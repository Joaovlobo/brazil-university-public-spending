"""Seleciona vínculos documentados entre itens de serviço e fornecedores da UFC."""

import json
import re
from collections import Counter, defaultdict

from public_spending.analysis.triage import (
    amount_text,
    contract_key,
    item_key,
    read_date,
)


def supplier_cnpj(value: str | None) -> str | None:
    if not value or not re.fullmatch(
        r"[0-9]{14}|[0-9]{2}\.[0-9]{3}\.[0-9]{3}/[0-9]{4}-[0-9]{2}", value
    ):
        return None
    digits = re.sub(r"\D", "", value)
    if len(set(digits)) == 1:
        return None
    for length in (12, 13):
        weights = [2 + i % 8 for i in range(length)]
        total = sum(
            int(digit) * weight
            for digit, weight in zip(reversed(digits[:length]), weights)
        )
        remainder = total % 11
        if int(digits[length]) != (0 if remainder < 2 else 11 - remainder):
            return None
    return digits


def build_rows(
    items: list[dict],
    records: list[dict],
    links: list[dict],
    *,
    uasg: str,
    start: str,
    end: str,
) -> list[dict]:
    services = {
        item_key(row): row
        for row in items
        if row["uasg"] == uasg and row["material_or_service"] == "S"
    }
    portal_items = {}
    headers = defaultdict(list)
    identities = defaultdict(set)
    for row in records:
        if row["uasg"] != uasg or row["dataset"] != "compras":
            continue
        if row["resource"] == "ITEMCOMPRA":
            portal_items[row["portal_record_id"]] = row
        elif row["resource"] == "COMPRAS" and row["contract_number"]:
            original = json.loads(row["original_fields"])
            cnpj = supplier_cnpj(row["supplier_id"])
            signed = read_date(original.get("Data Assinatura Contrato"), "%d/%m/%Y")
            name = (original.get("Nome Contratado") or "").strip()
            amount = amount_text(original.get("Valor Final Compra"))
            cents = round(amount * 100) if amount is not None else None
            headers[contract_key(row)].append((row, cnpj, signed, name, cents))
            identities[row["contract_number"]].add((cnpj, signed))

    by_item = {}
    for link in links:
        if (
            link["dataset"] != "compras"
            or link["link_status"] != "exact_item_and_purchase"
        ):
            continue
        key = item_key(link)
        if key not in services:
            continue
        record = portal_items.get(link["portal_record_id"])
        if record is None or item_key(record) != key:
            raise ValueError("Vínculo de serviço sem item correspondente no Portal")
        contract = record["contract_number"]
        matches = headers.get(contract_key(record), [])
        if not contract or len(matches) != 1 or len(identities[contract]) != 1:
            continue
        header, cnpj, signed, name, cents = matches[0]
        if not (cnpj and signed and start <= signed <= end):
            continue
        item = services[key]
        code = item["catalog_code"]
        short = " ".join(
            (json.loads(item["original_fields"]).get("descricaoResumida") or "").split()
        )
        description = (
            record["description_original"] or item["description_original"] or short
        )
        literal = " ".join(description.split())
        # Usa a descrição integral para reunir itens sem código apenas quando ela coincide.
        service = f"descricao:{literal.casefold()}" if literal else f"item:{key[1]}"
        if code:
            service = f"catser:{code}"
        row = {
            "service": service,
            "serviceLabel": (short if code else literal) or literal or f"Item {key[1]}",
            "serviceCode": code,
            "description": description,
            "cnpj": cnpj,
            "supplier": name or cnpj,
            "contract": contract,
            "contractValueCents": cents,
            "signed": signed,
            "purchase": key[0],
            "item": key[1],
            "source": record["source_url"],
            "itemMember": record["member"],
            "itemLine": record["csv_line"],
            "contractMember": header["member"],
            "contractLine": header["csv_line"],
        }
        identity = (contract, *key)
        existing = by_item.get(identity)
        # Retém um localizador por contrato e item, priorizando a edição mais recente.
        if existing is None or (row["itemMember"], -row["itemLine"]) > (
            existing["itemMember"],
            -existing["itemLine"],
        ):
            by_item[identity] = row

    rows = sorted(
        by_item.values(),
        key=lambda row: (row["signed"], row["contract"], row["item"]),
        reverse=True,
    )
    labels = defaultdict(Counter)
    for row in rows:
        labels[row["service"]][row["serviceLabel"]] += 1
    for row in rows:
        options = labels[row["service"]]
        row["serviceLabel"] = min(options, key=lambda label: (-options[label], label))
    return rows


def counts(rows: list[dict]) -> dict[str, int]:
    return {
        "service_contracts": len({row["contract"] for row in rows}),
        "service_suppliers": len({row["cnpj"] for row in rows}),
        "service_groups": len({row["service"] for row in rows}),
        "service_items": len({row["item"] for row in rows}),
    }
