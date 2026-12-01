import importlib
import json
from decimal import Decimal
from pathlib import Path

import httpx
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from test_analysis import END, START, reference, snapshot

from public_spending.analysis.enrichment import enrich_pilot
from public_spending.analysis.legacy import (
    inspect_legacy,
    number,
    proposed_identity,
    recover_legacy,
    supplier_identifier,
)
from public_spending.analysis.mart import observation_record
from public_spending.analysis.run import analyze
from public_spending.analysis.tables import digest
from public_spending.clients.compras import Compras
from public_spending.clients.http import HttpClient
from public_spending.config import Config
from public_spending.pipeline.prepare import records
from public_spending.storage import Store


# Prepara uma referência e seus registros oficiais correspondentes, com campos de fornecedor em
# formatos distintos.
@pytest.fixture
def legacy_case():
    observation = observation_record(
        reference(supplier_id="01234567000189"),
        "reference",
        START,
        END,
        "153045",
        "26233",
    )
    observation["observation_id"] = "r"
    item = {
        "id_compra": "ref-p",
        "id_compra_item": "ref",
        "codigo_item_material": 42,
        "uasg": "other-uasg",
        "cnpj_fornecedor": "01.234.567/0001-89",
        "unidade": "UNIDADE",
    }
    award = {
        "id_compra": "ref-p",
        "id_compra_item": "ref",
        "situacao_item": "homologado",
        "quantidade_item": "5",
        "unidade_fornecimento": "UNIDADE",
        "valor_homologado_item": "90",
        "dt_hom": "2025-03-02",
        "fornecedor_vencedor": None,
    }
    return observation, item, award


# Valores ambíguos, não finitos ou não positivos ficam fora dos valores numéricos utilizáveis.
@pytest.mark.parametrize(
    "value", ["6,91", "1.200,00", "NaN", "Infinity", "-1", "0", True, "R$ 6.91"]
)
def test_legacy_numbers_do_not_guess_format(value):
    assert number(value) is None


# CPF e CNPJ podem conter pontuação, mas precisam vir de um identificador explícito.
def test_legacy_supplier_identifier_is_not_inferred_from_name():
    assert supplier_identifier("01.234.567/0001-89") == "01234567000189"
    assert supplier_identifier("123.456.789-01") == "12345678901"
    assert supplier_identifier("EMPRESA 01234567000189") is None
    assert supplier_identifier("123") is None


# A correção de um zero inicial exige evidência no bruto e confirmação na resposta oficial.
def test_leading_zero_identity_requires_source_and_official_confirmation(legacy_case):
    observation, _, _ = legacy_case
    observation.update(
        purchase_id="8001406003572023", item_id="0800140600357202300003", uasg="080014"
    )
    raw = {
        "idCompra": 8001406003572023,
        "idCompraItem": observation["item_id"],
        "numeroItemCompra": 3,
        "codigoUasg": "080014",
    }
    candidate, proof = proposed_identity(observation, raw)
    assert candidate == "08001406003572023"
    effective = {
        **observation,
        "_legacy_purchase_id": candidate,
        "_legacy_identity_evidence": proof,
    }
    empty = inspect_legacy(effective, [], [], "6", START, END)
    assert empty["purchase_identity_rule"] == "unconfirmed_source_alias"
    item = {
        "id_compra": candidate,
        "id_compra_item": observation["item_id"],
        "co_uasg": 80014,
        "co_conjunto_materiais": 42,
        "no_unidade_medida": "UNIDADE",
    }
    found = inspect_legacy(effective, [item], [], "6", START, END)
    assert found["purchase_identity_rule"] == "confirmed_source_alias"
    assert found["purchase_id"] == observation["purchase_id"]
    assert found["official_purchase_id"] == candidate
    assert "legacy_uasg_conflict" not in found["remaining_blockers"]
    assert found["original_price"] == 90


# Modifica os campos de evidência para verificar quando o zero inicial deve continuar sem
# confirmação.
@pytest.mark.parametrize(
    "field,value",
    [
        ("idCompra", "8001406003572023"),
        ("idCompraItem", "unrelated"),
        ("numeroItemCompra", 4),
        ("codigoUasg", "153045"),
    ],
)
def test_leading_zero_is_not_padded_without_matching_source_evidence(field, value):
    observation = {
        "purchase_id": "8001406003572023",
        "item_id": "0800140600357202300003",
        "uasg": "080014",
    }
    raw = {
        "idCompra": 8001406003572023,
        "idCompraItem": observation["item_id"],
        "numeroItemCompra": 3,
        "codigoUasg": "080014",
    }
    raw[field] = value
    assert proposed_identity(observation, raw) == (observation["purchase_id"], {})


# Exercita cenários aritméticos que não bastam para identificar o significado do valor legado.
@pytest.mark.parametrize(
    "amount,quantity,relation",
    [
        ("90", "5", "equals_research_unit_value"),
        ("450", "5", "equals_research_line_total"),
        ("90", "1", "ambiguous_unit_or_total"),
        ("91", "5", "different_value"),
    ],
)
def test_legacy_amount_equality_never_promotes_price_type(
    legacy_case, amount, quantity, relation
):
    observation, item, award = legacy_case
    observation["quantity"] = Decimal(quantity)
    award.update(valor_homologado_item=amount, quantidade_item=quantity)
    check = inspect_legacy(observation, [item], [award], "5", START, END)
    assert check["recovery_status"] == "item_and_award_recovered"
    assert check["amount_relation"] == relation
    assert "legacy_amount_semantics_unverified" in check["remaining_blockers"]
    assert check["original_price_type"] == "praticado_pesquisa_preco"
    assert check["original_price"] == 90
    assert check["price_semantics_decision"] == "pending_documentary_review"


# Confere que fornecedor ausente ou identidade ambígua mantém a observação pendente.
def test_legacy_missing_supplier_and_ambiguous_ids_remain_pending(legacy_case):
    observation, item, award = legacy_case
    item["cnpj_fornecedor"] = None
    check = inspect_legacy(observation, [item], [award], "5", START, END)
    assert check["supplier_identity_status"] == "unverified"
    assert "legacy_supplier_unverified" in check["remaining_blockers"]
    check = inspect_legacy(observation, [item, dict(item)], [award], "5", START, END)
    assert check["item_identity_status"] == "ambiguous"
    assert "legacy_item_ambiguous" in check["remaining_blockers"]
    award["id_compra"] = "another-purchase"
    assert (
        inspect_legacy(observation, [item], [award], "5", START, END)[
            "award_identity_status"
        ]
        == "missing"
    )


# Exercita datas inválidas e versões conflitantes sem escolher um resultado por aproximação.
def test_legacy_conflicts_and_invalid_dates_are_not_cleared(legacy_case):
    observation, item, award = legacy_case
    item.update(
        codigo_item_material=43, uasg="different", cnpj_fornecedor="99999999000199"
    )
    award.update(situacao_item="cancelado", dt_hom="2025-99-99", quantidade_item="4")
    check = inspect_legacy(observation, [item], [award], "5", START, END)
    assert {
        "legacy_catmat_conflict",
        "legacy_uasg_conflict",
        "legacy_supplier_conflict",
        "legacy_award_not_homologated",
        "legacy_award_date_unknown",
        "legacy_quantity_conflict",
    } <= set(check["remaining_blockers"])
    award["dt_hom"] = "2024-01-01"
    assert (
        "legacy_award_date_outside_stratum"
        in inspect_legacy(observation, [item], [award], "5", START, END)[
            "remaining_blockers"
        ]
    )


# Um valor estimado de compra direta não comprova um resultado homologado.
def test_direct_purchase_estimate_is_not_used_as_award(legacy_case):
    observation, _, _ = legacy_case
    item = {
        "id_compra": "ref-p",
        "id_compra_item": "ref",
        "co_conjunto_materiais": 42,
        "co_uasg": "other-uasg",
        "qt_material_alt": 0,
        "vr_estimado_item": 9999,
        "no_unidade_medida": "UNIDADE",
    }
    check = inspect_legacy(observation, [item], [], "6", START, END)
    assert check["legacy_quantity_original"] == 0
    assert check["legacy_amount_original"] is None
    assert check["original_price"] == 90
    assert "legacy_award_route_not_available" in check["remaining_blockers"]


# Uma resposta truncada de rota por identificador deve gerar erro, pois a rota não documenta
# paginação.
def test_legacy_award_id_route_never_adds_pagination(tmp_path):
    def handler(request):
        assert dict(request.url.params) == {"id_compra": "p"}
        return httpx.Response(
            200, json={"resultado": [], "totalRegistros": 0, "totalPaginas": 2}
        )

    http = HttpClient(Config(rate=1e12, retries=0), httpx.MockTransport(handler))
    store = Store(tmp_path)
    with pytest.raises(ValueError, match="truncada"):
        Compras(http, store).rows("legacy_awards", {"id_compra": "p"})
    http.close()
    store.db.close()


# Monta os dados da análise, do enriquecimento e da aquisição documental com respostas simuladas.
def test_legacy_recovery_preserves_snapshots_and_replays_cache(tmp_path, monkeypatch):
    root = tmp_path / "source"
    snapshot(root)
    pq.write_table(
        pa.Table.from_pylist(
            [reference(original_fields='{"esfera":"F","modalidade":5}')]
        ),
        root / "processed/test/references.parquet",
    )
    analysis = Path(analyze(root, "test", tmp_path / "analysis")["directory"])
    config = Config(rate=1e12, retries=0)
    empty = httpx.MockTransport(
        lambda request: httpx.Response(
            200, json={"resultado": [], "totalRegistros": 0, "totalPaginas": 1}
        )
    )
    monkeypatch.setattr(
        "public_spending.analysis.enrichment.HttpClient",
        lambda config: HttpClient(config, empty),
    )
    enrichment = Path(
        enrich_pilot(analysis, tmp_path / "enrichment", config)["directory"]
    )
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    collector = importlib.import_module("collect_pilot_documents")
    documents = Path(
        collector.collect(analysis, enrichment, tmp_path / "documents", 0, True)[
            "directory"
        ]
    )
    assert all(
        "control_status" in row
        for row in records(documents / "document_acquisition_queue.parquet")
    )
    before = {
        p: digest(p)
        for directory in (analysis, enrichment, documents)
        for p in directory.iterdir()
    }
    calls = []

    def handler(request):
        calls.append(str(request.url))
        assert dict(request.url.params) == {
            "id_compra": "ref-p",
            "id_compra_item": "ref",
        }
        item = {
            "id_compra": "ref-p",
            "id_compra_item": "ref",
            "codigo_item_material": 42,
            "uasg": "other-uasg",
            "unidade": "UNIDADE",
        }
        if "4.1_consultarItensPregoes_Id" in request.url.path:
            item = {
                "id_compra": "ref-p",
                "id_compra_item": "ref",
                "situacao_item": "homologado",
                "valor_homologado_item": "90",
                "quantidade_item": "5",
                "dt_hom": "2025-03-02",
                "unidade_fornecimento": "UNIDADE",
            }
        return httpx.Response(
            200, json={"resultado": [item], "totalRegistros": 1, "totalPaginas": 1}
        )

    monkeypatch.setattr(
        "public_spending.analysis.legacy.HttpClient",
        lambda config: HttpClient(config, httpx.MockTransport(handler)),
    )
    output = tmp_path / "legacy"
    online = recover_legacy(analysis, enrichment, documents, output, config)
    assert len(calls) == 2
    assert online["observations_planned"] == online["observations_checked"] == 2
    assert online["recovery_counts"] == {
        "route_unresolved": 1,
        "item_and_award_recovered": 1,
    }
    assert online["blocker_counts"]["legacy_supplier_unverified"] == 2
    # Repete a recuperação em modo offline e verifica o reaproveitamento das respostas e a
    # integridade das entradas.
    offline = recover_legacy(
        analysis, enrichment, documents, output, config, offline=True
    )
    assert len(calls) == 2
    assert offline["documents_sha256"] == online["documents_sha256"]
    assert offline["pilot_observations"] == 2
    assert offline["statistical_analysis_ready"] is False
    assert {p: digest(p) for p in before} == before
    row = next(
        r
        for r in records(Path(offline["directory"]) / "legacy_checks.parquet")
        if r["role"] == "reference"
    )
    assert row["original_price_type"] == "praticado_pesquisa_preco"
    assert row["price_semantics_decision"] == "pending_documentary_review"
    limited = recover_legacy(
        analysis, enrichment, documents, output, config, limit=1, offline=True
    )
    assert limited["state"] == "partial"
    assert (
        len(list(records(Path(limited["directory"]) / "legacy_coverage.parquet"))) == 2
    )
    verifier = importlib.import_module("verify_validation")
    assert verifier.verify(Path(offline["directory"]))["status"] == "verified"
    manifest_path = documents / "document_manifest.json"
    metadata = json.loads(manifest_path.read_text())
    metadata["analysis_run_id"] = "wrong"
    manifest_path.write_text(json.dumps(metadata))
    with pytest.raises(ValueError, match="análises diferentes"):
        recover_legacy(analysis, enrichment, documents, output, config)
