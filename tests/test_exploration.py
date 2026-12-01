# Exercita a seleção de grupos, as estatísticas e a preservação do recorte e das fontes no
# relatório.
"""Exploração separa conceitos e produtos e reproduz os denominadores dos gráficos."""

import json
from decimal import Decimal
from pathlib import Path

import pytest
from test_consolidation import PARAMETERS, canonical, inputs  # noqa: F401

from public_spending.analysis.consolidation import consolidate
from public_spending.analysis.enrichment import CHECK_FIELDS, check_reference
from public_spending.analysis.exploration import (
    description_key,
    explore,
    group_statistics,
    official_observation,
    product_key,
    select_groups,
    usable_description,
    verify_exploration,
)
from public_spending.analysis.mart import OBSERVATION_FIELDS
from public_spending.analysis.tables import digest, write_rows
from public_spending.pipeline.prepare import records


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, default=str))


# Simula um resultado oficial com seus próprios campos para testar a criação de uma nova
# observação.
def recovered(parent, *, unit="UNIDADE", **result_updates):
    item = {
        "idCompra": parent["purchase_id"],
        "idCompraItem": parent["item_id"],
        "codItemCatalogo": int(parent["catmat"]),
        "codigoClasse": 7010,
        "materialOuServico": "M",
        "unidadeMedida": unit,
        "descricaodetalhada": parent["description_original"],
        "_raw_path": "raw/item.json",
    }
    result = {
        "idCompra": parent["purchase_id"],
        "idCompraItem": parent["item_id"],
        "niFornecedor": parent["supplier_id"],
        "quantidadeHomologada": "5",
        "valorUnitarioHomologado": "12",
        "valorTotalHomologado": "60",
        "situacaoCompraItemResultadoId": 1,
        "dataResultadoPncp": "2025-03-02",
        "sequencialResultado": 1,
        "_raw_path": "raw/result.json",
        **result_updates,
    }
    institution = {
        "codigoUasg": parent["uasg"],
        "codigoOrgao": parent["institution_code"],
        "nomeUasg": parent["institution_name"],
        "_raw_path": "raw/org.json",
    }
    check = check_reference(
        parent, [item], [result], [institution], PARAMETERS["start"], PARAMETERS["end"]
    )
    for key in ("official_item", "official_result", "official_institution", "issues"):
        check[key] = json.dumps(check[key])
    return check


# Reúne os insumos mínimos para executar a exploração e verificar o relatório resultante.
@pytest.fixture
def dataset(inputs, tmp_path):  # noqa: F811
    analysis, stage2 = inputs
    rows = list(records(analysis / "price_observations.parquet"))
    # t1 is described and homologated; r1 remains the original price-research observation.
    rows[0] = canonical("t1")
    write_rows(analysis / "price_observations.parquet", rows, OBSERVATION_FIELDS)
    base = json.loads((analysis / "analysis_manifest.json").read_text())
    base["outputs_sha256"]["price_observations.parquet"] = digest(
        analysis / "price_observations.parquet"
    )
    save(analysis / "analysis_manifest.json", base)
    consolidation = consolidate(analysis, stage2, tmp_path / "consolidated")
    enriched = tmp_path / "enrichment"
    enriched.mkdir()
    parent = next(r for r in rows if r["observation_id"] == "r1")
    check = recovered(parent)
    write_rows(enriched / "price_semantics_checks.parquet", [check], CHECK_FIELDS)
    cache = tmp_path / "cache"
    for key in ("official_item", "official_result", "official_institution"):
        raw = json.loads(check[key])
        save(cache / raw["_raw_path"], raw)
    save(
        enriched / "enrichment_manifest.json",
        {
            "state": "complete",
            "analysis_run_id": base["analysis_run_id"],
            "analysis_manifest_sha256": digest(analysis / "analysis_manifest.json"),
            "cache_directory": str(cache),
            "outputs_sha256": {
                "price_semantics_checks.parquet": digest(
                    enriched / "price_semantics_checks.parquet"
                )
            },
            "documents_sha256": {
                str(p.relative_to(cache)): digest(p) for p in cache.rglob("*.json")
            },
        },
    )
    return Path(consolidation["directory"]), enriched


def test_descriptions_preserve_numeric_punctuation_ranges_and_qualifiers():
    assert description_key("Resina, cor: BRANCA") == description_key(
        "resina; cor branca"
    )
    assert description_key("Frasco 1,5 L") != description_key("Frasco 15 L")
    assert description_key("Memória superior a 8 GB") != description_key("Memória 8 GB")
    assert description_key("RAM 8-16 GB") != description_key("RAM 16 GB")
    assert not usable_description("Objeto: Aquisição de equipamentos")
    assert not usable_description("  ")


def test_official_price_is_a_new_observation_with_its_own_unit_and_value(tmp_path):
    parent = canonical("r1", "reference")
    check = recovered(parent, unit="FRASCO 500 ML")
    row, reasons = official_observation(check, PARAMETERS, tmp_path, parent)
    assert not reasons
    assert row["price_type"] == "homologado"
    assert row["price_original"] == Decimal(12)
    assert row["price_original"] != parent["price_original"]
    assert Decimal(row["price_normalized_exact"]) == Decimal(24)
    assert row["parent_reference_observation_id"] == "r1"
    assert row["observation_id"] != "r1"
    assert row["price_raw_path"] == "raw/result.json"
    assert parent["price_type"] == "praticado_pesquisa_preco"


@pytest.mark.parametrize(
    "updates",
    [
        {"dataCancelamentoPncp": "2025-04-01"},
        {"niFornecedor": "different-vendor"},
        {"moedaEstrangeiraId": 1},
        {"dataResultadoPncp": "2026-03-02"},
    ],
)
def test_cached_success_does_not_override_conflicts_in_official_records(
    tmp_path, updates
):
    parent = canonical("r1", "reference")
    check = recovered(parent, **updates)
    check["status"] = "official_result_recovered"
    row, reasons = official_observation(check, PARAMETERS, tmp_path, parent)
    assert row is None and reasons


def test_group_identity_never_merges_price_concepts_years_units_or_descriptions():
    row = canonical()
    for update in (
        {"price_type": "praticado_pesquisa_preco"},
        {"analysis_year": "2024"},
        {"packaging_content_key": "10"},
        {"base_unit": "kg"},
        {"description_original": "Microcomputador, memória RAM: 8 GB"},
    ):
        assert product_key(row) != product_key({**row, **update})


@pytest.mark.parametrize(
    ("uasg_name", "expected_scope"),
    [
        ("PRÓ-REITORIA DE ADMINISTRAÇÃO", "other_university_candidate"),
        ("HOSPITAL UNIVERSITÁRIO", "hospital_or_ebserh"),
        ("MATERNIDADE ESCOLA", "hospital_or_ebserh"),
    ],
)
def test_official_unit_names_do_not_erase_university_identity_or_hospital_context(
    tmp_path, uasg_name, expected_scope
):
    parent = canonical("r1", "reference")
    check = recovered(parent)
    institution = json.loads(check["official_institution"])
    institution["nomeUasg"] = uasg_name
    check["official_institution"] = json.dumps(institution)
    row, reasons = official_observation(check, PARAMETERS, tmp_path, parent)
    assert not reasons and row["scope"] == expected_scope
    assert row["institution_name"] == parent["institution_name"]
    assert row["official_uasg_name"] == uasg_name


def test_selection_is_independent_of_price_values():
    a, b = canonical("a"), canonical("b", catmat="43")
    a.update(eligible=True, comparison_eligible=True)
    b.update(eligible=True, comparison_eligible=True)
    ref = {
        **a,
        "observation_id": "r",
        "role": "reference",
        "scope": "other_university_candidate",
        "institution_code": "other",
        "purchase_id": "other-p",
    }
    groups = {product_key(a): [a, ref], product_key(b): [b]}
    categories = [
        {
            "catalog_class": "7010",
            "described_count": 2,
            "distinct_purchases": 2,
            "included_count": 2,
        }
    ]
    before = [
        r["exploratory_group_id"]
        for r in select_groups(groups, categories, 1)
        if r["selected"]
    ]
    a["price_original"], ref["price_original"], b["price_original"] = (
        Decimal("999999"),
        Decimal("0.01"),
        Decimal("1000000"),
    )
    after = [
        r["exploratory_group_id"]
        for r in select_groups(dict(reversed(list(groups.items()))), categories, 1)
        if r["selected"]
    ]
    assert before == after


def test_descriptive_statistics_use_exact_values_and_keep_purchases_distinct():
    a = canonical("a")
    b = {
        **a,
        "observation_id": "b",
        "price_normalized_exact": "200",
        "supplier_id": "other",
    }
    result = group_statistics("g", [a, b])[0]
    assert result["price_median"] == Decimal(150)
    assert result["observation_count"] == 2 and result["distinct_purchases"] == 1
    assert result["distinct_suppliers"] == 2 and not result["benchmark_validated"]


def test_end_to_end_report_and_tables_preserve_sources_and_denominators(
    dataset, tmp_path
):
    consolidated, enriched = dataset
    before = digest(consolidated / "analysis_observations.parquet")
    result = explore(
        consolidated, tmp_path / "exploration", enrichment=enriched, category_limit=1
    )
    dest = Path(result["directory"])
    assert result["selected_groups"] == 1
    assert result["selected_targets"] == 1 and result["selected_references"] == 1
    assert result["official_observations"] == 1
    assert result["target_universe"] == 4
    assert result["targets_with_described_matching_universities"] == 1
    assert verify_exploration(dest)["status"] == "verified"
    assert digest(consolidated / "analysis_observations.parquet") == before
    report = (dest / "report.html").read_text()
    assert "<svg" in report and '<html lang="pt-BR"' in report
    assert "cdn." not in report and "<script src=" not in report
    assert len(list((dest / "figures").glob("*.png"))) == 6
    assert (
        sum(r["observation_count"] for r in records(dest / "coverage_by_year.parquet"))
        == 4
    )
    original = (dest / "policy.json").read_bytes()
    (dest / "policy.json").write_text("{}")
    with pytest.raises(ValueError, match="alterada"):
        verify_exploration(dest)
    (dest / "policy.json").write_bytes(original)
    (enriched / "price_semantics_checks.parquet").write_bytes(b"changed")
    with pytest.raises(ValueError, match="alterada"):
        verify_exploration(dest)


def test_exploration_without_enrichment_does_not_mix_homologated_with_research(
    dataset, tmp_path
):
    consolidated, _ = dataset
    result = explore(consolidated, tmp_path / "exploration", category_limit=1)
    assert result["selected_groups"] == 1 and result["selected_references"] == 0
    assert result["official_observations"] == 0
    assert result["targets_with_described_matching_universities"] == 0


def test_output_guard_and_lineage_checks(dataset, tmp_path):
    consolidated, enriched = dataset
    with pytest.raises(ValueError, match="fora dos dados"):
        explore(consolidated, consolidated / "overwrite", enrichment=enriched)
    with pytest.raises(ValueError, match="uma a doze"):
        explore(consolidated, tmp_path / "output", category_limit=0)
    meta = json.loads((enriched / "enrichment_manifest.json").read_text())
    meta["analysis_run_id"] = "another-analysis"
    save(enriched / "enrichment_manifest.json", meta)
    with pytest.raises(ValueError, match="outra análise"):
        explore(consolidated, tmp_path / "output", enrichment=enriched)
