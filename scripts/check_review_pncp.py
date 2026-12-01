"""Cruza observações auditadas com as respostas consultadas no PNCP."""

import argparse
import csv
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from audit_large_price_differences import write_csv

from public_spending.analysis.rules import search_text, unit

MATCH = "preco_quantidade_e_unidade_coincidem_pncp"


# Extrai o fornecedor e a sequência do resultado a partir da chave específica da fonte.
def identity(row):
    key = json.loads(row["source_key"])
    if len(key) == 5:
        return key[3], key[4]
    if row["price_file"].startswith("data/enrichment/"):
        return key[1], key[2]
    return key[2], key[1]


def item_url(control, number):
    organization, purchase = control.split("-1-")
    sequence, year = purchase.split("/")
    return (
        "https://pncp.gov.br/api/pncp/v1/orgaos/"
        f"{organization}/compras/{year}/{int(sequence)}/itens/{number}"
    )


def read_json(path):
    return json.loads(path.read_text(), parse_float=Decimal)


# Cruza a observação auditada com as respostas do PNCP e registra os campos conferidos.
def crosscheck(source, queue, directory):
    item = source["item_id"]
    row = {
        "observation_id": source["observation_id"],
        "item_id": item,
        "purchase_id": source["purchase_id"],
        "price_type": source["price_type"],
        "source_unit": source["unit_original"],
        "source_price": source["price_original"],
        "source_quantity": source["quantity"],
        "source_date": source["date"],
        "pncp_unit": "",
        "pncp_price": "",
        "pncp_quantity": "",
        "pncp_date": "",
        "pncp_result_status": "",
        "pncp_cancellation_date": "",
        "pncp_item_api": "",
        "pncp_result_api": "",
        "situacao": "sem_vinculo_pncp",
    }
    if item not in queue:
        return row
    control, number = queue[item]
    row["pncp_item_api"] = item_url(control, number)
    row["pncp_result_api"] = row["pncp_item_api"] + "/resultados"
    item_path = directory / "itens" / f"{item}.json"
    result_path = directory / "resultados" / f"{item}.json"
    if not item_path.is_file() or not result_path.is_file():
        row["situacao"] = "resposta_pncp_ausente"
        return row
    live_item = read_json(item_path)
    supplier, sequence = identity(source)
    matches = [
        result
        for result in read_json(result_path)
        if str(result["niFornecedor"]) == str(supplier)
        and (sequence is None or str(result["sequencialResultado"]) == str(sequence))
    ]
    row["pncp_unit"] = live_item.get("unidadeMedida") or ""
    expected_price = Decimal(source["price_original"])
    expected_quantity = Decimal(source["quantity"])
    same_values = [
        result
        for result in matches
        if Decimal(result["valorUnitarioHomologado"]) == expected_price
        and Decimal(result["quantidadeHomologada"]) == expected_quantity
    ]
    active = [
        result for result in same_values if result["situacaoCompraItemResultadoId"] == 1
    ]
    if matches:
        result = (active or same_values or matches)[0]
        row.update(
            pncp_price=result["valorUnitarioHomologado"],
            pncp_quantity=result["quantidadeHomologada"],
            pncp_date=result["dataResultado"],
            pncp_result_status=result.get("situacaoCompraItemResultadoNome"),
            pncp_cancellation_date=result.get("dataCancelamento"),
        )
    source_unit, pncp_unit = map(search_text, (row["source_unit"], row["pncp_unit"]))
    live_unit = unit({"unit_original": row["pncp_unit"]})
    same_unit = source_unit == pncp_unit or (
        live_unit["factor"] == Decimal(source["factor_from_source"])
        and source_unit.split()[:1] == pncp_unit.split()[:1]
    )
    live_catalog = live_item.get("catalogoCodigoItem")
    if (
        str(live_item.get("numeroItem")) != number
        or live_catalog
        and str(live_catalog) != source["catmat"]
    ):
        status = "identidade_do_item_divergente_pncp"
    elif not matches:
        status = "resultado_exato_ausente_pncp"
    elif not same_values:
        status = "preco_ou_quantidade_divergente_pncp"
    elif not active:
        status = "resultado_inativo_pncp"
    elif not same_unit:
        status = "unidade_divergente_entre_fontes"
    elif (
        source["source_total"]
        and result["valorTotalHomologado"] is not None
        and Decimal(source["source_total"]) != Decimal(result["valorTotalHomologado"])
    ):
        status = "total_divergente_entre_fontes"
    elif (
        source["price_type"] == "homologado"
        and (result["dataResultado"] or "")[:10] != source["date"][:10]
    ):
        status = "data_homologacao_divergente_pncp"
    else:
        status = MATCH
    row["situacao"] = status
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    queue = read_json(directory / "fila-pncp.json")
    with (directory / "brutos/observacoes.csv").open(encoding="utf-8") as stream:
        rows = [
            crosscheck(source, queue, directory) for source in csv.DictReader(stream)
        ]
    write_csv(directory / "conferencia-pncp.csv", rows)
    print(json.dumps(Counter(row["situacao"] for row in rows), ensure_ascii=False))


if __name__ == "__main__":
    main()
