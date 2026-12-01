"""Base acadêmica para exploração, sem exigir auditoria documental de cada item."""

import json
import shutil
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from uuid import uuid4

from public_spending.analysis.mart import GROUP_KEYS, OBSERVATION_FIELDS, export_csv
from public_spending.analysis.rules import search_text
from public_spending.analysis.run import source_inventory
from public_spending.analysis.snapshots import verified_analysis, verified_artifact
from public_spending.analysis.tables import digest, identifier, write_rows
from public_spending.pipeline.prepare import records
from public_spending.storage import now

POLICY = {
    "version": "academic-consolidation-v1",
    "purpose": "Exploração e visualização na disciplina de Visualização de Dados",
    "required": "Elegibilidade básica, identidade, preço/quantidade positivos, unidade conhecida, BRL, data no recorte e proveniência",
    "nonblocking": "Ausência de marca/descrição e revisão documental pendente geram indicadores de qualidade",
    "documentary_findings": "Observações envolvidas em parecer inconclusivo, divergente ou rejeitado ficam fora dos grupos comparativos; seus preços podem permanecer na exploração descritiva",
    "external_references": "Exclui a própria UFC e instituições desconhecidas",
    "duplicates": "Conflitos por papel/compra/item/fornecedor/tipo de preço excluem todas as variantes; duplicatas idênticas mantêm uma observação",
    "grouping": "CATMAT/ano/dimensão/unidade/apresentação/conteúdo/tipo de preço/moeda; universidades, hospitais e demais órgãos separados",
    "limitations": "Grupos são candidatos estruturados, sem certificação de equivalência; preço homologado, praticado e pagamento não são intercambiáveis",
}
EXTRA_FIELDS = (
    "quality_flags",
    "documentary_status",
    "comparison_eligible",
    "comparison_exclusion_reasons",
    "policy_version",
)
FIELDS = (*OBSERVATION_FIELDS, *EXTRA_FIELDS)
COUNT_FIELDS = (
    "observation_count",
    "distinct_items",
    "distinct_purchases",
    "distinct_institutions",
    "distinct_suppliers",
    "missing_supplier_count",
)
COHORT_FIELDS = (
    "candidate_group_id",
    *GROUP_KEYS,
    "role",
    "scope",
    *COUNT_FIELDS,
    "benchmark_validated",
    "comparison_status",
)
CATEGORY_KEYS = ("role", "scope", "analysis_year", "catalog_class", "price_type")
COVERAGE_FIELDS = (
    "target_observation_id",
    "item_id",
    "analysis_year",
    "catmat",
    "price_type",
    "eligible",
    "reasons",
    *EXTRA_FIELDS,
    "same_price_type_university_candidates",
    "same_price_type_federal_candidates",
    "same_price_type_hospital_candidates",
    "other_price_type_university_candidates",
    "other_price_type_federal_candidates",
    "other_price_type_hospital_candidates",
    "comparison_status",
)


def positive(value: Any) -> bool:
    try:
        number = Decimal(str(value))
        return number.is_finite() and number > 0
    except (InvalidOperation, ValueError, TypeError):
        return False


# Agrupa observações que representam o mesmo evento de compra para conferir repetições.
def event_key(row: dict) -> tuple:
    return tuple(
        row.get(k)
        for k in (
            "role",
            "purchase_id",
            "item_id",
            "supplier_id",
            "price_type",
        )
    )


def signature(row: dict) -> str:
    # Proveniência pode variar para uma mesma observação econômica.
    return identifier(
        *(
            row.get(k)
            for k in OBSERVATION_FIELDS
            if k
            not in {
                "observation_id",
                "price_raw_path",
                "item_raw_path",
                "source_url",
                "source_key",
                "unit_reference_raw_path",
            }
        )
    )


# Identifica divergências entre observações atribuídas ao mesmo evento.
def duplicate_conflicts(path: Path) -> set[tuple]:
    signatures: dict[tuple, str] = {}
    identities: dict[str, tuple] = {}
    conflicts = set()
    for row in records(path):
        key, sig, oid = event_key(row), signature(row), row["observation_id"]
        if oid in identities and identities[oid] != key:
            raise ValueError("Identidade reutilizada por eventos diferentes")
        identities[oid] = key
        if key in signatures and signatures[key] != sig:
            conflicts.add(key)
        signatures[key] = sig
    return conflicts


# Aplica os critérios de inclusão da consolidação e registra os motivos de exclusão.
def classify(row: dict, parameters: dict, concerns: dict, conflicts: set) -> dict:
    reasons = set(json.loads(row["reasons"]))
    if not row["eligible"] and not reasons:
        reasons.add("source_ineligible")
    if not positive(row["price_original"]):
        reasons.add("missing_or_nonpositive_price")
    if not positive(row["quantity"]):
        reasons.add("missing_or_nonpositive_quantity")
    if (
        row["unit_status"] != "known"
        or not all(row.get(k) for k in ("base_unit", "dimension", "packaging"))
        or not positive(row["conversion_factor"])
        or not positive(row["price_normalized_exact"])
    ):
        reasons.add("unit_or_conversion_unknown")
    if row["currency"] != "BRL":
        reasons.add("currency_not_brl")
    if row["price_type"] not in {"homologado", "praticado_pesquisa_preco"}:
        reasons.add("price_semantics_unknown")
    try:
        when = str(date.fromisoformat((row["price_date"] or "")[:10]))
        if not parameters["start"] <= when <= parameters["end"]:
            reasons.add("outside_analysis_period")
        if row["analysis_year"] != when[:4]:
            reasons.add("analysis_year_conflict")
    except ValueError:
        reasons.add("price_date_unknown")
    if not all(
        row.get(k) for k in ("item_id", "purchase_id", "catmat", "price_raw_path")
    ):
        reasons.add("identity_or_provenance_missing")
    if row["role"] not in {"target", "reference"}:
        raise ValueError("Papel de observação desconhecido")
    if row["role"] == "reference":
        if (
            row["scope"] == "target_institution"
            or row["uasg"] == parameters["uasg"]
            or row["institution_code"] == parameters["cadastro_orgao"]
            or "UNIVERSIDADE FEDERAL DO CEARA" in search_text(row["institution_name"])
        ):
            reasons.add("same_institution")
        if row["scope"] not in {
            "target_institution",
            "other_university_candidate",
            "other_federal_institution",
            "hospital_or_ebserh",
        } or not all(
            row.get(k) for k in ("uasg", "institution_code", "institution_name")
        ):
            reasons.add("institution_scope_unknown")
    if event_key(row) in conflicts:
        reasons.add("conflicting_duplicate_observation")
    flags = ["documentary_equivalence_unverified"]
    for field, reason in (
        ("description_original", "description_missing"),
        ("supplier_id", "supplier_missing"),
        ("brand_original", "brand_missing"),
    ):
        if not (row.get(field) or "").strip():
            flags.append(reason)
    states = sorted(concerns.get(row["observation_id"], set()))
    blockers = ["documentary_" + state for state in states]
    return {
        **row,
        "eligible": not reasons,
        "reasons": sorted(reasons),
        "quality_flags": flags,
        "documentary_status": states or ["not_reviewed"],
        "comparison_eligible": not reasons and not blockers,
        "comparison_exclusion_reasons": sorted(reasons) + blockers,
        "policy_version": POLICY["version"],
        "comparison_status": "structured_candidate_only"
        if not reasons and not blockers
        else "excluded_from_comparison",
    }


# Acumula as contagens usadas para resumir a cobertura.
def add_aggregate(groups: dict, key: tuple, row: dict) -> None:
    if key not in groups:
        groups[key] = {
            "observation_count": 0,
            "missing_supplier_count": 0,
            **{k: set() for k in ("items", "purchases", "institutions", "suppliers")},
        }
    group = groups[key]
    group["observation_count"] += 1
    group["missing_supplier_count"] += not row["supplier_id"]
    for noun, field in (
        ("items", "item_id"),
        ("purchases", "purchase_id"),
        ("institutions", "institution_code"),
        ("suppliers", "supplier_id"),
    ):
        if row[field]:
            group[noun].add(row[field])


def aggregate_counts(group: dict) -> dict:
    return {
        "observation_count": group["observation_count"],
        "missing_supplier_count": group["missing_supplier_count"],
        **{
            "distinct_" + k: len(group[k])
            for k in (
                "items",
                "purchases",
                "institutions",
                "suppliers",
            )
        },
    }


# Reúne as observações das fontes disponíveis e calcula a cobertura da base consolidada.
def build(analysis: Path, stage2: Path, dest: Path, parameters: dict) -> dict:
    source = analysis / "price_observations.parquet"
    conflicts = duplicate_conflicts(source)
    concerns: dict[str, set[str]] = defaultdict(set)
    # Associa apontamentos da revisão documental às observações em que aparecem.
    for pair in records(stage2 / "stage2_pairs.parquet"):
        if pair["final_decision"] not in {"not_reviewed", "accepted"}:
            for side in ("target", "reference"):
                concerns[pair[side + "_observation_id"]].add(pair["final_decision"])
    counts: Counter[str] = Counter()
    flags: Counter[str] = Counter()
    exclusions: Counter[str] = Counter()
    cohorts: dict[tuple, dict] = {}
    categories: dict[tuple, dict] = {}
    targets, excluded = [], []
    seen, seen_ids = set(), set()

    # Remove repetições, classifica a elegibilidade e acumula as contagens em uma leitura.
    def clean_rows():
        for original in records(source):
            counts[original["role"] + "_source_rows"] += 1
            key = (event_key(original), signature(original))
            if key in seen or original["observation_id"] in seen_ids:
                counts[original["role"] + "_duplicate_rows_removed"] += 1
                continue
            seen.add(key)
            seen_ids.add(original["observation_id"])
            row = classify(original, parameters, concerns, conflicts)
            role = row["role"]
            counts[role + "_observations"] += 1
            if positive(row["price_original"]):
                counts[role + "_with_price"] += 1
            if role == "target":
                targets.append(row)
            if not row["eligible"]:
                excluded.append(row)
                counts[role + "_excluded"] += 1
                exclusions.update(row["reasons"])
                continue
            counts[role + "_included"] += 1
            flags.update(row["quality_flags"])
            add_aggregate(categories, tuple(row[k] for k in CATEGORY_KEYS), row)
            # A tabela de grupos candidatos usa o recorte que também atende aos critérios de comparação.
            if row["comparison_eligible"]:
                counts[role + "_comparison_eligible"] += 1
                add_aggregate(
                    cohorts,
                    tuple(
                        row[k]
                        for k in (
                            *GROUP_KEYS,
                            "role",
                            "scope",
                        )
                    ),
                    row,
                )
            else:
                counts[role + "_documentary_skipped"] += 1
            yield row

    write_rows(dest / "analysis_observations.parquet", clean_rows(), FIELDS)
    write_rows(dest / "excluded_observations.parquet", excluded, FIELDS)
    cohort_rows = []
    reference_counts: Counter[tuple] = Counter()
    # Resume cada grupo candidato por papel da observação e relação institucional.
    for key, group in cohorts.items():
        row = dict(zip((*GROUP_KEYS, "role", "scope"), key, strict=True))
        cohort_rows.append(
            {
                **row,
                **aggregate_counts(group),
                "candidate_group_id": identifier(*key[:-2]),
                "benchmark_validated": False,
                "comparison_status": "structured_candidate_only",
            }
        )
        if row["role"] == "reference":
            reference_counts[key[:-2] + (row["scope"],)] += group["observation_count"]
    write_rows(dest / "comparison_groups.parquet", cohort_rows, COHORT_FIELDS)
    write_rows(
        dest / "category_summary.parquet",
        (
            {**dict(zip(CATEGORY_KEYS, key, strict=True)), **aggregate_counts(group)}
            for key, group in categories.items()
        ),
        (*CATEGORY_KEYS, *COUNT_FIELDS),
    )
    coverage = []
    # Registra a situação de cada observação-alvo, inclusive quando ela fica fora da base limpa.
    for target in targets:
        row = {**target, "target_observation_id": target["observation_id"]}
        for relation in ("same", "other"):
            for label, scope in (
                ("university", "other_university_candidate"),
                ("federal", "other_federal_institution"),
                ("hospital", "hospital_or_ebserh"),
            ):
                other_type = (
                    "homologado"
                    if target["price_type"] == "praticado_pesquisa_preco"
                    else "praticado_pesquisa_preco"
                )
                key = tuple(
                    other_type
                    if k == "price_type" and relation == "other"
                    else target.get(k)
                    for k in GROUP_KEYS
                ) + (scope,)
                row[f"{relation}_price_type_{label}_candidates"] = (
                    reference_counts[key] if target["comparison_eligible"] else 0
                )
        coverage.append(row)
    write_rows(dest / "target_coverage.parquet", coverage, COVERAGE_FIELDS)
    for path in sorted(dest.glob("*.parquet")):
        export_csv(path)
    years = {}
    for year in sorted({t["analysis_year"] for t in targets if t["analysis_year"]}):
        subset = [t for t in targets if t["analysis_year"] == year]
        years[year] = {
            "observations": len(subset),
            "included": sum(t["eligible"] for t in subset),
        }
    return {
        "counts": dict(counts),
        "exclusion_reasons": dict(exclusions),
        "quality_flags_in_included_observations": dict(flags),
        "target_years": years,
        "target_included_fraction_of_priced": counts["target_included"]
        / counts["target_with_price"]
        if counts["target_with_price"]
        else None,
        "target_included_fraction_of_universe": counts["target_included"] / len(targets)
        if targets
        else None,
        "targets_with_same_type_university_candidates": sum(
            r["same_price_type_university_candidates"] > 0 for r in coverage
        ),
        "targets_with_other_type_university_candidates": sum(
            r["other_price_type_university_candidates"] > 0 for r in coverage
        ),
        "comparison_groups": len(cohort_rows),
        "consolidation_complete": True,
        "exploratory_analysis_ready": bool(counts["target_included"]),
        "validated_price_comparison_ready": False,
        "validated_benchmarks": 0,
        "policy_version": POLICY["version"],
    }


def consolidate(analysis: Path, stage2: Path, output: Path) -> dict:
    analysis, stage2, output = (p.resolve() for p in (analysis, stage2, output))
    base = verified_analysis(analysis)
    reviews = verified_artifact(stage2, "stage2_manifest.json")
    # Exige que a revisão seja da mesma execução analítica usada para consolidar os preços.
    if reviews["analysis_run_id"] != base["analysis_run_id"]:
        raise ValueError("Revisão pertence a outra análise")
    for source in (analysis, stage2, Path(base["source_directory"]).resolve()):
        if output == source or source in output.parents:
            raise ValueError("A consolidação deve ficar fora das entradas preservadas")
    inputs = {
        str(p): digest(p)
        for p in (
            analysis / "analysis_manifest.json",
            stage2 / "stage2_manifest.json",
            *(analysis / name for name in base["outputs_sha256"]),
            *(stage2 / name for name in reviews["outputs_sha256"]),
        )
    }
    run_id = uuid4().hex
    dest = output / run_id
    dest.mkdir(parents=True, exist_ok=False)
    code = source_inventory()
    manifest = {
        "consolidation_run_id": run_id,
        "analysis_run_id": base["analysis_run_id"],
        "state": "running",
        "started_at": now(),
        "inputs_sha256": inputs,
        "parameters": base["parameters"],
        "code": code,
        "analysis_directory": str(analysis),
        "stage2_directory": str(stage2),
    }
    try:
        summary = build(analysis, stage2, dest, base["parameters"])
        for name, value in (
            ("policy.json", POLICY),
            ("consolidation_summary.json", summary),
        ):
            (dest / name).write_text(
                json.dumps(value, ensure_ascii=False, indent=2) + "\n"
            )
        root = Path(__file__).resolve().parents[3]
        for name in code["files_sha256"]:
            path = dest / "code" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, path)
        if any(digest(Path(p)) != checksum for p, checksum in inputs.items()):
            raise ValueError("Entrada alterada durante a consolidação")
        if source_inventory()["code_sha256"] != code["code_sha256"]:
            raise ValueError("Código alterado durante a consolidação")
        manifest.update(
            state="complete",
            inputs_unchanged=True,
            summary=summary,
            outputs_sha256={
                str(p.relative_to(dest)): digest(p)
                for p in sorted(dest.rglob("*"))
                if p.is_file()
            },
        )
    except Exception as exc:
        manifest.update(state="failed", error=str(exc))
        raise
    finally:
        manifest["finished_at"] = now()
        (dest / "consolidation_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        )
    return {"directory": str(dest), "consolidation_run_id": run_id, **summary}


# Confere os arquivos resultantes e a integridade dos insumos registrados.
def verify_consolidation(directory: Path) -> dict:
    manifest = verified_artifact(directory, "consolidation_manifest.json")
    if manifest["state"] != "complete" or not manifest["inputs_unchanged"]:
        raise ValueError("Consolidação incompleta")
    for path, checksum in manifest["inputs_sha256"].items():
        if digest(Path(path)) != checksum:
            raise ValueError(f"Entrada da consolidação alterada: {path}")
    ids, target_ids, included_targets = set(), set(), set()
    counts: Counter[str] = Counter()
    for name, included in (
        ("analysis_observations", True),
        ("excluded_observations", False),
    ):
        for row in records(directory / f"{name}.parquet"):
            if row["observation_id"] in ids or row["eligible"] != included:
                raise ValueError("Identidade duplicada ou elegibilidade inconsistente")
            ids.add(row["observation_id"])
            if row["role"] == "target":
                target_ids.add(row["observation_id"])
                if included:
                    included_targets.add(row["observation_id"])
            counts[row["role"] + ("_included" if included else "_excluded")] += 1
            if (
                included
                and row["role"] == "reference"
                and row["scope"] in {"target_institution", "unknown"}
            ):
                raise ValueError("Referência externa contaminada")
            if included and row["comparison_eligible"]:
                counts["grouped"] += 1
    coverage = list(records(directory / "target_coverage.parquet"))
    if (
        len(coverage) != len(target_ids)
        or {r["target_observation_id"] for r in coverage} != target_ids
    ):
        raise ValueError("Cobertura não preserva o universo-alvo")
    if {
        r["target_observation_id"] for r in coverage if r["eligible"]
    } != included_targets:
        raise ValueError("Cobertura diverge das observações incluídas")
    groups = list(records(directory / "comparison_groups.parquet"))
    if (
        any(r["benchmark_validated"] for r in groups)
        or sum(r["observation_count"] for r in groups) != counts["grouped"]
    ):
        raise ValueError("Grupos inconsistentes ou aprovação indevida")
    summary = json.loads((directory / "consolidation_summary.json").read_text())
    if summary != manifest["summary"] or any(
        counts[role + suffix] != summary["counts"].get(role + suffix, 0)
        for role in ("target", "reference")
        for suffix in ("_included", "_excluded")
    ):
        raise ValueError("Denominadores da consolidação inconsistentes")
    return {
        "status": "verified",
        "consolidation_run_id": manifest["consolidation_run_id"],
        "inputs_verified": len(manifest["inputs_sha256"]),
        "outputs_verified": len(manifest["outputs_sha256"]),
        "target_observations": len(target_ids),
        "counts": dict(counts),
    }
