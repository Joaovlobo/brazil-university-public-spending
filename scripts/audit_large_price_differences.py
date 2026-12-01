"""Rastreia diferenças acima de 100% do painel até os registros oficiais arquivados."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from hashlib import file_digest, sha256
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

import pyarrow.parquet as pq

from public_spending.analysis.disparities import history_key, median, percent
from public_spending.analysis.exploration import product_key
from public_spending.analysis.rules import unit

VIEWS = ("external", "history")
LIMIT = Decimal(100)


# Localiza o arquivo bruto associado à observação.
def source_path(row, field):
    return Path(row.get("source_raw_root") or ".") / row[field]


# Lê os registros brutos para a conferência dos campos originais.
def source_records(rows):
    locations = defaultdict(set)
    for row in rows.values():
        for field, ordinal in (
            ("price_raw_path", "source_csv_record"),
            ("item_raw_path", "item_csv_record"),
        ):
            if row[field]:
                locations[source_path(row, field)].add(row.get(ordinal))

    records = {}
    hashes = {}
    for path, ordinals in sorted(locations.items()):
        with path.open("rb") as stream:
            hashes[path] = file_digest(stream, "sha256").hexdigest()
        if path.suffix == ".json":
            advertised_hash = path.stem.rsplit("-", 1)[-1]
            if len(advertised_hash) == 64 and hashes[path] != advertised_hash:
                raise ValueError(f"Hash divergente no arquivo bruto {path}")
            records[path] = json.loads(path.read_text(), parse_float=Decimal)[
                "resultado"
            ]
            continue
        with ZipFile(path) as archive:
            (entry,) = (name for name in archive.namelist() if name.endswith(".csv"))
            pending = {int(number) for number in ordinals if number}
            with archive.open(entry) as stream:
                reader = csv.DictReader(
                    TextIOWrapper(stream, encoding="utf-8-sig"), delimiter=";"
                )
                records[path] = {}
                for number, raw in enumerate(reader, start=1):
                    if number in pending:
                        records[path][number] = raw
                        pending.remove(number)
                        if not pending:
                            break
    return records, hashes


# Extrai os identificadores usados para encontrar o registro no JSON de origem.
def json_identity(raw, row):
    return (
        str(raw.get("idCompra")) == row["purchase_id"]
        and str(raw.get("idCompraItem")) == row["item_id"]
        and str(raw.get("unidadeOrgaoCodigoUnidade")) == row["uasg"]
    )


def json_result(records, row):
    key = json.loads(row["source_key"])
    sequence = key[2] if row.get("source_raw_root") else key[1]
    matches = [
        raw
        for raw in records
        if json_identity(raw, row)
        and str(raw.get("niFornecedor")) == row["supplier_id"]
        and str(raw.get("sequencialResultado")) == str(sequence)
    ]
    if not matches or any(raw != matches[0] for raw in matches):
        raise ValueError(
            f"Resultado bruto ausente ou ambíguo em {row['observation_id']}"
        )
    return matches[0]


def source_fields(row, records):
    price_path = source_path(row, "price_raw_path")
    item_path = source_path(row, "item_raw_path")
    if price_path.suffix == ".json":
        result = json_result(records[price_path], row)
        items = [raw for raw in records[item_path] if json_identity(raw, row)]
        fields = (
            "codItemCatalogo",
            "unidadeMedida",
            "descricaodetalhada",
            "descricaoResumida",
            "valorUnitarioEstimado",
        )
        if (
            not items
            or len({tuple(item.get(key) for key in fields) for item in items}) != 1
        ):
            raise ValueError(
                f"Item bruto ausente ou ambíguo em {row['observation_id']}"
            )
        item = items[0]
        return {
            "purchase_id": str(result["idCompra"]),
            "item_id": str(result["idCompraItem"]),
            "uasg": str(result["unidadeOrgaoCodigoUnidade"]),
            "supplier_id": str(result["niFornecedor"]),
            "catmat": str(item["codItemCatalogo"]),
            "price_original": Decimal(result["valorUnitarioHomologado"]),
            "quantity": Decimal(result["quantidadeHomologada"]),
            "unit_original": item["unidadeMedida"],
            "description_original": item.get("descricaodetalhada")
            or item.get("descricaoResumida"),
            "date": result["dataResultadoPncp"],
            "source_total": result.get("valorTotalHomologado"),
            "source_estimate": item.get("valorUnitarioEstimado"),
            "result_status": str(result["situacaoCompraItemResultadoId"]),
            "brand": None,
        }
    result = records[price_path][int(row["source_csv_record"])]
    if row["price_type"] == "praticado_pesquisa_preco":
        return {
            "purchase_id": result["id_compra"],
            "item_id": result["id_compra_item"],
            "uasg": result["codigo_uasg"],
            "supplier_id": result["ni_fornecedor"],
            "catmat": result["codigo_item_catalogo"],
            "price_original": Decimal(result["preco_unitario"]),
            "quantity": Decimal(result["quantidade"]),
            "unit_original": result["nome_unidade_fornecimento"],
            "description_original": result["descricao_detalhada_item"]
            or result["descricao_item"],
            "date": result["data_compra"],
            "brand": result["marca"],
            "structured_unit_name": result["nome_unidade_fornecimento"],
            "structured_unit_capacity": (
                Decimal(result["capacidade_unidade_fornecimento"])
                if result["capacidade_unidade_fornecimento"]
                else None
            ),
            "structured_capacity_unit": result["sigla_unidade_medida"],
        }
    item = records[item_path][int(row["item_csv_record"])]
    for field in ("id_compra", "id_compra_item", "unidade_orgao_codigo_unidade"):
        if result[field] != item[field]:
            raise ValueError(
                f"Vínculo item/resultado divergente em {row['observation_id']}"
            )
    if result["sequencial_resultado"] != row["result_sequence"]:
        raise ValueError(
            f"Sequência de resultado divergente em {row['observation_id']}"
        )
    return {
        "purchase_id": result["id_compra"],
        "item_id": result["id_compra_item"],
        "uasg": result["unidade_orgao_codigo_unidade"],
        "supplier_id": result["ni_fornecedor"],
        "catmat": item["cod_item_catalogo"],
        "price_original": Decimal(result["valor_unitario_homologado"]),
        "quantity": Decimal(result["quantidade_homologada"]),
        "unit_original": item["unidade_medida"],
        "description_original": item["descricao_detalhada"]
        or item["descricao_resumida"],
        "date": result["data_resultado_pncp"],
        "source_total": result.get("valor_total_homologado"),
        "source_estimate": item.get("valor_unitario_estimado"),
        "result_status": result["situacao_compra_item_resultado_id"],
        "brand": None,
    }


# Reconstitui a observação a partir da origem para conferir o preço exibido.
def audit_observation(row, records, hashes):
    price_path = source_path(row, "price_raw_path")
    item_path = source_path(row, "item_raw_path")
    result = {
        "observation_id": row["observation_id"],
        "purchase_id": row["purchase_id"],
        "item_id": row["item_id"],
        "uasg": row["uasg"],
        "institution": row["institution_name"],
        "catmat": row["catmat"],
        "price_type": row["price_type"],
        "analysis_year": row["analysis_year"],
        "source_url": row["source_url"],
        "source_key": row["source_key"],
        "price_file": str(
            price_path.relative_to(Path.cwd())
            if price_path.is_absolute()
            else price_path
        ),
        "price_sha256": hashes[price_path],
        "price_record": row.get("source_csv_record"),
        "item_file": str(
            item_path.relative_to(Path.cwd()) if item_path.is_absolute() else item_path
        ),
        "item_sha256": hashes[item_path],
        "item_record": row.get("item_csv_record") or row.get("source_csv_record"),
    }
    raw = source_fields(row, records)
    fields = (
        "purchase_id",
        "item_id",
        "uasg",
        "supplier_id",
        "catmat",
        "price_original",
        "quantity",
        "unit_original",
        "description_original",
    )
    differences = [
        field
        for field in fields
        if raw[field] != row[field]
        and not (
            field in ("unit_original", "description_original")
            and (raw[field] or "").strip() == (row[field] or "").strip()
        )
    ]
    if raw["date"][:10] != row["price_date"][:10]:
        differences.append("price_date")
    if raw["date"][:4] != row["analysis_year"]:
        differences.append("analysis_year")
    if (
        row["price_type"] == "praticado_pesquisa_preco"
        and (raw["brand"] or None) != row["brand_original"]
    ):
        differences.append("brand")
    normalized = unit(raw)
    factor = normalized["factor"]
    if factor != Decimal(row["conversion_factor"]):
        differences.append("conversion_factor")
    if factor is not None:
        for field, recalculated in (
            ("price_normalized_exact", raw["price_original"] / factor),
            ("quantity_normalized_exact", raw["quantity"] * factor),
        ):
            if recalculated != Decimal(row[field]):
                differences.append(field)
    # Registra divergências internas da fonte separadamente das diferenças em relação à análise.
    source_total = raw.get("source_total")
    flags = []
    if (
        source_total not in (None, "")
        and Decimal(source_total) != raw["price_original"] * raw["quantity"]
    ):
        flags.append("total_fonte_diverge_de_preco_vezes_quantidade")
    if raw.get("result_status", "1") != "1":
        flags.append("resultado_fonte_fora_da_situacao_informado")
    return {
        **result,
        **{
            k: raw.get(k)
            for k in (
                "price_original",
                "quantity",
                "unit_original",
                "description_original",
                "date",
                "brand",
                "source_total",
                "source_estimate",
                "result_status",
                "structured_unit_capacity",
                "structured_capacity_unit",
            )
        },
        "brand_in_snapshot": row["brand_original"],
        "factor_from_source": factor,
        "factor_in_snapshot": row["conversion_factor"],
        "price_in_snapshot": row["price_original"],
        "quantity_in_snapshot": row["quantity"],
        "unit_in_snapshot": row["unit_original"],
        "differences": "|".join(differences),
        "source_flags": "|".join(flags),
    }


def delta(row):
    return Decimal(row["deltaExact"]) if row["deltaExact"] is not None else None


# Identifica as comparações que entram na auditoria de diferenças elevadas.
def cases(payload, *, pending=False):
    for view in VIEWS:
        for row in payload[view]:
            original, displayed = delta(row.get("originalComparison", row)), delta(row)
            if pending:
                include = bool(row.get("qualityReasons"))
            else:
                include = original > LIMIT or (
                    displayed is not None and displayed > LIMIT
                )
            if include:
                yield view, row


def compare(view, target, members, results):
    # Compute from the raw price and the factor rebuilt from the source unit.
    def price(record):
        source = results[record["observation_id"]]
        return source["price_original"] / source["factor_from_source"]

    if view == "external":
        current = price(target)
        earlier = [price(record) for _, record in members]
    else:
        current_group = [price(record) for role, record in members if role == "newer"]
        current = median(current_group) if current_group else None
        earlier = [price(record) for role, record in members if role == "older"]
    if not earlier or current is None:
        return None
    baseline = median(earlier)
    factor = results[target["observation_id"]]["factor_from_source"]
    current_price = (
        results[target["observation_id"]]["price_original"]
        if view == "external"
        else current * factor
    )
    return current_price, baseline * factor, percent(current, baseline)


# Cruza a composição da amostra com os valores usados no cálculo da diferença.
def audit_comparison(view, comparison, rows, results):
    target_id = comparison["observation"]
    target = rows[target_id]
    retained = comparison["members"]
    excluded = comparison.get("excludedMembers", [])
    # Inclui os membros retirados pela revisão para permitir a conferência da composição original.
    members = retained + excluded
    links = []
    if view == "external":
        links.append(("target", target_id, target["item_id"], False))
    links.extend(
        (m.get("periodRole", "reference"), m["id"], m["item"], m in excluded)
        for m in members
    )
    flags = []
    records = [rows[observation] for _, observation, _, _ in links]
    if any(results[row["observation_id"]]["differences"] for row in records):
        flags.append("divergencia_fonte_snapshot")
    if any(results[row["observation_id"]]["source_flags"] for row in records):
        flags.append("inconsistencia_em_campo_da_fonte")
    if len({Decimal(row["conversion_factor"]) for row in records}) > 1:
        flags.append("fatores_distintos")
    if len({row["brand_original"] for row in records if row["brand_original"]}) > 1:
        flags.append("marcas_ou_modelos_registrados_distintos")
    if any(not row["brand_original"] for row in records):
        flags.append("marca_ou_modelo_ausente")
    if len({(role, obs) for role, obs, _, _ in links}) != len(links):
        flags.append("observacao_repetida")
    if len({(role, item) for role, _, item, _ in links}) < len(links):
        flags.append("item_com_mais_de_um_registro_no_mesmo_papel")
    key = product_key if view == "external" else history_key
    if any(key(row) != key(target) for row in records):
        flags.append("chave_de_pareamento_divergente")
    if any(
        row["analysis_year"]
        != str(comparison["olderYear"] if role == "older" else comparison["year"])
        for (role, _, _, _), row in zip(links, records, strict=True)
    ):
        flags.append("ano_divergente")
    if (
        len(retained)
        if view == "external"
        else sum(m["periodRole"] == "older" for m in retained)
    ) != comparison["refCount"]:
        flags.append("contagem_de_referencias_divergente")
    if (
        view == "history"
        and sum(m["periodRole"] == "newer" for m in retained)
        != comparison["newerCount"]
    ):
        flags.append("contagem_do_ano_recente_divergente")
    if view == "external" and len(retained) == 1:
        flags.append("uma_referencia_externa")
    fields = ("priceExact", "baselineExact", "deltaExact")
    original = comparison.get("originalComparison", comparison)
    calculated = compare(
        view, target, [(m.get("periodRole"), rows[m["id"]]) for m in members], results
    )
    if calculated != tuple(Decimal(original[k]) for k in fields):
        flags.append("calculo_original_diverge_da_fonte")
    displayed = delta(comparison)
    if displayed is not None:
        current = compare(
            view,
            target,
            [(m.get("periodRole"), rows[m["id"]]) for m in retained],
            results,
        )
        if current != tuple(Decimal(comparison[k]) for k in fields):
            flags.append("calculo_exibido_diverge_da_fonte")
    documentary_conflict = bool(comparison.get("unitReview") or excluded)
    return {
        "view": view,
        "comparison_id": comparison["id"],
        "target_item_id": comparison["item"],
        "target_observation_id": target_id,
        "catmat": comparison["catmat"],
        "year": comparison["year"],
        "older_year": comparison.get("olderYear"),
        "price_type": comparison["type"],
        "description": comparison["description"],
        "displayed_unit": comparison["unit"],
        "original_price": original["priceExact"],
        "original_baseline": original["baselineExact"],
        "original_delta_pct": delta(original),
        "displayed_price": comparison["priceExact"],
        "displayed_baseline": comparison["baselineExact"],
        "displayed_delta_pct": displayed,
        "source_recalculated_original_delta_pct": calculated[2] if calculated else None,
        "reference_count": comparison["refCount"],
        "newer_count": comparison.get("newerCount"),
        "documentary_conflict": documentary_conflict,
        "quality_reasons": "|".join(comparison.get("qualityReasons", [])),
        "audit_flags": "|".join(flags),
    }, [
        {
            "comparison_id": comparison["id"],
            "role": role,
            "observation_id": observation,
            "item_id": item,
            "excluded": is_excluded,
            "pncp": pointer.get("pncp"),
            "pncp_item": pointer.get("pncpItem"),
            "documentary_note": pointer.get("unitReview", {}).get("note"),
            "documentary_source": pointer.get("unitReview", {}).get("source"),
        }
        for (role, observation, item, is_excluded), pointer in zip(
            links, ([comparison] if view == "external" else []) + members, strict=True
        )
    ]


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        if rows:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dashboard", type=Path, default=Path("data/dashboard/dashboard_data.json")
    )
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--pending", action="store_true", help="Confere toda a fila em revisão"
    )
    args = parser.parse_args()
    dashboard_bytes = args.dashboard.read_bytes()
    payload = json.loads(dashboard_bytes)
    selected = list(cases(payload, pending=args.pending))
    ids = {row["observation"] for _, row in selected}
    ids.update(
        m["id"]
        for _, row in selected
        for m in row["members"] + row.get("excludedMembers", [])
    )
    snapshots = payload["metadata"]["snapshots"]
    increment = args.data / "period-increment" / snapshots["increment"]
    disparities = args.data / "disparities" / snapshots["disparities"]
    rows = {
        row["observation_id"]: row
        for directory, name in (
            (increment, "target_observations"),
            (increment, "new_references"),
            (disparities, "reference_observations"),
        )
        for row in pq.read_table(
            directory / f"{name}.parquet",
            filters=[("observation_id", "in", sorted(ids))],
        ).to_pylist()
    }
    if rows.keys() != ids:
        raise ValueError(f"Observações ausentes dos snapshots: {ids - rows.keys()}")
    records, hashes = source_records(rows)
    with localcontext() as context:
        context.prec = 50
        observations = {
            identifier: audit_observation(row, records, hashes)
            for identifier, row in rows.items()
        }
        comparisons, membership = [], []
        for view, row in selected:
            comparison, links = audit_comparison(view, row, rows, observations)
            comparisons.append(comparison)
            membership.extend(links)
    comparisons.sort(key=lambda row: -row["original_delta_pct"])
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "comparacoes.csv", comparisons)
    write_csv(args.output / "observacoes.csv", list(observations.values()))
    write_csv(args.output / "composicao.csv", membership)
    summary = {
        "dashboard_sha256": sha256(dashboard_bytes).hexdigest(),
        "snapshots": snapshots,
        "source_files": len(hashes),
        "observations": len(observations),
        "links": len(membership),
        "observation_differences": sum(
            bool(r["differences"]) for r in observations.values()
        ),
        "source_flags": Counter(
            flag
            for r in observations.values()
            if r["source_flags"]
            for flag in r["source_flags"].split("|")
        ),
        "comparisons": dict(Counter(row["view"] for row in comparisons)),
        "documentary_conflicts": dict(
            Counter(row["view"] for row in comparisons if row["documentary_conflict"])
        ),
        "displayed_above_100": dict(
            Counter(
                row["view"]
                for row in comparisons
                if row["displayed_delta_pct"] is not None
                and row["displayed_delta_pct"] > LIMIT
            )
        ),
        "comparison_flags": Counter(
            flag
            for r in comparisons
            if r["audit_flags"]
            for flag in r["audit_flags"].split("|")
        ),
    }
    output = json.dumps(summary, indent=2, ensure_ascii=False)
    (args.output / "resumo.json").write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
