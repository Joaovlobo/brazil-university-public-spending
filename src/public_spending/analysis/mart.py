"""Tabelas completas para exploração: grupos de candidatos não aprovam produtos."""

import csv
import json
from collections import Counter, defaultdict
from collections.abc import Iterator
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

from public_spending.analysis.rules import (
    VERSION,
    converted_values,
    eligibility,
    institution,
    unit,
)
from public_spending.analysis.tables import identifier, write_rows
from public_spending.pipeline.prepare import records

OBSERVATION_FIELDS = (
    "observation_id",
    "role",
    "item_id",
    "purchase_id",
    "catmat",
    "pdm",
    "catalog_class",
    "catalog_group",
    "catalog_metadata_source",
    "description_original",
    "brand_original",
    "supplier_id",
    "institution_code",
    "institution_name",
    "uasg",
    "scope",
    "institution_criterion",
    "price_date",
    "analysis_year",
    "publication_date",
    "price_type",
    "currency",
    "price_original",
    "quantity",
    "unit_original",
    "unit_status",
    "dimension",
    "base_unit",
    "packaging",
    "conversion_factor",
    "packaging_content_key",
    "price_normalized",
    "quantity_normalized",
    "price_normalized_exact",
    "quantity_normalized_exact",
    "unit_evidence",
    "eligible",
    "reasons",
    "candidate_group_id",
    "comparison_status",
    "price_raw_path",
    "item_raw_path",
    "source_url",
    "source_key",
    "unit_reference_raw_path",
    "rule_version",
)
GROUP_KEYS = (
    "catmat",
    "analysis_year",
    "dimension",
    "base_unit",
    "packaging",
    "packaging_content_key",
    "price_type",
    "currency",
)
GROUP_FIELDS = (
    "candidate_group_id",
    *GROUP_KEYS,
    "role",
    "scope",
    "observation_count",
    "distinct_items",
    "distinct_purchases",
    "distinct_institutions",
    "distinct_suppliers",
    "missing_supplier_count",
    "price_min",
    "price_q1",
    "price_median",
    "price_q3",
    "price_max",
    "first_price_date",
    "last_price_date",
    "benchmark_validated",
    "comparison_status",
)
COVERAGE_FIELDS = (
    "target_observation_id",
    "item_id",
    "catmat",
    "analysis_year",
    "price_type",
    "eligible",
    "reasons",
    "candidate_group_id",
    "same_price_type_university_candidates",
    "same_price_type_federal_candidates",
    "same_price_type_hospital_candidates",
    "other_price_type_university_candidates",
    "other_price_type_federal_candidates",
    "other_price_type_hospital_candidates",
    "comparison_status",
)
GAP_FIELDS = (
    "observation_id",
    "role",
    "item_id",
    "purchase_id",
    "catmat",
    "analysis_year",
    "price_type",
    "unit_original",
    "unit_status",
    "reason",
    "action",
    "price_raw_path",
)


# Exporta uma cópia tabular do Parquet para consulta em ferramentas que leem CSV.
def export_csv(path: Path) -> None:
    """CSV interoperável: decimal com ponto, JSON apenas para campos compostos."""
    with path.with_suffix(".csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=pq.read_schema(path).names)
        writer.writeheader()
        for row in records(path):
            writer.writerow(row)


def rounded(value: Decimal) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = 50
        return value.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_EVEN)


# Interpola o percentil solicitado sobre a série de preços.
def percentile(values: list[Decimal], fraction: Decimal) -> Decimal:
    """Linear interpolation on sorted observations (descriptive, not a benchmark)."""
    with localcontext() as ctx:
        ctx.prec = 50
        position = (len(values) - 1) * fraction
        lower = int(position)
        upper = min(lower + 1, len(values) - 1)
        return rounded(
            values[lower] + (values[upper] - values[lower]) * (position - lower)
        )


# Organiza as informações de catálogo para consulta pelo código CATMAT.
def catalog_index(directory: Path) -> dict[str, dict[str, Any]]:
    candidates: dict[str, dict[str, dict[str, set[str]]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(set))
    )
    for resource in ("catalog", "items", "references"):
        for row in records(directory / f"{resource}.parquet"):
            if row.get("catmat"):
                for field in ("catalog_class", "catalog_group", "pdm"):
                    if row.get(field):
                        candidates[row["catmat"]][field][row[field]].add(resource)
    result: dict[str, dict[str, Any]] = {}
    for code, fields in candidates.items():
        result[code] = {}
        for field, values in fields.items():
            if len(values) == 1:
                value = next(iter(values))
                result[code][field] = value
                result[code][field + "_source"] = (
                    "+".join(sorted(values[value])) + ":exact_catmat_consensus"
                )
    return result


# Completa a classificação do registro com os campos disponíveis no catálogo.
def enrich_catalog(
    row: dict[str, Any], catalog: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    row = dict(row)
    sources = {}
    for field in ("catalog_class", "catalog_group", "pdm"):
        extra = catalog.get(row.get("catmat") or "", {})
        if not row.get(field) and field in extra:
            row[field] = extra[field]
            sources[field] = extra[field + "_source"]
    row["catalog_metadata_source"] = sources
    return row


# Empacota valores originais, conversões e resultado da elegibilidade no formato do mart.
def observation_record(row, role, start, end, uasg, orgao):
    normalized = unit(row)
    factor = normalized["factor"]
    canonical_factor = format(factor, "f") if factor is not None else None
    if canonical_factor and "." in canonical_factor:
        canonical_factor = canonical_factor.rstrip("0").rstrip(".")
    scope, criterion = (
        institution(row, uasg, orgao)
        if role == "reference"
        else ("target_institution", "snapshot_target")
    )
    reasons = eligibility(row, start, end, reference=role == "reference")
    price_date = (
        row.get("purchase_date") if role == "reference" else row.get("result_date")
    )
    record = {
        **row,
        "role": role,
        "scope": scope,
        "institution_criterion": criterion,
        "price_date": price_date,
        "analysis_year": price_date[:4] if price_date else None,
        "price_original": row.get("reference_unit_price")
        if role == "reference"
        else row.get("observed_unit_price"),
        "brand_original": row.get("brand")
        if role == "reference"
        else row.get("brand_original") or row.get("brand_from_exact_reference"),
        "unit_status": normalized["status"],
        "dimension": normalized["dimension"],
        "base_unit": normalized["base_unit"],
        "packaging": normalized["packaging"],
        "conversion_factor": canonical_factor,
        "packaging_content_key": canonical_factor
        if normalized["packaging"] != "bare_supply_unit"
        else None,
        "unit_evidence": normalized["evidence"],
        "eligible": not reasons,
        "reasons": reasons,
        "price_raw_path": row.get("price_raw_path") or row.get("raw_path"),
        "rule_version": VERSION,
        "comparison_status": "candidate_only_product_and_price_semantics_unverified",
    }
    if role == "target":
        record.update(
            uasg=uasg,
            institution_code=orgao,
            institution_name="Universidade Federal do Ceará",
        )
    if normalized["status"] == "known":
        converted = converted_values(row, normalized)
        for name in ("price", "quantity"):
            value = converted[name + "_after"]
            record[name + "_normalized_exact"] = value
            record[name + "_normalized"] = (
                rounded(Decimal(value)) if value is not None else None
            )
    record["candidate_group_id"] = (
        identifier(*(record.get(k) for k in GROUP_KEYS)) if not reasons else None
    )
    return record


# Grava o universo de observações, as tabelas agregadas de candidatos e a cobertura da seleção.
def build_mart(directory, dest, target_rows, start, end, uasg, orgao):
    # Full-universe output streams references; only eligible group members are retained.
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    all_targets = []
    counts: Counter[str] = Counter()
    unit_gaps: Counter[str] = Counter()
    gap_rows = []

    def observations() -> Iterator[dict[str, Any]]:
        for role, rows in (
            ("target", target_rows),
            ("reference", records(directory / "references.parquet")),
        ):
            for row in rows:
                if role == "reference":
                    row["observation_id"] = identifier(
                        "reference",
                        row["purchase_id"],
                        row["item_id"],
                        row["supplier_id"],
                        row["price_type"],
                    )
                record = observation_record(row, role, start, end, uasg, orgao)
                counts[role + "_observations"] += 1
                if record["eligible"]:
                    counts[role + "_eligible"] += 1
                    if role == "target" or record["scope"] not in (
                        "target_institution",
                        "unknown",
                    ):
                        key = (record["candidate_group_id"], role, record["scope"])
                        # Keep only fields required for aggregates, not full descriptions/raw JSON.
                        groups[key].append(
                            {
                                k: record.get(k)
                                for k in (
                                    *GROUP_KEYS,
                                    "price_normalized_exact",
                                    "item_id",
                                    "purchase_id",
                                    "institution_code",
                                    "supplier_id",
                                    "price_date",
                                )
                            }
                        )
                if role == "target":
                    all_targets.append(record)
                if record["unit_status"] != "known":
                    unit_gaps[role] += 1
                for reason in record["reasons"]:
                    gap_rows.append(
                        {
                            **{k: record.get(k) for k in GAP_FIELDS},
                            "reason": reason,
                            "action": "inspect_original_unit_and_explicit_content"
                            if reason.startswith("unit_")
                            else "inspect_source_record_and_scope",
                        }
                    )
                yield record

    write_rows(dest / "price_observations.parquet", observations(), OBSERVATION_FIELDS)
    group_rows = []
    for (group_id, role, scope), rows in sorted(groups.items()):
        prices = sorted(Decimal(r["price_normalized_exact"]) for r in rows)
        group_rows.append(
            {
                **{k: rows[0][k] for k in GROUP_KEYS},
                "candidate_group_id": group_id,
                "role": role,
                "scope": scope,
                "observation_count": len(rows),
                "distinct_items": len({r["item_id"] for r in rows}),
                "distinct_purchases": len({r["purchase_id"] for r in rows}),
                "distinct_institutions": len(
                    {r["institution_code"] for r in rows if r["institution_code"]}
                ),
                "distinct_suppliers": len(
                    {r["supplier_id"] for r in rows if r["supplier_id"]}
                ),
                "missing_supplier_count": sum(not r["supplier_id"] for r in rows),
                "price_min": rounded(prices[0]),
                "price_max": rounded(prices[-1]),
                "price_q1": percentile(prices, Decimal("0.25")),
                "price_median": percentile(prices, Decimal("0.5")),
                "price_q3": percentile(prices, Decimal("0.75")),
                "first_price_date": min(r["price_date"] for r in rows),
                "last_price_date": max(r["price_date"] for r in rows),
                "benchmark_validated": False,
                "comparison_status": "exploratory_candidate_distribution; product_equivalence_unverified",
            }
        )
    write_rows(dest / "price_candidate_groups.parquet", group_rows, GROUP_FIELDS)
    index: Counter[tuple[Any, ...]] = Counter()
    for group in group_rows:
        if group["role"] == "reference":
            index[tuple(group[k] for k in GROUP_KEYS) + (group["scope"],)] += group[
                "observation_count"
            ]
    coverage = []
    for target in all_targets:
        record = {**target, "target_observation_id": target["observation_id"]}
        for suffix, scope in (
            ("university", "other_university_candidate"),
            ("federal", "other_federal_institution"),
            ("hospital", "hospital_or_ebserh"),
        ):
            for relation in ("same", "other"):
                price_type = target["price_type"]
                if relation == "other":
                    price_type = (
                        "praticado_pesquisa_preco"
                        if price_type == "homologado"
                        else "homologado"
                    )
                key = tuple(
                    price_type if k == "price_type" else target.get(k)
                    for k in GROUP_KEYS
                ) + (scope,)
                record[f"{relation}_price_type_{suffix}_candidates"] = (
                    index[key] if target["eligible"] else 0
                )
        coverage.append(record)
    write_rows(dest / "price_candidate_coverage.parquet", coverage, COVERAGE_FIELDS)
    write_rows(dest / "acquisition_gaps.parquet", gap_rows, GAP_FIELDS)
    for name in (
        "price_observations",
        "price_candidate_groups",
        "price_candidate_coverage",
        "acquisition_gaps",
    ):
        export_csv(dest / f"{name}.parquet")
    summary = {
        **dict(counts),
        "candidate_groups": len(group_rows),
        "unit_pending_by_role": dict(unit_gaps),
        "target_observations_with_same_type_university_candidates": sum(
            r["same_price_type_university_candidates"] > 0 for r in coverage
        ),
        "target_observations_with_other_type_university_candidates": sum(
            r["other_price_type_university_candidates"] > 0 for r in coverage
        ),
        "validated_benchmarks": 0,
        "decimal_policy": "Decimal precision 50; numeric display columns quantized HALF_EVEN to 8 places; *_exact text preserves pre-quantization values",
        "group_policy": "exact CATMAT/calendar year/dimension/base unit/container/content factor/price type/currency; institutional scopes separate; target institution excluded from external references",
    }
    (dest / "mart_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False)
    )
    return summary
