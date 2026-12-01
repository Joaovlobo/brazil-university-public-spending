"""Confere a aritmética do painel e exporta diferenças de pelo menos 100 vezes."""

import argparse
import csv
import json
from collections import Counter
from decimal import Decimal, localcontext
from pathlib import Path

import pyarrow.parquet as pq

from public_spending.analysis.disparities import median


def observations(directory: Path, table: str) -> dict:
    # Lê apenas os campos necessários para refazer as conversões e indexa por observação.
    columns = [
        "observation_id",
        "price_original",
        "quantity",
        "conversion_factor",
        "price_normalized_exact",
        "quantity_normalized_exact",
    ]
    return {
        row["observation_id"]: row
        for row in pq.read_table(
            directory / f"{table}.parquet", columns=columns
        ).to_pylist()
    }


def snapshot_price(row: dict) -> Decimal:
    # Preço unitário e quantidade se transformam em sentidos opostos ao mudar a unidade de
    # referência.
    factor = Decimal(row["conversion_factor"])
    price = Decimal(row["price_original"]) / factor
    quantity = Decimal(row["quantity"]) * factor
    if price != Decimal(row["price_normalized_exact"]) or quantity != Decimal(
        row["quantity_normalized_exact"]
    ):
        raise ValueError(f"Normalização divergente em {row['observation_id']}")
    return price


def check_comparisons(payload: dict, records: dict) -> tuple[list[dict], dict]:
    flags = []
    counts: dict[str, Counter] = {}
    with localcontext() as context:
        context.prec = 50
        for section in ("external", "history"):
            count: Counter = Counter()
            counts[section] = count
            for row in payload[section]:
                # Inclui os membros excluídos na revisão para reconstituir o cálculo original
                # publicado.
                original = row.get("originalComparison", row)
                target = records[row["observation"]]
                factor = Decimal(target["conversion_factor"])
                prices = [
                    (
                        member,
                        records[member["id"]],
                        snapshot_price(records[member["id"]]),
                    )
                    for member in row["members"] + row.get("excludedMembers", [])
                ]
                # Na comparação externa, confronta a UFC com a mediana das referências. No
                # histórico, compara duas medianas anuais.
                if section == "external":
                    current = snapshot_price(target)
                    baseline = median([price for _, _, price in prices])
                    same_factor = [
                        price
                        for _, record, price in prices
                        if Decimal(record["conversion_factor"]) == factor
                    ]
                else:
                    current = median(
                        [
                            price
                            for member, _, price in prices
                            if member["periodRole"] == "newer"
                        ]
                    )
                    baseline = median(
                        [
                            price
                            for member, _, price in prices
                            if member["periodRole"] == "older"
                        ]
                    )
                    same_factor = []
                reported = tuple(
                    Decimal(original[key])
                    for key in ("priceExact", "baselineExact", "deltaExact")
                )
                # Confere os valores na unidade exibida pelo painel e recalcula a variação com os
                # valores normalizados.
                calculated = (
                    Decimal(target["price_original"])
                    if section == "external"
                    else current * factor,
                    baseline * factor,
                    (current / baseline - 1) * 100,
                )
                if reported != calculated:
                    raise ValueError(f"Cálculo publicado divergente em {row['id']}")
                mixed = any(
                    Decimal(record["conversion_factor"]) != factor
                    for _, record, _ in prices
                )
                # A razão é simétrica. Assim, a auditoria captura diferenças grandes em qualquer
                # direção.
                ratio = max(current, baseline) / min(current, baseline)
                count["checked"] += 1
                count["different_conversion_factors"] += int(mixed)
                if ratio < 100:
                    continue
                count["ratio_at_least_100"] += 1
                count["ratio_at_least_100_with_different_factors"] += int(mixed)
                restricted = median(same_factor) if same_factor else None
                flags.append(
                    {
                        "view": section,
                        "comparison_id": row["id"],
                        "target_item_id": row["item"],
                        "catmat": row["catmat"],
                        "year": row["year"],
                        "older_year": row.get("olderYear", ""),
                        "price_type": row["type"],
                        "unit": row["unit"],
                        "current": str(calculated[0]),
                        "reference": str(calculated[1]),
                        "ratio": ratio,
                        "different_conversion_factors": mixed,
                        "same_factor_only_reference": str(restricted * factor)
                        if restricted is not None
                        else "",
                        "same_factor_only_reference_count": len(same_factor)
                        if section == "external"
                        else "",
                        "calculation_members": json.dumps(
                            [
                                {
                                    "observation_id": member["id"],
                                    "item_id": member["item"],
                                    "price_original": str(record["price_original"]),
                                    "quantity_original": str(record["quantity"]),
                                    "unit_original": member["unitOriginal"],
                                    "conversion_factor": str(
                                        record["conversion_factor"]
                                    ),
                                    "period_role": member.get("periodRole"),
                                    "source_file": member["raw"],
                                    "source_record": member.get("csvRecord"),
                                }
                                for member, record, _ in prices
                            ],
                            ensure_ascii=False,
                        ),
                    }
                )
    return sorted(flags, key=lambda row: -row["ratio"]), counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dashboard", type=Path, required=True)
    parser.add_argument("--disparities", type=Path, required=True)
    parser.add_argument("--increment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = json.loads(args.dashboard.read_text())
    # Exige os mesmos conjuntos de dados usados na publicação para que os identificadores sejam
    # comparáveis.
    snapshots = payload["metadata"]["snapshots"]
    if (
        snapshots["disparities"] != args.disparities.name
        or snapshots["increment"] != args.increment.name
    ):
        parser.error("Informe os snapshots identificados no painel")
    records = {
        **observations(args.increment, "target_observations"),
        **observations(args.disparities, "reference_observations"),
        **observations(args.increment, "new_references"),
    }
    flags, counts = check_comparisons(payload, records)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        if flags:
            writer = csv.DictWriter(stream, fieldnames=flags[0].keys())
            writer.writeheader()
            writer.writerows(flags)
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
