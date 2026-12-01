"""Tabelas canônicas por recurso com origem e relatórios de cobertura."""

import json
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from itertools import islice
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from public_spending.config import Config
from public_spending.pipeline.validate import decimal_value, iso_date
from public_spending.storage import Store, decode, fingerprint, now

KEYS = {
    "uasg": ("codigoUasg",),
    "purchases": ("idCompra",),
    "items": ("idCompraItem",),
    "results": ("idCompraItem", "sequencialResultado", "niFornecedor"),
    "legacy_purchases": ("id_compra",),
    "legacy_items": ("id_compra_item",),
    "direct_purchases": ("id_compra",),
    "direct_items": ("id_compra_item",),
    "references": ("idCompraItem", "niFornecedor"),
    "catalog": ("codigoItem",),
    "pncp": ("numeroControlePNCP",),
}
NUMBERS = (
    "quantity",
    "estimated_unit_price",
    "estimated_total",
    "homologated_unit_price",
    "homologated_total",
    "reference_unit_price",
    "unit_capacity",
)


def newer_version(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    """Use source update time when comparable; otherwise retain the latest observation."""
    old, new = previous.get("updated_at_source"), current.get("updated_at_source")
    if old and new:
        old_time, new_time = datetime.fromisoformat(old), datetime.fromisoformat(new)
        if (old_time.tzinfo is None) == (new_time.tzinfo is None):
            return current if new_time >= old_time else previous
    return current if current["collected_at"] >= previous["collected_at"] else previous


# Traduz os campos das fontes para o formato comum usado nas tabelas processadas.
def canonical(resource: str, row: dict[str, Any]) -> dict[str, Any]:
    def first(*names: str) -> Any:
        return next((row[n] for n in names if row.get(n) is not None), None)

    material = first("materialOuServico", "in_material_servico") == "M" or bool(
        first("codigo_item_material", "co_conjunto_materiais")
    )
    r = {
        "purchase_id": first("idCompra", "id_compra"),
        "item_id": first("idCompraItem", "id_compra_item"),
        "item_number": first(
            "numeroItemCompra", "numero_item_licitacao", "nu_item_material"
        ),
        "pncp_control": first(
            "numeroControlePNCP", "numeroControlePNCPCompra", "idContratacaoPNCP"
        ),
        "process_id": first("processo", "numero_processo", "nu_processo"),
        "uasg": first("unidadeOrgaoCodigoUnidade", "codigoUasg", "uasg", "co_uasg"),
        "catalog_code": first(
            "codItemCatalogo",
            "codigoItemCatalogo",
            "codigo_item_material",
            "co_conjunto_materiais",
            "codigoItem",
        ),
        "catmat": first(
            "codItemCatalogo", "codigo_item_material", "co_conjunto_materiais"
        )
        if material
        else (
            first("codigoItemCatalogo", "codigoItem")
            if resource in ("references", "catalog")
            else None
        ),
        "pdm": first("codigoPdm"),
        "catalog_class": first("codigoClasse"),
        "catalog_group": first("codigoGrupo"),
        "institution_code": first("codigoOrgao", "co_orgao"),
        "institution_name": first("nomeOrgao", "orgaoEntidadeRazaoSocial"),
        "material_or_service": first("materialOuServico", "in_material_servico"),
        "description_original": first(
            "descricaodetalhada",
            "descricaoDetalhadaItem",
            "descricao_item",
            "ds_detalhada",
            "descricaoItem",
            "objetoCompra",
            "objeto",
            "ds_objeto_licitacao",
        ),
        "unit_original": first(
            "unidadeMedida", "unidade", "no_unidade_medida", "nomeUnidadeFornecimento"
        ),
        "unit_symbol": first("siglaUnidadeFornecimento"),
        "capacity_unit": first("siglaUnidadeMedida"),
        "unit_capacity": first("capacidadeUnidadeFornecimento"),
        "quantity": first("quantidadeHomologada", "quantidade", "qt_material_alt"),
        "estimated_unit_price": first("valorUnitarioEstimado"),
        # Legacy valor_estimado/vr_estimado_item has ambiguous unit/total semantics: retain only original.
        "estimated_total": first(
            "valorTotal", "valorTotalEstimado", "valor_estimado_total"
        ),
        "homologated_unit_price": first("valorUnitarioHomologado"),
        "homologated_total": first("valorTotalHomologado", "valor_homologado_total"),
        "reference_unit_price": first("precoUnitario"),
        "price_type": "praticado_pesquisa_preco"
        if resource == "references"
        else (
            "homologado"
            if resource == "results"
            else "estimado"
            if resource == "items"
            else None
        ),
        "currency": "BRL",
        "supplier_id": first(
            "niFornecedor",
            "codFornecedor",
            "cnpj_fornecedor",
            "nu_cnpj_vencedor",
            "nu_cpf_vencedor",
        ),
        "supplier_name": first(
            "nomeRazaoSocialFornecedor",
            "nomeFornecedor",
            "nome_fornecedor",
            "no_fornecedor_vencedor",
        ),
        "brand": first("marca", "no_marca_material"),
        "publication_date": first(
            "dataPublicacaoPncp", "data_publicacao", "dt_publicacao"
        ),
        "result_date": first("dataResultadoPncp", "dataResultado"),
        "purchase_date": first("dataCompra"),
        "updated_at_source": first(
            "dataAtualizacaoPncp", "dt_alteracao", "dataAtualizacaoFato"
        ),
        "status_source": first(
            "situacaoCompraItemResultadoNome",
            "situacaoCompraItemNome",
            "situacaoCompraNomePncp",
            "situacao_aviso",
        ),
    }
    return r


# Lê as páginas da execução e produz tabelas Parquet com campos e origens padronizados.
def normalize(config: Config, run_id: str | None = None) -> dict[str, Any]:
    store = Store(config.output)
    run = store.db.execute(
        "SELECT id,started,finished,state,config,error FROM runs "
        + ("WHERE id=?" if run_id else "ORDER BY started DESC LIMIT 1"),
        (run_id,) if run_id else (),
    ).fetchone()
    if not run:
        raise ValueError("Nenhuma execução encontrada")
    effective = json.loads(run[4])
    start, end = effective["start"], effective["end"]
    pages = store.db.execute(
        """SELECT resource,path,url,params,fetched_at,query,page FROM run_pages
        WHERE run_id=? ORDER BY fetched_at,page""",
        (run[0],),
    ).fetchall()
    tables: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    # Mantém o índice de referências no SQLite para processar um volume maior de registros.
    store.db.execute(
        "CREATE TEMP TABLE ref_rows (key TEXT PRIMARY KEY,payload TEXT NOT NULL, original TEXT NOT NULL)"
    )
    quarantine: list[dict[str, Any]] = []
    duplicates: Counter[str] = Counter()
    warnings: Counter[str] = Counter()
    conflicts: Counter[str] = Counter()
    outside: Counter[str] = Counter()
    year_counts: Counter[str] = Counter()
    # Percorre as páginas registradas e associa cada linha aos metadados da coleta.
    for resource, path, url, params, fetched, query, page in pages:
        envelope = decode((config.output / path).read_bytes())
        rows = [envelope] if resource == "pncp" else envelope["resultado"]
        for raw in rows:
            try:
                identity = [raw.get(k) for k in KEYS[resource]]
                if any(v is None for v in identity):
                    raise ValueError("chave de origem ausente")
                key = fingerprint(identity)
                row = canonical(resource, raw)
                notes = []
                for name in NUMBERS:
                    row[name] = decimal_value(row[name])
                for name in (
                    "publication_date",
                    "result_date",
                    "purchase_date",
                    "updated_at_source",
                ):
                    row[name] = iso_date(row[name])
                # Match the actual temporal meaning of the endpoint, never a result/publication interchange.
                temporal = (
                    row["purchase_date"]
                    if resource == "references"
                    else row["publication_date"]
                )
                if (
                    resource.endswith("purchases")
                    and temporal
                    and not start <= temporal[:10] <= end
                ):
                    outside[resource] += 1
                    continue
                if resource in (
                    "items",
                    "legacy_items",
                    "direct_items",
                    "references",
                    "results",
                ):
                    for name in ("quantity", "unit_original"):
                        if row[name] is None:
                            notes.append(f"{name}_missing")
                    if row["quantity"] == 0:
                        notes.append("quantity_zero")
                if resource in ("items", "references", "results"):
                    expected_price = {
                        "items": "estimated_unit_price",
                        "references": "reference_unit_price",
                        "results": "homologated_unit_price",
                    }[resource]
                    if row[expected_price] is None:
                        notes.append(expected_price + "_missing")
                if resource == "direct_purchases" and temporal is None:
                    notes.append("publication_missing_year_filter_only")
                if resource in ("legacy_items", "direct_items"):
                    notes.append("legacy_price_semantics_unverified")
                if resource == "results":
                    # Unit is on the item, not copied onto a different resource without a join.
                    notes = [n for n in notes if n != "unit_original_missing"]
                for note in notes:
                    warnings[note] += 1
                for name, value in list(row.items()):
                    if name not in NUMBERS and value is not None:
                        row[name] = str(value)
                # Guarda a chave, o caminho bruto e os campos originais junto com o registro normalizado.
                row.update(
                    source="pncp" if resource == "pncp" else "compras.gov.br",
                    resource=resource,
                    source_key=json.dumps(identity, default=str),
                    raw_path=path,
                    source_url=url,
                    query_id=query,
                    collected_at=fetched,
                    quality_status="incomplete" if notes else "accepted",
                    quality_notes=json.dumps(notes),
                    original_fields=json.dumps(raw, ensure_ascii=False, default=str),
                    category_match=str(
                        any(
                            k in str(row["description_original"]).casefold()
                            for k in effective["keywords"]
                        )
                    )
                    if effective["keywords"]
                    else None,
                )
                if resource == "references":
                    previous_ref = store.db.execute(
                        "SELECT original,payload FROM ref_rows WHERE key=?", (key,)
                    ).fetchone()
                    if previous_ref:
                        duplicates[resource] += 1
                        if previous_ref[0] != row["original_fields"]:
                            conflicts[resource] += 1
                        row = newer_version(json.loads(previous_ref[1]), row)
                    store.db.execute(
                        "INSERT OR REPLACE INTO ref_rows VALUES (?,?,?)",
                        (key, json.dumps(row, default=str), row["original_fields"]),
                    )
                else:
                    previous = tables[resource].get(key)
                    if previous:
                        duplicates[resource] += 1
                        if previous["original_fields"] != row["original_fields"]:
                            conflicts[resource] += 1
                    tables[resource][key] = (
                        newer_version(previous, row) if previous else row
                    )
            # Guarda os registros inválidos para auditoria e continua processando a página.
            except (ValueError, InvalidOperation, TypeError) as exc:
                quarantine.append(
                    {
                        "resource": resource,
                        "raw_path": path,
                        "reason": str(exc),
                        "original": raw,
                    }
                )
    dest = config.output / "processed" / run[0]
    dest.mkdir(parents=True, exist_ok=True)
    counts = {}
    coverage: dict[str, dict[str, Any]] = {}
    applicable = {
        "items": {"quantity", "unit_original", "estimated_unit_price", "catmat", "pdm"},
        "legacy_items": {"quantity", "unit_original", "catmat"},
        "direct_items": {"quantity", "unit_original", "catmat"},
        "results": {"quantity", "homologated_unit_price"},
        "references": {
            "quantity",
            "unit_original",
            "reference_unit_price",
            "catmat",
            "pdm",
        },
        "catalog": {"catmat", "pdm"},
        "purchases": {"process_id"},
        "legacy_purchases": {"process_id"},
        "direct_purchases": {"process_id"},
        "pncp": {"process_id"},
    }

    def reference_records():
        for (payload,) in store.db.execute("SELECT payload FROM ref_rows ORDER BY key"):
            r = json.loads(payload)
            for field in NUMBERS:
                if r[field] is not None:
                    r[field] = Decimal(r[field])
            yield r

    reference_accepted = reference_incomplete = external_refs = 0
    resources = list(tables)
    if store.db.execute("SELECT count(*) FROM ref_rows").fetchone()[0]:
        resources.append("references")
    coverage_fields = (
        "quantity",
        "unit_original",
        "estimated_unit_price",
        "homologated_unit_price",
        "reference_unit_price",
        "catmat",
        "pdm",
        "process_id",
    )
    # Exporta as tabelas e contabiliza a qualidade dos campos aplicáveis a cada recurso.
    for resource in resources:
        records = (
            reference_records()
            if resource == "references"
            else iter(tables[resource].values())
        )
        writer = None
        field_counts: Counter[str] = Counter()
        count = 0
        try:
            while batch := list(islice(records, 1000)):
                if writer is None:
                    schema = pa.schema(
                        [
                            (k, pa.decimal128(38, 8) if k in NUMBERS else pa.string())
                            for k in batch[0]
                        ]
                    )
                    writer = pq.ParquetWriter(dest / f"{resource}.parquet", schema)
                writer.write_table(pa.Table.from_pylist(batch, schema=writer.schema))
                count += len(batch)
                for r in batch:
                    for field in coverage_fields:
                        field_counts[field] += r[field] is not None
                    temporal = (
                        r["publication_date"] or r["purchase_date"] or r["result_date"]
                    )
                    year_counts[
                        f"{r['source']}:{resource}:{temporal[:4] if temporal else 'unknown'}"
                    ] += 1
                    if resource == "references":
                        reference_accepted += r["quality_status"] == "accepted"
                        reference_incomplete += r["quality_status"] == "incomplete"
                        external_refs += r["uasg"] is not None and r[
                            "uasg"
                        ] != effective.get("uasg", config.uasg)
        finally:
            if writer:
                writer.close()
        counts[resource] = count
        coverage[resource] = {
            field: {"present": field_counts[field], "total": count}
            if field in applicable.get(resource, set())
            else {
                "present": None,
                "total": None,
                "reason": "Campo não aplicável a este recurso; consultar recurso relacionado quando disponível",
            }
            for field in coverage_fields
        }
    # Cruza os identificadores das compras para registrar vínculos com o PNCP.
    purchase_controls = {
        r["pncp_control"]
        for r in tables.get("purchases", {}).values()
        if r["pncp_control"]
    }
    pncp_controls = {
        r["pncp_control"] for r in tables.get("pncp", {}).values() if r["pncp_control"]
    }
    modern = list(tables.get("purchases", {}).values())
    pncp_index = {r["pncp_control"]: r for r in tables.get("pncp", {}).values()}
    links = [
        {
            "purchase_id": r["purchase_id"],
            "pncp_control": r["pncp_control"],
            "compras_raw_path": r["raw_path"],
            "pncp_raw_path": pncp_index[r["pncp_control"]]["raw_path"],
            "method": "exact_numeroControlePNCP",
        }
        for r in modern
        if r["pncp_control"] in pncp_index
    ]
    if links:
        pq.write_table(pa.Table.from_pylist(links), dest / "source_links.parquet")
    received: Counter[str] = Counter()
    for resource, path, *_ in pages:
        body = decode((config.output / path).read_bytes())
        received[resource] += 1 if resource == "pncp" else len(body["resultado"])
    report = {
        "run_id": run[0],
        "generated_at": now(),
        "started": run[1],
        "finished": run[2],
        "state": run[3],
        "effective_config": effective,
        "errors": json.loads(run[5] or "[]"),
        "counts": counts,
        "received_by_resource": dict(received),
        "source_links": len(links),
        "distinct_purchase_ids": len(
            {
                r["purchase_id"]
                for name in ("purchases", "legacy_purchases", "direct_purchases")
                for r in tables.get(name, {}).values()
                if r["purchase_id"]
            }
        ),
        "external_reference_observations": external_refs,
        "pages": len(pages),
        "query_completion": [
            {"resource": resource, "state": state, "queries": count}
            for resource, state, count in store.db.execute(
                "SELECT resource,state,count(*) FROM query_status WHERE run_id=? GROUP BY resource,state",
                (run[0],),
            )
        ],
        "endpoints": sorted({p[2] for p in pages}),
        "requests": [
            {
                "resource": p[0],
                "raw_path": p[1],
                "url": p[2],
                "parameters": json.loads(p[3]),
                "fetched_at": p[4],
                "query_id": p[5],
                "page": p[6],
            }
            for p in pages
        ],
        "records_by_year_source_resource": dict(year_counts),
        "coverage": coverage,
        "duplicates": dict(duplicates),
        "conflicting_versions": dict(conflicts),
        "version_selection": "Maior data de atualização da fonte quando comparável; empate/ausência/fuso incompatível usa última observação. Todas as versões brutas preservadas.",
        "out_of_period_processed_exclusions": dict(outside),
        "rejected": len(quarantine),
        "warnings": dict(warnings),
        "incomplete": reference_incomplete
        + sum(
            r["quality_status"] == "incomplete"
            for table in tables.values()
            for r in table.values()
        ),
        "accepted": reference_accepted
        + sum(
            r["quality_status"] == "accepted"
            for table in tables.values()
            for r in table.values()
        ),
        "purchases_without_pncp_match": len(purchase_controls - pncp_controls)
        if modern
        else None,
        "pncp_without_purchase_match": len(pncp_controls - purchase_controls)
        if pncp_controls
        else None,
        "financial": {
            "state": "not_collected",
            "reason": "Integração autenticada e vínculo financeiro ainda não validados",
        },
        "limitations": [
            "Execução sample é parcial; uma execução target_complete ainda não inclui referências.",
            "PNCP desabilitado: reutilizadas somente respostas em cache; chamadas suspensas após HTTP 429."
            if not effective.get("pncp_enabled", True)
            else "PNCP consultado conforme disponibilidade.",
            "Marca/modelo, especificações estruturadas e pagamentos não disponíveis uniformemente.",
            "Preço legado ambíguo preservado no original_fields e bruto, sem inferência unitária.",
            "Referências são candidatas por CATMAT/esfera federal, não equivalência comprovada.",
            "Timestamps sem offset preservam timezone desconhecido.",
            "Paginação sem snapshot do servidor pode mudar durante coleta; --refresh cria versões.",
            "Categorias da fonte podem estar incorretas; não usadas para excluir ingestão.",
            "Resultados podem estar cancelados: status_source e original_fields devem ser consultados.",
        ],
    }
    report_dir = config.output / "reports"
    report_dir.mkdir(exist_ok=True)
    (report_dir / f"{run[0]}.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2)
    )
    (report_dir / f"{run[0]}-quarantine.json").write_text(
        json.dumps(quarantine, ensure_ascii=False, indent=2, default=str)
    )
    store.db.close()
    return report
