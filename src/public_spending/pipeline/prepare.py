"""Junções auditáveis e cobertura para a próxima etapa; não calcula anomalias."""

import json
import re
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import replace
from datetime import date as Date
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from public_spending.config import Config
from public_spending.storage import now


# Lê as linhas do Parquet em lotes para processar as tabelas sem carregá-las de uma vez.
def records(path: Path) -> Iterator[dict[str, Any]]:
    if path.exists():
        for batch in pq.ParquetFile(path).iter_batches(batch_size=1000):
            yield from batch.to_pylist()


def university_name(name: str | None) -> bool:
    """Indicador textual baseado no nome oficial do órgão; não classifica hospital como universidade."""
    return bool(name and re.search(r"\bUNIVERSIDADE\b|\bUNIVERS\.", name.upper()))


# Deriva as observações de preço e cataloga as referências para a etapa de análise.
def prepare(config: Config, quality: dict[str, Any]) -> dict[str, Any]:
    effective = quality.get("effective_config", {})
    config = replace(
        config,
        start=Date.fromisoformat(effective.get("start", str(config.start))),
        end=Date.fromisoformat(effective.get("end", str(config.end))),
        uasg=effective.get("uasg", config.uasg),
        orgao=effective.get("orgao", config.orgao),
    )
    directory = config.output / "processed" / quality["run_id"]
    items: dict[str, dict[str, Any]] = {}
    purchases: dict[str, dict[str, Any]] = {}
    for resource in ("direct_purchases", "legacy_purchases", "purchases"):
        for row in records(directory / f"{resource}.parquet"):
            purchases[row["purchase_id"]] = row
    for resource in ("direct_items", "legacy_items", "items"):
        for row in records(directory / f"{resource}.parquet"):
            items[row["item_id"]] = row
    material_items = {key: item for key, item in items.items() if item["catmat"]}
    target_refs: dict[str, list[dict[str, Any]]] = defaultdict(list)
    candidate_counts: Counter[tuple[str, str]] = Counter()
    external_counts: Counter[tuple[str, str]] = Counter()
    university_counts: Counter[tuple[str, str]] = Counter()
    institutions: dict[str, str] = {}
    target_codes = {item["catmat"] for item in material_items.values()}
    reference_year_counts: Counter[str] = Counter()
    foreign_currency = 0
    reference_identity_mismatches = 0
    result_identity_mismatches = 0
    # Identifica referências do próprio item e conta candidatos externos por CATMAT e ano.
    for ref in records(directory / "references.parquet"):
        if ref["item_id"] in material_items and ref["uasg"] == config.uasg:
            target_item = material_items[ref["item_id"]]
            if (
                ref["catmat"] == target_item["catmat"]
                and ref["purchase_id"] == target_item["purchase_id"]
            ):
                target_refs[ref["item_id"]].append(ref)
            else:
                reference_identity_mismatches += 1
        raw = json.loads(ref["original_fields"])
        # Sphere filter is also checked against the actual response, not merely requested.
        if raw.get("esfera") != "F" or ref["catmat"] not in target_codes:
            continue
        date = ref["purchase_date"]
        if not date or not str(config.start) <= date[:10] <= str(config.end):
            continue
        if ref["currency"] != "BRL":
            foreign_currency += 1
            continue
        if ref["reference_unit_price"] is None or ref["reference_unit_price"] <= 0:
            continue
        if ref["quantity"] is None or ref["quantity"] <= 0 or not ref["unit_original"]:
            continue
        key = (ref["catmat"], date[:4])
        candidate_counts[key] += 1
        reference_year_counts[date[:4]] += 1
        if (
            ref["uasg"] != config.uasg
            and ref["institution_code"]
            and ref["institution_code"] != config.orgao
        ):
            external_counts[key] += 1
            if university_name(ref["institution_name"]):
                university_counts[key] += 1
                institutions[ref["institution_code"]] = ref["institution_name"]
    outcomes: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records(directory / "results.parquet"):
        if (
            row["item_id"] in items
            and row["purchase_id"] == items[row["item_id"]]["purchase_id"]
        ):
            outcomes[row["item_id"]].append(row)
        else:
            result_identity_mismatches += 1
    observations = []
    material_years: Counter[str] = Counter()
    priced = unpriced = no_catalogue_date = 0
    for item_id, item in material_items.items():
        purchase = purchases.get(item["purchase_id"], {})
        awards = outcomes.get(item_id, [])
        refs = target_refs.get(item_id, [])
        active_awards = [
            r
            for r in awards
            if json.loads(r["original_fields"]).get("situacaoCompraItemResultadoId")
            == 1
            and not json.loads(r["original_fields"]).get("dataCancelamentoPncp")
        ]
        # Prioriza homologações ativas. Só usa a pesquisa de preços se o item estiver sem resultados.
        sources: list[dict[str, Any] | None] = list(
            active_awards or ([] if awards else refs)
        ) or [None]
        # Mesmo sem uma fonte de preço, o item entra na tabela para compor a cobertura.
        has_price = False
        for outcome in sources:
            is_result = outcome is not None and outcome["resource"] == "results"
            value = (
                (
                    outcome["homologated_unit_price"]
                    if is_result
                    else outcome["reference_unit_price"]
                )
                if outcome
                else None
            )
            date = (
                (outcome["result_date"] or outcome["purchase_date"])
                if outcome
                else None
            )
            year = date[:4] if date else None
            # Keep all outcomes, while exposing exactly which ones belong to the analysis period.
            in_period = bool(date and str(config.start) <= date[:10] <= str(config.end))
            has_price |= bool(value is not None and value > 0 and in_period)
            key = (item["catmat"], year or "")
            if year:
                material_years[year] += 1
            else:
                no_catalogue_date += 1
            # Only use structured unit data from an exact item/supplier match.
            matching_ref = next(
                (
                    r
                    for r in refs
                    if outcome
                    and r["supplier_id"] == outcome["supplier_id"]
                    and r["reference_unit_price"] == value
                ),
                None,
            )
            observations.append(
                {
                    "item_id": item_id,
                    "purchase_id": item["purchase_id"],
                    "catmat": item["catmat"],
                    "pdm": item["pdm"],
                    "catalog_class": item.get("catalog_class"),
                    "catalog_group": item.get("catalog_group"),
                    "category_match": item.get("category_match"),
                    "description_original": item["description_original"],
                    "unit_original": item["unit_original"],
                    "brand_original": item["brand"],
                    "brand_from_exact_reference": matching_ref["brand"]
                    if matching_ref
                    else None,
                    "publication_date": purchase.get("publication_date"),
                    "result_date": date,
                    "analysis_year": year,
                    "result_in_period": in_period,
                    "supplier_id": outcome["supplier_id"] if outcome else None,
                    "quantity": outcome["quantity"] if outcome else item["quantity"],
                    "estimated_unit_price": item["estimated_unit_price"],
                    "observed_unit_price": value,
                    "price_type": (
                        "homologado" if is_result else "praticado_pesquisa_preco"
                    )
                    if outcome
                    else "unavailable",
                    "currency": outcome["currency"] if outcome else item["currency"],
                    "status_source": outcome["status_source"]
                    if outcome
                    else item["status_source"],
                    "item_raw_path": item["raw_path"],
                    "price_raw_path": outcome["raw_path"] if outcome else None,
                    "unit_reference_raw_path": matching_ref["raw_path"]
                    if matching_ref
                    else None,
                    "structured_unit_name": matching_ref["unit_original"]
                    if matching_ref
                    else None,
                    "structured_unit_symbol": matching_ref["unit_symbol"]
                    if matching_ref
                    else None,
                    "structured_unit_capacity": matching_ref["unit_capacity"]
                    if matching_ref
                    else None,
                    "structured_capacity_unit": matching_ref["capacity_unit"]
                    if matching_ref
                    else None,
                    "federal_candidates_same_catmat_year": candidate_counts[key]
                    if year
                    else None,
                    "other_institution_candidates_same_catmat_year": external_counts[
                        key
                    ]
                    if year
                    else None,
                    "other_university_candidates_same_catmat_year": university_counts[
                        key
                    ]
                    if year
                    else None,
                    "comparability_status": "requires_description_quantity_unit_and_date_review",
                }
            )
        if has_price:
            priced += 1
        else:
            unpriced += 1
    if observations:
        decimal_fields = {
            "quantity",
            "estimated_unit_price",
            "observed_unit_price",
            "structured_unit_capacity",
        }
        schema = pa.schema(
            [
                (
                    key,
                    pa.decimal128(38, 8)
                    if key in decimal_fields
                    else pa.bool_()
                    if key == "result_in_period"
                    else pa.int64()
                    if key.endswith("_same_catmat_year")
                    else pa.string(),
                )
                for key in observations[0]
            ]
        )
        pq.write_table(
            pa.Table.from_pylist(observations, schema=schema),
            directory / "target_price_observations.parquet",
        )
    queries = quality.get("query_completion", [])
    price_observations = [
        r
        for r in observations
        if r["observed_unit_price"] is not None
        and r["observed_unit_price"] > 0
        and r["result_in_period"]
        and r["quantity"] is not None
        and r["quantity"] > 0
        and r["unit_original"]
    ]
    publication_years: Counter[str] = Counter()
    for item in items.values():
        published = purchases.get(item["purchase_id"], {}).get("publication_date")
        publication_years[published[:4] if published else "unknown"] += 1
    requested_codes = {
        str(request["parameters"]["codigo"])
        for request in quality.get("requests", [])
        if request["resource"] == "references"
        and request["parameters"].get("tipo") == "codigoItemCatalogo"
    }
    readiness = {
        "run_id": quality["run_id"],
        "generated_at": now(),
        "period": [str(config.start), str(config.end)],
        "collection_state": quality["state"],
        "query_completion": queries,
        "material_items": len(material_items),
        "material_items_with_catmat": len(material_items),
        "material_items_missing_catmat": sum(
            r["material_or_service"] == "M" and not r["catmat"] for r in items.values()
        ),
        "target_item_status_counts": dict(
            Counter(r["status_source"] or "unknown" for r in items.values())
        ),
        "material_catmat_codes": len(target_codes),
        "material_items_with_positive_observed_price_in_period": priced,
        "material_items_without_positive_observed_price_in_period": unpriced,
        "target_price_observations": len(observations),
        "target_items_by_publication_year": dict(publication_years),
        "priced_items_with_federal_candidates_same_catmat_year": len(
            {
                r["item_id"]
                for r in price_observations
                if r["federal_candidates_same_catmat_year"]
            }
        ),
        "priced_items_with_other_institution_candidates_same_catmat_year": len(
            {
                r["item_id"]
                for r in price_observations
                if r["other_institution_candidates_same_catmat_year"]
            }
        ),
        "priced_items_with_other_university_candidates_same_catmat_year": len(
            {
                r["item_id"]
                for r in price_observations
                if r["other_university_candidates_same_catmat_year"]
            }
        ),
        "target_observations_by_result_year": dict(material_years),
        "university_reference_institutions": institutions,
        "reference_observations_by_purchase_year": dict(reference_year_counts),
        "federal_candidate_observations": sum(candidate_counts.values()),
        "other_institution_candidate_observations": sum(external_counts.values()),
        "other_university_candidate_observations": sum(university_counts.values()),
        "reference_catmat_codes_requested": len(requested_codes),
        "requested_codes_without_federal_candidates": sorted(
            requested_codes - {key[0] for key in candidate_counts}
        ),
        "requested_codes_without_other_institution_candidates": sorted(
            requested_codes - {key[0] for key in external_counts}
        ),
        "requested_codes_without_other_university_candidates": sorted(
            requested_codes - {key[0] for key in university_counts}
        ),
        "material_catmat_codes_with_other_university_candidates": len(
            {key[0] for key in university_counts}
        ),
        "observations_without_result_date": no_catalogue_date,
        "non_brl_reference_observations_excluded": foreign_currency,
        "target_reference_identity_mismatches": reference_identity_mismatches,
        "result_identity_mismatches": result_identity_mismatches,
        "next_stage": "matching_and_comparability_validation",
        "limitations": [
            "Não existe preço padrão universal observado: a próxima etapa deve estimar referência entre itens equivalentes.",
            "Contagens de candidatos por CATMAT/ano não demonstram equivalência de especificações, marca/modelo, unidade, escala ou frete.",
            "Universidade é indicador textual do nome oficial do órgão; instituições EBSERH não são rotuladas automaticamente como universidade.",
            f"A descoberta usa publicação das compras de {config.start} a {config.end}. "
            "Datas de homologação são independentes. "
            f"A cobertura pode omitir homologações de compras publicadas antes de {config.start}.",
            "Preços registrados não comprovam pagamento nem desvio de recursos.",
        ],
    }
    (config.output / "reports" / f"{quality['run_id']}-readiness.json").write_text(
        json.dumps(readiness, ensure_ascii=False, indent=2)
    )
    return readiness
