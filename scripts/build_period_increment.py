"""Integra 2022 e 2026 aos preços da UFC, usando os arquivos oficiais locais."""

import argparse
import json
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from itertools import chain
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as csv
import pyarrow.parquet as pq

from public_spending.analysis.consolidation import FIELDS, verify_consolidation
from public_spending.analysis.disparities import (
    as_table,
    compare_universities,
    compare_years,
)
from public_spending.analysis.exploration import usable_description
from public_spending.analysis.mart import export_csv, observation_record
from public_spending.analysis.rules import search_text
from public_spending.analysis.snapshots import verified_artifact
from public_spending.analysis.tables import digest, identifier, write_rows
from public_spending.analysis.triage import verify_files

UASG = "153045"
ORGAO = "26233"
NEW_YEARS = {"2022", "2026"}
ARCHIVE_BASE = "https://repositorio.dados.gov.br/seges/comprasgov"
PRICE_FIELDS = (
    *FIELDS,
    "uf",
    "result_sequence",
    "source_kind",
    "source_csv_record",
    "item_csv_record",
    "purchase_csv_record",
    "purchase_raw_path",
)
PURCHASE_COLUMNS = (
    "id_compra",
    "unidade_orgao_codigo_unidade",
    "orgao_entidade_cnpj",
    "orgao_entidade_razao_social",
    "orgao_entidade_esfera_id",
    "unidade_orgao_nome_unidade",
    "unidade_orgao_uf_sigla",
    "data_publicacao_pncp",
    "contratacao_excluida",
    "data_atualizacao_pncp",
)
ITEM_COLUMNS = (
    "id_compra",
    "id_compra_item",
    "unidade_orgao_codigo_unidade",
    "cod_item_catalogo",
    "material_ou_servico",
    "codigo_classe",
    "codigo_grupo",
    "codigo_pdm",
    "descricao_detalhada",
    "descricao_resumida",
    "unidade_medida",
    "situacao_compra_item_nome",
    "data_atualizacao_pncp",
)
RESULT_COLUMNS = (
    "id_compra",
    "id_compra_item",
    "unidade_orgao_codigo_unidade",
    "unidade_orgao_uf_sigla",
    "orgao_entidade_cnpj",
    "ni_fornecedor",
    "sequencial_resultado",
    "situacao_compra_item_resultado_id",
    "situacao_compra_item_resultado_nome",
    "data_resultado_pncp",
    "data_cancelamento_pncp",
    "motivo_cancelamento",
    "valor_unitario_homologado",
    "quantidade_homologada",
    "moeda_estrangeira_id",
)
RESEARCH_COLUMNS = (
    "id_compra",
    "id_compra_item",
    "codigo_item_catalogo",
    "ni_fornecedor",
    "data_compra",
    "preco_unitario",
    "quantidade",
    "descricao_detalhada_item",
    "descricao_item",
    "marca",
    "sigla_unidade_fornecimento",
    "nome_unidade_fornecimento",
    "capacidade_unidade_fornecimento",
    "sigla_unidade_medida",
    "codigo_uasg",
    "codigo_orgao",
    "nome_orgao",
    "nome_uasg",
    "estado",
    "esfera",
    "codigo_classe",
    "codigo_grupo",
    "codigo_pdm",
)


def decimal(value) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        parsed = Decimal(value)
    except InvalidOperation:
        return None
    return parsed if parsed.is_finite() else None


def in_scope(value: str | None, end: str) -> bool:
    try:
        return bool(
            value
            and value[:4] in NEW_YEARS
            and date.fromisoformat(value[:10]).isoformat() <= end
        )
    except ValueError:
        return False


def university(label: str | None, unit_name: str | None) -> bool:
    unit = search_text(unit_name)
    org = search_text(label)
    return "UNIVERSIDADE" in org.split() and not any(
        word in org or word in unit
        for word in ("HOSPITAL", "EBSERH", "SERVICOS HOSPITALARES")
    )


# Percorre os dados do arquivo com projeção de colunas e filtro para reduzir a leitura.
def scan(path: Path, columns: tuple[str, ...], select):
    """Filtra por lotes e mantém o ordinal do registro no CSV, sem o cabeçalho."""
    with ZipFile(path) as archive:
        members = [item for item in archive.namelist() if item.endswith(".csv")]
        if len(members) != 1:
            raise ValueError(f"CSV único esperado em {path}")
        with archive.open(members[0]) as stream:
            reader = csv.open_csv(
                stream,
                read_options=csv.ReadOptions(block_size=4 * 1024 * 1024),
                parse_options=csv.ParseOptions(delimiter=";", newlines_in_values=True),
                convert_options=csv.ConvertOptions(
                    include_columns=list(columns),
                    column_types={name: pa.string() for name in columns},
                    strings_can_be_null=True,
                ),
            )
            offset = 1
            for batch in reader:
                table = pa.Table.from_batches([batch])
                mask = select(table)
                numbers = pc.indices_nonzero(mask)
                for index, row in zip(
                    numbers.to_pylist(), table.take(numbers).to_pylist(), strict=True
                ):
                    yield offset + index, row
                offset += table.num_rows


def equal(column, value):
    return pc.fill_null(pc.equal(column, value), False)


def listed(column, values):
    return pc.is_in(column, value_set=pa.array(sorted(values), type=pa.string()))


def present_year(column):
    return listed(pc.utf8_slice_codeunits(column, start=0, stop=4), NEW_YEARS)


def local_path(path: Path) -> str:
    return str(path.resolve())


def archive_url(path: Path) -> str:
    _, year, month = path.name.removesuffix(".csv.zip").rsplit("_", 2)
    dataset = "pesquisa_precos" if path.name.startswith("material_") else "pncp"
    return f"{ARCHIVE_BASE}/{dataset}/{year}/{month}/{path.name}"


# Indexa registros por identidade, priorizando a versão mais recente segundo os campos da fonte.
def latest(rows, key_fields: tuple[str, ...]) -> dict:
    records: dict[tuple, tuple[int, dict]] = {}
    conflicts = set()
    for number, row in rows:
        key = tuple(row[k] for k in key_fields)
        if not all(key):
            continue
        if key not in records or (row["data_atualizacao_pncp"] or "") > (
            records[key][1]["data_atualizacao_pncp"] or ""
        ):
            records[key] = (number, row)
            conflicts.discard(key)
        elif (row["data_atualizacao_pncp"] or "") == (
            records[key][1]["data_atualizacao_pncp"] or ""
        ) and row != records[key][1]:
            conflicts.add(key)
    for key in conflicts:
        del records[key]
    return records


# Cruza compras, itens e resultados dos arquivos oficiais para recuperar registros no escopo.
def official_rows(directory: Path, target_codes: set[str]):
    """Junção por compra, item, órgão e UASG, dentro da partição de publicação."""
    for purchases_path in sorted(directory.glob("compra_[0-9]*.csv.zip")):
        suffix = purchases_path.name.removeprefix("compra_")
        items_path = directory / f"compra_item_{suffix}"
        results_path = directory / f"item_resultado_{suffix}"
        if not items_path.is_file() or not results_path.is_file():
            raise ValueError(f"Partição PNCP incompleta: {suffix}")
        candidates = scan(
            purchases_path,
            PURCHASE_COLUMNS,
            lambda t: pc.or_(
                equal(t["unidade_orgao_codigo_unidade"], UASG),
                equal(t["orgao_entidade_esfera_id"], "F"),
            ),
        )
        purchases = latest(
            (
                (number, row)
                for number, row in candidates
                if (
                    row["unidade_orgao_codigo_unidade"] == UASG
                    or university(
                        row["orgao_entidade_razao_social"],
                        row["unidade_orgao_nome_unidade"],
                    )
                )
                and search_text(row["contratacao_excluida"]) not in ("S", "1", "TRUE")
            ),
            ("id_compra", "unidade_orgao_codigo_unidade"),
        )
        purchase_ids = {key[0] for key in purchases}
        candidate_items = scan(
            items_path,
            ITEM_COLUMNS,
            lambda t: pc.and_(
                pc.and_(
                    equal(t["material_ou_servico"], "M"),
                    listed(t["id_compra"], purchase_ids),
                ),
                pc.or_(
                    equal(t["unidade_orgao_codigo_unidade"], UASG),
                    listed(t["cod_item_catalogo"], target_codes),
                ),
            ),
        )
        items = latest(
            ((n, row) for n, row in candidate_items if row["cod_item_catalogo"]),
            ("id_compra", "id_compra_item", "unidade_orgao_codigo_unidade"),
        )
        for line, result in scan(
            results_path,
            RESULT_COLUMNS,
            lambda t: pc.and_(
                pc.and_(
                    equal(t["situacao_compra_item_resultado_id"], "1"),
                    present_year(t["data_resultado_pncp"]),
                ),
                listed(t["id_compra_item"], {key[1] for key in items}),
            ),
        ):
            pid, iid, uasg = (
                result[key]
                for key in (
                    "id_compra",
                    "id_compra_item",
                    "unidade_orgao_codigo_unidade",
                )
            )
            if (pid, iid, uasg) not in items or (pid, uasg) not in purchases:
                continue
            item_line, item = items[(pid, iid, uasg)]
            purchase_line, purchase = purchases[(pid, uasg)]
            if result["orgao_entidade_cnpj"] != purchase["orgao_entidade_cnpj"]:
                continue
            yield {
                "item_id": iid,
                "purchase_id": pid,
                "uasg": uasg,
                "institution_code": purchase["orgao_entidade_cnpj"],
                "institution_name": purchase["orgao_entidade_razao_social"],
                "uf": result["unidade_orgao_uf_sigla"]
                or purchase["unidade_orgao_uf_sigla"],
                "catmat": item["cod_item_catalogo"],
                "pdm": item["codigo_pdm"],
                "catalog_class": item["codigo_classe"],
                "catalog_group": item["codigo_grupo"],
                "description_original": item["descricao_detalhada"]
                or item["descricao_resumida"],
                "unit_original": item["unidade_medida"],
                "quantity": decimal(result["quantidade_homologada"]),
                "observed_unit_price": decimal(result["valor_unitario_homologado"]),
                "result_date": result["data_resultado_pncp"],
                "publication_date": purchase["data_publicacao_pncp"],
                "supplier_id": result["ni_fornecedor"],
                "result_sequence": result["sequencial_resultado"],
                "status_source": result["situacao_compra_item_resultado_nome"],
                "original_fields": json.dumps(
                    {
                        "situacaoCompraItemResultadoId": result[
                            "situacao_compra_item_resultado_id"
                        ],
                        "dataCancelamentoPncp": result["data_cancelamento_pncp"],
                        "motivoCancelamento": result["motivo_cancelamento"],
                        "moedaEstrangeiraId": result["moeda_estrangeira_id"],
                    }
                ),
                "price_type": "homologado",
                "currency": "BRL",
                "material_or_service": "M",
                "source_kind": "pncp_monthly",
                "price_raw_path": local_path(results_path),
                "item_raw_path": local_path(items_path),
                "purchase_raw_path": local_path(purchases_path),
                "source_url": archive_url(results_path),
                "source_csv_record": line,
                "item_csv_record": item_line,
                "purchase_csv_record": purchase_line,
            }
        print(f"PNCP {suffix.removesuffix('.csv.zip')} processado", flush=True)


# Seleciona as observações que vêm dos arquivos de pesquisa de preços.
def research_rows(directory: Path, target_codes: set[str]):
    for path in sorted(directory.glob("material_*.csv.zip")):
        for line, row in scan(
            path,
            RESEARCH_COLUMNS,
            lambda t: pc.and_(
                equal(t["esfera"], "F"),
                pc.or_(
                    equal(t["codigo_uasg"], UASG),
                    listed(t["codigo_item_catalogo"], target_codes),
                ),
            ),
        ):
            if row["codigo_uasg"] != UASG and not university(
                row["nome_orgao"], row["nome_uasg"]
            ):
                continue
            yield {
                "item_id": row["id_compra_item"],
                "purchase_id": row["id_compra"],
                "uasg": row["codigo_uasg"],
                "institution_code": row["codigo_orgao"],
                "institution_name": row["nome_orgao"],
                "uf": row["estado"],
                "catmat": row["codigo_item_catalogo"],
                "pdm": row["codigo_pdm"],
                "catalog_class": row["codigo_classe"],
                "catalog_group": row["codigo_grupo"],
                "description_original": row["descricao_detalhada_item"]
                or row["descricao_item"],
                "brand_original": row["marca"],
                "unit_original": row["nome_unidade_fornecimento"],
                "structured_unit_name": row["nome_unidade_fornecimento"],
                "structured_unit_symbol": row["sigla_unidade_fornecimento"],
                "structured_unit_capacity": decimal(
                    row["capacidade_unidade_fornecimento"]
                ),
                "structured_capacity_unit": row["sigla_unidade_medida"],
                "unit_reference_raw_path": local_path(path),
                "quantity": decimal(row["quantidade"]),
                "observed_unit_price": decimal(row["preco_unitario"]),
                "result_date": row["data_compra"],
                "supplier_id": row["ni_fornecedor"],
                "price_type": "praticado_pesquisa_preco",
                "currency": "BRL",
                "material_or_service": "M",
                "source_kind": "pesquisa_monthly",
                "price_raw_path": local_path(path),
                "item_raw_path": local_path(path),
                "source_url": archive_url(path),
                "source_csv_record": line,
            }
        print(f"Pesquisa {path.name} processada", flush=True)


# Reaproveita as observações disponíveis na coleta local.
def api_rows(acquisition: Path, run: str):
    processed = acquisition / "processed" / run
    items = {
        (r["purchase_id"], r["item_id"]): r
        for r in pq.read_table(processed / "items.parquet").to_pylist()
    }
    purchases = {
        r["purchase_id"]: r["publication_date"]
        for r in pq.read_table(processed / "purchases.parquet").to_pylist()
    }
    for result in pq.read_table(processed / "results.parquet").to_pylist():
        item = items.get((result["purchase_id"], result["item_id"]))
        if not item or item["material_or_service"] != "M" or not item["catmat"]:
            continue
        original = json.loads(result["original_fields"])
        yield {
            **item,
            "supplier_id": result["supplier_id"],
            "result_sequence": str(original.get("sequencialResultado")),
            "original_fields": result["original_fields"],
            "observed_unit_price": result["homologated_unit_price"],
            "quantity": result["quantity"],
            "result_date": result["result_date"],
            "publication_date": purchases.get(result["purchase_id"]),
            "status_source": result["status_source"],
            "price_type": "homologado",
            "source_kind": "compras_api",
            "uf": original.get("unidadeOrgaoUfSigla"),
            "item_raw_path": local_path(acquisition / item["raw_path"]),
            "price_raw_path": local_path(acquisition / result["raw_path"]),
            "source_url": result["source_url"],
            "source_key": result["source_key"],
        }


# Converte cada candidato para o formato usado na comparação com a base existente.
def normalized(row: dict, end: str) -> dict:
    # O formato de alvo normaliza ambos os conceitos. O papel final permanece explícito.
    record = observation_record(
        {**row, "result_in_period": in_scope(row["result_date"], end)},
        "target",
        "2022-01-01",
        end,
        UASG,
        ORGAO,
    )
    if not row.get("source_key"):
        record["source_key"] = json.dumps(row_key(row), ensure_ascii=False)
    if row["uasg"] != UASG:
        record.update(
            role="reference",
            scope="other_university_candidate",
            institution_criterion="federal_university_name_in_source",
            institution_name=row["institution_name"],
            institution_code=row["institution_code"],
            uasg=row["uasg"],
        )
    if not row.get("supplier_id"):
        record["reasons"].append("supplier_missing")
    if row["uasg"] != UASG and not row.get("institution_code"):
        record["reasons"].append("institution_identity_missing")
    record["eligible"] = not record["reasons"]
    record["comparison_eligible"] = record["eligible"] and usable_description(
        record["description_original"]
    )
    record["documentary_status"] = ["not_reviewed"]
    record["comparison_exclusion_reasons"] = record["reasons"]
    record["quality_flags"] = ["documentary_equivalence_unverified"]
    record["policy_version"] = "period-increment-v1"
    return record


# Compõe a chave de identidade usada na seleção de observações novas.
def row_key(row: dict) -> tuple:
    return (
        row["price_type"],
        row["purchase_id"],
        row["item_id"],
        row.get("supplier_id"),
        row.get("result_sequence"),
    )


# Representa os valores e campos relacionados ao preço para comparar versões do mesmo evento.
def fingerprint_prices(row: dict) -> tuple:
    return tuple(
        row.get(key)
        for key in (
            "catmat",
            "result_date",
            "observed_unit_price",
            "quantity",
            "unit_original",
            "description_original",
            "currency",
        )
    )


# Analisa registros do recorte ampliado e separa as observações aproveitáveis das pendências.
def select_new(rows, end: str) -> tuple[list[dict], list[dict]]:
    by_identity: dict[tuple, dict] = {}
    conflicts: set[tuple] = set()
    for row in rows:
        if not in_scope(row["result_date"], end):
            continue
        key = row_key(row)
        value = normalized(row, end)
        value["observation_id"] = identifier("period_increment", *key)
        if key in by_identity:
            previous = by_identity[key]
            # A decisão da API prevalece sobre o arquivo mensal, inclusive cancelamentos.
            if previous["source_kind"] == row["source_kind"] and (
                fingerprint_prices(previous) != fingerprint_prices(value)
                or previous["reasons"] != value["reasons"]
            ):
                conflicts.add(key)
        else:
            by_identity[key] = value
    for key in conflicts:
        row = by_identity[key]
        notes = ["conflicting_duplicate_observation"]
        row.update(
            eligible=False,
            comparison_eligible=False,
            reasons=notes,
            comparison_exclusion_reasons=notes,
        )
    return (
        [row for row in by_identity.values() if row["eligible"]],
        [
            row
            for row in by_identity.values()
            if not row["eligible"] and row["role"] == "target"
        ],
    )


# Confere se os arquivos necessários para o recorte escolhido estão disponíveis.
def check_archives(directory: Path, end: str) -> list[Path]:
    archives = sorted(directory.glob("*.csv.zip"))
    available = {path.name for path in archives}
    for year, months in ((2022, 12), (2026, int(end[5:7]))):
        for month in range(1, months + 1):
            for kind in ("compra", "compra_item", "item_resultado", "material"):
                name = f"{kind}_{year}_{month:02d}.csv.zip"
                if name not in available:
                    raise ValueError(f"Arquivo oficial ausente: {name}")
    return archives


def write_observations(path: Path, data: list[dict]) -> None:
    write_rows(path, data, PRICE_FIELDS)
    if not path.name.startswith("new_references"):
        export_csv(path)


# Integra arquivos e coleta local, preserva o vínculo com a base original e registra a
# ampliação.
def build(
    acquisition: Path, run: str, consolidated: Path, disparities: Path, output: Path
) -> dict:
    acquisition, consolidated, disparities, output = (
        path.resolve() for path in (acquisition, consolidated, disparities, output)
    )
    if any(
        path == output or path in output.parents
        for path in (acquisition, consolidated, disparities)
    ):
        raise ValueError("A saída deve ficar fora dos snapshots de entrada")
    verify_consolidation(consolidated)
    old_manifest = verified_artifact(disparities, "disparity_manifest.json")
    old_consolidation = consolidated / "consolidation_manifest.json"
    old_meta = json.loads(old_consolidation.read_text())
    old_analysis_path = Path(old_meta["analysis_directory"]) / "analysis_manifest.json"
    old_source = Path(json.loads(old_analysis_path.read_text())["source_directory"])
    if old_manifest["inputs_sha256"].get(str(old_consolidation)) != digest(
        old_consolidation
    ):
        raise ValueError("Comparações anteriores pertencem a outra consolidação")
    if old_manifest["state"] != "complete" or not old_manifest["inputs_unchanged"]:
        raise ValueError("O snapshot de disparidades anterior está incompleto")
    report_path = acquisition / "reports" / f"{run}.json"
    integrity_path = report_path.with_name(f"{run}-integrity.json")
    report = json.loads(report_path.read_text())
    integrity = json.loads(integrity_path.read_text())
    parameters = report["effective_config"]
    end = parameters["end"]
    if (
        report["state"] != "target_complete"
        or report["errors"]
        or parameters["uasg"] != UASG
        or parameters["orgao"] != ORGAO
        or parameters["start"] != "2022-01-01"
        or end[:4] != "2026"
    ):
        raise ValueError(
            "Coleta da UFC incompleta ou com recorte diferente de 2022–2026"
        )
    if integrity.get("status") != "verified" or integrity.get("run_id") != run:
        raise ValueError(
            "Verifique a coleta da UFC com verify_collection.py --target-only"
        )
    directory = acquisition / "archives"
    archives = check_archives(directory, end)
    processed = acquisition / "processed" / run
    inputs = {
        str(path): digest(path)
        for path in (
            *archives,
            report_path,
            integrity_path,
            *(processed / f"{n}.parquet" for n in ("items", "purchases", "results")),
            old_consolidation,
            old_analysis_path,
            consolidated / "analysis_observations.parquet",
            disparities / "disparity_manifest.json",
            disparities / "university_disparities.parquet",
            disparities / "comparison_membership.parquet",
            Path(__file__).resolve(),
        )
    }
    for request in report["requests"]:
        path = acquisition / request["raw_path"]
        inputs[str(path)] = path.stem.split("-", 1)[1]
    verify_files(inputs)

    # Reúne as observações da UFC disponíveis para descobrir quais códigos CATMAT devem ser
    # buscados também como referência.
    api = [r for r in api_rows(acquisition, run) if in_scope(r["result_date"], end)]
    research_targets = [
        r for r in research_rows(directory, set()) if in_scope(r["result_date"], end)
    ]
    target_codes = {r["catmat"] for r in chain(api, research_targets) if r["catmat"]}
    all_new, exclusions = select_new(
        chain(
            api,
            official_rows(directory, target_codes),
            research_rows(directory, target_codes),
        ),
        end,
    )
    new_targets = [r for r in all_new if r["role"] == "target"]
    references = [r for r in all_new if r["role"] == "reference"]
    old_targets = pq.read_table(
        consolidated / "analysis_observations.parquet",
        filters=[("role", "=", "target")],
    ).to_pylist()
    for row in old_targets:
        for field in ("item_raw_path", "price_raw_path", "unit_reference_raw_path"):
            if row[field]:
                row[field] = str(old_source / row[field])
        row["source_kind"] = "prior_consolidation"
    targets = [*old_targets, *new_targets]
    # Mantém as comparações externas publicadas e calcula as externas apenas para os novos
    # alvos.
    old_external = pq.read_table(
        disparities / "university_disparities.parquet"
    ).to_pylist()
    new_external, new_members = compare_universities(
        [r for r in new_targets if r["comparison_eligible"]],
        [r for r in references if r["comparison_eligible"]],
    )
    # Refaz o histórico anual com a base anterior e as observações do período ampliado.
    historic, historic_members = compare_years(
        [
            r
            for r in targets
            if r["comparison_eligible"]
            and usable_description(r["description_original"])
        ]
    )
    old_members = pq.read_table(
        disparities / "comparison_membership.parquet",
        filters=[("role", "=", "reference")],
    ).to_pylist()
    memberships = [*old_members, *new_members, *historic_members]
    comparison_ids = {
        r["comparison_id"] for r in chain(old_external, new_external, historic)
    }
    if any(r["comparison_id"] not in comparison_ids for r in memberships):
        raise ValueError("Membro sem comparação")
    verify_files(inputs)
    dest = output / uuid4().hex
    dest.mkdir(parents=True)
    write_observations(dest / "target_observations.parquet", targets)
    write_observations(dest / "new_references.parquet", references)
    write_observations(dest / "new_target_exclusions.parquet", exclusions)
    for name, data in (
        ("university_disparities", old_external + new_external),
        ("historical_disparities", historic),
        ("comparison_membership", memberships),
    ):
        as_table(dest / f"{name}.parquet", data)
    summary = {
        "period": ["2022-01-01", end],
        "acquisition_run": run,
        "target_observations": len(targets),
        "target_by_year": dict(
            sorted(Counter(r["analysis_year"] for r in targets).items())
        ),
        "new_target_events": {
            year: dict(
                Counter(
                    r["price_type"] for r in new_targets if r["analysis_year"] == year
                )
            )
            for year in sorted(NEW_YEARS)
        },
        "new_target_items": {
            year: len({r["item_id"] for r in new_targets if r["analysis_year"] == year})
            for year in sorted(NEW_YEARS)
        },
        "new_target_exclusions": len(exclusions),
        "new_reference_events": {
            year: dict(
                Counter(
                    r["price_type"] for r in references if r["analysis_year"] == year
                )
            )
            for year in sorted(NEW_YEARS)
        },
        "new_comparisons": {
            year: dict(
                Counter(
                    r["price_type"] for r in new_external if r["analysis_year"] == year
                )
            )
            for year in sorted(NEW_YEARS)
        },
        "university_comparisons_total": len(old_external) + len(new_external),
        "historical_comparisons_total": len(historic),
        "archives_verified": len(archives),
        "acquisition_counts": report["counts"],
        "acquisition_checks": integrity["checks"],
    }
    (dest / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    )
    manifest = {
        "state": "complete",
        "summary": summary,
        "inputs_sha256": inputs,
        "prior_reference_directory": str(disparities),
        "publication_archives": sorted(
            {
                p.name.removesuffix(".csv.zip").rsplit("_", 2)[-2]
                for p in archives
                if p.name.startswith("compra_")
            }
        ),
        "outputs_sha256": {
            path.name: digest(path) for path in dest.iterdir() if path.is_file()
        },
    }
    (dest / "period_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    return {"directory": str(dest), **summary}


# Verifica os arquivos e as contagens registrados no manifesto do incremento.
def verify(directory: Path) -> dict:
    manifest = verified_artifact(directory, "period_manifest.json")
    verify_files(manifest["inputs_sha256"])
    summary = manifest["summary"]
    actual = {
        name: pq.ParquetFile(directory / f"{name}.parquet").metadata.num_rows
        for name in (
            "target_observations",
            "university_disparities",
            "historical_disparities",
        )
    }
    if actual != {
        "target_observations": summary["target_observations"],
        "university_disparities": summary["university_comparisons_total"],
        "historical_disparities": summary["historical_comparisons_total"],
    }:
        raise ValueError("Contagens do snapshot ampliado divergentes")
    return {
        "status": "verified",
        "inputs_verified": len(manifest["inputs_sha256"]),
        **summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquisition", type=Path)
    parser.add_argument("--run-id")
    parser.add_argument("--consolidated", type=Path)
    parser.add_argument("--disparities", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/period-increment"))
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.verify:
        result = verify(args.verify)
    else:
        if not all(
            (args.acquisition, args.run_id, args.consolidated, args.disparities)
        ):
            parser.error(
                "O build exige --acquisition, --run-id, --consolidated e --disparities"
            )
        result = build(
            args.acquisition,
            args.run_id,
            args.consolidated,
            args.disparities,
            args.output,
        )
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
