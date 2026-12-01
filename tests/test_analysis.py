# Usa observações sintéticas para exercitar as regras do piloto e verificar a geração offline
# das tabelas.
import json
from decimal import Decimal

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from public_spending.analysis.rules import (
    attributes,
    converted_values,
    eligibility,
    institution,
    search_text,
    triage,
    unit,
)
from public_spending.analysis.run import analyze, deduplicate_references, digest

START, END = "2023-01-01", "2025-12-31"


# Fornece um registro da UFC com padrões conhecidos para isolar o efeito de cada variação no
# teste.
def observation(**updates):
    row = {
        "item_id": "target",
        "purchase_id": "target-p",
        "catmat": "42",
        "catalog_class": "7010",
        "catalog_group": "70",
        "material_or_service": "M",
        "description_original": "Microcomputador, memória RAM: 16 GB, modelo: A1",
        "unit_original": "UNIDADE",
        "quantity": Decimal(5),
        "observed_unit_price": Decimal(100),
        "estimated_unit_price": Decimal(999),
        "price_type": "homologado",
        "currency": "BRL",
        "result_date": "2025-03-01",
        "result_in_period": True,
        "supplier_id": "supplier",
        "status_source": "Informado",
        "price_raw_path": "raw/result.json",
        "item_raw_path": "raw/item.json",
        "brand_original": "example",
        "price_original_fields": json.dumps({"situacaoCompraItemResultadoId": 1}),
        "other_university_candidates_same_catmat_year": 1,
    }
    return dict(row, **updates)


# Fornece o lado externo do par, permitindo trocar características sem recriar a observação
# inteira.
def reference(**updates):
    row = {
        "item_id": "ref",
        "purchase_id": "ref-p",
        "catmat": "42",
        "description_original": "Microcomputador, memória RAM: 16 GB, modelo: A1",
        "unit_original": "UNIDADE",
        "quantity": Decimal(5),
        "reference_unit_price": Decimal(90),
        "price_type": "praticado_pesquisa_preco",
        "currency": "BRL",
        "brand": "example",
        "purchase_date": "2025-03-02",
        "result_date": "2025-03-02",
        "supplier_id": "other-supplier",
        "uasg": "other-uasg",
        "institution_code": "other-code",
        "status_source": None,
        "institution_name": "UNIVERSIDADE FEDERAL DA BAHIA",
        "raw_path": "raw/ref.json",
        "original_fields": json.dumps({"esfera": "F"}),
        "source_key": "ref-key",
    }
    return dict(row, **updates)


def test_ranges_and_brand_are_not_converted_into_exact_configuration():
    row = observation(
        description_original="Notebook, memória RAM superior a 8 GB, garantia on site 36 meses"
    )
    parsed = attributes(row)
    assert parsed["description_original"] == row["description_original"]
    ram = next(e for e in parsed["attribute_evidence"] if e["attribute"] == "ram")
    assert ram["value"] == "SUPERIOR A 8 GB"
    assert row["description_original"][slice(*ram["span"])] == ram["excerpt"]
    assert not any(e["attribute"] == "model" for e in parsed["attribute_evidence"])
    assert search_text("1,5 L") != search_text("15 L")


def test_unit_conversions_need_explicit_content_and_preserve_source():
    bare = unit(observation())
    assert bare["factor"] == 1 and bare["capacity_original"] is None
    assert unit(observation(unit_original="CAIXA"))["status"] == "unit_unknown"
    assert unit(observation(unit_original="KIT"))["factor"] is None
    packaged = observation(
        unit_original="CAIXA 10 UN", observed_unit_price=Decimal(100)
    )
    converted = converted_values(packaged, unit(packaged))
    assert Decimal(converted["price_after"]) == 10
    assert Decimal(converted["quantity_after"]) == 50
    assert packaged["observed_unit_price"] == 100
    structured = unit(
        observation(
            unit_original="FRASCO",
            structured_unit_capacity=Decimal(500),
            structured_capacity_unit="ML",
        )
    )
    assert structured["factor"] == Decimal("0.5")
    assert unit(observation(structured_unit_capacity=Decimal(10)))["status"] != "known"
    assert (
        unit(observation(structured_unit_capacity=Decimal(0)))["capacity_original"] == 0
    )


def test_conflicting_unit_evidence_is_not_converted():
    assert unit(observation(structured_unit_name="FRASCO"))["status"] != "known"
    assert (
        unit(
            observation(
                unit_original="FRASCO 500 ML",
                structured_unit_capacity=Decimal(1),
                structured_capacity_unit="L",
            )
        )["status"]
        != "known"
    )
    assert unit(observation(structured_unit_capacity=Decimal(-1)))["status"] != "known"


def test_exact_specification_conflict_is_rejected_but_ranges_need_review():
    target = observation(description_original="Computador, memória RAM: 16 GB")
    ref = reference(description_original="Computador, memória RAM: 8 GB")
    assert (
        "different_specification"
        in triage(target, ref, START, END, "153045", "26233")[1]
    )
    ref["description_original"] = "Computador, memória RAM superior a 8 GB"
    assert triage(target, ref, START, END, "153045", "26233")[0] == "needs_review"


def test_same_description_different_pack_content_remains_incompatible():
    target = observation(unit_original="CAIXA 10 UN")
    ref = reference(unit_original="CAIXA 20 UN")
    assert (
        "incompatible_packaging"
        in triage(target, ref, START, END, "153045", "26233")[1]
    )


@pytest.mark.parametrize(
    ("updates", "reason"),
    [
        ({"observed_unit_price": None}, "missing_or_nonpositive_price"),
        (
            {"result_date": "2026-01-01", "result_in_period": False},
            "outside_analysis_period",
        ),
        ({"quantity": Decimal(0)}, "missing_or_nonpositive_quantity"),
        ({"unit_original": None}, "unit_unknown"),
        ({"currency": "USD"}, "currency_not_brl"),
        (
            {"price_original_fields": '{"situacaoCompraItemResultadoId":2}'},
            "cancelled_or_inactive",
        ),
        (
            {
                "price_original_fields": '{"situacaoCompraItemResultadoId":1,"dataCancelamentoPncp":"2025-01-01"}'
            },
            "cancelled_or_inactive",
        ),
        (
            {
                "price_original_fields": '{"situacaoCompraItemResultadoId":1,"moedaEstrangeiraId":1}'
            },
            "foreign_currency_in_source",
        ),
    ],
)
def test_ineligible_observations_keep_explicit_reasons(updates, reason):
    assert reason in eligibility(observation(**updates), START, END)


def test_own_institution_other_uasg_and_hospitals_stay_separate():
    assert (
        institution(reference(institution_code="26233"), "153045", "26233")[0]
        == "target_institution"
    )
    assert (
        institution(
            reference(
                institution_name="Universidade Federal do Ceará",
                institution_code="incorrect",
            ),
            "153045",
            "26233",
        )[0]
        == "target_institution"
    )
    assert (
        institution(
            reference(institution_name="EMPRESA BRASILEIRA DE SERVIÇOS HOSPITALARES"),
            "153045",
            "26233",
        )[0]
        == "hospital_or_ebserh"
    )


@pytest.mark.parametrize(
    ("updates", "reason"),
    [
        ({"institution_code": "26233"}, "same_institution"),
        ({"purchase_date": "2024-03-01"}, "outside_time_window"),
        ({"description_original": "Microcomputador, modelo: B2"}, "different_model"),
        ({"unit_original": "CAIXA 10 UN"}, "incompatible_packaging"),
        ({"unit_original": "LITRO"}, "incompatible_unit_dimension"),
        ({"status_source": "Cancelado"}, "reference_cancelled_or_inactive"),
    ],
)
def test_known_incompatible_pairs_are_rejected(updates, reason):
    decision, reasons = triage(
        observation(), reference(**updates), START, END, "153045", "26233"
    )
    assert decision == "rejected" and reason in reasons


def test_identical_description_and_close_prices_cannot_approve_equivalence():
    target, ref = observation(), reference()
    decision, reasons = triage(target, ref, START, END, "153045", "26233")
    assert decision == "needs_review" and "different_price_type" in reasons
    ref["reference_unit_price"] = Decimal(999999)
    assert triage(target, ref, START, END, "153045", "26233") == (decision, reasons)


def test_duplicate_observation_preserves_origins_and_does_not_create_independence():
    first, second = reference(), reference(raw_path="raw/another-source.json")
    deduped = deduplicate_references([first, second])
    assert len(deduped) == 1 and len(deduped[0]["origins"]) == 2
    assert not deduped[0]["duplicate_conflict"]
    second["reference_unit_price"] = Decimal(999)
    assert deduplicate_references([first, second])[0]["duplicate_conflict"]


# Prepara os arquivos locais necessários para percorrer a análise completa em um diretório
# temporário.
def snapshot(root):
    directory = root / "processed/test"
    reports = root / "reports"
    directory.mkdir(parents=True)
    reports.mkdir()
    item = {
        "item_id": "target",
        "purchase_id": "target-p",
        "material_or_service": "M",
        "catmat": "42",
        "source_url": "https://official.test/items",
        "raw_path": "raw/item.json",
        "source_key": "item-key",
        "original_fields": "{}",
    }
    award = {
        "item_id": "target",
        "purchase_id": "target-p",
        "supplier_id": "supplier",
        "homologated_unit_price": Decimal(100),
        "raw_path": "raw/result.json",
        "result_date": "2025-03-01",
        "source_key": "result-key",
        "source_url": "https://official.test/results",
        "original_fields": json.dumps({"situacaoCompraItemResultadoId": 1}),
    }
    service = dict(item, item_id="service", material_or_service="S", catmat=None)
    datasets = {
        "items": [item, service],
        "results": [award],
        "references": [reference()],
        "target_price_observations": [observation()],
    }
    for name, rows in datasets.items():
        pq.write_table(pa.Table.from_pylist(rows), directory / f"{name}.parquet")
    report = {
        "run_id": "test",
        "state": "complete",
        "errors": [],
        "counts": {name: len(rows) for name, rows in datasets.items()},
        "effective_config": {
            "start": START,
            "end": END,
            "uasg": "153045",
            "orgao": "26233",
        },
    }
    (reports / "test.json").write_text(json.dumps(report))
    (reports / "test-integrity.json").write_text(
        json.dumps({"run_id": "test", "status": "verified"})
    )


def test_offline_analysis_preserves_inputs_and_denominators_and_empty_schema(
    tmp_path, monkeypatch
):
    root, output = tmp_path / "source", tmp_path / "analysis"
    snapshot(root)
    before = {str(p): digest(p) for p in root.rglob("*") if p.is_file()}
    import httpx

    def no_network(*args, **kwargs):
        raise AssertionError("Analysis must be offline")

    monkeypatch.setattr(httpx.Client, "send", no_network)
    result = analyze(root, "test", output)
    assert result["target_items"] == 2
    assert result["eligible_target_items"] == 1
    assert result["baseline_university_candidate_fate"] == {"needs_review": 1}
    assert result["pair_decisions"] == {"needs_review": 1}
    assert {str(p): digest(p) for p in root.rglob("*") if p.is_file()} == before
    dest = output / result["analysis_run_id"]
    manifest = json.loads((dest / "analysis_manifest.json").read_text())
    assert manifest["state"] == "complete" and manifest["inputs_unchanged"]
    assert all(
        digest(dest / name) == value
        for name, value in manifest["outputs_sha256"].items()
    )
    assert (
        pq.read_table(dest / "comparison_pairs.parquet").to_pylist()[0][
            "reference_price"
        ]
        == 90
    )
    assert pq.read_table(dest / "eligibility.parquet").num_rows == 2
    # A snapshot without a computer pilot still produces readable, typed empty tables.
    prepared_path = root / "processed/test/target_price_observations.parquet"
    pq.write_table(
        pa.Table.from_pylist([observation(catalog_class="9999")]), prepared_path
    )
    empty_result = analyze(root, "test", output)
    empty = output / empty_result["analysis_run_id"] / "comparison_pairs.parquet"
    assert pq.read_table(empty).num_rows == 0
    assert "pair_id" in pq.read_schema(empty).names


def test_analysis_refuses_to_write_in_acquisition_and_requires_verified_complete_snapshot(
    tmp_path,
):
    root = tmp_path / "source"
    snapshot(root)
    with pytest.raises(ValueError, match="fora do diretório"):
        analyze(root, "test", root / "analysis")
    (root / "reports/test-integrity.json").write_text(
        '{"run_id":"test","status":"failed"}'
    )
    with pytest.raises(ValueError, match="verify_collection"):
        analyze(root, "test", tmp_path / "analysis")
    with pytest.raises(ValueError, match="inválido"):
        analyze(root, "../test", tmp_path / "analysis")
