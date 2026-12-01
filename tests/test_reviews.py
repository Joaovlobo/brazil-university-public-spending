import copy

import pytest

from public_spending.analysis.reviews import DIMENSIONS, validate_reviews
from public_spending.analysis.tables import digest


# Cria um par e um parecer com documento, identificadores e dimensões que podem ser alterados em
# cada cenário.
@pytest.fixture
def case(tmp_path):
    document = tmp_path / "result.txt"
    document.write_text("Documento de teste; não representa revisão documental real.")
    pair = dict(
        pair_id="p",
        target_observation_id="t",
        reference_observation_id="r",
        rule_version="v1",
        scope="other_university_candidate",
    )
    manifest = dict(analysis_run_id="a", extraction_run_id="e")
    review = dict(
        review_id="one",
        pair_id="p",
        target_observation_id="t",
        reference_observation_id="r",
        rule_version="v1",
        **manifest,
        review_decision="accepted",
        review_justification="Conferência de teste",
        reason_codes=["equivalence_demonstrated"],
        reviewer="test",
        reviewed_at="2026-11-15T10:00:00+00:00",
        review_method="assisted",
        evidence=[
            dict(
                path=document.name,
                sha256=digest(document),
                source_url="https://example.org/result",
                locator="página 1",
                excerpt="Trecho de teste",
                dimension=d,
                observation_id=o,
            )
            for o in ("t", "r")
            for d in sorted(DIMENSIONS)
        ],
    )
    return pair, manifest, review, tmp_path


# Retira parte da evidência de um dos lados para verificar o bloqueio de uma aceitação incompleta.
def test_accept_requires_both_sides_and_all_dimensions(case):
    pair, manifest, review, base = case
    active, documents = validate_reviews([pair], [review], manifest, base)
    assert active["p"]["review_method"] == "assisted"
    assert len(documents) == 1
    review["evidence"].pop()
    with pytest.raises(ValueError, match="todas as dimensões"):
        validate_reviews([pair], [review], manifest, base)


def test_review_history_requires_json_objects(case):
    pair, manifest, _, base = case
    with pytest.raises(ValueError, match="objeto JSON"):
        validate_reviews([pair], ["invalid"], manifest, base)


# Exercita requisitos de identidade, data e vocabulário com um campo inválido por vez.
@pytest.mark.parametrize(
    "field,value",
    [
        ("pair_id", "missing"),
        ("analysis_run_id", "old"),
        ("extraction_run_id", "old"),
        ("rule_version", "old"),
        ("target_observation_id", "other"),
        ("review_method", "guessed"),
        ("reviewed_at", "2026-11-15T10:00:00"),
        ("reason_codes", ["insufficient_evidence"]),
    ],
)
def test_invalid_review(case, field, value):
    pair, manifest, review, base = case
    review[field] = value
    with pytest.raises(ValueError):
        validate_reviews([pair], [review], manifest, base)


# Verifica que o parecer vigente substitui explicitamente o anterior e que revisões simultâneas ou
# duplicadas são rejeitadas.
def test_history_is_explicit_and_preserved(case):
    pair, manifest, review, base = case
    second = copy.deepcopy(review)
    second.update(
        review_id="two",
        review_decision="needs_review",
        reason_codes=["insufficient_evidence"],
        evidence=[],
    )
    with pytest.raises(ValueError, match="concorrente"):
        validate_reviews([pair], [review, second], manifest, base)
    second["supersedes_review_id"] = "one"
    active, _ = validate_reviews([pair], [review, second], manifest, base)
    assert active["p"]["review_id"] == "two"
    assert review["review_decision"] == "accepted"
    with pytest.raises(ValueError, match="duplicada"):
        validate_reviews([pair], [review, review], manifest, base)


# Exercita a recusa de referência sem escopo externo e a detecção de alteração no arquivo de
# evidência.
def test_document_tampering_and_internal_reference(case):
    pair, manifest, review, base = case
    pair["scope"] = "target_institution"
    with pytest.raises(ValueError, match="externa"):
        validate_reviews([pair], [review], manifest, base)
    pair["scope"] = "other_university_candidate"
    (base / "result.txt").write_text("alterado")
    with pytest.raises(ValueError, match="hash"):
        validate_reviews([pair], [review], manifest, base)
