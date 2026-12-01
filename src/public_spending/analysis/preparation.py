"""Diagnóstico integral e seleção dirigida, sem usar diferenças de preço."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from public_spending.analysis.mart import GROUP_KEYS, export_csv
from public_spending.analysis.tables import identifier, write_rows
from public_spending.pipeline.prepare import records

SELECTION_VERSION = "stratified-pilot-v1"
STRATA = ("analysis_year", "catalog_class", "price_type")
DIAGNOSTIC_KEYS = (
    "role",
    *STRATA,
    "unit_status",
    "base_unit",
    "packaging",
    "scope",
    "eligible",
)
SELECTION_FIELDS = (
    "target_observation_id",
    "item_id",
    "purchase_id",
    "catmat",
    *STRATA,
    "selection_reason",
    "evaluation_partition",
    "candidate_relation",
    "planned_reference_ids",
    "selection_version",
)


# O hash do ID usa um dos cinco resíduos possíveis para reservar compras para a avaliação.
def partition(purchase_id: str) -> str:
    # A compra permanece na mesma partição, inclusive quando aparece nos dois papéis.
    return (
        "evaluation" if int(identifier(purchase_id)[:8], 16) % 5 == 0 else "development"
    )


# Descreve a distribuição dos registros para apoiar o desenho da amostra do piloto.
def diagnose(directory: Path) -> dict[str, Any]:
    groups: dict[tuple, dict[str, Any]] = {}
    totals: Counter[str] = Counter()
    reasons: Counter[str] = Counter()
    for row in records(directory / "price_observations.parquet"):
        key = tuple(row.get(k) for k in DIAGNOSTIC_KEYS)
        group = groups.setdefault(
            key,
            {
                "observations": 0,
                "items": set(),
                "purchases": set(),
                "institutions": set(),
                "suppliers": set(),
                "missing_supplier_count": 0,
            },
        )
        group["observations"] += 1
        for dest, source in (
            ("items", "item_id"),
            ("purchases", "purchase_id"),
            ("institutions", "institution_code"),
            ("suppliers", "supplier_id"),
        ):
            if row.get(source):
                group[dest].add(row[source])
        group["missing_supplier_count"] += not row.get("supplier_id")
        totals[row["role"]] += 1
        totals[row["role"] + ("_eligible" if row["eligible"] else "_ineligible")] += 1
        reasons.update(row["role"] + ":" + r for r in json.loads(row["reasons"]))
    rows = []
    for key, group in sorted(groups.items(), key=lambda entry: str(entry[0])):
        rows.append(
            {
                **dict(zip(DIAGNOSTIC_KEYS, key)),
                "observation_count": group["observations"],
                **{
                    "distinct_" + k: len(group[k])
                    for k in ("items", "purchases", "institutions", "suppliers")
                },
                "missing_supplier_count": group["missing_supplier_count"],
            }
        )
    write_rows(
        directory / "coverage_diagnostic.parquet",
        rows,
        (
            *DIAGNOSTIC_KEYS,
            "observation_count",
            "distinct_items",
            "distinct_purchases",
            "distinct_institutions",
            "distinct_suppliers",
            "missing_supplier_count",
        ),
    )
    export_csv(directory / "coverage_diagnostic.parquet")
    summary = {
        "counts": dict(totals),
        "exclusion_reasons": dict(reasons),
        "strata": len(rows),
    }
    (directory / "coverage_diagnostic.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False)
    )
    return summary


# Monta uma seleção estratificada de alvos e referências segundo a disponibilidade e os
# controles previstos.
def select_pilot(
    directory: Path, per_stratum: int = 1, references_per_target: int = 2
) -> tuple[list[dict[str, Any]], list[tuple[str, str]]]:
    if per_stratum < 1 or references_per_target < 1:
        raise ValueError("Limites do piloto devem ser positivos")
    coverage = {
        r["target_observation_id"]: r
        for r in records(directory / "price_candidate_coverage.parquet")
    }
    strata: dict[tuple, list[dict[str, Any]]] = defaultdict(list)
    for row in records(directory / "price_observations.parquet"):
        if row["role"] == "target" and row["eligible"]:
            strata[tuple(row.get(k) for k in STRATA)].append(row)

    def rank(row):
        c = coverage[row["observation_id"]]
        return (
            not c["same_price_type_university_candidates"],
            not c["other_price_type_university_candidates"],
            not (
                c["same_price_type_federal_candidates"]
                or c["other_price_type_federal_candidates"]
            ),
            not bool(row.get("price_raw_path") and row.get("source_url")),
            identifier(row["purchase_id"]),
            row["observation_id"],
        )

    selected = []
    for _, group in sorted(strata.items(), key=lambda entry: str(entry[0])):
        ordered = sorted(group, key=rank)
        unique_purchases: dict[str, dict[str, Any]] = {}
        for row in ordered:
            unique_purchases.setdefault(row["purchase_id"], row)
        chosen = list(unique_purchases.values())[:per_stratum]
        chosen_ids = {r["observation_id"] for r in chosen}
        chosen += [r for r in ordered if r["observation_id"] not in chosen_ids][
            : max(0, per_stratum - len(chosen))
        ]
        selected.extend(chosen)

    # Só reter referências dos CATMATs/anos selecionados, sem ordenar por valor.
    wanted = {(r["catmat"], r["analysis_year"]) for r in selected}
    index: dict[tuple, list[dict[str, Any]]] = defaultdict(list)
    for row in records(directory / "price_observations.parquet"):
        if (
            row["role"] == "reference"
            and row["eligible"]
            and row["scope"] not in ("target_institution", "unknown")
            and (row["catmat"], row["analysis_year"]) in wanted
        ):
            index[(row["catmat"], row["analysis_year"])].append(row)
    unit_keys = tuple(k for k in GROUP_KEYS if k != "price_type")
    selection: list[dict[str, Any]] = []
    pair_ids: list[tuple[str, str]] = []
    for target in selected:
        candidates = index[(target["catmat"], target["analysis_year"])]
        # Particionar por compra em ambos os papéis evita contaminação entre ajuste e avaliação.
        candidates = [
            r
            for r in candidates
            if partition(r["purchase_id"]) == partition(target["purchase_id"])
        ]
        ordered = sorted(
            candidates,
            key=lambda r: (
                r["scope"] != "other_university_candidate",
                r["price_type"] != target["price_type"],
                identifier(r["purchase_id"]),
                r["observation_id"],
            ),
        )
        compatible = [
            r for r in ordered if all(r.get(k) == target.get(k) for k in unit_keys)
        ]
        controls = [
            r for r in ordered if any(r.get(k) != target.get(k) for k in unit_keys)
        ]
        refs, purchases = [], set()
        for row in compatible:
            if row["purchase_id"] not in purchases:
                refs.append(row)
                purchases.add(row["purchase_id"])
            if len(refs) >= references_per_target:
                break
        if controls:
            refs.append(controls[0])
        relation = "no_candidate_in_partition"
        if compatible:
            relation = (
                "same_price_type"
                if any(r["price_type"] == target["price_type"] for r in refs)
                else "mixed_price_types"
            )
        ref_ids = [r["observation_id"] for r in refs]
        pair_ids.extend((target["observation_id"], rid) for rid in ref_ids)
        selection.append(
            {
                **target,
                "target_observation_id": target["observation_id"],
                "selection_reason": "directed_year_class_price_type; independent_of_price; distinct_purchases_first",
                "evaluation_partition": partition(target["purchase_id"]),
                "candidate_relation": relation,
                "planned_reference_ids": ref_ids,
                "selection_version": SELECTION_VERSION,
            }
        )
    write_rows(directory / "pilot_selection.parquet", selection, SELECTION_FIELDS)
    export_csv(directory / "pilot_selection.parquet")
    return selection, pair_ids
