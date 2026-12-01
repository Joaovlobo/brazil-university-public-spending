"""Triagem auditável de itens cujo preço está ausente na base consolidada."""

import json
import re
import shutil
from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import localcontext
from pathlib import Path
from uuid import uuid4

from public_spending.analysis.consolidation import positive, verify_consolidation
from public_spending.analysis.exploration import usable_description
from public_spending.analysis.mart import export_csv, rounded
from public_spending.analysis.rules import search_text
from public_spending.analysis.run import source_inventory
from public_spending.analysis.snapshots import verified_artifact
from public_spending.analysis.tables import digest, identifier, write_rows
from public_spending.pipeline.prepare import records
from public_spending.pipeline.transparency import decimal_br
from public_spending.storage import now

VERSION = "price-triage-v1"
POLICY = {
    "version": VERSION,
    "universe": "Alvos excluídos da consolidação sem preço original positivo.",
    "ranking": "Valor decrescente dentro do conceito de preço e da base do valor.",
    "portal_contract": "Data de assinatura para o recorte. Total calculado = unitário × quantidade.",
    "portal_tender": "Valor total literal, preservado como evidência contextual.",
    "comparison": "Alvo com detalhe além da descrição resumida. Candidatos por texto integral, unidade, ano e conceito.",
}
MANIFEST = "triage_manifest.json"
ITEM_FIELDS = (
    "observation_id",
    "purchase_id",
    "item_id",
    "uasg",
    "catmat",
    "catalog_code",
    "item_kind",
    "item_status",
    "description_original",
    "description_summary",
    "item_detail_present",
    "unit_original",
    "item_raw_path",
    "item_source_url",
    "reasons",
    "coverage_status",
    "evidence_count",
    "ranked_evidence_count",
)
EVIDENCE_FIELDS = (
    "evidence_id",
    "event_id",
    "observation_id",
    "purchase_id",
    "item_id",
    "uasg",
    "catmat",
    "catalog_code",
    "item_kind",
    "price_type",
    "resource",
    "source_record_id",
    "contract_number",
    "supplier_id",
    "description_original",
    "description_summary",
    "item_detail_present",
    "unit_original",
    "unit_origin",
    "brand_original",
    "currency",
    "quantity",
    "price_original",
    "total_original",
    "total_origin",
    "price_date",
    "date_origin",
    "analysis_year",
    "status_source",
    "item_status",
    "raw_path",
    "source_url",
    "member",
    "csv_line",
    "archive_month",
    "header_record_id",
    "header_member",
    "header_csv_line",
    "evidence_status",
    "reasons",
    "quality_flags",
    "candidate_group_id",
)
QUEUE_FIELDS = (
    "value_rank",
    "value_basis",
    "ranking_value",
    *EVIDENCE_FIELDS,
)
CANDIDATE_FIELDS = (
    "candidate_group_id",
    "evidence_id",
    "observation_id",
    "role",
    "scope",
    "institution_code",
    "institution_name",
    "purchase_id",
    "item_id",
    "supplier_id",
    "catmat",
    "catalog_code",
    "item_kind",
    "description_original",
    "unit_original",
    "brand_original",
    "analysis_year",
    "price_type",
    "currency",
    "price_original",
    "quantity",
    "raw_path",
    "source_url",
    "comparison_status",
)


def item_key(row: dict) -> tuple[str, str]:
    return row["purchase_id"], row["item_id"]


def contract_key(row: dict) -> tuple:
    return row["uasg"], row["raw_path"], row["contract_number"]


def read_date(value: str | None, date_format: str) -> str | None:
    if not value:
        return None
    try:
        if date_format == "iso":
            return date.fromisoformat(value[:10]).isoformat()
        return datetime.strptime(value.strip(), date_format).date().isoformat()
    except ValueError:
        return None


def cancelled(value: str | None) -> bool:
    status = search_text(value)
    return any(
        term in status for term in ("CANCELAD", "ANULAD", "REVOGAD", "RESCINDID")
    )


def amount_text(value: str | None):
    # The Portal CSVs use decimal comma and optional grouped thousands.
    if not re.fullmatch(r"[+-]?(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?", value or ""):
        return None
    value_decimal = decimal_br(value)
    if value_decimal is not None and (
        abs(value_decimal) < 10**30 and value_decimal == rounded(value_decimal)
    ):
        return value_decimal
    return None


# Extrai os campos usados para avaliar a evidência dos registros oficiais de compras.
def official_evidence(row: dict, item: dict, source: Path) -> dict:
    raw = json.loads(row["original_fields"])
    value = row["homologated_unit_price"]
    reasons = []
    if raw.get("situacaoCompraItemResultadoId") not in (1, "1"):
        reasons.append("result_not_active")
    if (
        raw.get("dataCancelamentoPncp")
        or raw.get("motivoCancelamento")
        or cancelled(row["status_source"])
    ):
        reasons.append("result_cancelled")
    if raw.get("moedaEstrangeiraId") not in (None, 0, "0") or row["currency"] != "BRL":
        reasons.append("currency_not_confirmed_brl")
    event_id = identifier("homologado", *item_key(item), row["source_key"])
    return {
        **item,
        "evidence_id": event_id,
        "event_id": event_id,
        "price_type": "homologado",
        "resource": "results",
        "source_record_id": row["source_key"],
        "supplier_id": row["supplier_id"],
        "unit_origin": "compras_item" if item["unit_original"] else None,
        "currency": row["currency"],
        "quantity": row["quantity"],
        "price_original": value,
        "total_original": row["homologated_total"],
        "total_origin": "published_homologated_total",
        "price_date": read_date(row["result_date"], "iso"),
        "date_origin": "homologation",
        "status_source": row["status_source"],
        "raw_path": str((source / row["raw_path"]).resolve())
        if row["raw_path"]
        else None,
        "source_url": row["source_url"],
        "reasons": reasons,
    }


# Extrai os campos correspondentes dos arquivos do Portal da Transparência.
def portal_evidence(row: dict, item: dict, headers: list[dict]) -> dict:
    raw = json.loads(row["original_fields"])
    contract = row["resource"] == "ITEMCOMPRA"
    header = headers[0] if contract and len(headers) == 1 else {}
    metadata = json.loads(header.get("original_fields", "{}"))
    value = amount_text(row["value_original"])
    quantity = amount_text(row["quantity_original"])
    total = value if not contract else None
    reasons = [] if contract else ["tender_total_context_only"]
    if contract and not header:
        reasons.append("contract_header_missing_or_ambiguous")
    if contract and cancelled(metadata.get("Situação Contrato")):
        reasons.append("contract_cancelled")
    if contract and positive(quantity) and positive(value):
        with localcontext() as ctx:
            ctx.prec = 76
            computed = value * quantity
            if computed < 10**30:
                total = rounded(computed)
    supplier = header.get("supplier_id") if contract else row["supplier_id"]
    evidence_id = identifier("portal", row["portal_record_id"])
    return {
        **item,
        "evidence_id": evidence_id,
        "event_id": identifier(
            "portal_contract", row["uasg"], row["contract_number"], *item_key(item)
        )
        if contract and row["contract_number"]
        else evidence_id,
        "price_type": "contratual_portal" if contract else "total_item_licitado_portal",
        "resource": row["resource"],
        "source_record_id": row["portal_record_id"],
        "contract_number": row["contract_number"],
        "supplier_id": supplier,
        "description_original": (
            row["description_original"]
            or raw.get("Descrição Item Compra")
            or item["description_original"]
        ),
        "unit_original": None,
        "unit_origin": None,
        "currency": "BRL",
        "quantity": quantity,
        "price_original": value if contract else None,
        "total_original": total,
        "total_origin": "unit_price_times_quantity"
        if contract and total is not None
        else "published_tender_item_total"
        if not contract
        else None,
        "price_date": read_date(metadata.get("Data Assinatura Contrato"), "%d/%m/%Y"),
        "date_origin": "contract_signature" if contract else None,
        "status_source": metadata.get("Situação Contrato"),
        "raw_path": row["raw_path"],
        "source_url": row["source_url"],
        "member": row["member"],
        "csv_line": row["csv_line"],
        "archive_month": row["month"],
        "header_record_id": header.get("portal_record_id"),
        "header_member": header.get("member"),
        "header_csv_line": header.get("csv_line"),
        "reasons": reasons,
    }


# Avalia o que os campos disponíveis sustentam sobre o preço observado.
def assess_evidence(row: dict, start: str, end: str) -> None:
    reasons = row["reasons"]
    flags = []
    if not row["raw_path"] or not row["source_record_id"]:
        reasons.append("source_locator_missing")
    if not row["price_date"]:
        reasons.append("date_unknown")
    elif not start <= row["price_date"] <= end:
        reasons.append("date_outside_scope")
    if not positive(row["price_original"]):
        reasons.append("unit_value_missing_or_nonpositive")
    if not positive(row["quantity"]):
        reasons.append("quantity_missing_or_nonpositive")
    if cancelled(row["item_status"]):
        reasons.append("compras_item_status_conflict")
    if not row["unit_original"]:
        flags.append("unit_not_confirmed")
    if not row["item_detail_present"] or not usable_description(
        row["description_original"]
    ):
        flags.append("description_needs_review")
    if not row["supplier_id"]:
        flags.append("supplier_unknown")
    if row["price_type"] == "contratual_portal":
        flags.append("unit_value_as_published_by_portal")
    row.update(
        analysis_year=row["price_date"][:4] if row["price_date"] else None,
        evidence_status="review_required" if reasons else "triage_ready",
        quality_flags=flags,
    )


# Agrupa as observações contratuais e encaminha as versões conflitantes para revisão.
def resolve_contract_events(evidence: list[dict]) -> None:
    contracts = defaultdict(list)
    for row in evidence:
        if row["price_type"] == "contratual_portal":
            contracts[row["event_id"]].append(row)
    for rows in contracts.values():
        if len(rows) < 2:
            continue
        signature = (
            "price_original",
            "quantity",
            "description_original",
            "supplier_id",
            "price_date",
            "status_source",
            "reasons",
        )
        if len({identifier(*(r.get(k) for k in signature)) for r in rows}) > 1:
            for row in rows:
                row["evidence_status"] = "review_required"
                row["reasons"].append("contract_versions_differ")
        else:
            latest = max(rows, key=lambda r: (r["archive_month"], r["evidence_id"]))
            for row in rows:
                if row is not latest:
                    row["evidence_status"] = "duplicate_archive"
                    row["reasons"].append("same_contract_item_in_another_archive")


def comparison_key(row: dict) -> tuple | None:
    description = row["description_original"]
    if (
        not usable_description(description)
        or not row["unit_original"]
        or row["item_kind"] not in {"material", "service"}
    ):
        return None
    return (
        row["item_kind"],
        row.get("catalog_code") if row["item_kind"] == "service" else None,
        search_text(description),
        search_text(row["unit_original"]),
        search_text(row.get("brand_original")),
        row["analysis_year"],
        row["price_type"],
        row["currency"],
    )


# Forma grupos candidatos mantendo distintos os tipos de preço e as compras.
def comparison_candidates(
    eligible: list[dict], consolidated: Path, source: Path, parameters: dict
) -> list[dict]:
    groups = defaultdict(list)
    for row in eligible:
        if row["item_detail_present"] and (key := comparison_key(row)):
            groups[key].append(
                {
                    **row,
                    "role": "target",
                    "scope": "target_institution",
                    "institution_code": parameters["cadastro_orgao"],
                    "institution_name": "Universidade Federal do Ceará",
                }
            )
    # External and priced local materials already passed the consolidation controls.
    if any(key[0] == "material" for key in groups):
        for reference in records(consolidated / "analysis_observations.parquet"):
            if not reference["comparison_eligible"]:
                continue
            row = {**reference, "item_kind": "material"}
            key = comparison_key(row)
            if key is not None and key in groups:
                groups[key].append(
                    {
                        **row,
                        "raw_path": str((source / row["price_raw_path"]).resolve()),
                        "evidence_id": None,
                    }
                )
    members = []
    qualifying = {}
    for key, rows in sorted(groups.items(), key=lambda entry: identifier(entry[0])):
        if len({r["purchase_id"] for r in rows}) < 2:
            continue
        group_id = identifier(VERSION, key)
        for row in rows:
            members.append(
                {
                    **row,
                    "candidate_group_id": group_id,
                    "comparison_status": "candidate_by_description",
                }
            )
            if row["evidence_id"]:
                qualifying[row["evidence_id"]] = group_id
    for row in eligible:
        row["candidate_group_id"] = qualifying.get(row["evidence_id"])
    return members


def describe_coverage(items: list[dict], evidence: list[dict]) -> list[dict]:
    by_item = defaultdict(list)
    for row in evidence:
        by_item[row["observation_id"]].append(row)
    coverage = []
    for item in items:
        found = by_item[item["observation_id"]]
        ranked_count = sum(r["evidence_status"] == "triage_ready" for r in found)
        coverage.append(
            {
                **item,
                "evidence_count": len(found),
                "ranked_evidence_count": ranked_count,
                "coverage_status": "triage_ready"
                if ranked_count
                else ("evidence_needs_review" if found else "no_linked_evidence"),
            }
        )
    return coverage


# Monta a fila de pendências da triagem com os motivos de cada caso.
def make_queue(eligible: list[dict]) -> list[dict]:
    buckets = defaultdict(list)
    for row in eligible:
        buckets[row["price_type"], "unit"].append((row["price_original"], row))
        if positive(row["total_original"]):
            buckets[row["price_type"], "total"].append((row["total_original"], row))
    return [
        {**row, "value_basis": basis, "ranking_value": value, "value_rank": rank}
        for (_, basis), rows in sorted(buckets.items())
        for rank, (value, row) in enumerate(
            sorted(rows, key=lambda pair: (-pair[0], pair[1]["evidence_id"])), start=1
        )
    ]


# Reúne os registros de origem usados para conferir os casos.
def collect_evidence(
    consolidated: Path, source: Path, processed: Path, portal: Path, parameters: dict
) -> tuple[list[dict], list[dict]]:
    items = {}
    for name in ("direct_items", "legacy_items", "items"):
        items.update({item_key(r): r for r in records(processed / f"{name}.parquet")})
    # Parte dos itens excluídos da consolidação para investigar a falta de preço na base limpa.
    cohort = {}
    for row in records(consolidated / "excluded_observations.parquet"):
        if row["role"] != "target" or positive(row["price_original"]):
            continue
        item = items[item_key(row)]
        kind = search_text(item["material_or_service"])
        raw = json.loads(item["original_fields"])
        short = raw.get("descricaoResumida")
        detailed = search_text(raw.get("descricaodetalhada"))
        if item_key(item) in cohort:
            raise ValueError("Mais de uma observação sem preço para o mesmo item")
        cohort[item_key(item)] = {
            **row,
            "item_kind": {
                "S": "service",
                "SERVICO": "service",
                "M": "material",
                "MATERIAL": "material",
            }.get(kind, "unknown"),
            "catalog_code": item["catalog_code"],
            "description_summary": short,
            "item_detail_present": bool(
                usable_description(short)
                and detailed
                and detailed != search_text(short)
                and detailed == search_text(row["description_original"])
            ),
            "item_status": item["status_source"],
            "item_source_url": item["source_url"],
            "item_raw_path": str((source / item["raw_path"]).resolve())
            if item["raw_path"]
            else None,
        }
    evidence = [
        official_evidence(row, cohort[item_key(row)], source)
        for row in records(processed / "results.parquet")
        if item_key(row) in cohort
    ]
    # Seleciona os vínculos de itens usados para acrescentar evidência do Portal da Transparência.
    linked_rows = [
        r
        for r in records(portal / "portal_item_links.parquet")
        if r["link_status"] == "exact_item_and_purchase" and item_key(r) in cohort
    ]
    links = {r["portal_record_id"]: item_key(r) for r in linked_rows}
    if len(links) != len(linked_rows):
        raise ValueError("Vínculo duplicado do Portal")
    portal_rows = list(records(portal / "portal_records.parquet"))
    headers = defaultdict(list)
    for row in portal_rows:
        if row["resource"] == "COMPRAS" and row["contract_number"]:
            headers[contract_key(row)].append(row)
    for row in portal_rows:
        if row["portal_record_id"] in links:
            key = links.pop(row["portal_record_id"])
            if (
                item_key(row) != key
                or row["uasg"] != parameters["uasg"]
                or row["resource"] not in {"ITEMCOMPRA", "ITEMLICITACAO"}
            ):
                raise ValueError("Identidade do vínculo do Portal divergente")
            evidence.append(
                portal_evidence(row, cohort[key], headers.get(contract_key(row), []))
            )
    if links:
        raise ValueError("Vínculo do Portal sem registro de origem")
    for row in evidence:
        assess_evidence(row, parameters["start"], parameters["end"])
    resolve_contract_events(evidence)
    return list(cohort.values()), evidence


def summarize(
    coverage: list[dict],
    evidence: list[dict],
    queue: list[dict],
    candidates: list[dict],
) -> dict:
    return {
        "items": len(coverage),
        "items_without_catmat": sum(not r["catmat"] for r in coverage),
        "ranked_items_without_catmat": sum(
            not r["catmat"] and r["coverage_status"] == "triage_ready" for r in coverage
        ),
        "item_coverage": dict(Counter(r["coverage_status"] for r in coverage)),
        "evidence_by_status": dict(Counter(r["evidence_status"] for r in evidence)),
        "evidence_by_price_type": dict(Counter(r["price_type"] for r in evidence)),
        "ranked_evidence_by_price_type": dict(
            Counter(
                r["price_type"]
                for r in evidence
                if r["evidence_status"] == "triage_ready"
            )
        ),
        "queue_entries": len(queue),
        "comparison_candidate_groups": len(
            {r["candidate_group_id"] for r in candidates}
        ),
        "comparison_candidate_members": len(candidates),
        "comparison_candidate_external_members": sum(
            r["role"] == "reference" for r in candidates
        ),
    }


def verify_files(paths: dict[str, str]) -> None:
    for location, checksum in paths.items():
        if digest(Path(location)) != checksum:
            raise ValueError(f"Arquivo de origem alterado: {location}")


# Produz o inventário, as decisões da triagem e o manifesto de rastreabilidade.
def run_triage(consolidated: Path, portal: Path, output: Path) -> dict:
    consolidated, portal, output = (p.resolve() for p in (consolidated, portal, output))
    verify_consolidation(consolidated)
    parent = json.loads((consolidated / "consolidation_manifest.json").read_text())
    analysis = Path(parent["analysis_directory"]).resolve()
    base_file = analysis / "analysis_manifest.json"
    base = json.loads(base_file.read_text())
    source = Path(base["source_directory"]).resolve()
    run_id = base["extraction_run_id"]
    processed = source / "processed" / run_id
    parameters = parent["parameters"]
    portal_manifest = verified_artifact(portal, "portal_manifest.json")
    if (
        portal_manifest["extraction_run_id"] != run_id
        or Path(portal_manifest["source_directory"]).resolve() != source
        or portal_manifest["uasg"] != parameters["uasg"]
        or not portal_manifest["inputs_unchanged"]
    ):
        raise ValueError("O complemento do Portal pertence a outra aquisição")
    if any(
        output == p or p in output.parents
        for p in (source, portal, analysis, consolidated)
    ):
        raise ValueError("A saída da triagem deve ficar fora das entradas preservadas")

    inputs = {
        str(path): digest(path)
        for path in (
            consolidated / "consolidation_manifest.json",
            base_file,
            portal / "portal_manifest.json",
        )
    }
    for name in ("excluded_observations.parquet", "analysis_observations.parquet"):
        inputs[str(consolidated / name)] = parent["outputs_sha256"][name]
    for name in ("direct_items", "legacy_items", "items", "results"):
        path = processed / f"{name}.parquet"
        inputs[str(path)] = base["inputs_sha256"][str(path.relative_to(source))]
    for name in ("portal_item_links.parquet", "portal_records.parquet"):
        inputs[str(portal / name)] = portal_manifest["outputs_sha256"][name]
    verify_files(inputs)
    code = source_inventory()

    items, evidence = collect_evidence(
        consolidated, source, processed, portal, parameters
    )
    eligible = [r for r in evidence if r["evidence_status"] == "triage_ready"]
    # Gera os grupos candidatos com as evidências que passaram pelos critérios da triagem.
    candidates = comparison_candidates(eligible, consolidated, source, parameters)
    queue = make_queue(eligible)
    coverage = describe_coverage(items, evidence)
    summary = summarize(coverage, evidence, queue, candidates)

    archives = {
        str(Path(r["raw_path"]).resolve()): r["sha256"]
        for r in portal_manifest["archives"]
        if r["state"] == "complete"
    }
    portal_paths = {
        r["raw_path"] for r in evidence if r.get("member") and r["raw_path"]
    }
    inputs.update({path: archives[path] for path in portal_paths})
    # Inclui no manifesto os arquivos brutos citados pelas evidências e pelos candidatos.
    raw_paths = {r["raw_path"] for r in evidence + candidates if r["raw_path"]} | {
        r["item_raw_path"] for r in coverage if r["item_raw_path"]
    }
    for path in raw_paths - portal_paths:
        filename_hash = Path(path).stem.rpartition("-")[2]
        if not re.fullmatch(r"[a-f0-9]{64}", filename_hash):
            raise ValueError(f"Origem sem SHA-256 rastreável: {path}")
        inputs[path] = filename_hash
    verify_files(inputs)

    triage_id = uuid4().hex
    dest = output / triage_id
    dest.mkdir(parents=True, exist_ok=False)
    manifest = {
        "triage_run_id": triage_id,
        "state": "running",
        "started_at": now(),
        "consolidation_run_id": parent["consolidation_run_id"],
        "consolidated_directory": str(consolidated),
        "extraction_run_id": run_id,
        "parameters": parameters,
        "portal_state": portal_manifest["state"],
        "portal_archive_states": portal_manifest["archive_states"],
        "inputs_sha256": inputs,
        "code": code,
    }
    try:
        for name, rows, fields in (
            ("item_coverage", coverage, ITEM_FIELDS),
            ("price_evidence", evidence, EVIDENCE_FIELDS),
            ("review_queue", queue, QUEUE_FIELDS),
            ("comparison_candidates", candidates, CANDIDATE_FIELDS),
        ):
            path = dest / f"{name}.parquet"
            write_rows(path, rows, fields)
            export_csv(path)
        for name, value in (("policy.json", POLICY), ("summary.json", summary)):
            (dest / name).write_text(
                json.dumps(value, ensure_ascii=False, indent=2) + "\n"
            )
        root = Path(__file__).resolve().parents[3]
        for name in code["files_sha256"]:
            path = dest / "code" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, path)
        verify_files(inputs)
        if source_inventory()["code_sha256"] != code["code_sha256"]:
            raise ValueError("Código alterado durante a triagem")
        manifest.update(
            state="complete",
            summary=summary,
            inputs_unchanged=True,
            outputs_sha256={
                str(path.relative_to(dest)): digest(path)
                for path in sorted(dest.rglob("*"))
                if path.is_file()
            },
        )
    except Exception as exc:
        manifest.update(state="failed", error=str(exc))
        raise
    finally:
        manifest["finished_at"] = now()
        (dest / MANIFEST).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        )
    return {"directory": str(dest), "triage_run_id": triage_id, **summary}


# Reconfere a integridade dos arquivos resultantes e de suas entradas registradas.
def verify_triage(directory: Path) -> dict:
    manifest = verified_artifact(directory, MANIFEST)
    if manifest["state"] != "complete" or not manifest["inputs_unchanged"]:
        raise ValueError("Triagem incompleta")
    verify_files(manifest["inputs_sha256"])
    coverage, evidence, queue, candidates = (
        list(records(directory / f"{name}.parquet"))
        for name in (
            "item_coverage",
            "price_evidence",
            "review_queue",
            "comparison_candidates",
        )
    )
    items = {r["observation_id"]: item_key(r) for r in coverage}
    if len(items) != len(coverage) or len(set(items.values())) != len(coverage):
        raise ValueError("Item duplicado na cobertura")
    exclusions = (
        Path(manifest["consolidated_directory"]) / "excluded_observations.parquet"
    )
    source_items = {
        r["observation_id"]: item_key(r)
        for r in records(exclusions)
        if r["role"] == "target" and not positive(r["price_original"])
    }
    if items != source_items:
        raise ValueError("Cobertura divergente da consolidação")
    if len({r["evidence_id"] for r in evidence}) != len(evidence) or any(
        items.get(r["observation_id"]) != item_key(r) for r in evidence
    ):
        raise ValueError("Evidência duplicada ou sem item de origem")
    if describe_coverage(coverage, evidence) != coverage:
        raise ValueError("Contagens de cobertura divergentes")
    eligible = [r for r in evidence if r["evidence_status"] == "triage_ready"]
    start, end = (manifest["parameters"][key] for key in ("start", "end"))
    if len({r["event_id"] for r in eligible}) != len(eligible) or any(
        json.loads(r["reasons"])
        or not positive(r["price_original"])
        or not positive(r["quantity"])
        or r["raw_path"] not in manifest["inputs_sha256"]
        or not r["price_date"]
        or not start <= r["price_date"] <= end
        or r["price_type"] not in {"homologado", "contratual_portal"}
        for r in eligible
    ):
        raise ValueError("Evento inválido ou duplicado na fila")
    if make_queue(eligible) != queue:
        raise ValueError("Ranking divergente")
    grouped = defaultdict(list)
    for row in candidates:
        grouped[row["candidate_group_id"]].append(row)
    eligible_ids = {r["evidence_id"]: r["candidate_group_id"] for r in eligible}
    detailed_ids = {r["evidence_id"] for r in eligible if r["item_detail_present"]}
    if any(
        len({r["purchase_id"] for r in group}) < 2
        or any(comparison_key(r) != comparison_key(group[0]) for r in group)
        or not any(
            r["evidence_id"] in detailed_ids
            and eligible_ids[r["evidence_id"]] == group_id
            for r in group
        )
        for group_id, group in grouped.items()
    ):
        raise ValueError("Grupo de candidatos inconsistente")
    summary = summarize(coverage, evidence, queue, candidates)
    if summary != manifest["summary"] or summary != json.loads(
        (directory / "summary.json").read_text()
    ):
        raise ValueError("Resumo divergente")
    return {
        "status": "verified",
        "triage_run_id": manifest["triage_run_id"],
        "inputs_verified": len(manifest["inputs_sha256"]),
        "outputs_verified": len(manifest["outputs_sha256"]),
        **summary,
    }
