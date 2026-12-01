"""Recuperação dirigida de resultados oficiais sem substituir a pesquisa de preços."""

import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from itertools import zip_longest
from pathlib import Path
from typing import Any
from uuid import uuid4

from public_spending.analysis.mart import export_csv
from public_spending.analysis.run import source_inventory
from public_spending.analysis.snapshots import verified_analysis
from public_spending.analysis.tables import digest, write_rows
from public_spending.clients.compras import Compras
from public_spending.clients.http import FetchError, HttpClient
from public_spending.config import Config
from public_spending.pipeline.prepare import records
from public_spending.storage import Store, now

VERSION = "official-result-check-v1"
CHECK_FIELDS = (
    "reference_observation_id",
    "purchase_id",
    "item_id",
    "supplier_id",
    "analysis_year",
    "scope",
    "status",
    "issues",
    "reference_price",
    "reference_quantity",
    "official_result",
    "official_item",
    "official_institution",
    "institution_check",
    "numerical_price_equal",
    "quantity_equal",
    "date_equal",
    "unit_text_equal",
    "price_semantics_decision",
    "checked_at",
)


# Preços e quantidades úteis à conferência precisam ser decimais finitos e positivos.
def positive(value: Any) -> bool:
    try:
        number = Decimal(str(value))
        return number.is_finite() and number > 0
    except (InvalidOperation, ValueError, TypeError):
        return False


# Compara valores de fontes diferentes com representação decimal, sem tolerância de
# arredondamento.
def equal_number(left: Any, right: Any) -> bool:
    try:
        a, b = Decimal(str(left)), Decimal(str(right))
        return a.is_finite() and b.is_finite() and a == b
    except (InvalidOperation, ValueError, TypeError):
        return False


def check_reference(
    reference: dict[str, Any],
    items: list[dict[str, Any]],
    results: list[dict[str, Any]],
    institutions: list[dict[str, Any]],
    start: str,
    end: str,
) -> dict[str, Any]:
    pid, iid, supplier = (
        reference[k] for k in ("purchase_id", "item_id", "supplier_id")
    )
    # Procura o item pela identidade completa e acrescenta o fornecedor para conferir o resultado
    # homologado.
    matched_items = [
        r
        for r in items
        if str(r.get("idCompra")) == pid and str(r.get("idCompraItem")) == iid
    ]
    matched_results = [
        r
        for r in results
        if str(r.get("idCompra")) == pid
        and str(r.get("idCompraItem")) == iid
        and str(r.get("niFornecedor")) == supplier
    ]
    item = matched_items[0] if len(matched_items) == 1 else {}
    result = matched_results[0] if len(matched_results) == 1 else {}
    cadastro = [
        r for r in institutions if str(r.get("codigoUasg")) == reference["uasg"]
    ]
    institution = cadastro[0] if len(cadastro) == 1 else {}
    # Registra ausências e ambiguidades como pendências, junto com divergências de catálogo,
    # unidade e resultado.
    issues = []
    if len(matched_items) != 1:
        issues.append("item_missing_or_ambiguous")
    if len(matched_results) != 1:
        issues.append("result_missing_or_ambiguous")
    if item and str(item.get("codItemCatalogo")) != reference["catmat"]:
        issues.append("catmat_conflict")
    if not item.get("unidadeMedida"):
        issues.append("official_unit_missing")
    if result:
        if result.get("situacaoCompraItemResultadoId") != 1 or result.get(
            "dataCancelamentoPncp"
        ):
            issues.append("cancelled_or_inactive_result")
        if result.get("moedaEstrangeiraId") not in (None, 0, "0"):
            issues.append("foreign_currency_result")
        if not positive(result.get("valorUnitarioHomologado")) or not positive(
            result.get("quantidadeHomologada")
        ):
            issues.append("invalid_price_or_quantity")
        try:
            result_date = str(
                date.fromisoformat(str(result.get("dataResultadoPncp") or "")[:10])
            )
        except ValueError:
            result_date = ""
        if (
            not result_date
            or not start <= result_date <= end
            or result_date[:4] != reference["analysis_year"]
        ):
            issues.append("official_date_outside_stratum")
    # Confere o órgão do registro de pesquisa com o órgão do cadastro da UASG.
    institutional_status = "not_demonstrated"
    if institution:
        institutional_status = (
            "code_matches"
            if str(institution.get("codigoOrgao")) == reference["institution_code"]
            else "code_conflict"
        )
    if institutional_status != "code_matches":
        issues.append("institution_" + institutional_status)
    # Mantém o preço original e os registros oficiais para conferência posterior da origem e do
    # significado do valor.
    return {
        "reference_observation_id": reference["observation_id"],
        **{
            k: reference.get(k)
            for k in ("purchase_id", "item_id", "supplier_id", "analysis_year", "scope")
        },
        "status": "official_result_recovered" if not issues else "needs_review",
        "issues": issues,
        "reference_price": reference["price_original"],
        "reference_quantity": reference["quantity"],
        "official_result": result,
        "official_item": item,
        "official_institution": institution,
        "institution_check": institutional_status,
        "numerical_price_equal": equal_number(
            reference["price_original"], result.get("valorUnitarioHomologado")
        )
        if result
        else None,
        "quantity_equal": equal_number(
            reference["quantity"], result.get("quantidadeHomologada")
        )
        if result
        else None,
        "date_equal": reference["price_date"][:10]
        == str(result.get("dataResultadoPncp") or "")[:10]
        if result
        else None,
        "unit_text_equal": reference["unit_original"] == item.get("unidadeMedida")
        if item
        else None,
        "price_semantics_decision": "pending_documentary_review",
        "checked_at": now(),
    }


def enrich_pilot(
    source: Path,
    output: Path,
    config: Config,
    *,
    limit: int = 0,
    offline: bool = False,
) -> dict[str, Any]:
    if limit < 0:
        raise ValueError("Limite deve ser não negativo; zero significa todos")
    source, output = source.resolve(), output.resolve()
    if output == source or source in output.parents:
        raise ValueError("Enriquecimento deve ficar fora da análise")
    manifest_path = source / "analysis_manifest.json"
    manifest_hash = digest(manifest_path)
    manifest = verified_analysis(source)
    # O universo do enriquecimento são as referências dos pares do piloto com escopo externo
    # conhecido.
    reference_ids = {
        p["reference_observation_id"]
        for p in records(source / "comparison_pairs.parquet")
        if p["scope"] not in ("target_institution", "unknown")
    }
    by_year: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in records(source / "price_observations.parquet"):
        if r["role"] == "reference" and r["observation_id"] in reference_ids:
            by_year[r["analysis_year"]].append(r)
    # Intercala referências de anos diferentes antes de aplicar o limite da execução.
    ordered = [
        r
        for batch in zip_longest(
            *(
                sorted(by_year[y], key=lambda r: r["observation_id"])
                for y in sorted(by_year)
            )
        )
        for r in batch
        if r is not None
    ]
    selected = ordered[:limit] if limit else ordered
    run_id = uuid4().hex
    dest = output / run_id
    dest.mkdir(parents=True, exist_ok=False)
    cache = output / "cache"
    store, http = Store(cache), HttpClient(config)
    client = Compras(http, store, snapshot=VERSION, run_id=run_id, offline=offline)
    code = source_inventory()
    summary: dict[str, Any] = {
        "enrichment_run_id": run_id,
        "state": "running",
        "started_at": now(),
        "analysis_run_id": manifest["analysis_run_id"],
        "source_directory": str(source),
        "analysis_manifest_sha256": manifest_hash,
        "cache_directory": str(cache),
        "parameters": {"limit": limit, "offline": offline, "check_version": VERSION},
        "code": code,
        "directory": str(dest),
        "statistical_analysis_ready": False,
    }
    checks, errors = [], []
    responses: dict[tuple[str, str], list[dict[str, Any]]] = {}
    failures: dict[tuple[str, str], str] = {}
    try:
        # Reaproveita respostas e falhas por recurso e identificador de compra ou UASG durante a
        # execução.
        for reference in selected:
            returned = {}
            request_errors = []
            for resource in ("items", "results", "uasg"):
                key = (
                    resource,
                    reference["uasg"]
                    if resource == "uasg"
                    else reference["purchase_id"],
                )
                if key not in responses and key not in failures:
                    params = (
                        {"codigoUasg": key[1], "statusUasg": True}
                        if resource == "uasg"
                        else {"tipo": "idCompra", "codigo": key[1]}
                    )
                    try:
                        responses[key] = client.rows(resource, params)
                    except (FetchError, ValueError) as exc:
                        failures[key] = str(exc)
                        errors.append(
                            {
                                "resource": resource,
                                "identifier": key[1],
                                "error": str(exc),
                            }
                        )
                if key in failures:
                    request_errors.append(resource + ":" + failures[key])
                returned[resource] = responses.get(key, [])
            check = check_reference(
                reference,
                returned["items"],
                returned["results"],
                returned["uasg"],
                manifest["parameters"]["start"],
                manifest["parameters"]["end"],
            )
            if request_errors:
                check["status"] = "request_failed"
                check["issues"] += request_errors
            checks.append(check)
        write_rows(dest / "price_semantics_checks.parquet", checks, CHECK_FIELDS)
        export_csv(dest / "price_semantics_checks.parquet")
        by_id = {c["reference_observation_id"]: c for c in checks}
        # Conserva na fila as referências ainda não consultadas por causa do limite.
        tasks = [
            {
                "reference_observation_id": r["observation_id"],
                "purchase_id": r["purchase_id"],
                "item_id": r["item_id"],
                "analysis_year": r["analysis_year"],
                "status": by_id.get(r["observation_id"], {}).get(
                    "status", "deferred_limit"
                ),
                "next_action": "review_official_result_product_unit_conditions_and_price_semantics",
            }
            for r in ordered
        ]
        write_rows(
            dest / "enrichment_queue.parquet",
            tasks,
            (
                "reference_observation_id",
                "purchase_id",
                "item_id",
                "analysis_year",
                "status",
                "next_action",
            ),
        )
        export_csv(dest / "enrichment_queue.parquet")
        # Registra hashes das respostas usadas e volta a conferir a análise antes de fechar o
        # manifesto.
        documents = {
            p: digest(cache / p)
            for (p,) in store.db.execute(
                "SELECT DISTINCT path FROM run_pages WHERE run_id=?", (run_id,)
            )
        }
        verified_analysis(source)
        if (
            digest(manifest_path) != manifest_hash
            or source_inventory()["code_sha256"] != code["code_sha256"]
        ):
            raise ValueError("Análise ou código mudou durante o enriquecimento")
        summary.update(
            state="partial" if errors or len(selected) < len(ordered) else "complete",
            references_planned=len(ordered),
            references_checked=len(checks),
            status_counts=dict(Counter(c["status"] for c in checks)),
            errors=errors,
            documents_sha256=documents,
            stage_2_exit_gate="pending_documentary_review_and_quality_policy",
            outputs_sha256={p.name: digest(p) for p in dest.iterdir()},
        )
    except Exception as exc:
        summary.update(state="failed", error=str(exc))
        raise
    finally:
        http.close()
        store.db.close()
        summary["finished_at"] = now()
        (dest / "enrichment_manifest.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False)
        )
    return summary
