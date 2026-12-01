"""Execução reproduzível da preparação e do piloto, sem reprocessar a aquisição."""

import json
import subprocess
from collections import Counter, defaultdict
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from uuid import uuid4

import pyarrow.parquet as pq

from public_spending.analysis.mart import build_mart, catalog_index, enrich_catalog
from public_spending.analysis.matching import (
    deduplicate_references,
    pair_record,
    pilot_codes,
    targets,
)
from public_spending.analysis.preparation import diagnose, select_pilot
from public_spending.analysis.rules import (
    VERSION,
    attributes,
    converted_values,
    eligibility,
    institution,
    unit,
)
from public_spending.analysis.tables import (
    ATTRIBUTE_FIELDS,
    CONVERSION_FIELDS,
    ELIGIBILITY_FIELDS,
    PAIR_FIELDS,
    digest,
    identifier,
    provenance,
    write_rows,
)
from public_spending.pipeline.prepare import records
from public_spending.storage import now


def eligibility_record(
    row: dict[str, Any],
    start: str,
    end: str,
    *,
    reference: bool = False,
    uasg: str,
    orgao: str,
) -> dict[str, Any]:
    # Mantém o motivo de cada exclusão e o escopo institucional de cada observação para cálculo de
    # cobertura.
    reasons = eligibility(row, start, end, reference=reference)
    scope, criterion = (
        institution(row, uasg, orgao)
        if reference
        else ("target_institution", "snapshot_target")
    )
    return {
        **row,
        "role": "reference" if reference else "target",
        "price_date": row.get("purchase_date") if reference else row.get("result_date"),
        "eligible": not reasons,
        "reasons": reasons,
        "scope": scope,
        "institution_criterion": criterion,
        "rule_version": VERSION,
        "price_raw_path": row.get("price_raw_path")
        or (row.get("raw_path") if reference else None),
    }


def source_inventory() -> dict[str, Any]:
    # Registra os hashes dos arquivos de código e, quando disponível, o commit que identifica a
    # versão executada.
    root = Path(__file__).resolve().parents[3]
    paths = sorted((root / "src").rglob("*.py")) + [
        root / "pyproject.toml",
        root / "uv.lock",
    ]
    hashes = {str(p.relative_to(root)): digest(p) for p in paths if p.exists()}
    head = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    return {
        "git_head": head.stdout.strip() if head.returncode == 0 else None,
        "files_sha256": hashes,
        "code_sha256": identifier(hashes),
    }


def analyze(
    source: Path,
    run_id: str,
    output: Path,
    pilot_limit: int = 5,
    *,
    pilot_strategy: str = "informatics",
    pilot_per_stratum: int = 1,
    references_per_target: int = 2,
) -> dict[str, Any]:
    if pilot_limit < 1:
        raise ValueError("pilot_limit deve ser positivo")
    if pilot_strategy not in {"informatics", "stratified"}:
        raise ValueError("Estratégia de piloto inválida")
    if pilot_per_stratum < 1 or references_per_target < 1:
        raise ValueError("Limites do piloto devem ser positivos")
    if not run_id or Path(run_id).name != run_id or run_id in (".", ".."):
        raise ValueError("ID de extração inválido")
    source, output = source.resolve(), output.resolve()
    if output == source or source in output.parents:
        raise ValueError("A análise deve ficar fora do diretório de aquisição")
    # A análise depende das tabelas de aquisição, de um relatório completo e da conferência de
    # integridade.
    directory = source / "processed" / run_id
    for name in ("references", "target_price_observations"):
        if not (directory / f"{name}.parquet").is_file():
            raise ValueError(f"Entrada obrigatória ausente: {name}.parquet")
    report_path = source / "reports" / f"{run_id}.json"
    report = json.loads(report_path.read_text())
    integrity_path = source / "reports" / f"{run_id}-integrity.json"
    integrity = json.loads(integrity_path.read_text())
    if report["state"] != "complete" or report["errors"] or report["run_id"] != run_id:
        raise ValueError("A extração deve estar completa e sem erros")
    if integrity.get("status") != "verified" or integrity.get("run_id") != run_id:
        raise ValueError("Execute verify_collection.py antes da análise")
    for name, count in report["counts"].items():
        if pq.ParquetFile(directory / f"{name}.parquet").metadata.num_rows != count:
            raise ValueError(f"Contagem divergente: {name}")
    # Fixa as entradas por hash e cria um identificador novo para que cada execução tenha saídas
    # próprias.
    inputs = sorted(directory.glob("*.parquet")) + [report_path, integrity_path]
    readiness = source / "reports" / f"{run_id}-readiness.json"
    if readiness.exists():
        inputs.append(readiness)
    hashes = {str(p.relative_to(source)): digest(p) for p in inputs}
    analysis_id = uuid4().hex
    dest = output / analysis_id
    dest.mkdir(parents=True, exist_ok=False)
    # Usa os parâmetros efetivamente registrados na coleta para manter o mesmo recorte de datas e
    # instituições.
    effective = report["effective_config"]
    start, end = effective["start"], effective["end"]
    uasg, orgao = effective["uasg"], effective["orgao"]
    manifest: dict[str, Any] = {
        "analysis_run_id": analysis_id,
        "extraction_run_id": run_id,
        "source_directory": str(source),
        "started_at": now(),
        "state": "running",
        "inputs_sha256": hashes,
        "code": source_inventory(),
        "rule_version": VERSION,
        "parameters": {
            "start": start,
            "end": end,
            "uasg": uasg,
            "cadastro_orgao": orgao,
            "pilot_limit": pilot_limit,
            "pilot_strategy": pilot_strategy,
            "pilot_per_stratum": pilot_per_stratum,
            "references_per_target": references_per_target,
            "time_design": "retrospective_same_calendar_year",
            "price_types": "separate; mixed pairs need methodological review",
            "automatic_acceptance": False,
            "pilot_selection": (
                "directed year/class/price_type; distinct purchases first; partition by purchase hash; no price ranking"
                if pilot_strategy == "stratified"
                else "classes 7010/7025 and equipment prefix; rank distinct priced items with university candidates, then candidate count, then CATMAT"
            ),
        },
    }
    manifest_path = dest / "analysis_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    try:
        summary = build(
            directory,
            dest,
            start,
            end,
            uasg,
            orgao,
            pilot_limit,
            pilot_strategy,
            pilot_per_stratum,
            references_per_target,
        )
        # Volta a conferir as entradas e o código antes de publicar o manifesto como completo.
        if any(digest(source / name) != value for name, value in hashes.items()):
            raise ValueError("A entrada mudou durante a análise; execução invalidada")
        if source_inventory()["code_sha256"] != manifest["code"]["code_sha256"]:
            raise ValueError("O código mudou durante a análise; execução invalidada")
        manifest.update(
            state="complete",
            finished_at=now(),
            selected_pilot_catmats=summary["pilot_catmats"],
            inputs_unchanged=True,
            outputs_sha256={
                p.name: digest(p)
                for p in sorted(dest.iterdir())
                if p.name != manifest_path.name
            },
        )
    except Exception as exc:
        manifest.update(state="failed", finished_at=now(), error=str(exc))
        raise
    finally:
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    return {"analysis_run_id": analysis_id, "directory": str(dest), **summary}


def build(
    directory: Path,
    dest: Path,
    start: str,
    end: str,
    uasg: str,
    orgao: str,
    pilot_limit: int,
    pilot_strategy: str = "informatics",
    pilot_per_stratum: int = 1,
    references_per_target: int = 2,
) -> dict[str, Any]:
    # Enriquece com o catálogo, calcula elegibilidade e prepara o conjunto de dados completo antes
    # de avaliar o piloto.
    catalog = catalog_index(directory)
    rows = [enrich_catalog(r, catalog) for r in targets(directory)]
    eligible_rows = [
        eligibility_record(r, start, end, uasg=uasg, orgao=orgao) for r in rows
    ]
    eligible_ids = {r["observation_id"] for r in eligible_rows if r["eligible"]}
    codes = pilot_codes(rows, eligible_ids, pilot_limit)
    mart_summary = build_mart(directory, dest, rows, start, end, uasg, orgao)
    diagnostic = diagnose(dest)
    planned_pairs: list[tuple[str, str]] = []
    selected_target_ids: set[str] | None = None
    selected_reference_ids: set[str] = set()
    # O piloto estratificado fornece identificadores específicos de alvos e referências para
    # formar pares.
    if pilot_strategy == "stratified":
        selection, planned_pairs = select_pilot(
            dest, pilot_per_stratum, references_per_target
        )
        selected_target_ids = {r["target_observation_id"] for r in selection}
        selected_reference_ids = {r for _, r in planned_pairs}
        codes = sorted({r["catmat"] for r in selection})
    write_rows(dest / "eligibility.parquet", eligible_rows, ELIGIBILITY_FIELDS)
    selected_refs = []
    external_counts: Counter[tuple[str, str, str]] = Counter()
    reference_reasons: Counter[str] = Counter()
    reference_counts: Counter[str] = Counter()

    # Percorre a tabela completa para registrar a elegibilidade, mantendo em memória só as
    # referências selecionadas.
    def reference_eligibility() -> Iterator[dict[str, Any]]:
        for ref in records(directory / "references.parquet"):
            ref["observation_id"] = identifier(
                "reference",
                ref["purchase_id"],
                ref["item_id"],
                ref["supplier_id"],
                ref["price_type"],
            )
            ref["origins"] = [provenance(ref)]
            checked = eligibility_record(
                ref, start, end, reference=True, uasg=uasg, orgao=orgao
            )
            reference_counts["total"] += 1
            reference_counts["eligible" if checked["eligible"] else "ineligible"] += 1
            reference_reasons.update(checked["reasons"])
            if checked["eligible"] and checked["scope"] not in (
                "target_institution",
                "unknown",
            ):
                external_counts[
                    (ref["catmat"], ref["purchase_date"][:4], checked["scope"])
                ] += 1
            if (
                ref["observation_id"] in selected_reference_ids
                if selected_target_ids is not None
                else ref["catmat"] in codes
            ):
                selected_refs.append(ref)
            yield checked

    write_rows(
        dest / "reference_eligibility.parquet",
        reference_eligibility(),
        ELIGIBILITY_FIELDS,
    )
    # Deduplica as referências e monta apenas os pares previstos pela estratégia de seleção.
    refs = deduplicate_references(selected_refs)
    pilot = [
        r
        for r in rows
        if (
            r["observation_id"] in selected_target_ids
            if selected_target_ids is not None
            else r["catmat"] in codes and r["observation_id"] in eligible_ids
        )
    ]
    ref_index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ref in refs:
        ref_index[ref["catmat"]].append(ref)
    if selected_target_ids is None:
        pairs = [
            pair_record(t, r, start, end, uasg, orgao)
            for t in pilot
            for r in ref_index[t["catmat"]]
        ]
    else:
        target_index = {t["observation_id"]: t for t in pilot}
        reference_index = {r["observation_id"]: r for r in refs}
        pairs = [
            pair_record(target_index[t], reference_index[r], start, end, uasg, orgao)
            for t, r in planned_pairs
        ]
    write_rows(dest / "comparison_pairs.parquet", pairs, PAIR_FIELDS)
    # Mantém observações e conversões em tabelas separadas para rastrear os valores na unidade
    # original.
    normalized = []
    conversions = []
    for role, observations in (("target", rows), ("reference", refs)):
        for observation in observations:
            normalized_unit = unit(observation)
            normalized.append(
                {
                    **observation,
                    **attributes(observation),
                    "role": role,
                    "normalized_unit": normalized_unit,
                    "rule_version": VERSION,
                }
            )
            if normalized_unit["status"] == "known":
                conversions.append(
                    {
                        "observation_id": observation["observation_id"],
                        **normalized_unit,
                        **converted_values(observation, normalized_unit),
                    }
                )
    write_rows(dest / "normalized_attributes.parquet", normalized, ATTRIBUTE_FIELDS)
    write_rows(dest / "unit_conversions.parquet", conversions, CONVERSION_FIELDS)
    summary = coverage(
        dest,
        rows,
        eligible_rows,
        pairs,
        codes,
        external_counts,
        {r["item_id"] for r in pilot} if selected_target_ids is not None else None,
    )
    summary.update(
        pilot_strategy=pilot_strategy,
        pilot_selection_description=(
            "Seleção dirigida por ano/classe/tipo de preço, priorizando candidatos universitários "
            "e compras distintas, sem usar diferenças de preço. Partições por hash da compra "
            "separam desenvolvimento e avaliação em ambos os papéis; referências incluem "
            "controles de unidade/apresentação incompatível quando disponíveis. "
            "pilot_selection.csv registra alvos, partições e ausência de candidatos na partição."
            if pilot_strategy == "stratified"
            else None
        ),
        selected_target_observations=len(pilot),
        pilot_by_year=dict(
            Counter((r.get("result_date") or "unknown")[:4] for r in pilot)
        ),
        coverage_diagnostic=diagnostic,
        reference_eligibility=dict(reference_counts),
        reference_exclusion_reasons=dict(reference_reasons),
        pilot_reference_rows=len(selected_refs),
        pilot_reference_observations=len(refs),
        pilot_conflicting_duplicates=sum(r["duplicate_conflict"] for r in refs),
    )
    summary["mart"] = mart_summary
    from public_spending.analysis.report import write_quality

    write_quality(dest, summary, pairs)
    (dest / "coverage.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2)
    )
    return summary


def coverage(
    dest: Path,
    rows: list[dict[str, Any]],
    eligibility_rows: list[dict[str, Any]],
    pairs: list[dict[str, Any]],
    codes: list[str],
    external_counts: Counter,
    pilot_item_ids: set[str] | None = None,
) -> dict[str, Any]:
    by_item: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_target: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in eligibility_rows:
        by_item[row["item_id"]].append(row)
    for pair in pairs:
        if pair["scope"] not in ("target_institution", "unknown"):
            by_target[pair["target_item_id"]].append(pair)
    # O indicador de base usa a disponibilidade de referências no mesmo CATMAT e ano como ponto de
    # partida.
    baseline = {
        r["item_id"]
        for r in rows
        if r.get("observed_unit_price") is not None
        and r["observed_unit_price"] > 0
        and r.get("result_in_period")
        and r.get("quantity") is not None
        and r["quantity"] > 0
        and r.get("unit_original")
        and r.get("other_university_candidates_same_catmat_year")
    }
    item_coverage = []
    # Registra a situação de todos os itens, inclusive os que não entraram no piloto ou ficaram
    # sem par externo.
    for item_id, observations in sorted(by_item.items()):
        eligible = [r for r in observations if r["eligible"]]
        item_pairs = by_target[item_id]
        status = "ineligible"
        if eligible:
            if (
                item_id not in pilot_item_ids
                if pilot_item_ids is not None
                else observations[0]["catmat"] not in codes
            ):
                status = "outside_pilot"
            elif any(p["decision"] == "accepted" for p in item_pairs):
                status = "accepted"
            elif any(p["decision"] == "needs_review" for p in item_pairs):
                status = "needs_review"
            else:
                status = "no_comparable_external_pair"
        item_coverage.append(
            {
                "item_id": item_id,
                "catmat": observations[0]["catmat"],
                "matching_status": status,
                "baseline_university_candidate": item_id in baseline,
                "eligibility_reasons": sorted(
                    {reason for r in observations for reason in r["reasons"]}
                ),
                "pair_reasons": sorted(
                    {reason for p in item_pairs for reason in p["reasons"]}
                ),
                "external_eligible_reference_counts": {
                    scope: sum(
                        external_counts[(code, year, scope)]
                        for code, year in {
                            (r["catmat"], (r["price_date"] or "")[:4]) for r in eligible
                        }
                    )
                    for scope in (
                        "other_university_candidate",
                        "other_federal_institution",
                        "hospital_or_ebserh",
                    )
                },
            }
        )
    write_rows(
        dest / "target_coverage.parquet",
        item_coverage,
        (
            "item_id",
            "catmat",
            "matching_status",
            "baseline_university_candidate",
            "eligibility_reasons",
            "pair_reasons",
            "external_eligible_reference_counts",
        ),
    )
    strata: Counter[tuple[str, ...]] = Counter()
    for row in eligibility_rows:
        strata[
            (
                row["price_date"][:4] if row["price_date"] else "unknown",
                row.get("catalog_class") or "unknown",
                row["price_type"],
                row.get("status_source") or "unknown",
                str(row["eligible"]),
            )
        ] += 1
    return {
        "rule_version": VERSION,
        "pilot_catmats": codes,
        "target_items": len(by_item),
        "target_observations": len(rows),
        "eligible_target_observations": sum(r["eligible"] for r in eligibility_rows),
        "eligible_target_items": sum(
            any(r["eligible"] for r in group) for group in by_item.values()
        ),
        "target_exclusion_reasons": dict(
            Counter(reason for r in eligibility_rows for reason in r["reasons"])
        ),
        "target_item_matching_status": dict(
            Counter(r["matching_status"] for r in item_coverage)
        ),
        "baseline_university_candidate_items": len(baseline),
        "baseline_university_candidate_fate": dict(
            Counter(
                r["matching_status"]
                for r in item_coverage
                if r["baseline_university_candidate"]
            )
        ),
        "pairs": len(pairs),
        "pair_decisions": dict(Counter(p["decision"] for p in pairs)),
        "pair_reasons": dict(Counter(reason for p in pairs for reason in p["reasons"])),
        "pairs_by_institutional_scope_and_decision": dict(
            Counter(f"{p['scope']}:{p['decision']}" for p in pairs)
        ),
        "coverage_by_year_class_price_type_status_eligibility": [
            {
                "year": key[0],
                "catalog_class": key[1],
                "price_type": key[2],
                "status_source": key[3],
                "eligible": key[4] == "True",
                "observations": count,
            }
            for key, count in sorted(strata.items())
        ],
        "human_review": {
            "reviewed_pairs": 0,
            "false_acceptance_rate": None,
            "false_rejection_rate": None,
            "status": "pending_independent_documentary_review",
            "expansion_quality_threshold": None,
        },
        "stage_2_exit_gate": "pending_documentary_review_and_quality_policy",
    }
