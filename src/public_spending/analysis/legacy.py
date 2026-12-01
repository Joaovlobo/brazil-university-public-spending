"""Evidência de itens/pregões legados, sem presumir semântica unitária ou fornecedor."""

import json
import re
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from typing import Any
from uuid import uuid4

from public_spending.analysis.mart import export_csv
from public_spending.analysis.run import source_inventory
from public_spending.analysis.snapshots import verified_analysis, verified_artifact
from public_spending.analysis.tables import digest, write_rows
from public_spending.clients.compras import Compras
from public_spending.clients.http import FetchError, HttpClient
from public_spending.config import Config
from public_spending.pipeline.prepare import records
from public_spending.storage import Store, now

VERSION = "legacy-evidence-v2"
FIELDS = (
    "observation_id",
    "role",
    "purchase_id",
    "official_purchase_id",
    "purchase_identity_rule",
    "purchase_identity_evidence",
    "item_id",
    "supplier_id",
    "catmat",
    "analysis_year",
    "original_price_type",
    "original_price",
    "original_quantity",
    "original_unit",
    "modality",
    "recovery_status",
    "remaining_blockers",
    "legacy_item",
    "legacy_award",
    "item_identity_status",
    "award_identity_status",
    "supplier_identity_status",
    "legacy_amount_original",
    "legacy_quantity_original",
    "legacy_unit_original",
    "legacy_award_date",
    "amount_relation",
    "quantity_equal",
    "price_semantics_decision",
    "checked_at",
)


def number(value: Any) -> Decimal | None:
    # O contrato observado usa ponto decimal; separadores ambíguos não são inferidos.
    if value is None or not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", str(value).strip()):
        return None
    try:
        result = Decimal(str(value).strip())
        return result if result.is_finite() and result > 0 else None
    except InvalidOperation:
        return None


# Valida identificadores explícitos de fornecedor sem inferir um código a partir da razão
# social.
def supplier_identifier(value: Any) -> str | None:
    text = str(value or "").strip()
    if re.fullmatch(r"\d{11}|\d{14}", text):
        return text
    if re.fullmatch(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|\d{3}\.\d{3}\.\d{3}-\d{2}", text):
        return re.sub(r"\D", "", text)
    return None


def same_uasg(left: Any, right: Any) -> bool:
    if left is None or right is None:
        return False
    a, b = str(left), str(right)
    if re.fullmatch(r"\d{1,6}", a) and re.fullmatch(r"\d{1,6}", b):
        return int(a) > 0 and a.zfill(6) == b.zfill(6)
    return a == b


# Prepara uma hipótese de vínculo com a fonte oficial a partir das pistas de identidade
# registradas.
def proposed_identity(
    observation: dict[str, Any], raw: dict[str, Any]
) -> tuple[str, dict[str, Any]]:
    """Propõe representação textual; só a resposta oficial confirma o vínculo."""
    original, iid = observation["purchase_id"], observation["item_id"]
    parent, item_number = raw.get("idCompra"), raw.get("numeroItemCompra")
    uasg = str(raw.get("codigoUasg") or "")
    if (
        type(parent) is not int
        or parent <= 0
        or str(parent) != original
        or type(item_number) is not int
        or not 0 < item_number <= 99999
        or raw.get("idCompraItem") != iid
        or not iid.endswith(f"{item_number:05d}")
        or not re.fullmatch(r"\d{1,6}", uasg)
        or not same_uasg(uasg, observation["uasg"])
    ):
        return original, {}
    candidate = iid[:-5]
    if (
        not candidate.isdigit()
        or not candidate.startswith("0")
        or not candidate.startswith(uasg.zfill(6))
        or candidate == original
        or int(candidate) != parent
    ):
        return original, {}
    evidence = {
        k: raw[k]
        for k in ("idCompra", "idCompraItem", "numeroItemCompra", "codigoUasg")
    }
    return candidate, evidence


# Confronta os campos legados com a evidência oficial e mantém explícitas as pendências de
# identidade e preço.
def inspect_legacy(
    observation: dict[str, Any],
    items: list[dict[str, Any]],
    awards: list[dict[str, Any]],
    modality: str | None,
    start: str,
    end: str,
) -> dict[str, Any]:
    original_pid, iid = observation["purchase_id"], observation["item_id"]
    pid = observation.get("_legacy_purchase_id", original_pid)
    matched_items = [
        r
        for r in items
        if str(r.get("id_compra")) == pid and str(r.get("id_compra_item")) == iid
    ]
    matched_awards = [
        r
        for r in awards
        if str(r.get("id_compra")) == pid and str(r.get("id_compra_item")) == iid
    ]
    item = matched_items[0] if len(matched_items) == 1 else {}
    award = matched_awards[0] if len(matched_awards) == 1 else {}
    blockers = []
    item_status = "exact" if item else "missing" if not matched_items else "ambiguous"
    award_status = (
        "exact" if award else "missing" if not matched_awards else "ambiguous"
    )
    if not item:
        blockers.append("legacy_item_" + item_status)
    else:
        material = (
            item.get("codigo_item_material")
            if modality == "5"
            else item.get("co_conjunto_materiais")
        )
        if str(material) != observation["catmat"]:
            blockers.append("legacy_catmat_conflict")
        uasg = item.get("uasg") if modality == "5" else item.get("co_uasg")
        if not same_uasg(uasg, observation["uasg"]):
            blockers.append("legacy_uasg_conflict")
    if not award:
        blockers.append(
            "legacy_award_" + award_status
            if modality == "5"
            else "legacy_award_route_not_available"
        )
    identifiers = {
        parsed
        for row in (item, award)
        for field in (
            "cnpj_fornecedor",
            "cpf_vencedor",
            "fornecedor_vencedor",
            "nu_cnpj_vencedor",
            "nu_cpf_vencedor",
        )
        if (parsed := supplier_identifier(row.get(field)))
    }
    supplier_status = "unverified"
    if len(identifiers) == 1:
        supplier_status = (
            "exact" if observation["supplier_id"] in identifiers else "conflict"
        )
    elif len(identifiers) > 1:
        supplier_status = "conflict"
    if supplier_status != "exact":
        blockers.append("legacy_supplier_" + supplier_status)
    amount, quantity = (
        number(award.get("valor_homologado_item")),
        number(award.get("quantidade_item")),
    )
    research_price, research_quantity = (
        number(observation["price_original"]),
        number(observation["quantity"]),
    )
    relation = "not_assessable"
    if (
        amount is not None
        and research_price is not None
        and research_quantity is not None
    ):
        with localcontext() as context:
            context.prec = 80
            unit_equal, total_equal = (
                amount == research_price,
                amount == research_price * research_quantity,
            )
        relation = (
            "ambiguous_unit_or_total"
            if unit_equal and total_equal
            else "equals_research_unit_value"
            if unit_equal
            else "equals_research_line_total"
            if total_equal
            else "different_value"
        )
    if award:
        if str(award.get("situacao_item") or "").strip().casefold() not in {
            "homologado",
            "homologada",
        }:
            blockers.append("legacy_award_not_homologated")
        if amount is None or quantity is None:
            blockers.append("legacy_invalid_amount_or_quantity")
        if quantity is not None and quantity != research_quantity:
            blockers.append("legacy_quantity_conflict")
        try:
            when = str(date.fromisoformat(str(award.get("dt_hom") or "")[:10]))
        except ValueError:
            when = None
        if when is None:
            blockers.append("legacy_award_date_unknown")
        elif not start <= when <= end or when[:4] != observation["analysis_year"]:
            blockers.append("legacy_award_date_outside_stratum")
        # Nem o nome do campo nem a coincidência numérica demonstram valor unitário.
        blockers.append("legacy_amount_semantics_unverified")
    else:
        when = None
    legacy_unit = (
        award.get("unidade_fornecimento")
        or item.get("unidade")
        or item.get("no_unidade_medida")
    )
    legacy_quantity = next(
        (
            v
            for v in (
                award.get("quantidade_item"),
                item.get("quantidade"),
                item.get("qt_material_alt"),
            )
            if v is not None
        ),
        None,
    )
    if not legacy_unit:
        blockers.append("legacy_unit_missing")
    if not modality:
        blockers.append("legacy_modality_unresolved")
    recovery = (
        "item_and_award_recovered"
        if item and award
        else "item_recovered"
        if item
        else "award_recovered"
        if award
        else "no_unambiguous_legacy_record"
    )
    return {
        **{
            k: observation.get(k)
            for k in (
                "observation_id",
                "role",
                "purchase_id",
                "item_id",
                "supplier_id",
                "catmat",
                "analysis_year",
            )
        },
        "official_purchase_id": pid,
        "purchase_identity_rule": (
            "confirmed_source_alias"
            if matched_items or matched_awards
            else "unconfirmed_source_alias"
        )
        if pid != original_pid
        else "original_identifier",
        "purchase_identity_evidence": observation.get("_legacy_identity_evidence", {}),
        "original_price_type": observation["price_type"],
        "original_price": observation["price_original"],
        "original_quantity": observation["quantity"],
        "original_unit": observation["unit_original"],
        "modality": modality,
        "recovery_status": recovery,
        "remaining_blockers": sorted(set(blockers)),
        "legacy_item": item,
        "legacy_award": award,
        "item_identity_status": item_status,
        "award_identity_status": award_status,
        "supplier_identity_status": supplier_status,
        "legacy_amount_original": award.get("valor_homologado_item"),
        "legacy_quantity_original": legacy_quantity,
        "legacy_unit_original": legacy_unit,
        "legacy_award_date": when,
        "amount_relation": relation,
        "quantity_equal": quantity == research_quantity
        if quantity is not None
        else None,
        "price_semantics_decision": "pending_documentary_review",
        "checked_at": now(),
    }


# Verifica os snapshots utilizados como ponto de partida da recuperação.
def checked_inputs(analysis: Path, enrichment: Path, documents: Path) -> dict[str, Any]:
    base = verified_analysis(analysis)
    extra = verified_artifact(enrichment, "enrichment_manifest.json")
    docs = verified_artifact(documents, "document_manifest.json")
    if docs.get("document_policy_version") != "pilot-document-acquisition-v2":
        raise ValueError("Recuperação exige a fila documental completa v2")
    if (
        extra["analysis_run_id"] != base["analysis_run_id"]
        or docs["analysis_run_id"] != base["analysis_run_id"]
    ):
        raise ValueError("Snapshots pertencem a análises diferentes")
    if (
        Path(extra["source_directory"]).resolve() != analysis
        or digest(analysis / "analysis_manifest.json")
        != extra["analysis_manifest_sha256"]
        or Path(docs["analysis_directory"]).resolve() != analysis
        or Path(docs["enrichment_directory"]).resolve() != enrichment
    ):
        raise ValueError("Filiação dos snapshots divergente")
    for path, checksum in docs["inputs_sha256"].items():
        if digest(Path(path)) != checksum:
            raise ValueError("Entrada da aquisição documental alterada")
    return base


# Tenta recuperar evidências legadas e grava o resultado da conferência com a proveniência das
# respostas.
def recover_legacy(
    analysis: Path,
    enrichment: Path,
    documents: Path,
    output: Path,
    config: Config,
    *,
    limit: int = 0,
    offline: bool = False,
) -> dict[str, Any]:
    analysis, enrichment, documents, output = (
        p.resolve() for p in (analysis, enrichment, documents, output)
    )
    if limit < 0 or any(
        output == p or p in output.parents for p in (analysis, enrichment, documents)
    ):
        raise ValueError("Limite inválido ou saída dentro de um snapshot de entrada")
    base = checked_inputs(analysis, enrichment, documents)
    input_paths = [
        analysis / "analysis_manifest.json",
        enrichment / "enrichment_manifest.json",
        documents / "document_manifest.json",
    ]
    inputs = {str(p): digest(p) for p in input_paths}
    pending_refs = {
        r["reference_observation_id"]
        for r in records(enrichment / "price_semantics_checks.parquet")
        if {"item_missing_or_ambiguous", "result_missing_or_ambiguous"}
        & set(json.loads(r["issues"]))
    }
    doc_queue = list(records(documents / "document_acquisition_queue.parquet"))
    pilot_ids = {(r["role"], r["observation_id"]) for r in doc_queue}
    pending_targets = {
        r["observation_id"]
        for r in doc_queue
        if r["role"] == "target" and not r["pncp_control"]
    }
    observations = [
        r
        for r in records(analysis / "price_observations.parquet")
        if (r["role"], r["observation_id"]) in pilot_ids
    ]
    planned = sorted(
        [
            r
            for r in observations
            if r["observation_id"] in pending_refs | pending_targets
        ],
        key=lambda r: (r["analysis_year"], r["role"], r["observation_id"]),
    )
    selected = planned[:limit] if limit else planned
    wanted = {(r["purchase_id"], r["item_id"], r["supplier_id"]) for r in selected}
    modalities: dict[tuple, set[str]] = defaultdict(set)
    identities: dict[tuple, dict[str, dict[str, Any]]] = defaultdict(dict)
    source = Path(base["source_directory"]) / "processed" / base["extraction_run_id"]
    for row in records(source / "references.parquet"):
        key = (row["purchase_id"], row["item_id"], row["supplier_id"])
        if key in wanted:
            raw = json.loads(row["original_fields"])
            value = raw.get("modalidade")
            if value is not None:
                modalities[key].add(str(value))
            candidate, evidence = proposed_identity(
                {
                    "purchase_id": row["purchase_id"],
                    "item_id": row["item_id"],
                    "uasg": row["uasg"],
                },
                raw,
            )
            identities[key][candidate] = evidence
    dest = output / uuid4().hex
    dest.mkdir(parents=True, exist_ok=False)
    contract_path = (
        Path(__file__).resolve().parents[3] / "docs/evidence/compras-openapi.json"
    )
    contract_hash = digest(contract_path)
    (dest / "api_contract.json").write_bytes(contract_path.read_bytes())
    cache = output / "cache"
    store, http = Store(cache), HttpClient(config)
    client = Compras(http, store, snapshot=VERSION, run_id=dest.name, offline=offline)
    code = source_inventory()
    manifest: dict[str, Any] = {
        "state": "running",
        "started_at": now(),
        "legacy_run_id": dest.name,
        "analysis_run_id": base["analysis_run_id"],
        "analysis_directory": str(analysis),
        "enrichment_directory": str(enrichment),
        "documents_directory": str(documents),
        "directory": str(dest),
        "cache_directory": str(cache),
        "inputs_sha256": inputs,
        "code": code,
        "parameters": {
            "limit": limit,
            "offline": offline,
            "policy_version": VERSION,
            "rate_per_minute": config.rate,
            "timeout": config.timeout,
            "retries": config.retries,
        },
        "statistical_analysis_ready": False,
        "stage_2_exit_gate": "pending_documentary_review_and_quality_policy",
        "contract_sha256": contract_hash,
    }
    responses: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    failures: dict[tuple[str, str, str], str] = {}
    checks, errors = [], []
    try:
        for observation in selected:
            key = (
                observation["purchase_id"],
                observation["item_id"],
                observation["supplier_id"],
            )
            codes = modalities[key]
            modality = next(iter(codes)) if len(codes) == 1 else None
            alternatives = identities[key]
            official_pid = (
                next(iter(alternatives))
                if len(alternatives) == 1
                else observation["purchase_id"]
            )
            effective = {
                **observation,
                "_legacy_purchase_id": official_pid,
                "_legacy_identity_evidence": alternatives.get(official_pid, {}),
            }
            resources = (
                ("legacy_items", "legacy_awards")
                if modality == "5"
                else ("direct_items",)
                if modality in {"6", "7"}
                else ()
            )
            fetched = {}
            request_errors = []
            for resource in resources:
                request_key = (
                    resource,
                    official_pid,
                    observation["item_id"],
                )
                if request_key not in responses and request_key not in failures:
                    try:
                        responses[request_key] = client.rows(
                            resource,
                            {
                                "id_compra": official_pid,
                                "id_compra_item": observation["item_id"],
                            },
                        )
                    except (FetchError, ValueError) as exc:
                        failures[request_key] = str(exc)
                        errors.append(
                            {
                                "resource": resource,
                                "purchase_id": observation["purchase_id"],
                                "official_purchase_id": official_pid,
                                "item_id": observation["item_id"],
                                "error": str(exc),
                            }
                        )
                if request_key in failures:
                    request_errors.append(resource + ":" + failures[request_key])
                fetched[resource] = responses.get(request_key, [])
            check = inspect_legacy(
                effective,
                fetched.get("legacy_items", fetched.get("direct_items", [])),
                fetched.get("legacy_awards", []),
                modality,
                base["parameters"]["start"],
                base["parameters"]["end"],
            )
            if not resources:
                check["recovery_status"] = "route_unresolved"
                check["remaining_blockers"].append("unsupported_or_ambiguous_modality")
            if request_errors:
                check["recovery_status"] = "request_failed"
                check["remaining_blockers"].extend(request_errors)
            checks.append(check)
        write_rows(dest / "legacy_checks.parquet", checks, FIELDS)
        export_csv(dest / "legacy_checks.parquet")
        by_id = {r["observation_id"]: r for r in checks}
        planned_ids = {r["observation_id"] for r in planned}
        coverage = [
            {
                "observation_id": r["observation_id"],
                "role": r["role"],
                "analysis_year": r["analysis_year"],
                "status": by_id[r["observation_id"]]["recovery_status"]
                if r["observation_id"] in by_id
                else "deferred_limit"
                if r["observation_id"] in planned_ids
                else "not_selected_for_legacy",
            }
            for r in observations
        ]
        write_rows(
            dest / "legacy_coverage.parquet",
            coverage,
            ("observation_id", "role", "analysis_year", "status"),
        )
        export_csv(dest / "legacy_coverage.parquet")
        checked_inputs(analysis, enrichment, documents)
        if (
            any(digest(Path(p)) != h for p, h in inputs.items())
            or source_inventory()["code_sha256"] != code["code_sha256"]
            or digest(contract_path) != contract_hash
        ):
            raise ValueError("Entradas ou código mudaram durante a recuperação")
        manifest.update(
            state="partial" if errors or len(selected) < len(planned) else "complete",
            observations_planned=len(planned),
            observations_checked=len(checks),
            pilot_observations=len(coverage),
            recovery_counts=dict(Counter(r["recovery_status"] for r in checks)),
            supplier_identity_counts=dict(
                Counter(r["supplier_identity_status"] for r in checks)
            ),
            purchase_identity_counts=dict(
                Counter(r["purchase_identity_rule"] for r in checks)
            ),
            blocker_counts=dict(
                Counter(b for r in checks for b in r["remaining_blockers"])
            ),
            amount_relation_counts=dict(Counter(r["amount_relation"] for r in checks)),
            errors=errors,
            documents_sha256={
                p: digest(cache / p)
                for (p,) in store.db.execute(
                    "SELECT DISTINCT path FROM run_pages WHERE run_id=?", (dest.name,)
                )
            },
            outputs_sha256={p.name: digest(p) for p in dest.iterdir()},
        )
    except Exception as exc:
        manifest.update(state="failed", error=str(exc))
        raise
    finally:
        http.close()
        store.db.close()
        manifest["finished_at"] = now()
        (dest / "legacy_manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False)
        )
    return manifest
