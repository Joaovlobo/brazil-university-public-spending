"""Descoberta e enriquecimento independentes; falhas opcionais não bloqueiam Compras."""

import json
import logging
import uuid
from collections.abc import Iterator
from dataclasses import asdict
from datetime import date, timedelta
from typing import Any

from public_spending.clients.compras import Compras
from public_spending.clients.http import HttpClient
from public_spending.config import Config
from public_spending.storage import Store, fingerprint, now

LOG = logging.getLogger(__name__)


# Divide o período solicitado em janelas de consulta consecutivas.
def windows(start: date, end: date) -> Iterator[tuple[str, str]]:
    while start <= end:
        stop = min(end, start + timedelta(days=364))
        yield start.isoformat(), stop.isoformat()
        start = stop + timedelta(days=1)


# Confirma que o cadastro retornado identifica a unidade compradora configurada.
def verify(client: Compras, config: Config) -> dict[str, Any]:
    rows = client.rows("uasg", {"codigoUasg": config.uasg, "statusUasg": "true"})
    matches = [
        r
        for r in rows
        if r.get("codigoUasg") == config.uasg
        and str(r.get("codigoOrgao")) == config.orgao
    ]
    if len(matches) != 1:
        raise ValueError("UASG/órgão não confirmado na fonte oficial")
    return matches[0]


# Coordena as consultas por recurso e mantém o estado da execução para retomada.
def collect(
    config: Config, sample: bool = False, refresh: bool = False, stage: str = "all"
) -> str:
    store, http = Store(config.output), HttpClient(config)
    run_id = uuid.uuid4().hex
    # Usa apenas os parâmetros públicos para identificar o escopo e registrá-lo.
    public_config = {k: v for k, v in asdict(config).items() if k != "transparency_key"}
    scope = fingerprint([public_config, sample])
    client = Compras(http, store, scope, refresh, run_id)
    store.db.execute(
        "INSERT INTO runs VALUES (?,?,?,?,?,?)",
        (run_id, now(), None, "running", json.dumps(public_config, default=str), None),
    )
    store.db.commit()
    errors: list[str] = []
    state = "failed"
    pncp_available = config.pncp_enabled

    # Registra a falha de cada consulta e permite que as demais fontes sejam processadas.
    def fetch(
        resource: str, params: dict[str, Any], small: bool = sample
    ) -> list[dict[str, Any]]:
        LOG.info(
            json.dumps(
                {
                    "event": "fetch",
                    "resource": resource,
                    "params": params,
                    "run": run_id,
                }
            )
        )
        try:
            return client.rows(resource, params, small)
        except (RuntimeError, ValueError) as exc:
            errors.append(f"{resource}: {exc}")
            LOG.error(errors[-1])
            return []

    try:
        unit = verify(client, config)  # No purchases until identity is confirmed.
        spans = list(windows(config.start, config.end))
        if sample:
            spans = spans[:1]
        purchases: list[dict[str, Any]] = []
        for start, end in spans:
            for modality in (5,) if sample else config.modalities:
                purchases.extend(
                    fetch(
                        "purchases",
                        {
                            "unidadeOrgaoCodigoUnidade": config.uasg,
                            "dataPublicacaoPncpInicial": start,
                            "dataPublicacaoPncpFinal": end,
                            "codigoModalidade": modality,
                            "tamanhoPagina": 10 if sample else config.page_size,
                        },
                    )
                )
            purchases.extend(
                fetch(
                    "legacy_purchases",
                    {
                        "uasg": config.uasg,
                        "data_publicacao_inicial": start,
                        "data_publicacao_final": end,
                        "tamanhoPagina": 10 if sample else config.page_size,
                    },
                )
            )
        # Direct legacy acquisitions have a distinct year filter and schema.
        for year in (
            range(config.start.year, config.start.year + 1)
            if sample
            else range(config.start.year, config.end.year + 1)
        ):
            purchases.extend(
                fetch(
                    "direct_purchases",
                    {
                        "co_uasg": config.uasg,
                        "dt_ano_aviso": year,
                        "tamanhoPagina": 10 if sample else config.page_size,
                    },
                )
            )
        # Separa os materiais encontrados dos que precisam de referências para comparação.
        codes: set[str] = set()
        reference_codes: set[str] = set()
        pdms: dict[str, str] = {}
        seen: set[tuple[str, str]] = set()
        modern_ids = {p["idCompra"] for p in purchases if p["_resource"] == "purchases"}
        for purchase in purchases:
            resource = purchase["_resource"]
            purchase_id = str(purchase.get("idCompra") or purchase.get("id_compra"))
            if (resource, purchase_id) in seen:
                continue
            seen.add((resource, purchase_id))
            if resource != "purchases" and purchase_id in modern_ids:
                continue  # Modern items/results cover this exact official purchase ID.
            if resource == "purchases":
                identity = purchase["idCompra"]
                items = fetch("items", {"tipo": "idCompra", "codigo": identity}, False)
                results = fetch(
                    "results", {"tipo": "idCompra", "codigo": identity}, False
                )
                # Usa as homologações ativas com preço positivo para escolher os materiais modernos a comparar.
                awarded_ids = {
                    r["idCompraItem"]
                    for r in results
                    if r.get("situacaoCompraItemResultadoId") == 1
                    and not r.get("dataCancelamentoPncp")
                    and r.get("valorUnitarioHomologado") is not None
                    and r["valorUnitarioHomologado"] > 0
                }
                cnpj = purchase.get("orgaoEntidadeCnpj")
                if cnpj == unit["cnpjCpfOrgao"] and purchase.get(
                    "sequencialCompraPncp"
                ):
                    url = f"https://pncp.gov.br/api/consulta/v1/orgaos/{cnpj}/compras/{purchase['anoCompraPncp']}/{purchase['sequencialCompraPncp']}"
                    query = store.query_id("pncp", url, {}, scope)
                    store.bind(run_id, query, "pncp")
                    try:
                        saved = None if refresh else store.reuse(query, 1, url, {})
                        if saved is not None or pncp_available:
                            value, pncp_path = saved or store.save(
                                query, 1, url, {}, http.get(url, {})
                            )
                            store.pin(run_id, query, 1, "pncp", pncp_path)
                            if (
                                value.get("numeroControlePNCP")
                                != purchase["numeroControlePNCP"]
                            ):
                                errors.append(
                                    f"PNCP: controle divergente para {identity}"
                                )
                    except (RuntimeError, ValueError) as exc:
                        errors.append(
                            f"PNCP: {exc}; demais consultas complementares suspensas nesta execução"
                        )
                        # Suspende novas consultas ao PNCP nesta execução após uma falha nessa fonte.
                        pncp_available = False
            else:
                identity = purchase.get("id_compra") or purchase.get("idCompra")
                if not identity:
                    errors.append(f"{resource}: compra sem identificador")
                    continue
                items = fetch(
                    "legacy_items"
                    if resource == "legacy_purchases"
                    else "direct_items",
                    {"id_compra": identity},
                    False,
                )
            for item in items:
                code = (
                    item.get("codItemCatalogo")
                    if item.get("materialOuServico") == "M"
                    else item.get("codigo_item_material")
                    or item.get("co_conjunto_materiais")
                )
                if code:
                    codes.add(str(code))
                    if (
                        resource != "purchases"
                        or item.get("idCompraItem") in awarded_ids
                    ):
                        reference_codes.add(str(code))
                    if item.get("codigoPdm"):
                        pdms[str(code)] = str(item["codigoPdm"])
        plan: dict[str, Any] = {
            "start": str(config.start),
            "end": str(config.end),
            "material_codes": sorted(codes),
            "reference_material_codes": sorted(reference_codes),
            "reference_scope": "Materiais com homologação ativa e preço positivo; todos os materiais legados com semântica de preço a recuperar. Itens sem compra efetivada permanecem preservados, sem exigir comparadores.",
            "pdm_by_catmat": pdms,
            "unique_purchase_ids": len(
                {str(p.get("idCompra") or p.get("id_compra")) for p in purchases}
            ),
        }
        (config.output / "extraction_plan.json").write_text(
            json.dumps(plan, ensure_ascii=False, indent=2)
        )
        # Sample inspects only one code, explicitly reported as partial coverage.
        if stage != "target":
            # Modern item records already supply PDM/class/description. Enrich only missing catalog metadata.
            if sample:
                for code in sorted(codes)[:1]:
                    fetch("catalog", {"codigoItem": code, "tamanhoPagina": 10})
            else:
                for code in sorted(codes - set(pdms)):
                    fetch(
                        "catalog",
                        {"codigoItem": code, "tamanhoPagina": config.page_size},
                    )
            reference_base = {
                "esfera": "F",
                "dataCompraInicio": str(config.start),
                "dataCompraFim": str(config.end),
                "tamanhoPagina": 10 if sample else config.page_size,
            }
            reference_scope = sorted(codes)[:1] if sample else sorted(reference_codes)
            plan["reference_operations"] = [
                {**reference_base, "tipo": "codigoItemCatalogo", "codigo": code}
                for code in reference_scope
            ]
            (config.output / "extraction_plan.json").write_text(
                json.dumps(plan, ensure_ascii=False, indent=2)
            )
            for index, params in enumerate(plan["reference_operations"], 1):
                LOG.info(
                    json.dumps(
                        {
                            "event": "reference_progress",
                            "type": params["tipo"],
                            "code": params["codigo"],
                            "index": index,
                            "total": len(reference_scope),
                        }
                    )
                )
                fetch("references", params)
        state = (
            "partial"
            if errors or sample
            else "target_complete"
            if stage == "target"
            else "complete"
        )
    except Exception:
        state = "failed"
        errors.append(
            "Coleta interrompida; consultar logs e retomar com a mesma configuração"
        )
        raise
    finally:
        store.db.execute(
            "UPDATE runs SET finished=?,state=?,error=? WHERE id=?",
            (now(), state, json.dumps(errors), run_id),
        )
        store.db.commit()
        http.close()
        store.db.close()
    return run_id
