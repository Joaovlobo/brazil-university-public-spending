"""Downloads públicos do Portal: aquisição complementar, sem substituir preços."""

import csv
import io
import json
import logging
import re
import time
import zipfile
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

from public_spending.analysis.rules import search_text
from public_spending.analysis.tables import digest, identifier, write_rows
from public_spending.clients.http import retry_after
from public_spending.pipeline.prepare import records
from public_spending.storage import now

BASE = "https://portaldatransparencia.gov.br/download-de-dados"
FIELDS = (
    "portal_record_id",
    "dataset",
    "resource",
    "month",
    "uasg",
    "item_id",
    "purchase_id",
    "contract_number",
    "procurement_number",
    "modality_code",
    "supplier_id",
    "description_original",
    "quantity_original",
    "value_original",
    "value_semantics",
    "raw_path",
    "member",
    "csv_line",
    "source_url",
    "original_fields",
)
LINK_FIELDS = (
    "portal_record_id",
    "dataset",
    "resource",
    "month",
    "item_id",
    "purchase_id",
    "link_status",
    "link_method",
    "target_catmat",
    "portal_supplier_id",
    "value_comparison_status",
    "portal_value_original",
    "raw_path",
    "member",
    "csv_line",
)


def months(start: date, end: date) -> list[str]:
    result = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        result.append(f"{year:04}{month:02}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return result


# Identifica os períodos divulgados para download pelo Portal da Transparência.
def announced_months(html: str) -> set[str]:
    return {
        year + month
        for year, month in re.findall(
            r'"ano"\s*:\s*"(\d{4})"\s*,\s*"mes"\s*:\s*"(\d{2})"', html
        )
    }


def archive_rows(path: Path, dataset: str, month: str, uasg: str, url: str):
    """Stream CSV inside ZIP; no extraction to paths supplied by the archive."""
    with zipfile.ZipFile(path) as archive:
        resources = {"COMPRAS", "ITEMCOMPRA", "LICITACAO", "ITEMLICITACAO"}
        found = set()
        for member in archive.namelist():
            resource = search_text(Path(member).stem.split("_", 1)[-1])
            if resource not in resources:
                continue
            found.add(resource)
            with archive.open(member) as binary:
                reader = csv.DictReader(
                    io.TextIOWrapper(binary, encoding="cp1252"), delimiter=";"
                )
                if not reader.fieldnames or "Código UG" not in reader.fieldnames:
                    raise ValueError(f"Leiaute sem Código UG: {member}")
                if (
                    resource.startswith("ITEM")
                    and "Código Item Compra" not in reader.fieldnames
                ):
                    raise ValueError(f"Leiaute sem Código Item Compra: {member}")
                for raw in reader:
                    if raw.get("Código UG") != uasg:
                        continue
                    item_id = raw.get("Código Item Compra") or None
                    purchase_id = None
                    if (
                        item_id
                        and re.fullmatch(r"\d{22}", item_id)
                        and item_id.startswith(uasg)
                    ):
                        purchase_id = item_id[:-5]
                    elif resource == "LICITACAO":
                        number = raw.get("Número Licitação", "")
                        modality = raw.get("Código Modalidade Compra", "")
                        if re.fullmatch(r"\d{9}", number) and re.fullmatch(
                            r"\d{1,2}", modality
                        ):
                            purchase_id = uasg + modality.zfill(2) + number
                    yield {
                        "portal_record_id": identifier(
                            dataset, month, member, reader.line_num, raw
                        ),
                        "dataset": dataset,
                        "resource": resource,
                        "month": month,
                        "uasg": uasg,
                        "item_id": item_id,
                        "purchase_id": purchase_id,
                        "contract_number": raw.get("Número Contrato")
                        or raw.get("Número do Contrato"),
                        "procurement_number": raw.get("Número Licitação"),
                        "modality_code": raw.get("Código Modalidade Compra"),
                        "supplier_id": raw.get("Código Vencedor")
                        or raw.get("Código Contratado"),
                        "description_original": raw.get(
                            "Descrição Complementar Item Compra"
                        )
                        or raw.get("Descrição")
                        or raw.get("Objeto"),
                        "quantity_original": raw.get("Quantidade Item"),
                        "value_original": raw.get("Valor Item")
                        or raw.get("Valor Licitação")
                        or raw.get("Valor Final Compra"),
                        "value_semantics": "portal_field_verbatim_not_used_as_observed_unit_price",
                        "raw_path": str(path.resolve()),
                        "member": member,
                        "csv_line": reader.line_num,
                        "source_url": url,
                        "original_fields": raw,
                    }
        expected = (
            {"LICITACAO", "ITEMLICITACAO"}
            if dataset == "licitacoes"
            else {"COMPRAS", "ITEMCOMPRA"}
        )
        if not expected <= found:
            raise ValueError(
                f"ZIP sem arquivos obrigatórios: {sorted(expected - found)}"
            )


# Interpreta a representação numérica do portal como valor decimal.
def decimal_br(value: str | None) -> Decimal | None:
    if not value:
        return None
    try:
        result = Decimal(value.replace(".", "").replace(",", "."))
        return result if result.is_finite() else None
    except InvalidOperation:
        return None


# Vincula as linhas do portal aos itens usando os identificadores disponíveis.
def link_rows(rows, source: Path, run_id: str):
    directory = source / "processed" / run_id
    items = {}
    for name in ("direct_items", "legacy_items", "items"):
        items.update({r["item_id"]: r for r in records(directory / f"{name}.parquet")})
    prices: dict[str, list[dict[str, Any]]] = {}
    for row in records(directory / "target_price_observations.parquet"):
        prices.setdefault(row["item_id"], []).append(row)
    for row in rows:
        if not row["item_id"]:
            continue
        item = items.get(row["item_id"])
        linked = bool(item and row["purchase_id"] == item["purchase_id"])
        value = decimal_br(row["value_original"])
        candidates = prices.get(row["item_id"], []) if linked else []
        same_supplier = [
            r
            for r in candidates
            if row["supplier_id"] and r.get("supplier_id") == row["supplier_id"]
        ]
        # Equality is a diagnostic; it does not establish price semantics or an event date.
        equality = (
            any(r.get("observed_unit_price") == value for r in same_supplier)
            if value is not None
            else False
        )
        yield {
            **row,
            "link_status": "exact_item_and_purchase"
            if linked
            else "item_not_in_snapshot"
            if item is None
            else "purchase_identity_conflict",
            "link_method": "exact_official_item_id_and_purchase_prefix; no_fuzzy_match",
            "target_catmat": item.get("catmat") if linked and item else None,
            "portal_supplier_id": row["supplier_id"],
            "value_comparison_status": "same_supplier_and_numeric_value_semantics_unverified"
            if equality
            else "not_demonstrated",
            "portal_value_original": row["value_original"],
        }


# Organiza os arquivos mensais do portal e registra a origem dos vínculos encontrados.
def collect_transparency(
    source: Path, run_id: str, output: Path, *, offline: bool = False
) -> dict[str, Any]:
    if not run_id or Path(run_id).name != run_id or run_id in (".", ".."):
        raise ValueError("ID de extração inválido")
    report_path = source / "reports" / f"{run_id}.json"
    report = json.loads(report_path.read_text())
    if report["run_id"] != run_id or report["state"] != "complete":
        raise ValueError("Snapshot de entrada não está completo")
    effective = report["effective_config"]
    expected = months(
        date.fromisoformat(effective["start"]), date.fromisoformat(effective["end"])
    )
    output = output.resolve()
    if output == source.resolve() or source.resolve() in output.parents:
        raise ValueError("Portal deve ficar fora da aquisição original")
    from public_spending.analysis.run import source_inventory

    input_paths = [
        report_path,
        *sorted((source / "processed" / run_id).glob("*.parquet")),
    ]
    inputs = {str(p.resolve()): digest(p) for p in input_paths}
    prior_listings = {}
    if offline:
        for dataset in ("licitacoes", "compras"):
            candidates = list(output.glob(f"*/{dataset}-listing.html"))
            if not candidates:
                raise ValueError(
                    f"Sem listagem preservada para {dataset}; execute portal com rede"
                )
            prior_listings[dataset] = max(
                candidates, key=lambda p: p.stat().st_mtime
            ).read_bytes()
    dest = output / uuid4().hex
    dest.mkdir(parents=True)
    cache = output / "cache"
    cache.mkdir(exist_ok=True)
    manifest: dict[str, Any] = {
        "started_at": now(),
        "state": "running",
        "extraction_run_id": run_id,
        "source_directory": str(source.resolve()),
        "uasg": effective["uasg"],
        "expected_months": expected,
        "archives": [],
        "discovery": [],
        "credential_required": False,
        "financial_execution": "not_collected",
        "price_policy": "preserve Portal values; never overwrite observed prices",
        "offline": offline,
        "version": "portal-bulk-0.1.0",
        "inputs_sha256": inputs,
        "code": source_inventory(),
    }
    manifest_path = dest / "portal_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    collected = []
    try:
        with httpx.Client(timeout=90, follow_redirects=True) as client:
            for dataset in ("licitacoes", "compras"):
                listing_url = f"{BASE}/{dataset}"
                if offline:
                    listing_content = prior_listings[dataset]
                else:
                    listing = client.get(listing_url)
                    listing.raise_for_status()
                    listing_content = listing.content
                listing_path = dest / f"{dataset}-listing.html"
                listing_path.write_bytes(listing_content)
                available = announced_months(listing_content.decode("utf-8"))
                if not available:
                    raise ValueError(
                        f"Não foi possível identificar os meses anunciados: {dataset}"
                    )
                manifest["discovery"].append(
                    {
                        "dataset": dataset,
                        "url": listing_url,
                        "sha256": digest(listing_path),
                        "announced_months": sorted(available),
                    }
                )
                for month in expected:
                    entry: dict[str, Any] = {
                        "dataset": dataset,
                        "month": month,
                        "url": f"{BASE}/{dataset}/{month}",
                    }
                    manifest["archives"].append(entry)
                    if month not in available:
                        entry["state"] = "not_announced_by_source"
                        continue
                    pointer = cache / f"{dataset}-{month}.json"
                    try:
                        metadata = (
                            json.loads(pointer.read_text())
                            if pointer.exists()
                            else None
                        )
                        path = cache / metadata["filename"] if metadata else None
                        if (
                            metadata is None
                            or not path
                            or not path.exists()
                            or digest(path) != metadata["sha256"]
                        ):
                            if offline:
                                raise ValueError(
                                    "Arquivo ausente ou hash inválido no cache; consultar execução online para o erro da fonte"
                                )
                            partial = cache / f"{dataset}-{month}.partial"
                            for attempt in range(3):
                                time.sleep(1 + attempt * 2)
                                try:
                                    with client.stream("GET", entry["url"]) as response:
                                        response.raise_for_status()
                                        entry["resolved_url"] = str(response.url)
                                        with partial.open("wb") as stream:
                                            for chunk in response.iter_bytes():
                                                stream.write(chunk)
                                    break
                                except httpx.HTTPStatusError as exc:
                                    if (
                                        exc.response.status_code
                                        not in (429, 500, 502, 503, 504)
                                        or attempt == 2
                                    ):
                                        raise
                                    time.sleep(
                                        retry_after(
                                            exc.response.headers.get("Retry-After")
                                        )
                                    )
                                except httpx.TransportError:
                                    if attempt == 2:
                                        raise
                            # Registra o ZIP concluído pelo hash e atualiza o ponteiro usado na próxima execução.
                            checksum = digest(partial)
                            path = cache / f"{dataset}-{month}-{checksum}.zip"
                            partial.replace(path)
                            metadata = {"filename": path.name, "sha256": checksum}
                            pointer.write_text(json.dumps(metadata))
                        batch = list(
                            archive_rows(
                                path, dataset, month, effective["uasg"], entry["url"]
                            )
                        )
                        collected.extend(batch)
                        entry.update(
                            state="complete",
                            raw_path=str(path),
                            sha256=digest(path),
                            selected_rows=len(batch),
                            cache_metadata=metadata,
                        )
                        logging.info(
                            "Portal %s %s: %d linhas UASG %s",
                            dataset,
                            month,
                            len(batch),
                            effective["uasg"],
                        )
                    except (
                        httpx.HTTPError,
                        zipfile.BadZipFile,
                        ValueError,
                        UnicodeError,
                    ) as exc:
                        entry.update(state="failed", error=str(exc))
                        logging.warning(
                            "Portal %s %s: %s", dataset, month, entry["error"]
                        )
                    manifest_path.write_text(
                        json.dumps(manifest, indent=2, ensure_ascii=False)
                    )
        write_rows(dest / "portal_records.parquet", collected, FIELDS)
        links = list(link_rows(collected, source, run_id))
        write_rows(dest / "portal_item_links.parquet", links, LINK_FIELDS)
        items = {}
        for name in ("direct_items", "legacy_items", "items"):
            items.update(
                {
                    r["item_id"]: r
                    for r in records(source / "processed" / run_id / f"{name}.parquet")
                }
            )
        # A cobertura de cada item considera apenas vínculos exatos entre item e compra.
        linked_counts = Counter(
            r["item_id"] for r in links if r["link_status"] == "exact_item_and_purchase"
        )
        coverage = [
            {
                "item_id": item_id,
                "purchase_id": item["purchase_id"],
                "catmat": item.get("catmat"),
                "portal_linked_records": linked_counts[item_id],
                "portal_coverage_status": "linked"
                if linked_counts[item_id]
                else "not_found_in_available_portal_archives",
            }
            for item_id, item in sorted(items.items())
        ]
        write_rows(
            dest / "portal_target_coverage.parquet",
            coverage,
            (
                "item_id",
                "purchase_id",
                "catmat",
                "portal_linked_records",
                "portal_coverage_status",
            ),
        )
        from public_spending.analysis.mart import export_csv

        for name in ("portal_records", "portal_item_links", "portal_target_coverage"):
            export_csv(dest / f"{name}.parquet")
        failed = sum(e["state"] == "failed" for e in manifest["archives"])
        missing = sum(
            e["state"] == "not_announced_by_source" for e in manifest["archives"]
        )
        manifest.update(
            state="partial" if failed or missing else "complete",
            acquisition_status="completed_for_announced_archives"
            if not failed
            else "download_failures",
            record_count=len(collected),
            item_link_counts=dict(Counter(r["link_status"] for r in links)),
            linked_distinct_items=len(
                {
                    r["item_id"]
                    for r in links
                    if r["link_status"] == "exact_item_and_purchase"
                }
            ),
            archive_states=dict(Counter(e["state"] for e in manifest["archives"])),
            target_coverage_counts=dict(
                Counter(r["portal_coverage_status"] for r in coverage)
            ),
        )
        manifest["outputs_sha256"] = {
            p.name: digest(p)
            for p in sorted(dest.iterdir())
            if p.suffix in (".parquet", ".csv")
        }
        if any(digest(Path(name)) != value for name, value in inputs.items()):
            raise ValueError("O snapshot mudou durante a integração do Portal")
        manifest["inputs_unchanged"] = True
    except Exception as exc:
        manifest.update(state="failed", error=str(exc))
        raise
    finally:
        manifest["finished_at"] = now()
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    return {"directory": str(dest), **manifest}
