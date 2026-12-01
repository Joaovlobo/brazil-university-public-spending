"""Unidades dimensionais e apresentações explícitas; sem inferir conteúdo de kits."""

import re
from decimal import Decimal
from typing import Any

# Keep discrete supply forms distinct: a pair is never two interchangeable items.
UNIT_ALIASES = {
    **dict.fromkeys(("UN", "UND", "UNIDADE", "UNIDADES"), ("count", "unit", "1")),
    **dict.fromkeys(("KG", "QUILOGRAMA", "QUILOGRAMAS"), ("mass", "kg", "1")),
    **dict.fromkeys(("G", "GRAMA", "GRAMAS"), ("mass", "kg", "0.001")),
    **dict.fromkeys(("MG", "MILIGRAMA"), ("mass", "kg", "0.000001")),
    **dict.fromkeys(("L", "LITRO", "LITROS"), ("volume", "l", "1")),
    **dict.fromkeys(("ML", "MILILITRO", "MILILITROS"), ("volume", "l", "0.001")),
    **dict.fromkeys(("M", "METRO", "METROS"), ("length", "m", "1")),
    **dict.fromkeys(("CM", "CENTIMETRO"), ("length", "m", "0.01")),
    **dict.fromkeys(("FL", "FOLHA", "FOLHAS"), ("sheet", "sheet", "1")),
    **dict.fromkeys(("PAR", "PARES"), ("pair", "pair", "1")),
    **dict.fromkeys(("TESTE", "TESTES"), ("test", "test", "1")),
    **dict.fromkeys(("DOSE", "DOSES"), ("dose", "dose", "1")),
}
PACKAGING = {
    "CAIXA",
    "PACOTE",
    "FRASCO",
    "GARRAFA",
    "EMBALAGEM",
    "SACO",
    "SERINGA",
    "TUBETE",
    "ROLO",
    "LATA",
    "BOTIJAO",
    "TABLETE",
    "BOBINA",
    "TUBO",
    "GALAO",
    "POTE",
    "BISNAGA",
    "ENVELOPE",
    "BANDEJA",
    "SACHE",
    "AMPOLA",
    "FRASCO-AMPOLA",
    "BOLSA",
    "BALDE",
    "BOMBONA",
    "FARDO",
}


# Interpreta a unidade de fornecimento e registra o conteúdo e a evidência da conversão.
def unit(row: dict[str, Any]) -> dict[str, Any]:
    # Local import avoids a cycle while retaining the public rules.unit entry point.
    from public_spending.analysis.rules import VERSION, search_text

    original = row.get("unit_original")
    structured = row.get("structured_unit_name")
    capacity = row.get("structured_unit_capacity", row.get("unit_capacity"))
    capacity_unit = row.get("structured_capacity_unit", row.get("capacity_unit"))
    normalized = search_text(original)
    result: dict[str, Any] = {
        "unit_original": original,
        "structured_unit_name": structured or original,
        "capacity_original": capacity,
        "capacity_unit_original": capacity_unit,
        "dimension": None,
        "base_unit": None,
        "factor": None,
        "packaging": None,
        "evidence": None,
        "status": "unit_unknown",
        "rule_version": VERSION,
    }
    if capacity is not None and capacity < 0:
        result["status"] = "unit_capacity_requires_review"
        return result
    # Lê o conteúdo expresso no rótulo, como caixa com 12 unidades, ou usa a capacidade estruturada.
    match = re.fullmatch(
        r"([A-Z-]+)\s+(?:COM\s+)?(\d+(?:[.,]\d+)?)\s*([A-Z]+)", normalized
    )
    presentation = match[1] if match else normalized
    amount = Decimal(match[2].replace(",", ".")) if match else capacity
    symbol = match[3] if match else search_text(capacity_unit)
    # Source names must describe the same container/unit when both are present.
    if structured and search_text(structured) != presentation:
        left, right = (
            UNIT_ALIASES.get(presentation),
            UNIT_ALIASES.get(search_text(structured)),
        )
        if not left or left != right:
            result["status"] = "unit_capacity_requires_review"
            return result
    if presentation in UNIT_ALIASES:
        dimension, base, factor = UNIT_ALIASES[presentation]
        content = UNIT_ALIASES.get(symbol)
        # PAR 2 UN confirms a pair, without decomposing it into individual pieces.
        pair_content = (
            dimension == "pair" and content == ("count", "unit", "1") and amount == 2
        )
        if amount is not None and (match or amount > 0):
            if not pair_content and (
                amount != 1 or (symbol and content != (dimension, base, factor))
            ):
                result["status"] = "unit_capacity_requires_review"
                return result
        if match and capacity is not None and capacity > 0:
            if (
                amount != capacity
                or UNIT_ALIASES.get(search_text(capacity_unit)) != content
            ):
                result["status"] = "unit_capacity_requires_review"
                return result
        result.update(
            dimension=dimension,
            base_unit=base,
            factor=Decimal(factor),
            packaging="bare_supply_unit",
            status="known",
            evidence={
                "field": "unit_original",
                "value": original,
                "basis": "own_supply_unit; no_component_decomposition",
                "structured_capacity": str(capacity),
                "structured_capacity_unit": capacity_unit,
            },
        )
        return result
    if (
        presentation not in PACKAGING
        or symbol not in UNIT_ALIASES
        or amount is None
        or amount <= 0
    ):
        return result
    # Calcula o conteúdo da embalagem na unidade-base e confere a concordância das duas fontes.
    dimension, base, factor = UNIT_ALIASES[symbol]
    if match and capacity is not None and capacity > 0:
        content = UNIT_ALIASES.get(search_text(capacity_unit))
        if (
            not content
            or content[0] != dimension
            or capacity * Decimal(content[2]) != amount * Decimal(factor)
        ):
            result["status"] = "unit_capacity_requires_review"
            return result
    result.update(
        dimension=dimension,
        base_unit=base,
        factor=amount * Decimal(factor),
        packaging=presentation,
        status="known",
        evidence={
            "field": "unit_original" if match else "structured_unit_capacity",
            "unit": original,
            "capacity": str(amount),
            "capacity_unit": symbol,
            "basis": "explicit_content",
        },
    )
    return result
