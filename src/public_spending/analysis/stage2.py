"""Consolidação offline da avaliação independente e liberação restrita por par.

O programa verifica rastreabilidade e aplica a política de consenso. A suficiência
substantiva das evidências continua sendo uma decisão dos revisores identificados.
"""

import json
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

from public_spending.analysis.mart import export_csv
from public_spending.analysis.run import source_inventory
from public_spending.analysis.snapshots import verified_analysis, verified_artifact
from public_spending.analysis.tables import digest, write_rows
from public_spending.pipeline.prepare import records
from public_spending.storage import now

DIMENSIONS = ("identity", "product", "unit", "conditions", "price_semantics")
DECISIONS = {"accepted", "rejected", "insufficient_evidence"}
SUPPORTED = {"supported", "sufficient"}


# Lê JSON e confere a assinatura quando o chamador fornece um hash esperado.
def checked_json(path: Path, checksum: str | None = None) -> Any:
    if checksum is not None and digest(path) != checksum:
        raise ValueError(f"Arquivo alterado: {path}")
    return json.loads(path.read_text())


# Reúne os documentos apontados nos pareceres para permitir a conferência de origem.
def review_evidence(review: dict) -> list[dict]:
    """Aceita provas no nível da revisão ou da dimensão, sem duplicá-las."""
    result = list(review.get("evidence", []))
    for dimensions in review["dimension_assessments"].values():
        for assessment in dimensions.values():
            result.extend(assessment.get("evidence", []))
    unique = {}
    for evidence in result:
        key = tuple(
            json.dumps(evidence.get(k), sort_keys=True, ensure_ascii=False)
            for k in ("observation_id", "dimension", "path", "locator")
        )
        unique[key] = evidence
    return list(unique.values())


# Confere a identidade do par e os requisitos de evidência da decisão.
def validate_review(review: dict, pair: dict, file_hashes: dict[str, str]) -> None:
    for field in (
        "pair_id",
        "target_observation_id",
        "reference_observation_id",
        "rule_version",
    ):
        if review.get(field) != pair[field]:
            raise ValueError(f"Revisão de outro par/snapshot: {field}")
    if (
        review.get("decision") not in DECISIONS
        or review.get("method") != "automated"
        or not review.get("reviewer_id")
    ):
        raise ValueError("Decisão, método ou autoria inválidos")
    if datetime.fromisoformat(review["reviewed_at"]).tzinfo is None:
        raise ValueError("Revisão sem fuso horário")
    if not (review.get("justification") or review.get("rationale")):
        raise ValueError("Decisão sem justificativa substantiva")
    assessments = review["dimension_assessments"]
    for side in ("target", "reference"):
        if set(assessments[side]) != set(DIMENSIONS):
            raise ValueError("Dimensões obrigatórias incompletas")
        if any(
            assessments[side][d].get("status")
            not in SUPPORTED | {"insufficient", "insufficient_evidence", "incompatible"}
            for d in DIMENSIONS
        ):
            raise ValueError("Estado de dimensão inválido")
        if review["decision"] == "accepted" and any(
            assessments[side][d]["status"] not in SUPPORTED for d in DIMENSIONS
        ):
            raise ValueError("Aceitação com dimensão insuficiente/incompatível")
    if (
        review["decision"] == "accepted"
        and "comparison" in assessments
        and any(
            assessments["comparison"][d]["status"] not in SUPPORTED for d in DIMENSIONS
        )
    ):
        raise ValueError("Aceitação com confronto do par insuficiente/incompatível")
    evidence = review_evidence(review)
    ids = {pair["target_observation_id"], pair["reference_observation_id"]}
    coverage = set()
    for proof in evidence:
        if (
            proof.get("observation_id") not in ids
            or proof.get("dimension") not in DIMENSIONS
        ):
            raise ValueError("Prova de outra observação ou dimensão")
        for key in ("source_url", "locator", "excerpt", "sha256", "path"):
            if not proof.get(key):
                raise ValueError(f"Prova sem {key}")
        path = str(Path(proof["path"]).resolve())
        if path not in file_hashes:
            file_hashes[path] = digest(Path(path))
        if file_hashes[path] != proof["sha256"]:
            raise ValueError(f"Evidência alterada: {path}")
        coverage.add((proof["observation_id"], proof["dimension"]))
    if review["decision"] == "accepted" and coverage != {
        (oid, dim) for oid in ids for dim in DIMENSIONS
    }:
        raise ValueError(
            "Aceitação sem evidência das cinco dimensões de ambos os membros"
        )
    if review["decision"] == "rejected" and not evidence:
        raise ValueError("Rejeição sem evidência positiva")


# Carrega os pareceres congelados usando os arquivos e hashes do manifesto de revisão.
def frozen_reviews(
    directory: Path, packet: Path, pairs: dict, files: dict[str, str]
) -> tuple[dict, dict]:
    """Lê versões preservadas. V1 usa relatório+hashes; V2 pode usar freeze.json."""
    pin = directory / "freeze.json"
    if pin.exists():
        meta = checked_json(pin)
        checksums = meta["outputs_sha256"]
        if "report.json" in checksums:
            report = checked_json(directory / "report.json", checksums["report.json"])
            meta = {**report, **meta}
    else:
        pin = directory / "outputs.sha256.json"
        checksums = checked_json(pin)
        meta = checked_json(directory / "report.json", checksums["report.json"])
    files[str(pin.resolve())] = digest(pin)
    expected = digest(packet / "packet_manifest.json")
    if not meta.get(
        "packet_manifest_sha256", meta.get("input_packet_manifest_sha256")
    ) and isinstance(meta.get("supersedes"), dict):
        predecessor = meta["supersedes"]
        prior_path = str(Path(predecessor["path"]).resolve())
        if files.get(prior_path) == predecessor["sha256"]:
            meta["packet_manifest_sha256"] = expected
    if (
        meta.get("packet_manifest_sha256", meta.get("input_packet_manifest_sha256"))
        != expected
    ):
        raise ValueError("Congelamento vinculado a outro pacote")
    if meta.get("policy_sha256") != digest(packet / "policy.json"):
        raise ValueError("Congelamento vinculado a outra política")
    for name, checksum in checksums.items():
        path = directory / name
        if digest(path) != checksum:
            raise ValueError(f"Revisão congelada alterada: {path}")
        files[str(path.resolve())] = checksum
    rows = checked_json(directory / "decisions.json", checksums["decisions.json"])
    reviewed = {}
    for review in rows:
        pid = review["pair_id"]
        if pid in reviewed or pid not in pairs:
            raise ValueError("Par duplicado ou fora da avaliação reservada")
        if review.get("policy_sha256", meta["policy_sha256"]) != meta["policy_sha256"]:
            raise ValueError("Política da decisão difere do congelamento")
        if meta.get("reviewer_id", review["reviewer_id"]) != review["reviewer_id"]:
            raise ValueError("Autoria diverge do congelamento")
        validate_review(review, pairs[pid], files)
        reviewed[pid] = review
    return reviewed, meta


# Aplica a política de concordância entre o parecer primário e o independente.
def consensus(primary: dict, independent: dict) -> str:
    if primary["reviewer_id"] == independent["reviewer_id"]:
        raise ValueError("Revisores devem ser distintos")
    if primary["decision"] != independent["decision"]:
        return "reviewer_disagreement"
    return primary["decision"]


# Confronta a classificação institucional da observação com os dados do pacote de revisão.
def institutional_checks(observation: dict, packet_observation: dict) -> list[str]:
    reasons = []
    if observation["institution_code"] in (None, "", "26233") or observation[
        "scope"
    ] in ("target_institution", "unknown"):
        reasons.append("institution_scope_unverified")
    official = packet_observation.get("modern_source_records", {}).get(
        "official_institution", {}
    )
    if str(official.get("codigoOrgao", "")) != observation["institution_code"] or str(
        official.get("codigoUasg", "")
    ).zfill(6) != observation["uasg"].zfill(6):
        reasons.append("official_institution_not_confirmed")
    return reasons


# Resume o estágio da avaliação de um item de acordo com sua elegibilidade, seleção e pares.
def coverage_status(eligible: bool, pairs: list[dict], selected: bool) -> str:
    if not eligible:
        return "ineligible"
    states = {p["final_decision"] for p in pairs}
    if "accepted" in states:
        return "validated_comparator_available"
    if not pairs:
        return "selected_without_pair" if selected else "outside_pilot"
    if "not_reviewed" in states:
        return (
            "documentary_review_pending"
            if states == {"not_reviewed"}
            else "partially_reviewed"
        )
    if "reviewer_disagreement" in states:
        return "reviewer_disagreement"
    if states <= {"rejected", "historical_rejected"}:
        return "reviewed_rejected"
    return "reviewed_insufficient_evidence"


# Integra pareceres, verificações institucionais e cobertura antes de aplicar a política de
# liberação.
def finalize(
    analysis: Path,
    packet: Path,
    primary_directory: Path,
    independent_directory: Path,
    text_directory: Path,
    output: Path,
    primary_amendment: Path | None = None,
    independent_amendment: Path | None = None,
    historical_directory: Path | None = None,
    primary_additional: Path | None = None,
    independent_additional: Path | None = None,
    additional_batches: Path | None = None,
) -> dict:
    analysis, packet, output = analysis.resolve(), packet.resolve(), output.resolve()
    base = verified_analysis(analysis)
    parent = checked_json(packet / "packet_manifest.json")
    if parent["analysis_run_id"] != base["analysis_run_id"]:
        raise ValueError("Pacote pertence a outra análise")
    files = {
        str((packet / "packet_manifest.json").resolve()): digest(
            packet / "packet_manifest.json"
        )
    }
    for name, checksum in parent["outputs_sha256"].items():
        if digest(packet / name) != checksum:
            raise ValueError(f"Pacote alterado: {name}")
        files[str((packet / name).resolve())] = checksum
    for path, checksum in parent.get("inputs_sha256", {}).items():
        if digest(Path(path)) != checksum:
            raise ValueError(f"Entrada do pacote alterada: {path}")
        files[str(Path(path).resolve())] = checksum
    files[str(analysis / "analysis_manifest.json")] = digest(
        analysis / "analysis_manifest.json"
    )
    policy = checked_json(packet / "policy.json")
    if (
        policy["version"] != "stage2-quality-v1"
        or tuple(policy["mandatory_dimensions"]) != DIMENSIONS
    ):
        raise ValueError("Política não suportada")
    thresholds = policy["release_thresholds"]
    if any(
        thresholds.get(k) != value
        for k, value in {
            "independent_confirmation_fraction_of_released_pairs": 1.0,
            "mandatory_dimension_coverage_fraction": 1.0,
            "allowed_unresolved_disagreements_in_released_pairs": 0,
            "allowed_unverified_institution_or_conflicting_duplicate_in_released_pairs": 0,
            "require_distinct_reviewers": True,
            "require_both_decisions_accepted": True,
            "require_at_least_one_released_pair_to_enable_statistical_preparation": True,
        }.items()
    ):
        raise ValueError(
            "Limites de liberação alterados; requer nova versão do protocolo"
        )
    cases = {r["pair_id"]: r for r in checked_json(packet / "evaluation_cases.json")}
    reserved_cases = dict(cases)
    original_pairs = {
        r["pair_id"]: r for r in records(analysis / "comparison_pairs.parquet")
    }
    if set(cases) - set(original_pairs):
        raise ValueError("Par reservado fora da análise")
    for pid, pair in cases.items():
        for k in ("target_observation_id", "reference_observation_id", "rule_version"):
            if pair[k] != original_pairs[pid][k]:
                raise ValueError("Identidade do pacote difere da análise")
    selection = list(records(analysis / "pilot_selection.parquet"))
    partitions = {
        r["target_observation_id"]: r["evaluation_partition"] for r in selection
    }
    partition_purchases: dict[str, set[str]] = defaultdict(set)
    for row in selection:
        partition_purchases[row["evaluation_partition"]].add(row["purchase_id"])
    if partition_purchases["development"] & partition_purchases["evaluation"]:
        raise ValueError("Compras-alvo atravessam partições")
    observations = checked_json(packet / "observations.json")
    purchases: dict[str, set[str]] = defaultdict(set)
    for pair in original_pairs.values():
        partition = partitions[pair["target_observation_id"]]
        for key in ("target_observation_id", "reference_observation_id"):
            purchases[partition].add(observations[pair[key]]["purchase_id"])
    if purchases["development"] & purchases["evaluation"]:
        raise ValueError("Compras de alvos/referências atravessam partições")
    primary, primary_meta = frozen_reviews(primary_directory, packet, cases, files)
    independent, independent_meta = frozen_reviews(
        independent_directory, packet, cases, files
    )
    if set(primary) != set(cases) or set(independent) != set(cases):
        raise ValueError("Todos os pares reservados precisam das duas avaliações")
    histories = {"primary": dict(primary), "independent": dict(independent)}
    if bool(primary_amendment) != bool(independent_amendment):
        raise ValueError("Complemento exige nova avaliação de ambos os revisores")
    if primary_amendment and independent_amendment:
        supplement = packet / "supplemental-evidence-v2.json"
        files[str(supplement.resolve())] = digest(supplement)
        newer_primary, pm = frozen_reviews(primary_amendment, packet, cases, files)
        newer_independent, im = frozen_reviews(
            independent_amendment, packet, cases, files
        )
        if set(newer_primary) != set(newer_independent) or not newer_primary:
            raise ValueError("Complementos avaliam conjuntos diferentes")
        for meta in (pm, im):
            if meta.get("supplement_sha256") != digest(supplement) or not meta.get(
                "supersedes"
            ):
                raise ValueError("Complemento sem evidência nova e histórico explícito")
        for newer, older in (
            (newer_primary, primary),
            (newer_independent, independent),
        ):
            for pid, row in newer.items():
                if row["reviewer_id"] != older[pid][
                    "reviewer_id"
                ] or datetime.fromisoformat(
                    row["reviewed_at"]
                ) < datetime.fromisoformat(older[pid]["reviewed_at"]):
                    raise ValueError("Complemento muda autoria ou retrocede no tempo")
        primary.update(newer_primary)
        independent.update(newer_independent)
    if bool(primary_additional) != bool(independent_additional):
        raise ValueError("Casos adicionais exigem dois revisores")
    batches = []
    if primary_additional and independent_additional:
        batches.append(
            {
                "cases": str(packet / "additional_cases.json"),
                "primary": str(primary_additional),
                "independent": str(independent_additional),
            }
        )
    if additional_batches:
        files[str(additional_batches.resolve())] = digest(additional_batches)
        batches.extend(checked_json(additional_batches))
    additional = {}
    for batch in batches:
        additional_path = Path(batch["cases"]).resolve()
        if additional_path.parent != packet:
            raise ValueError("Casos adicionais fora do pacote")
        batch_cases = {r["pair_id"]: r for r in checked_json(additional_path)}
        files[str(additional_path.resolve())] = digest(additional_path)
        if set(batch_cases) & set(cases):
            raise ValueError("Caso adicional contamina a avaliação reservada")
        for pid, pair in batch_cases.items():
            if (
                pid not in original_pairs
                or partitions[pair["target_observation_id"]] != "development"
            ):
                raise ValueError("Caso adicional fora do desenvolvimento da análise")
            for field in (
                "target_observation_id",
                "reference_observation_id",
                "rule_version",
            ):
                if pair[field] != original_pairs[pid][field]:
                    raise ValueError("Identidade adicional difere da análise")
        extra_primary, pm = frozen_reviews(
            Path(batch["primary"]), packet, batch_cases, files
        )
        extra_independent, im = frozen_reviews(
            Path(batch["independent"]), packet, batch_cases, files
        )
        if set(extra_primary) != set(batch_cases) or set(extra_independent) != set(
            batch_cases
        ):
            raise ValueError("Avaliação adicional incompleta")
        for meta in (pm, im):
            if meta.get(
                "additional_cases_sha256", meta.get("paper_cases_sha256")
            ) != digest(additional_path):
                raise ValueError("Congelamento adicional de outros casos")
        primary.update(extra_primary)
        independent.update(extra_independent)
        cases.update(batch_cases)
        additional.update(batch_cases)
    text_manifest = verified_artifact(text_directory, "text_manifest.json")
    if Path(text_manifest["packet_directory"]).resolve() != packet:
        raise ValueError("Extração textual de outro pacote")
    files[str((text_directory / "text_manifest.json").resolve())] = digest(
        text_directory / "text_manifest.json"
    )
    for path, checksum in text_manifest["inputs_sha256"].items():
        # Código corrente pode evoluir; a cópia preservada e seu hash ficam no snapshot.
        if Path(path).name == "extract_document_text.py":
            if digest(text_directory / "extractor_source.py") != checksum:
                raise ValueError("Cópia do extrator diverge do código registrado")
            continue
        if digest(Path(path)) != checksum:
            raise ValueError(f"Entrada da extração alterada: {path}")
        files[path] = checksum
    selected_ids = {
        p[k]
        for p in original_pairs.values()
        for k in ("target_observation_id", "reference_observation_id")
    }
    mart, targets = {}, []
    for row in records(analysis / "price_observations.parquet"):
        if row["role"] == "target":
            targets.append(row)
        if row["observation_id"] in selected_ids:
            stored = observations[row["observation_id"]]
            for field in (
                "purchase_id",
                "item_id",
                "supplier_id",
                "price_type",
                "price_date",
                "unit_original",
                "currency",
                "institution_code",
                "uasg",
                "price_original",
                "quantity",
            ):
                original, frozen = row[field], stored[field]
                if (
                    original is not None
                    and frozen is not None
                    and field in ("price_original", "quantity")
                ):
                    original, frozen = Decimal(str(original)), Decimal(str(frozen))
                if original != frozen:
                    raise ValueError(
                        f"Observação difere do pacote congelado: {row['observation_id']}/{field}"
                    )
            mart[row["observation_id"]] = row
    historical = {}
    if historical_directory:
        prior = verified_artifact(historical_directory, "comparability_manifest.json")
        if prior["analysis_run_id"] != base["analysis_run_id"]:
            raise ValueError("Histórico de outra análise")
        files[str((historical_directory / "comparability_manifest.json").resolve())] = (
            digest(historical_directory / "comparability_manifest.json")
        )
        historical = {
            r["pair_id"]: r
            for r in records(historical_directory / "reviewed_comparison_pairs.parquet")
            if r.get("review_decision")
        }
    dispositions, evidence_rows = [], []
    # Parte do universo original de pares para preservar também os casos ainda não avaliados.
    for pid, pair in original_pairs.items():
        current = {
            "pair_id": pid,
            "target_observation_id": pair["target_observation_id"],
            "reference_observation_id": pair["reference_observation_id"],
            "automatic_decision": pair["decision"],
            "partition": partitions[pair["target_observation_id"]],
            "primary_decision": None,
            "independent_decision": None,
            "historical_review_decision": historical.get(pid, {}).get(
                "review_decision"
            ),
            "final_decision": "not_reviewed",
            "release_blockers": ["documentary_review_not_completed"],
            "reviewer_ids": [],
        }
        if pid in historical and historical[pid]["review_decision"] == "rejected":
            current.update(
                final_decision="historical_rejected",
                release_blockers=["documented_incompatibility"],
            )
        if pid in cases:
            state = consensus(primary[pid], independent[pid])
            current.update(
                primary_decision=primary[pid]["decision"],
                independent_decision=independent[pid]["decision"],
                final_decision=state,
                release_blockers=[] if state == "accepted" else [state],
                reviewer_ids=[
                    primary[pid]["reviewer_id"],
                    independent[pid]["reviewer_id"],
                ],
            )
            # Mesmo com consenso, verifica a elegibilidade dos dois lados e a independência das
            # compras antes de liberar.
            if state == "accepted":
                target, reference = (
                    mart[pair["target_observation_id"]],
                    mart[pair["reference_observation_id"]],
                )
                blockers = institutional_checks(
                    reference, observations[reference["observation_id"]]
                )
                if not target["eligible"] or not reference["eligible"]:
                    blockers.append("basic_eligibility_failed")
                if target["purchase_id"] == reference["purchase_id"]:
                    blockers.append("same_purchase")
                if blockers:
                    current.update(
                        final_decision="release_blocked", release_blockers=blockers
                    )
            for label, reviews in (("primary", primary), ("independent", independent)):
                for proof in review_evidence(reviews[pid]):
                    evidence_rows.append(
                        {"pair_id": pid, "review_family": label, **proof}
                    )
        dispositions.append(current)
    # Conflitos no mesmo evento/item/fornecedor impedem liberar a observação.
    approved_ids = {
        r[k]
        for r in dispositions
        if r["final_decision"] == "accepted"
        for k in ("target_observation_id", "reference_observation_id")
    }

    # Identifica registros que representam o mesmo evento para as verificações de repetição.
    def event_key(row: dict) -> tuple:
        return tuple(
            row[k] for k in ("purchase_id", "item_id", "supplier_id", "price_type")
        )

    keys = {event_key(mart[oid]) for oid in approved_ids}
    variants: dict[tuple, set[tuple]] = defaultdict(set)
    if keys:
        for row in records(analysis / "price_observations.parquet"):
            event = event_key(row)
            if event in keys:
                variants[event].add(
                    tuple(
                        str(row[k])
                        for k in (
                            "price_original",
                            "quantity",
                            "price_date",
                            "unit_original",
                            "currency",
                        )
                    )
                )
    for row in dispositions:
        if row["final_decision"] == "accepted" and any(
            len(variants[event_key(mart[row[k]])]) != 1
            for k in ("target_observation_id", "reference_observation_id")
        ):
            row.update(
                final_decision="release_blocked",
                release_blockers=["conflicting_duplicate_observation"],
            )
    by_target: dict[str, list[dict]] = defaultdict(list)
    for row in dispositions:
        by_target[row["target_observation_id"]].append(row)
    coverage = []
    for target in targets:
        oid = target["observation_id"]
        associated = by_target[oid]
        counts = Counter(r["final_decision"] for r in associated)
        state = coverage_status(target["eligible"], associated, oid in partitions)
        coverage.append(
            {
                "target_observation_id": oid,
                "item_id": target["item_id"],
                "analysis_year": target["analysis_year"],
                "eligible": target["eligible"],
                "coverage_state": state,
                "pair_count": len(associated),
                "reviewed_pair_count": len(associated) - counts["not_reviewed"],
                "released_pairs": counts["accepted"],
                "pair_states": dict(counts),
                "eligibility_reasons": target["reasons"],
            }
        )
    released = []
    for row in dispositions:
        if row["final_decision"] == "accepted":
            a, b = (
                mart[row["target_observation_id"]],
                mart[row["reference_observation_id"]],
            )
            released.append(
                {
                    "pair_id": row["pair_id"],
                    "target_observation_id": a["observation_id"],
                    "reference_observation_id": b["observation_id"],
                    "target_purchase_id": a["purchase_id"],
                    "reference_purchase_id": b["purchase_id"],
                    "target_item_id": a["item_id"],
                    "reference_item_id": b["item_id"],
                    "target_price": a["price_original"],
                    "reference_price": b["price_original"],
                    "target_quantity": a["quantity"],
                    "reference_quantity": b["quantity"],
                    "target_price_type": a["price_type"],
                    "reference_price_type": b["price_type"],
                    "reference_scope": b["scope"],
                    "target_unit": a["unit_original"],
                    "reference_unit": b["unit_original"],
                    "reviewer_ids": row["reviewer_ids"],
                    "contextual_differences": primary[row["pair_id"]].get(
                        "contextual_differences", {}
                    ),
                    "policy_version": policy["version"],
                }
            )
    matrix = Counter(
        (primary[pid]["decision"], independent[pid]["decision"])
        for pid in reserved_cases
    )
    initial_matrix = Counter(
        (
            histories["primary"][pid]["decision"],
            histories["independent"][pid]["decision"],
        )
        for pid in reserved_cases
    )
    auto_matrix = Counter(
        (original_pairs[pid]["decision"], histories["independent"][pid]["decision"])
        for pid in reserved_cases
    )
    independent_accepted = sum(
        r["decision"] == "accepted" for r in histories["independent"].values()
    )
    automatic_accepted = sum(
        original_pairs[pid]["decision"] == "accepted" for pid in reserved_cases
    )
    quality = {
        "design": "Partição dirigida por compra; revisão independente automatizada e cega aos vereditos primários/automáticos e razões de preço. Sem extrapolação populacional.",
        "reserved_pairs": len(reserved_cases),
        "additional_directed_development_pairs": len(additional),
        "initial_primary_independent_matrix": [
            {"primary": a, "independent": b, "pairs": n}
            for (a, b), n in sorted(initial_matrix.items())
        ],
        "current_primary_independent_matrix": [
            {"primary": a, "independent": b, "pairs": n}
            for (a, b), n in sorted(matrix.items())
        ],
        "automatic_vs_independent_initial_matrix": [
            {"automatic": a, "independent": b, "pairs": n}
            for (a, b), n in sorted(auto_matrix.items())
        ],
        "initial_exact_agreement": sum(
            n for (a, b), n in initial_matrix.items() if a == b
        ),
        "initial_inconclusive_independent": sum(
            r["decision"] == "insufficient_evidence"
            for r in histories["independent"].values()
        ),
        "false_acceptance_rate": None
        if not automatic_accepted
        else sum(
            original_pairs[pid]["decision"] == "accepted"
            and histories["independent"][pid]["decision"] == "rejected"
            for pid in reserved_cases
        )
        / automatic_accepted,
        "false_rejection_rate": None
        if not independent_accepted
        else sum(
            original_pairs[pid]["decision"] == "rejected"
            and histories["independent"][pid]["decision"] == "accepted"
            for pid in reserved_cases
        )
        / independent_accepted,
        "error_rate_interpretation": "Métricas relativas ao parecer automatizado independente inicial, sem padrão-ouro humano. Sem positivos/aprovações no denominador, a taxa correspondente é indisponível; inconclusivos não contam como erros confirmados.",
        "supplemented_pairs": sorted(set(primary) & set(newer_primary))
        if primary_amendment
        else [],
        "limitation": "Dois agentes automatizados podem compartilhar vieses. O complemento dirigido não é nova amostra independente nem mede acurácia populacional.",
        "primary_freeze": primary_meta,
        "independent_freeze": independent_meta,
    }
    per_year = {}
    for year in ("2023", "2024", "2025"):
        subset = [r for r in coverage if r["analysis_year"] == year]
        per_year[year] = {
            "target_observations": len(subset),
            "coverage_states": dict(Counter(r["coverage_state"] for r in subset)),
            "released_pairs": sum(r["released_pairs"] for r in subset),
        }
    summary = {
        "state": "complete",
        "created_at": now(),
        "analysis_run_id": base["analysis_run_id"],
        "analysis_directory": str(analysis),
        "packet_directory": str(packet),
        "policy_version": policy["version"],
        "validation_execution_complete": True,
        "stage_2_complete": bool(released),
        "statistical_preparation_ready": bool(released),
        "statistical_analysis_ready": False,
        "stage_2_exit_gate": "restricted_pairs_released"
        if released
        else "blocked_no_independently_confirmed_pair",
        "statistical_analysis_limitation": "Etapa 3 ainda precisa definir e validar suficiência amostral e referência por alvo; nenhum benchmark ou sinal é calculado aqui.",
        "pair_count": len(dispositions),
        "reserved_pairs_reviewed_by_both": len(reserved_cases),
        "additional_development_pairs_reviewed_by_both": len(additional),
        "released_pair_count": len(released),
        "pair_states": dict(Counter(r["final_decision"] for r in dispositions)),
        "target_observations": len(coverage),
        "targets_with_any_review": sum(r["reviewed_pair_count"] > 0 for r in coverage),
        "targets_reviewed_by_both": len(
            {p["target_observation_id"] for p in cases.values()}
        ),
        "target_observations_other_year_or_unknown": sum(
            r["analysis_year"] not in ("2023", "2024", "2025") for r in coverage
        ),
        "per_year": per_year,
        "scope": "Somente pares liberados individualmente; restantes preservados e não autorizados para estatística. Conclusão no subconjunto documentado, sem aprovação geral da base.",
        "inputs_sha256": files,
    }
    dest = output / uuid4().hex
    dest.mkdir(parents=True, exist_ok=False)
    summary["directory"] = str(dest)
    code = source_inventory()
    summary["code"] = code
    root = Path(__file__).resolve().parents[3]
    # Preserva uma cópia do código usado nesta execução para permitir a verificação posterior do
    # snapshot.
    for name, checksum in code["files_sha256"].items():
        saved = dest / "code" / name
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.write_bytes((root / name).read_bytes())
        if digest(saved) != checksum:
            raise ValueError("Código alterado durante preservação")
    tables = {
        "stage2_pairs": (dispositions, tuple(dispositions[0])),
        "stage2_coverage": (coverage, tuple(coverage[0])),
        "document_evidence": (
            evidence_rows,
            (
                "pair_id",
                "review_family",
                "observation_id",
                "dimension",
                "path",
                "sha256",
                "source_url",
                "locator",
                "excerpt",
            ),
        ),
        "validated_pairs": (
            released,
            (
                "pair_id",
                "target_observation_id",
                "reference_observation_id",
                "target_purchase_id",
                "reference_purchase_id",
                "target_item_id",
                "reference_item_id",
                "target_price",
                "reference_price",
                "target_quantity",
                "reference_quantity",
                "target_price_type",
                "reference_price_type",
                "reference_scope",
                "target_unit",
                "reference_unit",
                "reviewer_ids",
                "contextual_differences",
                "policy_version",
            ),
        ),
    }
    for name, (rows, fields) in tables.items():
        write_rows(dest / (name + ".parquet"), rows, fields)
        export_csv(dest / (name + ".parquet"))
    (dest / "matching_quality.json").write_text(
        json.dumps(quality, ensure_ascii=False, indent=2)
    )
    review_history = [
        {
            "pair_id": pid,
            "initial_primary": histories["primary"].get(pid),
            "initial_independent": histories["independent"].get(pid),
            "current_primary": primary[pid],
            "current_independent": independent[pid],
        }
        for pid in cases
    ]
    (dest / "stage2_review_history.json").write_text(
        json.dumps(review_history, ensure_ascii=False, indent=2)
    )
    pending = []
    for row in dispositions:
        pid = row["pair_id"]
        if pid not in cases or row["final_decision"] in ("accepted", "rejected"):
            continue
        pending.append(
            {
                "pair_id": pid,
                "target_observation_id": row["target_observation_id"],
                "reference_observation_id": row["reference_observation_id"],
                "state": row["final_decision"],
                "primary_reason": primary[pid].get(
                    "justification", primary[pid].get("rationale")
                ),
                "independent_reason": independent[pid].get(
                    "justification", independent[pid].get("rationale")
                ),
                "primary_next_evidence": primary[pid].get("next_evidence"),
                "independent_next_evidence": independent[pid].get(
                    "next_evidence_needed", independent[pid].get("missing_criteria")
                ),
            }
        )
    (dest / "pending_evidence.json").write_text(
        json.dumps(pending, ensure_ascii=False, indent=2)
    )
    (dest / "release_summary.json").write_text(
        json.dumps(
            {k: v for k, v in summary.items() if k != "inputs_sha256"},
            ensure_ascii=False,
            indent=2,
        )
    )
    (dest / "policy.json").write_bytes((packet / "policy.json").read_bytes())
    verified_analysis(analysis)
    if any(digest(Path(path)) != checksum for path, checksum in files.items()):
        raise ValueError("Entrada ou prova alterada durante consolidação")
    summary["outputs_sha256"] = {
        str(p.relative_to(dest)): digest(p) for p in dest.rglob("*") if p.is_file()
    }
    (dest / "stage2_manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2)
    )
    return summary


# Reconfere os insumos congelados e os resultados produzidos pela etapa.
def verify_stage2(directory: Path) -> dict:
    """Reconfere artefato e denominadores sem rede ou reescrever snapshots."""
    manifest = verified_artifact(directory, "stage2_manifest.json")
    base = verified_analysis(Path(manifest["analysis_directory"]))
    if base["analysis_run_id"] != manifest["analysis_run_id"]:
        raise ValueError("Identidade da análise divergente")
    for path, checksum in manifest["inputs_sha256"].items():
        if digest(Path(path)) != checksum:
            raise ValueError(f"Entrada ou evidência alterada: {path}")
    pairs = list(records(directory / "stage2_pairs.parquet"))
    coverage = list(records(directory / "stage2_coverage.parquet"))
    released = list(records(directory / "validated_pairs.parquet"))
    expected_pairs = {
        r["pair_id"]
        for r in records(
            Path(manifest["analysis_directory"]) / "comparison_pairs.parquet"
        )
    }
    expected_targets = {
        r["observation_id"]
        for r in records(
            Path(manifest["analysis_directory"]) / "price_observations.parquet"
        )
        if r["role"] == "target"
    }
    if (
        len(pairs) != len(expected_pairs)
        or {r["pair_id"] for r in pairs} != expected_pairs
    ):
        raise ValueError("Universo de pares divergente")
    if (
        len(coverage) != len(expected_targets)
        or {r["target_observation_id"] for r in coverage} != expected_targets
    ):
        raise ValueError("Universo-alvo divergente")
    approved = {r["pair_id"] for r in pairs if r["final_decision"] == "accepted"}
    if len(released) != len(approved) or {r["pair_id"] for r in released} != approved:
        raise ValueError("Liberação diverge das decisões consolidadas")
    for row in pairs:
        if row["pair_id"] in approved and (
            row["primary_decision"] != "accepted"
            or row["independent_decision"] != "accepted"
            or json.loads(row["release_blockers"])
        ):
            raise ValueError("Liberação sem dupla confirmação")
    if (
        manifest["released_pair_count"] != len(released)
        or manifest["pair_count"] != len(pairs)
        or manifest["target_observations"] != len(coverage)
    ):
        raise ValueError("Denominadores do manifesto divergentes")
    if (
        manifest["stage_2_complete"] != bool(released)
        or manifest["statistical_preparation_ready"] != bool(released)
        or manifest["statistical_analysis_ready"]
    ):
        raise ValueError("Condição de saída inconsistente")
    if manifest["pair_states"] != dict(Counter(r["final_decision"] for r in pairs)):
        raise ValueError("Contagens de decisão divergentes")
    return {
        "status": "verified",
        "analysis_run_id": manifest["analysis_run_id"],
        "inputs_verified": len(manifest["inputs_sha256"]),
        "outputs_verified": len(manifest["outputs_sha256"]),
        "counts": {
            "pairs": len(pairs),
            "targets": len(coverage),
            "released_pairs": len(released),
        },
        "stage_2_exit_gate": manifest["stage_2_exit_gate"],
        "stage_2_complete": manifest["stage_2_complete"],
        "statistical_analysis_ready": False,
    }
