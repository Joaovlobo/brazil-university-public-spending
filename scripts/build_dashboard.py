"""Gera um painel D3 autocontido a partir dos snapshots auditados."""

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

import build_period_increment
import pyarrow.parquet as pq

from public_spending.analysis import (
    price_review,
    rules,
    service_network,
    unit_labels,
    units,
)
from public_spending.analysis.consolidation import verify_consolidation
from public_spending.analysis.snapshots import verified_artifact
from public_spending.analysis.tables import digest, identifier
from public_spending.analysis.triage import verify_files, verify_triage

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "dashboard"
CATALOG = SOURCE / "assets" / "catmat-classes.json"
BRAZIL = SOURCE / "assets" / "brasil-ufs.geojson"
PRICE_UNIT_REVIEWS = SOURCE / "assets" / "price-unit-reviews.json"
PRICE_VALIDATIONS = SOURCE / "assets" / "price-validations.json"
SERVICE_CONTRACT_DETAILS = SOURCE / "assets" / "service-contract-details.json"
STATES = {
    "11": ("RO", "Rondônia"),
    "12": ("AC", "Acre"),
    "13": ("AM", "Amazonas"),
    "14": ("RR", "Roraima"),
    "15": ("PA", "Pará"),
    "16": ("AP", "Amapá"),
    "17": ("TO", "Tocantins"),
    "21": ("MA", "Maranhão"),
    "22": ("PI", "Piauí"),
    "23": ("CE", "Ceará"),
    "24": ("RN", "Rio Grande do Norte"),
    "25": ("PB", "Paraíba"),
    "26": ("PE", "Pernambuco"),
    "27": ("AL", "Alagoas"),
    "28": ("SE", "Sergipe"),
    "29": ("BA", "Bahia"),
    "31": ("MG", "Minas Gerais"),
    "32": ("ES", "Espírito Santo"),
    "33": ("RJ", "Rio de Janeiro"),
    "35": ("SP", "São Paulo"),
    "41": ("PR", "Paraná"),
    "42": ("SC", "Santa Catarina"),
    "43": ("RS", "Rio Grande do Sul"),
    "50": ("MS", "Mato Grosso do Sul"),
    "51": ("MT", "Mato Grosso"),
    "52": ("GO", "Goiás"),
    "53": ("DF", "Distrito Federal"),
}
STATE_NAMES = dict(STATES.values())
PNCP_CONTROL = re.compile(r"([0-9]{14})-1-([0-9]{6,})/([0-9]{4})")


def add_service_contract_details(services: list[dict]) -> None:
    details = {
        (record["contract"], record["signed"], record["cnpj"]): record["id"]
        for record in json.loads(SERVICE_CONTRACT_DETAILS.read_text())
    }
    for row in services:
        contract_id = details.get((row["contract"], row["signed"], row["cnpj"]))
        if contract_id is not None:
            row["contractDetailId"] = contract_id


def brazil_geography() -> dict:
    geography = json.loads(BRAZIL.read_text())
    if {f["properties"]["codarea"] for f in geography["features"]} != set(STATES):
        raise ValueError("A malha do IBGE deve conter todas as 27 UFs")
    for feature in geography["features"]:
        feature["properties"]["uf"], feature["properties"]["name"] = STATES[
            feature["properties"]["codarea"]
        ]
    return geography


@lru_cache
def result_locations(path: Path) -> dict:
    """Indexa a UF informada no resultado homologado, pela identidade completa."""
    locations: dict[tuple, set] = defaultdict(set)
    for row in json.loads(path.read_text())["resultado"]:
        key = tuple(
            str(row.get(field))
            for field in (
                "idCompra",
                "unidadeOrgaoCodigoUnidade",
                "idCompraItem",
                "niFornecedor",
                "sequencialResultado",
            )
        )
        locations[key].add(row.get("unidadeOrgaoUfSigla"))
    return locations


def reference_state(row: dict) -> str | None:
    item, supplier, sequence = json.loads(row["source_key"])
    if str(item) != str(row["item_id"]) or str(supplier) != str(row["supplier_id"]):
        raise ValueError("Identidade de referência divergente da chave de origem")
    path = Path(row["source_raw_root"]) / row["price_raw_path"]
    key = tuple(
        str(value)
        for value in (row["purchase_id"], row["uasg"], item, supplier, sequence)
    )
    found = result_locations(path).get(key, set())
    if len(found) == 1:
        uf = next(iter(found))
        if uf in STATE_NAMES:
            return uf
    return None


def parquet(directory: Path, name: str, **options) -> list[dict]:
    return pq.read_table(directory / f"{name}.parquet", **options).to_pylist()


def add_public_lookup(payload: dict, purchase_tables: list[Path]) -> None:
    """Recupera controles do PNCP com as identidades originais da compra e do item."""
    rows = [
        *payload["external"],
        *payload["history"],
        *payload["coverage"],
        *payload["evidence"],
        *(
            ref
            for key in ("external", "history")
            for row in payload[key]
            for ref in row["members"] + row.get("excludedMembers", [])
        ),
    ]
    controls: dict[str, set[str]] = defaultdict(set)
    item_numbers: dict[tuple[str, str], set[tuple[str, str]]] = defaultdict(set)

    def remember(purchase, control, item=None, number=None):
        if not (purchase and control and PNCP_CONTROL.fullmatch(control)):
            return
        controls[purchase].add(control)
        if item and re.fullmatch(r"[0-9]+", str(number)) and int(number) > 0:
            item_numbers[purchase, item].add((control, str(int(number))))

    for path in purchase_tables:
        for purchase in pq.read_table(
            path, columns=["purchase_id", "pncp_control"]
        ).to_pylist():
            remember(purchase["purchase_id"], purchase["pncp_control"])

    raw_items: dict[Path, set[tuple[str, str]]] = defaultdict(set)
    for row in rows:
        address = urlsplit(row["source"] or "")
        if row["raw"] and (
            address.path.startswith("/modulo-contratacoes/")
            or address.path.startswith("/seges/comprasgov/pncp/")
        ):
            raw_items[ROOT / row["raw"]].add((row["purchase"], row["item"]))
    for path, keys in raw_items.items():
        if path.suffix == ".json":
            for entry in json.loads(path.read_text())["resultado"]:
                key = entry.get("idCompra"), entry.get("idCompraItem")
                if key in keys:
                    remember(
                        key[0],
                        entry.get("numeroControlePNCPCompra")
                        or entry.get("idContratacaoPNCP"),
                        key[1],
                        entry.get("numeroItemPncp"),
                    )
        elif path.suffix == ".zip":
            purchases = {key[0] for key in keys}
            fields = (
                "id_compra",
                "id_compra_item",
                "numero_controle_PNCP_compra",
                "numero_item_pncp",
            )
            for _, entry in build_period_increment.scan(
                path,
                fields,
                lambda table: build_period_increment.listed(
                    table["id_compra"], purchases
                ),
            ):
                key = entry["id_compra"], entry["id_compra_item"]
                if key in keys:
                    remember(
                        key[0],
                        entry["numero_controle_PNCP_compra"],
                        key[1],
                        entry["numero_item_pncp"],
                    )

    for row in rows:
        observed = item_numbers.get((row["purchase"], row["item"]), set())
        if len(observed) == 1:
            control, row["pncpItem"] = next(iter(observed))
        elif len(choices := controls.get(row["purchase"], set())) == 1:
            control = next(iter(choices))
        else:
            continue
        row["pncp"] = control


def number(value) -> float | None:
    if value in (None, ""):
        return None
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError("Valor não finito no snapshot")
    return parsed


def exact_decimal(value: str) -> str:
    return format(Decimal(value), "f")


def raw_location(value: str | None, directory: Path | None) -> str | None:
    if not value:
        return None
    path = Path(value)
    if not path.is_absolute() and directory:
        path = directory / path
    return (
        path.relative_to(ROOT).as_posix()
        if path.is_relative_to(ROOT)
        else path.as_posix()
    )


# Prepara os campos que permitem rastrear uma observação até sua fonte.
def audit(row: dict, source: Path, *, with_description: bool = True) -> dict:
    source_fields = {
        "publicationDate": (row.get("publication_date") or "")[:10],
        "csvRecord": row.get("source_csv_record"),
    }
    return {
        "id": row["observation_id"],
        "item": row["item_id"],
        "purchase": row["purchase_id"],
        **({"catmat": row["catmat"]} if row.get("catmat") else {}),
        "date": (row["price_date"] or "")[:10],
        **({"description": row["description_original"]} if with_description else {}),
        **unit_fields(row),
        "model": row.get("brand_original"),
        "source": row["source_url"],
        **{key: value for key, value in source_fields.items() if value},
        "raw": raw_location(
            row.get("price_raw_path") or row.get("item_raw_path"),
            Path(row["source_raw_root"]) if row.get("source_raw_root") else source,
        ),
    }


def unit_fields(row: dict) -> dict:
    label, group = unit_labels.supply_unit_labels(row)
    return {"unit": label, "unitGroup": group, "unitOriginal": row["unit_original"]}


def product(row: dict, supply_unit: str | None) -> str:
    return identifier(
        row["catmat"],
        row["description_original"],
        supply_unit,
        row["price_type"],
    )[:24]


# Prepara as comparações com os campos necessários à exibição e à conferência.
def price_analysis(
    disparities: Path, source: Path, increment: Path | None
) -> tuple[list[dict], list[dict], dict, dict]:
    analysis = increment or disparities
    targets = {r["observation_id"]: r for r in parquet(analysis, "target_observations")}
    membership = defaultdict(list)
    for row in parquet(analysis, "comparison_membership"):
        membership[row["comparison_id"]].append(row)
    used_ids = {
        r["observation_id"]
        for group in membership.values()
        for r in group
        if r["role"] == "reference"
    }
    refs = {
        r["observation_id"]: r
        for r in parquet(
            disparities,
            "reference_observations",
            filters=[("observation_id", "in", sorted(used_ids))],
        )
    }
    states = {observation: reference_state(row) for observation, row in refs.items()}
    if increment:
        for row in parquet(
            increment,
            "new_references",
            filters=[("observation_id", "in", sorted(used_ids - refs.keys()))],
        ):
            observation = row["observation_id"]
            refs[observation] = row
            states[observation] = row["uf"] if row["uf"] in STATE_NAMES else None
    if refs.keys() != used_ids:
        raise ValueError("Há referências da amostra sem observação de origem")
    names: dict[str, str] = {}
    external = []
    for row in parquet(analysis, "university_disparities"):
        comparison = row["comparison_id"]
        target = targets[row["target_observation_id"]]
        members = [refs[r["observation_id"]] for r in membership[comparison]]
        codes = sorted({r["institution_code"] for r in members})
        if (
            len(members) != row["reference_count"]
            or len(codes) != row["reference_institutions"]
        ):
            raise ValueError(f"Denominadores divergentes na comparação {comparison}")
        for member in members:
            names[member["institution_code"]] = member["institution_name"]
        target_audit = audit(target, source)
        external.append(
            {
                **target_audit,
                "id": comparison,
                "observation": target["observation_id"],
                "product": product(row, target_audit["unit"]),
                "classCode": target["catalog_class"] or "—",
                "catmat": row["catmat"],
                "year": row["analysis_year"],
                "type": row["price_type"],
                "delta": number(row["above_median_pct_exact"]),
                "deltaExact": exact_decimal(row["above_median_pct_exact"]),
                "price": number(row["target_price_original_exact"]),
                "priceExact": exact_decimal(row["target_price_original_exact"]),
                "baseline": number(row["reference_median_in_target_unit_exact"]),
                "baselineExact": exact_decimal(
                    row["reference_median_in_target_unit_exact"]
                ),
                "mean": number(row["reference_mean_in_target_unit_exact"]),
                "quantity": number(row["target_quantity_original_exact"]),
                "refCount": row["reference_count"],
                "refPurchases": row["reference_purchases"],
                "refInstitutions": row["reference_institutions"],
                "refSuppliers": row["reference_suppliers"],
                "institutions": codes,
                "states": sorted(
                    {
                        uf
                        for ref in members
                        if (uf := states[ref["observation_id"]]) is not None
                    }
                ),
                "members": [
                    {
                        **audit(ref, source, with_description=False),
                        "institution": ref["institution_code"],
                        "uf": states[ref["observation_id"]],
                        "price": number(ref["price_original"]),
                        "quantity": number(ref["quantity"]),
                    }
                    for ref in members
                ],
            }
        )
    historical = []
    for row in parquet(analysis, "historical_disparities"):
        comparison = row["comparison_id"]
        members = membership[comparison]
        later = [targets[r["observation_id"]] for r in members if r["role"] == "newer"]
        earlier = [
            targets[r["observation_id"]] for r in members if r["role"] == "older"
        ]
        if len(earlier) != row["older_count"] or len(later) != row["newer_count"]:
            raise ValueError(f"Denominadores divergentes no histórico {comparison}")
        target_audit = audit(later[0], source)
        member_details = [
            {
                **audit(ref, source, with_description=False),
                "periodRole": role,
                "price": number(ref["price_original"]),
                "quantity": number(ref["quantity"]),
            }
            for role, observations in (("older", earlier), ("newer", later))
            for ref in observations
        ]
        labels_by_period = defaultdict(set)
        for member in member_details:
            labels_by_period[member["periodRole"]].add(member["unit"])
        historical.append(
            {
                **target_audit,
                "id": comparison,
                "observation": later[0]["observation_id"],
                "product": product(row, target_audit["unit"]),
                "classCode": later[0]["catalog_class"] or "—",
                "catmat": row["catmat"],
                "year": row["newer_year"],
                "olderYear": row["older_year"],
                "type": row["price_type"],
                "description": row["description_original"],
                "delta": number(row["change_pct_exact"]),
                "deltaExact": exact_decimal(row["change_pct_exact"]),
                "price": number(row["newer_median_in_newer_unit_exact"]),
                "priceExact": exact_decimal(row["newer_median_in_newer_unit_exact"]),
                "baseline": number(row["older_median_in_newer_unit_exact"]),
                "baselineExact": exact_decimal(row["older_median_in_newer_unit_exact"]),
                "refCount": row["older_count"],
                "refPurchases": row["older_purchases"],
                "newerCount": row["newer_count"],
                "newerPurchases": row["newer_purchases"],
                "unitChanged": labels_by_period["older"] != labels_by_period["newer"],
                "members": member_details,
            }
        )
    return external, historical, names, {**targets, **refs}


def coverage_row(row: dict, source: Path, included: bool, triage_item: dict) -> dict:
    price = number(row["price_original"])
    return {
        **audit(row, source),
        "year": row["analysis_year"],
        "catmat": row["catmat"],
        "classCode": row["catalog_class"] or "—",
        "type": row["price_type"],
        "price": price,
        "quantity": number(row["quantity"]),
        "coverage": "included"
        if included
        else ("excluded_priced" if price and price > 0 else "missing"),
        "triage": triage_item.get("coverage_status"),
        "kind": triage_item.get("item_kind"),
        "reasons": json.loads(row["reasons"]),
    }


def item_key(row: dict) -> tuple:
    return row["purchase_id"], row["item_id"]


def price_key(row: dict) -> tuple:
    return (
        *item_key(row),
        row["supplier_id"],
        row["price_type"],
        row["analysis_year"],
        Decimal(row["price_original"]),
    )


def evidence_source_id(row: dict) -> str:
    source_id = row["source_record_id"]
    if row["resource"] == "results":
        item_id, sequence, _supplier_id = json.loads(source_id)
        return f"{item_id} · resultado {sequence}"
    return source_id


# Monta os dados usados nos gráficos e filtros de cobertura.
def coverage_data(
    consolidated: Path, triage: Path, source: Path, increment: Path | None
) -> tuple[list[dict], list[dict]]:
    items = {r["observation_id"]: r for r in parquet(triage, "item_coverage")}
    target_filter = [("role", "=", "target")]
    targets = (
        parquet(increment, "target_observations")
        if increment
        else parquet(consolidated, "analysis_observations", filters=target_filter)
    )
    excluded = parquet(consolidated, "excluded_observations", filters=target_filter)
    coverage = [
        coverage_row(row, source, True, items.get(row["observation_id"], {}))
        for row in targets
    ]
    superseded: dict[str, str] = {}
    if increment:
        new_targets = [r for r in targets if r["source_kind"] != "prior_consolidation"]
        by_price = {price_key(r): r["observation_id"] for r in new_targets}
        by_item = {item_key(r): r["observation_id"] for r in new_targets}
        for row in excluded:
            if row["price_original"]:
                replacement = by_price.get(price_key(row))
            else:
                replacement = by_item.get(item_key(row))
            if replacement:
                superseded[row["observation_id"]] = replacement
        coverage.extend(
            coverage_row(row, source, False, {})
            for row in parquet(increment, "new_target_exclusions")
        )
    coverage.extend(
        coverage_row(row, source, False, items.get(row["observation_id"], {}))
        for row in excluded
        if row["observation_id"] not in superseded
    )
    evidence = [
        {
            "id": r["evidence_id"],
            "observation": r["observation_id"],
            "coverageObservation": superseded.get(
                r["observation_id"], r["observation_id"]
            ),
            "item": r["item_id"],
            "purchase": r["purchase_id"],
            "contract": r["contract_number"],
            "catmat": r["catmat"],
            "catalog": r["catalog_code"],
            "kind": r["item_kind"],
            "description": r["description_original"],
            "year": r["analysis_year"],
            "date": r["price_date"],
            "dateOrigin": r["date_origin"],
            "type": r["price_type"],
            "quantity": number(r["quantity"]),
            "price": number(r["price_original"]),
            "total": number(r["total_original"]),
            "totalOrigin": r["total_origin"],
            **unit_fields(r),
            "source": r["source_url"],
            "raw": raw_location(r["raw_path"], source),
            "member": r["member"],
            "line": r["csv_line"],
            "sourceId": evidence_source_id(r),
            "status": r["evidence_status"],
            "reasons": json.loads(r["reasons"]),
            "flags": json.loads(r["quality_flags"]),
        }
        for r in parquet(triage, "price_evidence")
    ]
    coverage_ids = {r["id"] for r in coverage}
    ids = {r["id"] for r in coverage if r["triage"] == "triage_ready"}
    if (
        len(coverage_ids) != len(coverage)
        or any(r["coverageObservation"] not in coverage_ids for r in evidence)
        or ids
        != {r["coverageObservation"] for r in evidence if r["status"] == "triage_ready"}
    ):
        raise ValueError("A fila não corresponde à cobertura da triagem")
    return coverage, evidence


# Reúne os artefatos verificados do projeto e empacota o painel para abrir localmente.
def build(
    consolidated: Path,
    disparities: Path,
    triage: Path,
    output: Path,
    increment: Path | None = None,
) -> dict:
    consolidated, disparities, triage, output = (
        path.resolve() for path in (consolidated, disparities, triage, output)
    )
    increment = increment.resolve() if increment else None
    if any(
        path == output or path in output.parents
        for path in (consolidated, disparities, triage, increment)
        if path
    ):
        raise ValueError("A saída deve ficar fora dos snapshots de entrada")
    # Confere se consolidação, triagem e diferenças de preço pertencem à mesma base verificada.
    verified = verify_consolidation(consolidated)
    triage_counts = verify_triage(triage)
    disparity_manifest = verified_artifact(disparities, "disparity_manifest.json")
    current_manifest = consolidated / "consolidation_manifest.json"
    if (
        disparity_manifest["state"] != "complete"
        or not disparity_manifest["inputs_unchanged"]
    ):
        raise ValueError("Snapshot de disparidades incompleto")
    if disparity_manifest["inputs_sha256"].get(str(current_manifest)) != digest(
        current_manifest
    ):
        raise ValueError("As disparidades pertencem a outra consolidação")
    triage_meta = json.loads((triage / "triage_manifest.json").read_text())
    if triage_meta["inputs_sha256"].get(str(current_manifest)) != digest(
        current_manifest
    ):
        raise ValueError("A triagem pertence a outra consolidação")
    verify_files(disparity_manifest["inputs_sha256"])

    consolidation_meta = json.loads(current_manifest.read_text())
    analysis_meta = json.loads(
        (
            Path(consolidation_meta["analysis_directory"]) / "analysis_manifest.json"
        ).read_text()
    )
    source = Path(analysis_meta["source_directory"])
    parameters = consolidation_meta["parameters"]
    processed = source / "processed" / analysis_meta["extraction_run_id"]
    purchase_tables = [processed / "purchases.parquet"]
    triage_inputs = triage_meta["inputs_sha256"]
    (portal_manifest,) = (
        Path(path)
        for path in triage_inputs
        if Path(path).name == "portal_manifest.json"
    )
    portal = portal_manifest.parent
    service_inputs = [
        processed / "items.parquet",
        portal_manifest,
        portal / "portal_records.parquet",
        portal / "portal_item_links.parquet",
    ]
    if any(str(path) not in triage_inputs for path in service_inputs):
        raise ValueError(
            "As fontes da rede de serviços devem pertencer à triagem verificada"
        )
    services = service_network.build_rows(
        parquet(processed, "items"),
        parquet(portal, "portal_records"),
        parquet(portal, "portal_item_links"),
        uasg=parameters["uasg"],
        start=parameters["start"],
        end=parameters["end"],
    )
    add_service_contract_details(services)
    start, end = parameters["start"], parameters["end"]
    snapshots = {
        "consolidated": verified["consolidation_run_id"],
        "disparities": disparity_manifest["disparity_run_id"],
        "triage": triage_counts["triage_run_id"],
    }
    increment_manifest_path = increment / "period_manifest.json" if increment else None
    increment_summary = None
    if increment:
        manifest = verified_artifact(increment, "period_manifest.json")
        inputs = manifest["inputs_sha256"]
        if manifest["state"] != "complete" or any(
            inputs.get(str(path)) != digest(path)
            for path in (current_manifest, disparities / "disparity_manifest.json")
        ):
            raise ValueError(
                "O período ampliado deve pertencer aos snapshots de entrada"
            )
        verify_files(inputs)
        increment_summary = manifest["summary"]
        acquisition = increment_summary["acquisition_run"]
        purchase_tables.extend(
            Path(path)
            for path in inputs
            if Path(path).parts[-3:] == ("processed", acquisition, "purchases.parquet")
        )
        start, end = increment_summary["period"]
        snapshots["increment"] = increment.name

    external, historical, institutions, observations = price_analysis(
        disparities, source, increment
    )
    coverage, evidence = coverage_data(consolidated, triage, source, increment)
    ready_count = sum(r["status"] == "triage_ready" for r in evidence)
    if ready_count != sum(triage_counts["ranked_evidence_by_price_type"].values()):
        raise ValueError("Contagem da fila de revisão divergente do manifesto")
    expected = disparity_manifest["summary"]
    original_external = [
        r
        for r in external
        if parameters["start"][:4] <= r["year"] <= parameters["end"][:4]
    ]
    if len(original_external) != expected["external_compared_targets"]:
        raise ValueError("A contagem das comparações originais diverge do manifesto")
    if increment_summary:
        included = Counter(r["year"] for r in coverage if r["coverage"] == "included")
        new_external = Counter(
            (r["year"], r["type"])
            for r in external
            if not parameters["start"][:4] <= r["year"] <= parameters["end"][:4]
        )
        expected_new = {
            (year, kind): count
            for year, kinds in increment_summary["new_comparisons"].items()
            for kind, count in kinds.items()
        }
        if (
            included != increment_summary["target_by_year"]
            or new_external != expected_new
            or len(external) != increment_summary["university_comparisons_total"]
            or len(historical) != increment_summary["historical_comparisons_total"]
        ):
            raise ValueError("Contagens exportadas divergentes do incremento")
    elif (len(external), len(historical), len(coverage)) != (
        expected["external_compared_targets"],
        expected["historical_comparisons"],
        verified["target_observations"],
    ):
        raise ValueError("Contagens exportadas divergentes dos manifestos")
    reported_comparisons = {
        "external_above_median": sum(r["delta"] > 0 for r in original_external),
        "external_more_than_100pct_above_median": sum(
            r["delta"] > 100 for r in original_external
        ),
        "external_with_3refs_2institutions": sum(
            r["refCount"] >= 3 and r["refInstitutions"] >= 2 for r in original_external
        ),
    }
    if not increment:
        reported_comparisons["historical_increases"] = sum(
            r["delta"] > 0 for r in historical
        )
    if any(expected[key] != count for key, count in reported_comparisons.items()):
        raise ValueError("Indicadores de disparidades divergentes do manifesto")
    # Aplica as revisões de unidade e os pareceres de preço antes de publicar os dados.
    unit_reviews = json.loads(PRICE_UNIT_REVIEWS.read_text())
    price_review.review_comparisons(
        external,
        historical,
        observations,
        unit_reviews,
        json.loads(PRICE_VALIDATIONS.read_text()),
    )
    priced_comparisons = [r for r in external if r["delta"] is not None]
    location_counts = {
        "states": len({uf for row in priced_comparisons for uf in row["states"]}),
        "linked": sum(
            ref["uf"] is not None
            for row in priced_comparisons
            for ref in row["members"]
        ),
        "unlinked": sum(
            ref["uf"] is None for row in priced_comparisons for ref in row["members"]
        ),
    }
    units_registry = parquet(processed, "uasg")
    # Usa o cadastro da unidade compradora para identificar a UF da UFC no mapa.
    registered = [json.loads(row["original_fields"]) for row in units_registry]
    target_ufs = {
        row.get("siglaUf")
        for row in registered
        if str(row["codigoUasg"]) == parameters["uasg"]
        and row.get("siglaUf") in STATE_NAMES
    }
    target_uf = next(iter(target_ufs)) if len(target_ufs) == 1 else None
    payload = {
        "metadata": {
            "snapshots": snapshots,
            "start": start,
            "end": end,
            "triageStart": parameters["start"],
            "triageEnd": parameters["end"],
            "uasg": parameters["uasg"],
            "targetUF": target_uf,
            "referenceLocations": location_counts,
            "portalState": triage_meta["portal_state"],
            "priceScaleReviewLimit": price_review.SCALE_LIMIT,
        },
        "external": external,
        "history": historical,
        "institutions": institutions,
        "catalog": json.loads(CATALOG.read_text()),
        "geography": brazil_geography(),
        "coverage": coverage,
        "evidence": evidence,
        "services": services,
    }
    payload["metadata"]["priceReview"] = price_review.review_counts(payload)
    add_public_lookup(payload, purchase_tables)
    data = json.dumps(
        payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    # Escapa o sinal de menor para que dados textuais não encerrem o elemento de script.
    javascript = "const DASHBOARD_DATA=" + data.replace("<", r"\u003c") + ";"
    # Combina o HTML com a folha de estilos, as bibliotecas locais e os dados da análise.
    template = (SOURCE / "index.html").read_text()
    sources = [
        SOURCE / "vendor" / "d3.min.js",
        *(SOURCE / f"{name}.js" for name in ("analysis", "charts", "services", "app")),
    ]
    scripts = "\n".join(
        f"<script>{text}</script>"
        for text in [javascript, *(path.read_text() for path in sources)]
    )
    page = template.replace(
        "<!-- STYLES -->", f"<style>{(SOURCE / 'styles.css').read_text()}</style>"
    )
    license_path = SOURCE / "vendor" / "D3-LICENSE"
    page = page.replace(
        "<!-- SCRIPTS -->",
        "<!-- D3 license\n" + license_path.read_text() + "-->\n" + scripts,
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / "index.html").write_text(page, encoding="utf-8")
    (output / "dashboard_data.json").write_text(data + "\n", encoding="utf-8")
    counts = {
        "external": len(external),
        "history": len(historical),
        "coverage": len(coverage),
        "triage": ready_count,
        "evidence": len(evidence),
        "reference_states": location_counts["states"],
        "references_without_state": location_counts["unlinked"],
        **service_network.counts(services),
    }
    manifest = {
        "built_at": datetime.now(UTC).isoformat(),
        "snapshots": snapshots,
        "counts": counts,
        "price_review": payload["metadata"]["priceReview"],
        "inputs_sha256": {
            str(p): digest(p)
            for p in (
                current_manifest,
                disparities / "disparity_manifest.json",
                triage / "triage_manifest.json",
                Path(__file__),
                Path(unit_labels.__file__),
                Path(price_review.__file__),
                Path(service_network.__file__),
                Path(units.__file__),
                Path(rules.__file__),
                Path(build_period_increment.__file__),
                *purchase_tables,
                *service_inputs,
                SOURCE / "index.html",
                SOURCE / "styles.css",
                license_path,
                CATALOG,
                BRAZIL,
                PRICE_UNIT_REVIEWS,
                PRICE_VALIDATIONS,
                SERVICE_CONTRACT_DETAILS,
                *sources,
                *([increment_manifest_path] if increment_manifest_path else []),
            )
        },
        "outputs_sha256": {
            name: digest(output / name)
            for name in ("index.html", "dashboard_data.json")
        },
    }
    (output / "dashboard_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    return {
        "directory": str(output),
        **counts,
        "price_review": manifest["price_review"],
    }


# Confere os arquivos gerados com os registros do manifesto do painel.
def verify_dashboard(output: Path) -> dict:
    manifest = json.loads((output / "dashboard_manifest.json").read_text())
    verify_files(manifest["inputs_sha256"])
    verify_files(
        {str(output / name): sha for name, sha in manifest["outputs_sha256"].items()}
    )
    payload = json.loads((output / "dashboard_data.json").read_text())
    actual = {
        key: len(payload[key])
        for key in ("external", "history", "coverage", "evidence")
    }
    actual["triage"] = sum(
        row["status"] == "triage_ready" for row in payload["evidence"]
    )
    usable = [r for r in payload["external"] if r["delta"] is not None]
    actual["reference_states"] = len({uf for row in usable for uf in row["states"]})
    actual["references_without_state"] = sum(
        ref["uf"] is None for row in usable for ref in row["members"]
    )
    if "services" in payload:
        actual.update(service_network.counts(payload["services"]))
    review = price_review.review_counts(payload)
    if (
        actual != manifest["counts"]
        or payload["metadata"]["snapshots"] != manifest["snapshots"]
        or ("price_review" in manifest and manifest["price_review"] != review)
    ):
        raise ValueError("Contagem ou identidade do painel divergente")
    return {"status": "verified", **actual, "price_review": review}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consolidated", type=Path)
    parser.add_argument("--disparities", type=Path)
    parser.add_argument("--triage", type=Path)
    parser.add_argument("--increment", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/dashboard"))
    parser.add_argument(
        "--verify", action="store_true", help="Confere o painel em --output"
    )
    args = parser.parse_args()
    if args.verify:
        result = verify_dashboard(args.output)
    else:
        if not (args.consolidated and args.disparities and args.triage):
            parser.error("O build exige --consolidated, --disparities e --triage")
        result = build(
            args.consolidated,
            args.disparities,
            args.triage,
            args.output,
            args.increment,
        )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
