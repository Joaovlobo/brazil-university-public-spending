"""Identidades, seleção do piloto e decisões rastreáveis de comparabilidade."""

from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from public_spending.analysis.rules import (
    VERSION,
    attributes,
    institution,
    search_text,
    triage,
    unit,
)
from public_spending.analysis.tables import identifier, provenance
from public_spending.pipeline.prepare import records


# Lê as observações que representam os itens-alvo da UFC.
def targets(directory: Path) -> list[dict[str, Any]]:
    items: dict[str, dict[str, Any]] = {}
    origins: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for resource in ("direct_items", "legacy_items", "items"):
        for row in records(directory / f"{resource}.parquet"):
            items[row["item_id"]] = row
            origins[row["item_id"]].append(provenance(row))
    prices: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in records(directory / "results.parquet"):
        prices[(row["item_id"], "homologado")].append(row)
    # Only target references are needed for the exact price/provenance join.
    for row in records(directory / "references.parquet"):
        if (
            row["item_id"] in items
            and row["purchase_id"] == items[row["item_id"]]["purchase_id"]
        ):
            prices[(row["item_id"], "praticado_pesquisa_preco")].append(row)
    prepared = list(records(directory / "target_price_observations.parquet"))
    represented = {r["item_id"] for r in prepared}
    for item_id, item in sorted(items.items()):
        if item_id not in represented:
            # Explicitly retain services and materials without CATMAT. Their price is
            # outside this material/catalogue preparation, not evidence of a missing payment.
            prepared.append(
                {
                    **item,
                    "price_type": "unavailable",
                    "observed_unit_price": None,
                    "result_in_period": False,
                    "result_date": None,
                    "item_raw_path": item["raw_path"],
                    "price_raw_path": None,
                }
            )
    result = []
    for observation in prepared:
        item = items[observation["item_id"]]
        observation["material_or_service"] = item["material_or_service"]
        observation["origins"] = list(origins[observation["item_id"]])
        matches = [
            r for r in prices[(observation["item_id"], observation["price_type"])]
        ]
        matches = [
            r
            for r in matches
            if (
                r["purchase_id"] == observation["purchase_id"]
                and r["supplier_id"] == observation.get("supplier_id")
                and r["raw_path"] == observation.get("price_raw_path")
                and (
                    r["homologated_unit_price"]
                    if observation["price_type"] == "homologado"
                    else r["reference_unit_price"]
                )
                == observation.get("observed_unit_price")
                and (r["result_date"] or r["purchase_date"])
                == observation.get("result_date")
            )
        ]
        if len(matches) == 1:
            price = matches[0]
            observation.update(
                price_original_fields=price["original_fields"],
                source_key=price["source_key"],
                source_url=price["source_url"],
                price_join_status="exact",
            )
            observation["origins"].append(provenance(price))
        else:
            # Missing/ambiguous result join must not inherit the item's status.
            observation["price_original_fields"] = "{}"
            observation["price_join_status"] = (
                "missing_or_ambiguous"
                if observation["price_type"] != "unavailable"
                else "not_applicable"
            )
            observation["source_url"] = item["source_url"]
            observation["source_key"] = item["source_key"]
        for ref in prices[(observation["item_id"], "praticado_pesquisa_preco")]:
            if (
                ref["raw_path"] == observation.get("unit_reference_raw_path")
                and ref["supplier_id"] == observation.get("supplier_id")
                and ref["reference_unit_price"]
                == observation.get("observed_unit_price")
            ):
                origin = provenance(ref)
                if origin not in observation["origins"]:
                    observation["origins"].append(origin)
        observation["observation_id"] = identifier(
            "target",
            observation["item_id"],
            observation["price_type"],
            observation.get("supplier_id"),
            observation.get("source_key"),
            observation.get("observed_unit_price"),
            observation.get("result_date"),
        )
        result.append(observation)
    return result


# Seleciona os códigos de material usados no piloto a partir dos itens elegíveis.
def pilot_codes(
    rows: list[dict[str, Any]], eligible: set[str], limit: int
) -> list[str]:
    coverage: dict[str, set[str]] = defaultdict(set)
    candidates: Counter[str] = Counter()
    for row in rows:
        if row["observation_id"] not in eligible:
            continue
        text = search_text(row.get("description_original"))
        if row.get("catalog_class") not in ("7010", "7025") or not text.startswith(
            ("MICROCOMPUTADOR", "NOTEBOOK", "MONITOR DE VIDEO", "MONITOR VIDEO")
        ):
            continue
        if row.get("other_university_candidates_same_catmat_year"):
            coverage[row["catmat"]].add(row["item_id"])
            candidates[row["catmat"]] += row[
                "other_university_candidates_same_catmat_year"
            ]
    return sorted(
        coverage, key=lambda code: (-len(coverage[code]), -candidates[code], code)
    )[:limit]


# Reúne as origens das referências repetidas para evitar contá-las como independentes.
def deduplicate_references(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        key = identifier(
            "reference",
            row["purchase_id"],
            row["item_id"],
            row["supplier_id"],
            row["price_type"],
        )
        groups[key].append(row)
    unique = []
    for key, group in sorted(groups.items()):
        row = dict(group[0], observation_id=key, origins=[provenance(r) for r in group])
        signatures = {
            identifier(
                *(
                    r.get(field)
                    for field in (
                        "reference_unit_price",
                        "quantity",
                        "purchase_date",
                        "unit_original",
                        "unit_capacity",
                        "capacity_unit",
                        "description_original",
                        "brand",
                    )
                )
            )
            for r in group
        }
        row["duplicate_conflict"] = len(signatures) > 1
        unique.append(row)
    return unique


# Monta o par candidato e registra os critérios aplicados na comparação.
def pair_record(
    target: dict[str, Any],
    ref: dict[str, Any],
    start: str,
    end: str,
    uasg: str,
    orgao: str,
) -> dict[str, Any]:
    decision, reasons = triage(target, ref, start, end, uasg, orgao)
    if ref.get("duplicate_conflict"):
        decision, reasons = (
            "rejected",
            sorted(set(reasons + ["conflicting_duplicate_observation"])),
        )
    scope, criterion = institution(ref, uasg, orgao)
    return {
        "pair_id": identifier(target["observation_id"], ref["observation_id"], VERSION),
        "target_observation_id": target["observation_id"],
        "reference_observation_id": ref["observation_id"],
        "target_item_id": target["item_id"],
        "reference_item_id": ref["item_id"],
        "target_purchase_id": target["purchase_id"],
        "reference_purchase_id": ref["purchase_id"],
        "catmat": target["catmat"],
        "scope": scope,
        "institution_criterion": criterion,
        "institution_code": ref["institution_code"],
        "institution_name": ref["institution_name"],
        "reference_uasg": ref["uasg"],
        "target_supplier_id": target.get("supplier_id"),
        "reference_supplier_id": ref["supplier_id"],
        "target_date": target.get("result_date"),
        "reference_date": ref.get("purchase_date"),
        "target_price_type": target["price_type"],
        "reference_price_type": ref["price_type"],
        "target_price": target.get("observed_unit_price"),
        "reference_price": ref["reference_unit_price"],
        "target_quantity": target.get("quantity"),
        "reference_quantity": ref["quantity"],
        "target_unit": unit(target),
        "reference_unit": unit(ref),
        "target_attributes": attributes(target),
        "reference_attributes": attributes(ref),
        "target_origins": target["origins"],
        "reference_origins": ref["origins"],
        "decision": decision,
        "reasons": reasons,
        "decision_method": "conservative_rule_triage",
        "rule_version": VERSION,
    }
