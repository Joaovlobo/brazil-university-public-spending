# Cobre a conclusão da aquisição, da interpretação das unidades ao mart e à reprodução dos
# arquivos mensais do Portal.
import csv
import io
import json
import zipfile
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from test_analysis import END, START, observation, reference, snapshot

from public_spending.analysis.mart import build_mart, observation_record
from public_spending.analysis.rules import converted_values, triage, unit
from public_spending.pipeline.transparency import (
    announced_months,
    archive_rows,
    collect_transparency,
    link_rows,
)


@pytest.mark.parametrize(
    ("label", "dimension", "factor"),
    [
        ("Par", "pair", "1"),
        ("Par 2,00 UN", "pair", "1"),
        ("Teste", "test", "1"),
        ("Folha", "sheet", "1"),
        ("Saco 25,00 KG", "mass", "25"),
        ("Seringa 2,50 G", "mass", "0.0025"),
        ("Tubete 1,80 ML", "volume", "0.0018"),
        ("Pacote 250,00 FL", "sheet", "250"),
        ("Rolo 100,00 M", "length", "100"),
        ("Botijão 13,00 KG", "mass", "13"),
        ("Quilograma 1 KG", "mass", "1"),
        ("Galão 5 L", "volume", "5"),
    ],
)
def test_real_supply_forms_keep_dimensions_and_evidence(label, dimension, factor):
    row = observation(unit_original=label)
    normalized = unit(row)
    assert normalized["status"] == "known"
    assert normalized["dimension"] == dimension
    assert normalized["factor"] == Decimal(factor)
    assert normalized["evidence"]
    converted = converted_values(row, normalized)
    assert abs(
        Decimal(converted["price_after"]) * Decimal(factor) - row["observed_unit_price"]
    ) < Decimal("1e-20")
    assert Decimal(converted["quantity_after"]) == row["quantity"] * Decimal(factor)


def test_structured_capacity_and_conflicts_preserve_exclusions():
    row = observation(
        unit_original="Saco",
        structured_unit_name="SACO",
        structured_unit_capacity=Decimal(50),
        structured_capacity_unit="KG",
    )
    assert unit(row)["factor"] == 50
    assert unit(observation(unit_original="Saco"))["status"] == "unit_unknown"
    assert unit(observation(unit_original="KIT 10 UN"))["status"] == "unit_unknown"
    assert unit(observation(unit_original="Conjunto"))["status"] == "unit_unknown"
    assert unit(observation(unit_original="Saco 0 KG"))["status"] != "known"
    assert unit(observation(unit_original="Par 3 UN"))["status"] != "known"
    row["unit_original"] = "Saco 25 KG"
    assert unit(row)["status"] == "unit_capacity_requires_review"
    row["unit_original"] = "Caixa 50 KG"
    assert unit(row)["status"] == "unit_capacity_requires_review"
    decision, reasons = triage(
        observation(unit_original="Par"), reference(), START, END, "153045", "26233"
    )
    assert decision == "rejected" and "incompatible_unit_dimension" in reasons


def test_group_keys_canonicalize_capacity_but_separate_price_semantics():
    target = observation_record(
        observation(unit_original="Saco 25,00 KG"),
        "target",
        START,
        END,
        "153045",
        "26233",
    )
    ref = observation_record(
        reference(
            unit_original="SACO",
            unit_capacity=Decimal("25.00000000"),
            capacity_unit="KG",
        ),
        "reference",
        START,
        END,
        "153045",
        "26233",
    )
    assert target["conversion_factor"] == ref["conversion_factor"] == "25"
    assert target["candidate_group_id"] != ref["candidate_group_id"]
    row = observation(
        unit_original="Saco 25,00 KG", price_type="praticado_pesquisa_preco"
    )
    same_type = observation_record(row, "target", START, END, "153045", "26233")
    assert same_type["candidate_group_id"] == ref["candidate_group_id"]
    kg = observation_record(
        observation(unit_original="KG"), "target", START, END, "153045", "26233"
    )
    grams = observation_record(
        observation(unit_original="G", observed_unit_price=Decimal("0.1")),
        "target",
        START,
        END,
        "153045",
        "26233",
    )
    assert kg["candidate_group_id"] == grams["candidate_group_id"]
    assert kg["price_normalized"] == grams["price_normalized"]


# Confere que a cobertura mantém o universo completo e que os registros da UFC ficam fora da
# referência externa.
def test_mart_outputs_full_universe_and_excludes_target_from_external_groups(tmp_path):
    source = tmp_path / "source"
    snapshot(source)
    directory = source / "processed/test"
    import pyarrow as pa

    pq.write_table(
        pa.Table.from_pylist(
            [
                reference(),
                reference(item_id="own", institution_code="26233"),
                reference(item_id="wrong-unit", unit_original="Par"),
            ]
        ),
        directory / "references.parquet",
    )
    dest = tmp_path / "mart"
    dest.mkdir()
    target = observation(observation_id="target-observation")
    summary = build_mart(directory, dest, [target], START, END, "153045", "26233")
    assert summary["reference_observations"] == 3
    rows = pq.read_table(dest / "price_observations.parquet").to_pylist()
    assert len(rows) == 4 and rows[0]["price_original"] == 100
    assert rows[0]["price_normalized"] == Decimal(100)
    groups = pq.read_table(dest / "price_candidate_groups.parquet").to_pylist()
    assert not any(
        g["role"] == "reference" and g["scope"] == "target_institution" for g in groups
    )
    coverage = pq.read_table(dest / "price_candidate_coverage.parquet").to_pylist()[0]
    assert coverage["same_price_type_university_candidates"] == 0
    assert coverage["other_price_type_university_candidates"] == 1
    assert all(g["benchmark_validated"] is False for g in groups)
    assert (
        (dest / "price_observations.csv")
        .read_text(encoding="utf-8-sig")
        .startswith("observation_id,")
    )


# Cria um ZIP de teste com o esquema e os registros esperados pelo leitor do Portal.
def portal_archive(path: Path, headers=None, rows=None):
    headers = headers or [
        "Código UG",
        "Código Item Compra",
        "Código Vencedor",
        "Quantidade Item",
        "Valor Item",
    ]
    rows = rows or [
        ["153045", "1530450500001202500001", "supplier", "5", "100,00"],
        ["999999", "9999990500001202500001", "other", "5", "90,00"],
    ]
    stream = io.StringIO()
    writer = csv.writer(stream, delimiter=";")
    writer.writerow(headers)
    writer.writerows(rows)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("202501_ItemLicitação.csv", stream.getvalue().encode("cp1252"))
        archive.writestr(
            "202501_Licitação.csv",
            '"Código UG";"Número Licitação"\r\n'.encode("cp1252"),
        )


def test_portal_csv_filter_exact_item_link_and_price_non_substitution(tmp_path):
    path = tmp_path / "portal.zip"
    portal_archive(path)
    rows = list(
        archive_rows(path, "licitacoes", "202501", "153045", "https://official.test")
    )
    assert len(rows) == 1
    assert rows[0]["purchase_id"] == "15304505000012025"
    assert rows[0]["value_original"] == "100,00"
    source = tmp_path / "source"
    snapshot(source)
    # No approximate linkage to the fixture's different official identifier.
    linked = list(link_rows(rows, source, "test"))
    assert linked[0]["link_status"] == "item_not_in_snapshot"
    rows[0].update(item_id="target", purchase_id="target-p")
    linked = list(link_rows(rows, source, "test"))
    assert linked[0]["link_status"] == "exact_item_and_purchase"
    assert (
        linked[0]["value_comparison_status"]
        == "same_supplier_and_numeric_value_semantics_unverified"
    )
    assert "observed_unit_price" not in linked[0]
    assert "not_used_as_observed_unit_price" in rows[0]["value_semantics"]


def test_portal_fails_on_schema_drift_and_only_discovers_announced_months(tmp_path):
    path = tmp_path / "bad.zip"
    portal_archive(path, headers=["different"], rows=[["x"]])
    with pytest.raises(ValueError, match="Leiaute"):
        list(archive_rows(path, "licitacoes", "202501", "153045", "test"))
    html = 'arquivos.push({"ano" : "2024", "mes" : "04", "origem": "Licitacoes"});'
    assert announced_months(html) == {"202404"}


def test_portal_offline_replays_cached_archives_and_preserves_input_hashes(
    tmp_path, monkeypatch
):
    import httpx

    from public_spending.analysis.tables import digest

    source, output = tmp_path / "source", tmp_path / "portal"
    snapshot(source)
    prior = output / "prior"
    cache = output / "cache"
    prior.mkdir(parents=True)
    cache.mkdir()
    (prior / "licitacoes-listing.html").write_text('{"ano":"2025","mes":"01"}')
    (prior / "compras-listing.html").write_text('{"ano":"2026","mes":"01"}')
    archive = cache / "sample.zip"
    portal_archive(archive)
    (cache / "licitacoes-202501.json").write_text(
        json.dumps({"filename": archive.name, "sha256": digest(archive)})
    )

    def no_network(*args, **kwargs):
        raise AssertionError("Offline replay must not send requests")

    monkeypatch.setattr(httpx.Client, "send", no_network)
    result = collect_transparency(source, "test", output, offline=True)
    assert result["state"] == "partial" and result["inputs_unchanged"]
    assert result["record_count"] == 1
    assert result["archive_states"] == {"not_announced_by_source": 71, "complete": 1}
    assert result["financial_execution"] == "not_collected"
    dest = Path(result["directory"])
    assert all(
        digest(dest / name) == checksum
        for name, checksum in result["outputs_sha256"].items()
    )
