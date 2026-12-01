from decimal import Decimal
from pathlib import Path

from public_spending.analysis.triage import (
    assess_evidence,
    comparison_candidates,
    make_queue,
    portal_evidence,
    resolve_contract_events,
)


# Exercita valores unitários, totais publicados e repetições da mesma observação em arquivos
# mensais.
def test_portal_unit_total_and_repeated_contract_observations():
    item = {
        "item_id": "I-1",
        "purchase_id": "P-1",
        "item_kind": "material",
        "item_detail_present": True,
        "description_original": "Ar-condicionado split",
        "item_status": None,
    }
    base_row = {
        "resource": "ITEMCOMPRA",
        "uasg": "153045",
        "original_fields": "{}",
        "contract_number": "C-1",
        "quantity_original": "50",
        "value_original": "2.000,00",
        "description_original": None,
        "supplier_id": None,
        "raw_path": "archive.zip",
        "source_url": "https://example.test/",
        "member": "items.csv",
        "csv_line": 1,
    }
    header = {
        "original_fields": '{"Data Assinatura Contrato": "10/05/2024"}',
        "portal_record_id": "header",
        "member": "contracts.csv",
        "csv_line": 4,
        "supplier_id": "supplier",
    }
    contract = portal_evidence(
        {**base_row, "portal_record_id": "may", "month": "202405"}, item, [header]
    )
    repeated = portal_evidence(
        {**base_row, "portal_record_id": "jun", "month": "202406"}, item, [header]
    )
    tender = portal_evidence(
        {
            **base_row,
            "resource": "ITEMLICITACAO",
            "portal_record_id": "tender",
            "month": "202405",
            "value_original": "100.000,00",
            "contract_number": None,
        },
        item,
        [],
    )
    rows = [contract, repeated, tender]
    for row in rows:
        assess_evidence(row, "2023-01-01", "2025-12-31")
    resolve_contract_events(rows)
    assert contract["evidence_status"] == "duplicate_archive"
    assert repeated["evidence_status"] == "triage_ready"
    assert repeated["unit_original"] is None
    assert repeated["price_date"] == "2024-05-10"
    assert repeated["total_origin"] == "unit_price_times_quantity"
    assert tender["evidence_status"] == "review_required"
    assert tender["price_original"] is None
    assert tender["total_original"] == Decimal("100000")
    assert [(r["value_basis"], r["ranking_value"]) for r in make_queue([repeated])] == [
        ("total", Decimal("100000")),
        ("unit", Decimal("2000")),
    ]


# Dois registros do mesmo contrato com conteúdo conflitante precisam de conferência antes de
# seguir para a fila.
def test_conflicting_versions_of_a_contract_require_review():
    first = {
        "event_id": "event",
        "evidence_id": "first",
        "price_type": "contratual_portal",
        "price_original": Decimal("100"),
        "evidence_status": "triage_ready",
        "reasons": [],
    }
    second = {
        **first,
        "evidence_id": "second",
        "price_original": Decimal("110"),
        "reasons": [],
    }
    rows = [first, second]
    resolve_contract_events(rows)
    assert all(r["evidence_status"] == "review_required" for r in rows)
    assert all(r["reasons"] == ["contract_versions_differ"] for r in rows)


# Usa registros de compras diferentes e varia descrição e tipo de preço para testar o agrupamento
# de candidatos.
def test_candidate_groups_depend_on_text_price_type_and_distinct_purchases(
    tmp_path: Path,
):
    original = {
        "evidence_id": "first",
        "purchase_id": "purchase-1",
        "item_kind": "service",
        "item_detail_present": True,
        "catalog_code": "2020",
        "description_original": "Instalação split 12.000 BTU",
        "unit_original": "unidade",
        "analysis_year": "2024",
        "price_type": "homologado",
        "currency": "BRL",
    }
    rows = [
        original,
        {**original, "evidence_id": "same-purchase"},
        {**original, "evidence_id": "separate", "purchase_id": "purchase-2"},
        {
            **original,
            "evidence_id": "other-type",
            "purchase_id": "purchase-3",
            "price_type": "contratual_portal",
        },
        {
            **original,
            "evidence_id": "other-capacity",
            "purchase_id": "purchase-4",
            "description_original": "Instalação split 18.000 BTU",
        },
        {
            **original,
            "evidence_id": "no-detail",
            "purchase_id": "purchase-5",
            "item_detail_present": False,
        },
    ]
    assert not comparison_candidates(
        rows[:2], tmp_path, tmp_path, {"cadastro_orgao": "26233"}
    )
    members = comparison_candidates(
        rows, tmp_path, tmp_path, {"cadastro_orgao": "26233"}
    )
    assert {r["evidence_id"] for r in members} == {"first", "same-purchase", "separate"}
    assert rows[3]["candidate_group_id"] is None
    assert rows[4]["candidate_group_id"] is None
