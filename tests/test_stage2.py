"""A liberação exige consenso, provas completas e a cobertura preservada."""

import copy
import json
from pathlib import Path

import pytest

from public_spending.analysis.stage2 import (
    DIMENSIONS,
    consensus,
    coverage_status,
    finalize,
    validate_review,
    verify_stage2,
)
from public_spending.analysis.tables import digest, write_rows
from public_spending.pipeline.prepare import records


def save(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, default=str))


# Gera um parecer de teste com cinco dimensões de evidência para cada membro do par.
def review(tmp_path: Path, decision: str = "accepted", author: str = "primary") -> dict:
    proof = tmp_path / "official.json"
    proof.write_text('{"item":"i1","unit":"litro"}')
    evidence = [
        {
            "observation_id": oid,
            "dimension": dim,
            "path": str(proof),
            "sha256": digest(proof),
            "source_url": "https://example.gov/official",
            "locator": "$.item, $.unit",
            "excerpt": "item i1, litro",
        }
        for oid in ("t1", "r1")
        for dim in DIMENSIONS
    ]
    return {
        "pair_id": "p1",
        "target_observation_id": "t1",
        "reference_observation_id": "r1",
        "rule_version": "v1",
        "decision": decision,
        "reviewer_id": author,
        "method": "automated",
        "reviewed_at": "2026-11-16T10:00:00+00:00",
        "justification": "Decisão de teste, sem certificação substantiva pelo código.",
        "dimension_assessments": {
            side: {dim: {"status": "supported"} for dim in DIMENSIONS}
            for side in ("target", "reference")
        },
        "evidence": evidence,
    }


# Retira uma evidência da referência para conferir se a validação exige cobertura dos dois
# membros.
def test_acceptance_requires_both_members_and_all_dimensions(tmp_path):
    row = review(tmp_path)
    row["evidence"] = [
        e
        for e in row["evidence"]
        if not (e["observation_id"] == "r1" and e["dimension"] == "conditions")
    ]
    with pytest.raises(ValueError, match="cinco dimensões"):
        validate_review(row, row, {})


# A avaliação da dimensão também precisa ser positiva. A presença de um anexo por si só não
# autoriza a aceitação.
@pytest.mark.parametrize("side", ["target", "reference", "comparison"])
def test_presence_of_evidence_does_not_override_negative_assessment(tmp_path, side):
    row = review(tmp_path)
    row["dimension_assessments"].setdefault(
        side, {d: {"status": "supported"} for d in DIMENSIONS}
    )
    row["dimension_assessments"][side]["product"]["status"] = "insufficient_evidence"
    with pytest.raises(ValueError, match="insuficiente"):
        validate_review(row, row, {})


# Verifica que o documento precisa manter o hash e que o parecer precisa apontar para o mesmo par.
def test_evidence_tampering_and_pair_substitution_are_rejected(tmp_path):
    row = review(tmp_path)
    Path(row["evidence"][0]["path"]).write_text("alterado")
    with pytest.raises(ValueError, match="alterada"):
        validate_review(row, row, {})
    wrong_pair = {**row, "reference_observation_id": "another"}
    with pytest.raises(ValueError, match="outro par"):
        validate_review(row, wrong_pair, {})


def test_structured_page_locator_is_preserved_in_independent_evidence(tmp_path):
    row = review(tmp_path)
    row["evidence"][0]["locator"] = {"member": "TR.pdf", "page": 3, "item": 11}
    validate_review(row, row, {})


# O consenso só é avaliado entre revisores distintos. Decisões divergentes ficam pendentes.
def test_distinct_reviewers_and_unresolved_disagreement(tmp_path):
    a = review(tmp_path)
    with pytest.raises(ValueError, match="distintos"):
        consensus(a, a)
    b = {**a, "reviewer_id": "independent", "decision": "insufficient_evidence"}
    assert consensus(a, b) == "reviewer_disagreement"


def test_coverage_does_not_label_unreviewed_pairs_as_documentary_findings():
    pending = {"final_decision": "not_reviewed"}
    inconclusive = {"final_decision": "insufficient_evidence"}
    assert coverage_status(True, [pending], True) == "documentary_review_pending"
    assert coverage_status(True, [pending, inconclusive], True) == "partially_reviewed"
    assert (
        coverage_status(True, [inconclusive], True) == "reviewed_insufficient_evidence"
    )


# Monta a análise, o pacote e os pareceres congelados com hashes coerentes para testar a
# publicação.
@pytest.fixture
def snapshot(tmp_path):
    analysis, packet, text = (
        tmp_path / name for name in ("analysis", "packet", "text")
    )
    analysis.mkdir()
    packet.mkdir()
    text.mkdir()
    a = review(tmp_path)
    pairs = [
        {
            k: a[k]
            for k in (
                "pair_id",
                "target_observation_id",
                "reference_observation_id",
                "rule_version",
            )
        }
    ]
    pairs[0]["decision"] = "needs_review"
    targets = [
        dict(
            observation_id="t1",
            role="target",
            purchase_id="buy1",
            item_id="i1",
            supplier_id="vendor1",
            price_type="homologado",
            price_original=10,
            quantity=5,
            price_date="2024-01-01",
            unit_original="Litro",
            currency="BRL",
            eligible=True,
            analysis_year="2024",
            reasons="[]",
            institution_code="26233",
            scope="target_institution",
            uasg="153045",
        ),
        dict(
            observation_id="t2",
            role="target",
            purchase_id="buy2",
            item_id="i2",
            supplier_id="vendor2",
            price_type="homologado",
            price_original=10,
            quantity=5,
            price_date="2023-01-01",
            unit_original="Litro",
            currency="BRL",
            eligible=True,
            analysis_year="2023",
            reasons="[]",
            institution_code="26233",
            scope="target_institution",
            uasg="153045",
        ),
    ]
    reference = {
        **targets[0],
        "observation_id": "r1",
        "role": "reference",
        "purchase_id": "buyref",
        "item_id": "ir1",
        "institution_code": "26248",
        "scope": "other_university_candidate",
        "uasg": "153165",
        "price_type": "praticado_pesquisa_preco",
    }
    write_rows(analysis / "comparison_pairs.parquet", pairs, tuple(pairs[0]))
    selection = [
        {
            "target_observation_id": "t1",
            "purchase_id": "buy1",
            "evaluation_partition": "evaluation",
        }
    ]
    write_rows(analysis / "pilot_selection.parquet", selection, tuple(selection[0]))
    write_rows(
        analysis / "price_observations.parquet", targets + [reference], tuple(reference)
    )
    save(
        analysis / "analysis_manifest.json",
        {
            "state": "complete",
            "inputs_unchanged": True,
            "analysis_run_id": "analysis1",
            "source_directory": str(tmp_path),
            "inputs_sha256": {},
            "outputs_sha256": {p.name: digest(p) for p in analysis.iterdir()},
        },
    )
    policy = Path(__file__).resolve().parents[1] / "docs/stage2_quality_policy.json"
    (packet / "policy.json").write_bytes(policy.read_bytes())
    save(packet / "evaluation_cases.json", [{**pairs[0], "partition": "evaluation"}])
    save(packet / "development_cases.json", [])
    obs = {r["observation_id"]: r for r in targets + [reference]}
    obs["r1"]["modern_source_records"] = {
        "official_institution": {"codigoOrgao": 26248, "codigoUasg": "153165"}
    }
    save(packet / "observations.json", obs)
    save(packet / "documents.json", [])
    save(
        packet / "packet_manifest.json",
        {
            "analysis_run_id": "analysis1",
            "outputs_sha256": {p.name: digest(p) for p in packet.iterdir()},
        },
    )
    for role in ("primary", "independent"):
        directory = packet / role
        row = {**copy.deepcopy(a), "reviewer_id": role}
        save(directory / "decisions.json", [row])
        save(
            directory / "freeze.json",
            {
                "policy_sha256": digest(packet / "policy.json"),
                "packet_manifest_sha256": digest(packet / "packet_manifest.json"),
                "outputs_sha256": {
                    "decisions.json": digest(directory / "decisions.json")
                },
            },
        )
    save(
        text / "text_manifest.json",
        {
            "state": "complete",
            "packet_directory": str(packet),
            "inputs_sha256": {},
            "outputs_sha256": {},
        },
    )
    return {
        "analysis": analysis,
        "packet": packet,
        "primary_directory": packet / "primary",
        "independent_directory": packet / "independent",
        "text_directory": text,
        "output": tmp_path / "stage2",
    }


# Atualiza também o hash congelado para testar o efeito da decisão em si, sem simular corrupção do
# arquivo.
def change_decision(snapshot: dict, decision: str) -> None:
    directory = snapshot["independent_directory"]
    rows = json.loads((directory / "decisions.json").read_text())
    rows[0]["decision"] = decision
    save(directory / "decisions.json", rows)
    pin = json.loads((directory / "freeze.json").read_text())
    pin["outputs_sha256"]["decisions.json"] = digest(directory / "decisions.json")
    save(directory / "freeze.json", pin)


# Confere os tipos e preços liberados no par e a presença do alvo que ficou fora do piloto na
# cobertura.
def test_release_is_individual_keeps_prices_types_and_full_target_coverage(snapshot):
    result = finalize(**snapshot)
    dest = Path(result["directory"])
    assert verify_stage2(dest)["counts"] == {
        "pairs": 1,
        "targets": 2,
        "released_pairs": 1,
    }
    assert result["released_pair_count"] == 1
    assert result["stage_2_complete"] is True
    assert result["statistical_analysis_ready"] is False
    rows = list(records(dest / "validated_pairs.parquet"))
    assert rows[0]["reference_price_type"] == "praticado_pesquisa_preco"
    assert str(rows[0]["target_price"]) == "10.00000000"
    coverage = list(records(dest / "stage2_coverage.parquet"))
    assert {r["target_observation_id"] for r in coverage} == {"t1", "t2"}
    assert (
        next(r for r in coverage if r["target_observation_id"] == "t2")[
            "coverage_state"
        ]
        == "outside_pilot"
    )


# Um desacordo bloqueia a conclusão. A tabela sem pares liberados ainda deve ser legível.
def test_disagreement_blocks_stage_completion_and_empty_release_has_schema(snapshot):
    change_decision(snapshot, "insufficient_evidence")
    result = finalize(**snapshot)
    assert result["stage_2_complete"] is False
    assert result["statistical_preparation_ready"] is False
    assert result["pair_states"] == {"reviewer_disagreement": 1}
    assert list(records(Path(result["directory"]) / "validated_pairs.parquet")) == []


# Alterar o parecer sem atualizar o hash congelado simula uma quebra de integridade.
def test_changed_frozen_review_is_rejected_before_publication(snapshot):
    (snapshot["independent_directory"] / "decisions.json").write_text("[]")
    with pytest.raises(ValueError, match="congelada alterada"):
        finalize(**snapshot)
