"""Falhas locais não bloqueiam a base; semântica e rastreabilidade são preservadas."""

import json
from decimal import Decimal
from pathlib import Path

import pytest
from test_analysis import END, START, observation, reference

from public_spending.analysis.consolidation import (
    build,
    classify,
    consolidate,
    verify_consolidation,
)
from public_spending.analysis.mart import OBSERVATION_FIELDS, observation_record
from public_spending.analysis.tables import digest, write_rows
from public_spending.pipeline.prepare import records

PARAMETERS = {
    "start": START,
    "end": END,
    "uasg": "153045",
    "cadastro_orgao": "26233",
}


# Cria um registro analítico da UFC ou de referência. Cada teste informa as variações relevantes.
def canonical(oid="t1", role="target", **updates):
    factory = reference if role == "reference" else observation
    row = observation_record(
        factory(item_id=oid, purchase_id="purchase-" + oid, **updates),
        role,
        START,
        END,
        "153045",
        "26233",
    )
    row["observation_id"] = oid
    row["reasons"] = json.dumps(row["reasons"])
    return row


def save(path, data):
    path.write_text(json.dumps(data))


# Monta os arquivos mínimos da coleta, da análise e da etapa documental dentro de um diretório
# temporário.
@pytest.fixture
def inputs(tmp_path):
    analysis, stage2 = tmp_path / "analysis", tmp_path / "stage2"
    analysis.mkdir()
    stage2.mkdir()
    rows = [
        canonical(price_type="praticado_pesquisa_preco", description_original=""),
        canonical("t2"),
        canonical("t3", unit_original="KIT"),
        canonical("t4", observed_unit_price=None),
        canonical("r1", "reference"),
        canonical("r2", "reference", institution_code="26233"),
        canonical("r3", "reference", institution_code=None),
        canonical("r4", "reference"),
    ]
    path = analysis / "price_observations.parquet"
    write_rows(path, rows, OBSERVATION_FIELDS)
    save(
        analysis / "analysis_manifest.json",
        {
            "state": "complete",
            "analysis_run_id": "analysis-test",
            "source_directory": str(tmp_path / "acquisition"),
            "inputs_unchanged": True,
            "inputs_sha256": {},
            "outputs_sha256": {path.name: digest(path)},
            "parameters": PARAMETERS,
        },
    )
    path = stage2 / "stage2_pairs.parquet"
    write_rows(
        path,
        [
            {
                "target_observation_id": "t2",
                "reference_observation_id": "r4",
                "final_decision": "insufficient_evidence",
            }
        ],
        ("target_observation_id", "reference_observation_id", "final_decision"),
    )
    save(
        stage2 / "stage2_manifest.json",
        {
            "state": "complete",
            "analysis_run_id": "analysis-test",
            "outputs_sha256": {path.name: digest(path)},
        },
    )
    return analysis, stage2


# Confere a publicação com cobertura parcial e verifica que cada observação ainda tem um estado na
# base.
def test_partial_data_is_released_with_full_coverage_and_without_false_approval(
    inputs, tmp_path
):
    analysis, stage2 = inputs
    before = digest(analysis / "price_observations.parquet")
    result = consolidate(analysis, stage2, tmp_path / "output")
    dest = Path(result["directory"])
    assert result["exploratory_analysis_ready"] is True
    assert result["validated_price_comparison_ready"] is False
    assert result["counts"]["target_included"] == 2
    assert result["counts"]["reference_included"] == 2
    assert result["counts"]["target_documentary_skipped"] == 1
    assert result["targets_with_same_type_university_candidates"] == 1
    assert result["targets_with_other_type_university_candidates"] == 0
    included = {
        r["observation_id"]: r for r in records(dest / "analysis_observations.parquet")
    }
    assert included["t1"]["price_original"] == Decimal(100)
    assert "description_missing" in json.loads(included["t1"]["quality_flags"])
    assert included["t2"]["comparison_eligible"] is False
    assert included["r4"]["comparison_eligible"] is False
    assert "r2" not in included and "r3" not in included
    assert len(list(records(dest / "target_coverage.parquet"))) == 4
    assert verify_consolidation(dest)["status"] == "verified"
    assert digest(analysis / "price_observations.parquet") == before
    assert not any(
        r["benchmark_validated"] for r in records(dest / "comparison_groups.parquet")
    )


# Exercita diferentes causas de exclusão para confirmar que a falha de uma observação fica
# restrita a ela.
@pytest.mark.parametrize(
    ("updates", "reason"),
    [
        ({"price_original": Decimal(0)}, "missing_or_nonpositive_price"),
        ({"price_original": Decimal("NaN")}, "missing_or_nonpositive_price"),
        ({"quantity": Decimal(-1)}, "missing_or_nonpositive_quantity"),
        ({"price_date": "2026-01-01"}, "outside_analysis_period"),
        ({"price_date": "invalid"}, "price_date_unknown"),
        ({"currency": "USD"}, "currency_not_brl"),
        ({"price_raw_path": None}, "identity_or_provenance_missing"),
        ({"conversion_factor": None}, "unit_or_conversion_unknown"),
    ],
)
def test_material_failures_remain_local_exclusions(updates, reason):
    row = classify({**canonical(), **updates}, PARAMETERS, {}, set())
    assert not row["eligible"] and reason in row["reasons"]


# A consolidação precisa manter separados eventos de preço, anos e apresentações comerciais
# distintos.
def test_price_concepts_years_and_packaging_stay_separate(inputs, tmp_path):
    analysis, stage2 = inputs
    rows = [
        canonical(price_type="praticado_pesquisa_preco"),
        canonical("r1", "reference"),
        canonical(
            "r2",
            "reference",
            price_type="homologado",
            original_fields='{"esfera":"F","situacaoCompraItemResultadoId":1}',
        ),
        canonical("r3", "reference", unit_original="CAIXA 10 UN"),
        canonical("r4", "reference", purchase_date="2024-03-02"),
    ]
    write_rows(analysis / "price_observations.parquet", rows, OBSERVATION_FIELDS)
    dest = tmp_path / "tables"
    dest.mkdir()
    summary = build(analysis, stage2, dest, PARAMETERS)
    coverage = next(records(dest / "target_coverage.parquet"))
    assert coverage["same_price_type_university_candidates"] == 1
    assert coverage["other_price_type_university_candidates"] == 1
    assert summary["validated_benchmarks"] == 0


# Compara a repetição idêntica de um evento com uma repetição em que os valores divergem.
@pytest.mark.parametrize("conflict", [False, True])
def test_repeated_event_is_never_counted_twice_and_conflicts_are_excluded(
    inputs, tmp_path, conflict
):
    analysis, stage2 = inputs
    row = canonical()
    duplicate = {**row, "price_original": Decimal(999)} if conflict else row
    write_rows(
        analysis / "price_observations.parquet", [row, duplicate], OBSERVATION_FIELDS
    )
    dest = tmp_path / "tables"
    dest.mkdir()
    result = build(analysis, stage2, dest, PARAMETERS)
    assert result["counts"]["target_duplicate_rows_removed"] == 1
    if conflict:
        assert result["counts"].get("target_included", 0) == 0
        assert result["exclusion_reasons"]["conflicting_duplicate_observation"] == 1
    else:
        assert result["counts"]["target_included"] == 1


# Altera saídas e entradas em sequência para verificar que a auditoria detecta as duas situações.
def test_verification_detects_changed_outputs_and_inputs(inputs, tmp_path):
    analysis, stage2 = inputs
    result = consolidate(analysis, stage2, tmp_path / "output")
    dest = Path(result["directory"])
    policy = dest / "policy.json"
    original = policy.read_bytes()
    policy.write_text("{}")
    with pytest.raises(ValueError, match="alterada"):
        verify_consolidation(dest)
    policy.write_bytes(original)
    (stage2 / "stage2_manifest.json").write_text("{}")
    with pytest.raises(ValueError, match="alterada"):
        verify_consolidation(dest)


# Garante que a consolidação preserve a pasta de aquisição e rejeite uma etapa documental de outra
# análise.
def test_output_cannot_modify_acquisition_and_stage2_must_match(inputs, tmp_path):
    analysis, stage2 = inputs
    with pytest.raises(ValueError, match="fora das entradas"):
        consolidate(analysis, stage2, analysis / "derived")
    manifest = json.loads((stage2 / "stage2_manifest.json").read_text())
    manifest["analysis_run_id"] = "different"
    save(stage2 / "stage2_manifest.json", manifest)
    with pytest.raises(ValueError, match="outra análise"):
        consolidate(analysis, stage2, tmp_path / "output")
