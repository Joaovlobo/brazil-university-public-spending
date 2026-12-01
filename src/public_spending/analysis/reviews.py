"""Incorporação offline de revisões documentais sem alterar o snapshot original."""

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from public_spending.analysis.review_coverage import write_review_coverage
from public_spending.analysis.run import source_inventory
from public_spending.analysis.snapshots import verified_analysis
from public_spending.analysis.tables import PAIR_FIELDS, digest, write_rows
from public_spending.pipeline.prepare import records
from public_spending.storage import now

VERSION = "documentary-review-v1"
REASONS = {
    "equivalence_demonstrated",
    "incompatible_product",
    "incompatible_unit",
    "incompatible_conditions",
    "incompatible_price_semantics",
    "insufficient_evidence",
    "identity_conflict",
    "duplicate_observation",
    "institution_scope",
}
DIMENSIONS = {"product", "unit", "conditions", "price_semantics", "identity"}
REVIEW_FIELDS = (
    "review_id",
    "pair_id",
    "target_observation_id",
    "reference_observation_id",
    "analysis_run_id",
    "extraction_run_id",
    "rule_version",
    "review_decision",
    "review_justification",
    "reason_codes",
    "reviewer",
    "reviewed_at",
    "review_method",
    "evidence",
    "supersedes_review_id",
)


def validate_reviews(
    pairs: list[dict[str, Any]],
    history: list[dict[str, Any]],
    manifest: dict[str, Any],
    base: Path,
) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    # Indexa os pares e valida que cada revisão aponta para os membros e as execuções originais.
    index = {p["pair_id"]: p for p in pairs}
    if len(index) != len(pairs):
        raise ValueError("Identidade de par duplicada")
    active: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    documents: dict[str, str] = {}
    for review in history:
        if not isinstance(review, dict):
            raise ValueError("Cada revisão deve ser um objeto JSON")
        if any(
            not isinstance(review.get(k), str) or not review[k].strip()
            for k in REVIEW_FIELDS
            if k not in {"evidence", "reason_codes", "supersedes_review_id"}
        ):
            raise ValueError("Campos obrigatórios da revisão ausentes")
        rid, pid = review["review_id"], review["pair_id"]
        if rid in seen or pid not in index:
            raise ValueError("Revisão duplicada ou par inexistente")
        pair = index[pid]
        for field in (
            "target_observation_id",
            "reference_observation_id",
            "rule_version",
        ):
            if review[field] != pair[field]:
                raise ValueError(f"Identidade/versão divergente: {field}")
        for field in ("analysis_run_id", "extraction_run_id"):
            if review[field] != manifest[field]:
                raise ValueError(f"Snapshot divergente: {field}")
        if review["review_decision"] not in {"accepted", "rejected", "needs_review"}:
            raise ValueError("Decisão inválida")
        if review["review_method"] not in {"human", "assisted", "automated"}:
            raise ValueError("Método inválido")
        # A revisão precisa ter data com fuso e indicar explicitamente qual decisão anterior
        # substitui.
        date = datetime.fromisoformat(review["reviewed_at"])
        if date.tzinfo is None or date.utcoffset() is None:
            raise ValueError("Data da revisão deve incluir fuso")
        previous = active.get(pid)
        if review.get("supersedes_review_id") != (
            previous["review_id"] if previous else None
        ):
            raise ValueError("Revisão concorrente ou substituição inválida")
        if previous and date < datetime.fromisoformat(previous["reviewed_at"]):
            raise ValueError("Substituição anterior à revisão precedente")
        # Valida o vocabulário dos motivos e sua compatibilidade com a decisão declarada.
        reasons = review["reason_codes"]
        if (
            not isinstance(reasons, list)
            or not reasons
            or any(r not in REASONS for r in reasons)
        ):
            raise ValueError("Motivos controlados inválidos")
        decision = review["review_decision"]
        if (decision == "accepted" and reasons != ["equivalence_demonstrated"]) or (
            decision != "accepted" and "equivalence_demonstrated" in reasons
        ):
            raise ValueError("Decisão e motivos contraditórios")
        # Cada evidência identifica a observação e a dimensão, localiza o trecho citado e aponta
        # para o arquivo preservado.
        evidence = review["evidence"]
        if not isinstance(evidence, list) or (
            decision != "needs_review" and not evidence
        ):
            raise ValueError("Decisão conclusiva exige documentos")
        coverage: set[tuple[str, str]] = set()
        for entry in evidence:
            if not isinstance(entry, dict) or any(
                not isinstance(entry.get(k), str) or not entry[k].strip()
                for k in (
                    "path",
                    "sha256",
                    "source_url",
                    "locator",
                    "excerpt",
                    "dimension",
                    "observation_id",
                )
            ):
                raise ValueError("Evidência incompleta")
            if entry["dimension"] not in DIMENSIONS or entry["observation_id"] not in {
                pair["target_observation_id"],
                pair["reference_observation_id"],
            }:
                raise ValueError("Evidência sem vínculo ao par/dimensão")
            path = (base / entry["path"]).resolve()
            if not path.is_file() or digest(path) != entry["sha256"]:
                raise ValueError("Documento ausente ou hash divergente")
            documents[str(path)] = entry["sha256"]
            coverage.add((entry["observation_id"], entry["dimension"]))
        # Uma aceitação exige evidência para cada dimensão nos dois membros e identificação do
        # escopo externo.
        if decision == "accepted":
            required = {
                (pair[f"{role}_observation_id"], d)
                for role in ("target", "reference")
                for d in DIMENSIONS
            }
            if not required <= coverage:
                raise ValueError(
                    "Aceitação exige evidência de todas as dimensões dos dois lados"
                )
            if pair["scope"] in {"target_institution", "unknown"}:
                raise ValueError("Referência sem identidade institucional externa")
        seen.add(rid)
        active[pid] = review
    return active, documents


def incorporate(source: Path, review_file: Path, output: Path) -> dict[str, Any]:
    source, review_file, output = (
        source.resolve(),
        review_file.resolve(),
        output.resolve(),
    )
    # Grava a incorporação em outra pasta para preservar a versão original da análise.
    if output == source or source in output.parents:
        raise ValueError("Revisões devem ficar fora do snapshot de análise")
    manifest_path = source / "analysis_manifest.json"
    manifest_hash = digest(manifest_path)
    manifest = verified_analysis(source)
    review_hash = digest(review_file)
    history = json.loads(review_file.read_text())
    if not isinstance(history, list):
        raise ValueError("O arquivo de revisões deve ser uma lista JSON")
    pairs = list(records(source / "comparison_pairs.parquet"))
    active, documents = validate_reviews(pairs, history, manifest, review_file.parent)
    code = source_inventory()
    # Mantém todos os pares e registra separadamente o resultado automático e a decisão documental
    # vigente.
    rows = []
    for pair in pairs:
        review = active.get(pair["pair_id"])
        rows.append(
            {
                **pair,
                "automatic_decision": pair["decision"],
                "review_id": review["review_id"] if review else None,
                "review_decision": review["review_decision"] if review else None,
                "final_decision": review["review_decision"]
                if review
                else pair["decision"],
            }
        )
    dest = output / uuid4().hex
    dest.mkdir(parents=True, exist_ok=False)
    result = {
        "state": "running",
        "review_policy_version": VERSION,
        "analysis_run_id": manifest["analysis_run_id"],
        "source_directory": str(source),
        "analysis_manifest_sha256": manifest_hash,
        "review_file": str(review_file),
        "review_file_sha256": review_hash,
        "documents_sha256": documents,
        "code": code,
        "started_at": now(),
        "directory": str(dest),
    }
    try:
        write_rows(dest / "review_decisions.parquet", history, REVIEW_FIELDS)
        # Escreve o histórico e as decisões em tabelas que podem ser conferidas sem reexecutar a
        # análise.
        with (dest / "review_decisions.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=REVIEW_FIELDS, extrasaction="ignore"
            )
            writer.writeheader()
            for r in history:
                writer.writerow(
                    {
                        k: json.dumps(v, ensure_ascii=False)
                        if isinstance(v, list)
                        else v
                        for k, v in r.items()
                    }
                )
        write_rows(
            dest / "reviewed_comparison_pairs.parquet",
            rows,
            (
                *PAIR_FIELDS,
                "automatic_decision",
                "review_id",
                "review_decision",
                "final_decision",
            ),
        )
        quality = write_review_coverage(source, dest, rows, active)
        # Antes de concluir, confirma que a análise, as revisões e o código permaneceram iguais
        # durante a execução.
        if (
            digest(manifest_path) != manifest_hash
            or digest(review_file) != review_hash
            or any(digest(Path(p)) != h for p, h in documents.items())
            or source_inventory()["code_sha256"] != code["code_sha256"]
        ):
            raise ValueError("Entradas ou código mudaram durante a incorporação")
        verified_analysis(source)
        result.update(
            state="complete",
            review_count=len(history),
            reviewed_pairs=len(active),
            coverage=quality,
            stage_2_exit_gate="pending_quality_evaluation_and_documentary_coverage",
            outputs_sha256={p.name: digest(p) for p in dest.iterdir()},
        )
    except Exception as exc:
        result.update(state="failed", error=str(exc))
        raise
    finally:
        result["finished_at"] = now()
        (dest / "comparability_manifest.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False)
        )
    return result
