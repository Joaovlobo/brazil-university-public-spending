"""Disparidades nominais no universo descrito, incluindo o cache oficial completo."""

import json
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from pathlib import Path
from uuid import uuid4

import pyarrow as pa
import pyarrow.parquet as pq

from public_spending.analysis.consolidation import verify_consolidation
from public_spending.analysis.enrichment import check_reference
from public_spending.analysis.exploration import (
    PLOT_FIELDS,
    official_observation,
    product_key,
    usable_description,
)
from public_spending.analysis.mart import export_csv
from public_spending.analysis.rules import search_text
from public_spending.analysis.run import source_inventory
from public_spending.analysis.snapshots import verified_artifact
from public_spending.analysis.tables import digest, identifier, write_rows
from public_spending.storage import now

VERSION = "price-disparities-v1"


def median(values: list[Decimal]) -> Decimal:
    values = sorted(values)
    n = len(values)
    if not n:
        raise ValueError("A mediana exige observações")
    with localcontext() as context:
        context.prec = 50
        return (values[n // 2] + values[(n - 1) // 2]) / 2


# Calcula a diferença relativa em relação à referência. Um preço igual à referência produz zero
# por cento.
def percent(price: Decimal, baseline: Decimal) -> Decimal:
    if not price.is_finite() or not baseline.is_finite() or baseline <= 0:
        raise ValueError("Base da comparação deve ser positiva e finita")
    with localcontext() as context:
        context.prec = 50
        return (price / baseline - 1) * 100


# Retira o ano da chave do produto para permitir a comparação das medianas anuais.
def history_key(row: dict) -> tuple:
    key = product_key(row)
    return key[:1] + key[2:]  # Only calendar year is removed.


def as_table(path: Path, rows: list[dict]) -> None:
    clean = [
        {
            k: str(v)
            if isinstance(v, Decimal)
            else json.dumps(v, ensure_ascii=False, default=str)
            if isinstance(v, (list, dict))
            else v
            for k, v in row.items()
        }
        for row in rows
    ]
    pq.write_table(pa.Table.from_pylist(clean), path)
    export_csv(path)


# Reconstrói referências com as respostas oficiais preservadas no cache local.
def cached_references(
    consolidated: Path, enrichment: Path, parameters: dict
) -> tuple[list[dict], dict]:
    manifest = verified_artifact(enrichment, "enrichment_manifest.json")
    cache = Path(manifest["cache_directory"])
    items: dict[str, dict] = {}
    results: dict[tuple, dict] = {}
    organizations: dict[str, dict] = {}
    item_signatures: dict[str, tuple] = {}
    result_signatures: dict[tuple, tuple] = {}
    item_conflicts, result_conflicts, organization_conflicts = set(), set(), set()
    for name in sorted(manifest["documents_sha256"]):
        for original in json.loads((cache / name).read_text(), parse_float=Decimal).get(
            "resultado", []
        ):
            row = {**original, "_raw_path": name}
            if "valorUnitarioHomologado" in row:
                key = tuple(
                    str(row.get(k))
                    for k in (
                        "idCompra",
                        "idCompraItem",
                        "niFornecedor",
                        "sequencialResultado",
                    )
                )
                sig = tuple(
                    str(row.get(k))
                    for k in (
                        "valorUnitarioHomologado",
                        "quantidadeHomologada",
                        "dataResultadoPncp",
                        "situacaoCompraItemResultadoId",
                        "dataCancelamentoPncp",
                        "moedaEstrangeiraId",
                    )
                )
                if key in result_signatures and result_signatures[key] != sig:
                    result_conflicts.add(key)
                results[key], result_signatures[key] = row, sig
            elif "codItemCatalogo" in row:
                item_key = str(row.get("idCompraItem"))
                sig = tuple(
                    str(row.get(k))
                    for k in (
                        "idCompra",
                        "codItemCatalogo",
                        "unidadeMedida",
                        "descricaodetalhada",
                        "materialOuServico",
                    )
                )
                if item_key in item_signatures and item_signatures[item_key] != sig:
                    item_conflicts.add(item_key)
                items[item_key], item_signatures[item_key] = row, sig
            elif "codigoUasg" in row:
                uasg_key = str(row["codigoUasg"])
                if uasg_key in organizations and str(
                    organizations[uasg_key]["codigoOrgao"]
                ) != str(row.get("codigoOrgao")):
                    organization_conflicts.add(uasg_key)
                organizations[uasg_key] = row
    names: dict[tuple, Counter] = defaultdict(Counter)
    brands: dict[tuple, set] = defaultdict(set)
    blocked = set()
    columns = [
        "role",
        "item_id",
        "purchase_id",
        "supplier_id",
        "brand_original",
        "institution_code",
        "institution_name",
        "uasg",
        "documentary_status",
    ]
    for name in ("analysis_observations", "excluded_observations"):
        for batch in pq.ParquetFile(consolidated / f"{name}.parquet").iter_batches(
            columns=columns
        ):
            for row in batch.to_pylist():
                if row["role"] != "reference":
                    continue
                if row["institution_name"]:
                    names[(row["uasg"], row["institution_code"])][
                        row["institution_name"]
                    ] += 1
                if row["item_id"] in items:
                    if row["brand_original"]:
                        brands[(row["item_id"], row["supplier_id"])].add(
                            row["brand_original"]
                        )
                    if any(
                        s != "not_reviewed"
                        for s in json.loads(row["documentary_status"])
                    ):
                        blocked.add(
                            (row["purchase_id"], row["item_id"], row["supplier_id"])
                        )
    included = []
    reasons: Counter[str] = Counter()
    for key, result in sorted(results.items()):
        item = items.get(key[1])
        uasg = str(
            result.get("unidadeOrgaoCodigoUnidade")
            or (item or {}).get("unidadeOrgaoCodigoUnidade")
            or ""
        )
        organization = organizations.get(uasg)
        if (
            key in result_conflicts
            or key[1] in item_conflicts
            or uasg in organization_conflicts
        ):
            reasons["conflicting_official_record"] += 1
            continue
        if key[:3] in blocked:
            reasons["known_documentary_concern"] += 1
            continue
        if not item or not organization:
            reasons["item_or_institution_missing"] += 1
            continue
        org_names = names[(uasg, str(organization.get("codigoOrgao")))]
        parent = {
            "observation_id": "cache_derived",
            "purchase_id": key[0],
            "item_id": key[1],
            "supplier_id": key[2],
            "analysis_year": str(result.get("dataResultadoPncp") or "")[:4],
            "catmat": str(item.get("codItemCatalogo")),
            "uasg": uasg,
            "institution_code": str(organization.get("codigoOrgao")),
            "institution_name": org_names.most_common(1)[0][0]
            if org_names
            else organization.get("nomeUasg"),
            "price_original": result.get("valorUnitarioHomologado"),
            "quantity": result.get("quantidadeHomologada"),
            "price_date": result.get("dataResultadoPncp") or "",
            "unit_original": item.get("unidadeMedida"),
        }
        checked = check_reference(
            parent,
            [item],
            [result],
            [organization],
            parameters["start"],
            parameters["end"],
        )
        for field in (
            "official_item",
            "official_result",
            "official_institution",
            "issues",
        ):
            checked[field] = json.dumps(checked[field], default=str)
        official, issues = official_observation(checked, parameters, cache, parent)
        if official is None:
            reasons.update(issues)
            continue
        matching_brands = brands[(key[1], key[2])]
        official.update(
            brand_original=next(iter(matching_brands))
            if len(matching_brands) == 1
            else None,
            parent_reference_observation_id=None,
            observation_origin="cached_official_result",
        )
        included.append(official)
    return included, {
        "cached_items": len(items),
        "cached_results": len(results),
        "cached_uasgs": len(organizations),
        "item_conflicts": len(item_conflicts),
        "result_conflicts": len(result_conflicts),
        "institution_conflicts": len(organization_conflicts),
        "included_official_observations": len(included),
        "scopes": dict(Counter(r["scope"] for r in included)),
        "exclusion_reasons": dict(reasons),
    }


# Busca referências com a mesma chave de produto e compara o preço da UFC com a mediana e a
# média da amostra.
def compare_universities(
    targets: list[dict], references: list[dict]
) -> tuple[list[dict], list[dict]]:
    index: dict[tuple, list[dict]] = defaultdict(list)
    for row in references:
        if row["scope"] == "other_university_candidate" and usable_description(
            row["description_original"]
        ):
            index[product_key(row)].append(row)
    comparisons: list[dict] = []
    members: list[dict] = []
    for target in targets:
        refs = index.get(product_key(target), [])
        if not refs:
            continue
        prices = [Decimal(r["price_normalized_exact"]) for r in refs]
        with localcontext() as context:
            context.prec = 50
            med, mean = median(prices), sum(prices, Decimal(0)) / Decimal(len(prices))
            # As estatísticas são calculadas na unidade normalizada e convertidas para a unidade
            # de fornecimento da UFC na saída.
            factor = Decimal(target["conversion_factor"])
            tp = Decimal(target["price_normalized_exact"])
            gid = identifier("university_disparity", target["observation_id"])
            comparisons.append(
                {
                    "comparison_id": gid,
                    "target_observation_id": target["observation_id"],
                    **{
                        k: target[k]
                        for k in (
                            "catmat",
                            "description_original",
                            "analysis_year",
                            "price_type",
                            "unit_original",
                            "item_id",
                            "purchase_id",
                            "supplier_id",
                            "brand_original",
                        )
                    },
                    "target_price_original_exact": target["price_original"],
                    "target_quantity_original_exact": target["quantity"],
                    "reference_median_in_target_unit_exact": med * factor,
                    "reference_mean_in_target_unit_exact": mean * factor,
                    "above_median_pct_exact": percent(tp, med),
                    "above_mean_pct_exact": percent(tp, mean),
                    "reference_count": len(refs),
                    "reference_purchases": len({r["purchase_id"] for r in refs}),
                    "reference_institutions": len(
                        {r["institution_code"] for r in refs}
                    ),
                    "reference_suppliers": len(
                        {r["supplier_id"] for r in refs if r["supplier_id"]}
                    ),
                    "reference_min_in_target_unit_exact": min(prices) * factor,
                    "reference_max_in_target_unit_exact": max(prices) * factor,
                    "reference_quantities_in_target_unit_exact": [
                        str(Decimal(r["quantity_normalized_exact"]) / factor)
                        for r in refs
                    ],
                    "reference_brands": [r["brand_original"] for r in refs],
                    "reference_names": sorted({r["institution_name"] for r in refs}),
                    "reference_ids": [r["observation_id"] for r in refs],
                }
            )
        members.extend(
            {
                "comparison_id": gid,
                "role": "reference",
                "observation_id": r["observation_id"],
                "item_id": r["item_id"],
                "purchase_id": r["purchase_id"],
            }
            for r in refs
        )
    return sorted(
        comparisons,
        key=lambda r: (-r["above_median_pct_exact"], r["target_observation_id"]),
    ), members


# Compara as medianas em pares de anos consecutivos entre os anos com observações de cada
# produto.
def compare_years(targets: list[dict]) -> tuple[list[dict], list[dict]]:
    grouped: dict[tuple, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for row in targets:
        grouped[history_key(row)][row["analysis_year"]].append(row)
    comparisons: list[dict] = []
    members: list[dict] = []
    for key, years in grouped.items():
        ordered = sorted(years)
        for older_year, newer_year in zip(ordered, ordered[1:]):
            older, newer = years[older_year], years[newer_year]
            before = median([Decimal(r["price_normalized_exact"]) for r in older])
            after = median([Decimal(r["price_normalized_exact"]) for r in newer])
            gid = identifier("year_disparity", *key, older_year, newer_year)
            exemplar = newer[0]
            factor = Decimal(exemplar["conversion_factor"])
            with localcontext() as context:
                context.prec = 50
                comparisons.append(
                    {
                        "comparison_id": gid,
                        **{
                            k: exemplar[k]
                            for k in (
                                "catmat",
                                "description_original",
                                "price_type",
                                "unit_original",
                            )
                        },
                        "older_year": older_year,
                        "newer_year": newer_year,
                        "older_median_in_newer_unit_exact": before * factor,
                        "newer_median_in_newer_unit_exact": after * factor,
                        "change_pct_exact": percent(after, before),
                        "older_count": len(older),
                        "newer_count": len(newer),
                        "older_purchases": len({r["purchase_id"] for r in older}),
                        "newer_purchases": len({r["purchase_id"] for r in newer}),
                        "older_items": [r["item_id"] for r in older],
                        "newer_items": [r["item_id"] for r in newer],
                        "older_quantities": [str(r["quantity"]) for r in older],
                        "newer_quantities": [str(r["quantity"]) for r in newer],
                        "older_brands": [r["brand_original"] for r in older],
                        "newer_brands": [r["brand_original"] for r in newer],
                        "older_units": sorted({r["unit_original"] for r in older}),
                        "unit_label_changed": {
                            search_text(r["unit_original"]) for r in older
                        }
                        != {search_text(r["unit_original"]) for r in newer},
                    }
                )
            members.extend(
                {
                    "comparison_id": gid,
                    "role": role,
                    "observation_id": r["observation_id"],
                    "item_id": r["item_id"],
                    "purchase_id": r["purchase_id"],
                }
                for role, rows in (("older", older), ("newer", newer))
                for r in rows
            )
    return sorted(
        comparisons, key=lambda r: (-r["change_pct_exact"], r["comparison_id"])
    ), members


# Carrega os insumos, executa as duas comparações e salva as tabelas com seus membros e
# manifesto.
def assess(consolidated: Path, enrichment: Path, output: Path) -> dict:
    consolidated, enrichment, output = (
        p.resolve() for p in (consolidated, enrichment, output)
    )
    verify_consolidation(consolidated)
    parent = json.loads((consolidated / "consolidation_manifest.json").read_text())
    enriched = verified_artifact(enrichment, "enrichment_manifest.json")
    base_path = Path(parent["analysis_directory"]) / "analysis_manifest.json"
    if enriched["analysis_run_id"] != parent["analysis_run_id"] or enriched[
        "analysis_manifest_sha256"
    ] != digest(base_path):
        raise ValueError("Fontes de análises diferentes")
    sources = (
        consolidated,
        enrichment,
        Path(enriched["cache_directory"]),
        Path(json.loads(base_path.read_text())["source_directory"]),
    )
    if any(output == p or p in output.parents for p in sources):
        raise ValueError("Saída deve ficar fora das entradas preservadas")
    inputs = {
        str(consolidated / "consolidation_manifest.json"): digest(
            consolidated / "consolidation_manifest.json"
        ),
        str(enrichment / "enrichment_manifest.json"): digest(
            enrichment / "enrichment_manifest.json"
        ),
        **{str(consolidated / k): v for k, v in parent["outputs_sha256"].items()},
        **{
            str(Path(enriched["cache_directory"]) / k): v
            for k, v in enriched["documents_sha256"].items()
        },
    }
    run_id = uuid4().hex
    dest = output / run_id
    dest.mkdir(parents=True, exist_ok=False)
    code = source_inventory()
    manifest: dict = {
        "disparity_run_id": run_id,
        "state": "running",
        "started_at": now(),
        "inputs_sha256": inputs,
        "code": code,
        "policy": {
            "version": VERSION,
            "external": "Same description/CATMAT/year/unit/presentation/content/price type/currency; universities only, hospitals excluded",
            "internal": "Same product key without year; compare medians across consecutive available years",
            "percent": "100 * (price / baseline - 1); nominal BRL, no inflation adjustment",
            "aggregation": "Unweighted prices per official result observation; distinct purchases/institutions/suppliers explicit",
            "caveat": "Numerical ranking, not certification of product equivalence, market benchmark or overpricing; inspect model and supply-unit conflicts",
        },
    }
    path = dest / "disparity_manifest.json"
    try:
        targets = pq.read_table(
            consolidated / "analysis_observations.parquet",
            filters=[("role", "=", "target"), ("comparison_eligible", "=", True)],
        ).to_pylist()
        targets = [r for r in targets if usable_description(r["description_original"])]
        refs, cache_summary = cached_references(
            consolidated, enrichment, parent["parameters"]
        )
        external, external_members = compare_universities(targets, refs)
        internal, internal_members = compare_years(targets)
        write_rows(dest / "reference_observations.parquet", refs, PLOT_FIELDS)
        as_table(dest / "university_disparities.parquet", external)
        as_table(dest / "historical_disparities.parquet", internal)
        as_table(
            dest / "comparison_membership.parquet", external_members + internal_members
        )
        write_rows(dest / "target_observations.parquet", targets, PLOT_FIELDS)
        summary = {
            "target_described_observations": len(targets),
            "cache": cache_summary,
            "external_compared_targets": len(external),
            "external_above_median": sum(
                r["above_median_pct_exact"] > 0 for r in external
            ),
            "external_more_than_100pct_above_median": sum(
                r["above_median_pct_exact"] > 100 for r in external
            ),
            "external_with_3refs_2institutions": sum(
                r["reference_count"] >= 3 and r["reference_institutions"] >= 2
                for r in external
            ),
            "historical_comparisons": len(internal),
            "historical_increases": sum(r["change_pct_exact"] > 0 for r in internal),
        }
        (dest / "summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
        )
        if (
            any(digest(Path(p)) != v for p, v in inputs.items())
            or source_inventory()["code_sha256"] != code["code_sha256"]
        ):
            raise ValueError("Entradas ou código alterados durante a avaliação")
        manifest.update(
            state="complete",
            inputs_unchanged=True,
            summary=summary,
            outputs_sha256={
                p.name: digest(p) for p in dest.iterdir() if p.is_file() and p != path
            },
        )
    except Exception as exc:
        manifest.update(state="failed", error=str(exc))
        raise
    finally:
        manifest["finished_at"] = now()
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return {"directory": str(dest), "disparity_run_id": run_id, **summary}
