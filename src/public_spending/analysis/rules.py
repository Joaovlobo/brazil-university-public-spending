"""Regras conservadoras de elegibilidade e triagem; preço não decide equivalência."""

import json
import re
import unicodedata
from datetime import date
from decimal import localcontext
from typing import Any

from public_spending.analysis.units import unit

VERSION = "comparability-0.2.0"


# Padroniza acentos, caixa e espaços para permitir buscas e comparações textuais.
def search_text(value: str | None) -> str:
    text = "".join(
        c
        for c in unicodedata.normalize("NFD", value or "")
        if unicodedata.category(c) != "Mn"
    )
    # Retain numbers, punctuation and qualifiers: 1,5 must not become 15.
    return " ".join(text.upper().split())


# Extrai atributos técnicos explícitos e preserva os fragmentos que sustentam cada leitura.
def attributes(row: dict[str, Any]) -> dict[str, Any]:
    original = row.get("description_original") or ""
    evidence = []
    # Extract literal labelled clauses, including ranges. Never turn a range into a value.
    patterns = {
        "ram": r"MEM[ÓO]RIA\s*RAM\s*:?[ ]*([^,;\n]+)",
        "processor": r"(?:PROCESSADOR|N[ÚU]CLEOS POR PROCESSADOR)\s*:?[ ]*([^,;\n]+)",
        "ssd": r"ARMAZENAMENTO\s*SSD\s*:?[ ]*([^,;\n]+)",
        "hdd": r"ARMAZENAMENTO\s*HDD\s*:?[ ]*([^,;\n]+)",
        "screen": r"(?:TELA|MONITOR)\s*:?[ ]*(\d[^,;\n]*)",
        "resolution": r"RESOLU[ÇC][ÃA]O\s*:?[ ]*([^,;\n]+)",
        "warranty": r"GARANTIA\s*:?[ ]*([^,;\n]+)",
        "accessories": r"(?:ACESS[ÓO]RIOS|COMPONENTES ADICIONAIS)\s*:?[ ]*([^,;\n]+)",
        "operating_system": r"SISTEMA\s*OPERACIONAL\s*:?[ ]*([^,;\n]+)",
        "model": r"\bMODELO\s*:\s*([^,;\n]+)",
        "condition": r"\b(?:CONDI[ÇC][ÃA]O|ESTADO DO PRODUTO)\s*:\s*([^,;\n]+)",
    }
    for name, pattern in patterns.items():
        for match in re.finditer(pattern, original, flags=re.IGNORECASE):
            evidence.append(
                {
                    "attribute": name,
                    "value": search_text(match.group(1)),
                    "source_field": "description_original",
                    "excerpt": match.group(0),
                    "span": list(match.span()),
                    "method": "literal_label_regex",
                    "rule_version": VERSION,
                }
            )
    brand_field = "brand_original" if "brand_original" in row else "brand"
    brand = row.get(brand_field)
    if not brand and row.get("brand_from_exact_reference"):
        brand_field, brand = (
            "brand_from_exact_reference",
            row["brand_from_exact_reference"],
        )
    if brand:
        evidence.append(
            {
                "attribute": "brand_field",
                "value": search_text(brand),
                "source_field": brand_field,
                "excerpt": brand,
                "method": "source_field_verbatim_semantics_unverified",
                "rule_version": VERSION,
            }
        )
    return {
        "description_original": original,
        "search_text": search_text(original),
        "brand_field_original": brand,
        "attribute_evidence": evidence,
    }


# Acumula todos os motivos de exclusão de uma observação, considerando seu papel de alvo ou
# referência.
def eligibility(
    row: dict[str, Any], start: str, end: str, *, reference: bool = False
) -> list[str]:
    reasons = []
    if row.get("material_or_service") == "S":
        reasons.append("not_material")
    if not row.get("catmat"):
        reasons.append("missing_catmat")
    price = (
        row.get("reference_unit_price") if reference else row.get("observed_unit_price")
    )
    if price is None or price <= 0:
        reasons.append("missing_or_nonpositive_price")
    if row.get("currency") != "BRL":
        reasons.append("currency_not_brl")
    if row.get("quantity") is None or row["quantity"] <= 0:
        reasons.append("missing_or_nonpositive_quantity")
    unit_status = unit(row)["status"]
    if unit_status != "known":
        reasons.append(unit_status)
    when = row.get("purchase_date") if reference else row.get("result_date")
    try:
        parsed = str(date.fromisoformat(when[:10])) if when else None
    except (ValueError, TypeError):
        parsed = None
    if not parsed:
        reasons.append("price_date_unknown")
    elif not start <= parsed <= end or (
        not reference and not row.get("result_in_period")
    ):
        reasons.append("outside_analysis_period")
    if row.get("price_type") not in ("homologado", "praticado_pesquisa_preco"):
        reasons.append("price_semantics_unknown")
    raw = json.loads(
        row.get("price_original_fields") or row.get("original_fields") or "{}"
    )
    if raw.get("moedaEstrangeiraId") not in (None, 0, "0"):
        reasons.append("foreign_currency_in_source")
    status = search_text(row.get("status_source"))
    if (
        raw.get("dataCancelamentoPncp")
        or raw.get("motivoCancelamento")
        or any(word in status for word in ("CANCELAD", "ANULAD", "REVOGAD"))
        or (raw.get("situacaoCompraItemResultadoId") not in (None, 1, "1"))
    ):
        reasons.append("cancelled_or_inactive")
    if row.get("price_type") == "homologado" and raw.get(
        "situacaoCompraItemResultadoId"
    ) not in (1, "1"):
        reasons.append("result_status_unknown")
    if not row.get("item_id") or not row.get("purchase_id"):
        reasons.append("identity_missing")
    if not (row.get("price_raw_path") or row.get("raw_path")):
        reasons.append("price_provenance_missing")
    if row.get("price_join_status") == "missing_or_ambiguous":
        reasons.append("price_identity_join_unverified")
    if reference and raw.get("esfera") != "F":
        reasons.append("not_federal")
    return reasons


# Identifica a instituição de compra e distingue a UFC, as demais universidades e o contexto
# hospitalar.
def institution(row: dict[str, Any], uasg: str, orgao: str) -> tuple[str, str]:
    """codigoOrgao from pesquisa-preco/cadastro only; never a PNCP code."""
    name = search_text(row.get("institution_name"))
    if (
        row.get("uasg") == uasg
        or row.get("institution_code") == orgao
        or re.search(r"UNIVERSIDADE FEDERAL DO CEARA\b", name)
    ):
        return "target_institution", "cadastro_codigoOrgao_or_uasg_or_ufc_name"
    if not row.get("institution_code") or not row.get("uasg") or not name:
        return "unknown", "missing_cadastro_identity"
    if "HOSPITAL" in name or "EBSERH" in name or "SERVICOS HOSPITALARES" in name:
        return "hospital_or_ebserh", "cadastro_name_indicator_requires_review"
    if re.search(r"\bUNIVERSIDADE\b|\bUNIVERS\.", name):
        return "other_university_candidate", "cadastro_name_indicator_requires_review"
    return "other_federal_institution", "cadastro_identity_and_response_esfera_F"


# Aplica as exclusões objetivas ao par e encaminha possíveis candidatos para revisão documental.
def triage(
    target: dict[str, Any],
    ref: dict[str, Any],
    start: str,
    end: str,
    uasg: str,
    orgao: str,
) -> tuple[str, list[str]]:
    rejected, review = [], []
    scope, _ = institution(ref, uasg, orgao)
    if scope == "target_institution":
        rejected.append("same_institution")
    if (
        target["item_id"] == ref["item_id"]
        or target["purchase_id"] == ref["purchase_id"]
    ):
        rejected.append("same_purchase_or_item")
    if target.get("catmat") != ref.get("catmat"):
        rejected.append("different_catmat")
    rejected.extend(
        "reference_" + r for r in eligibility(ref, start, end, reference=True)
    )
    rejected.extend("target_" + r for r in eligibility(target, start, end))
    if (target.get("result_date") or "")[:4] != (ref.get("purchase_date") or "")[:4]:
        rejected.append("outside_time_window")
    tu, ru = unit(target), unit(ref)
    if tu["status"] == ru["status"] == "known":
        if tu["dimension"] != ru["dimension"]:
            rejected.append("incompatible_unit_dimension")
        elif tu["packaging"] != ru["packaging"] or (
            tu["packaging"] != "bare_supply_unit" and tu["factor"] != ru["factor"]
        ):
            rejected.append("incompatible_packaging")
    ta, ra = attributes(target), attributes(ref)
    for name in ("model", "condition", "resolution"):
        left = {e["value"] for e in ta["attribute_evidence"] if e["attribute"] == name}
        right = {e["value"] for e in ra["attribute_evidence"] if e["attribute"] == name}
        if len(left) == len(right) == 1 and left != right:
            rejected.append("different_" + name)
    # Numeric conflicts require two exact values in the same unit. Ranges and
    # qualifiers cannot be promoted to an exact delivered configuration.
    for name in ("ram", "ssd", "hdd"):
        values = []
        for parsed in (ta, ra):
            clauses = [
                e["value"]
                for e in parsed["attribute_evidence"]
                if e["attribute"] == name
            ]
            values.append(
                re.fullmatch(r"(\d+)\s*(GB|TB)", clauses[0])
                if len(clauses) == 1
                else None
            )
        left_value, right_value = values
        if (
            left_value
            and right_value
            and left_value[2] == right_value[2]
            and int(left_value[1]) != int(right_value[1])
        ):
            rejected.append("different_specification")
    if target["price_type"] != ref["price_type"]:
        review.append("different_price_type")
    if scope in ("unknown", "other_university_candidate", "hospital_or_ebserh"):
        review.append("institution_classification_requires_review")
    if not ta["search_text"] or not ra["search_text"]:
        review.append("insufficient_description")
    elif ta["search_text"] != ra["search_text"]:
        review.append("different_description_requires_review")
    else:
        review.append("catalog_description_does_not_prove_delivered_specification")
    if ta["brand_field_original"] != ra["brand_field_original"]:
        review.append("brand_field_requires_review")
    if target.get("quantity") != ref.get("quantity"):
        review.append("quantity_conditions_require_review")
    review.append("documentary_product_and_supply_conditions_unverified")
    # This first pilot is a triage, before independent documentary review.
    # No text/price shortcut can approve a pair.
    return (
        ("rejected", sorted(set(rejected)))
        if rejected
        else ("needs_review", sorted(set(review)))
    )


# Calcula preço e quantidade em uma unidade comum usando o fator fornecido pela normalização.
def converted_values(
    row: dict[str, Any], normalized_unit: dict[str, Any]
) -> dict[str, Any]:
    price = row.get("observed_unit_price", row.get("reference_unit_price"))
    quantity = row.get("quantity")
    with localcontext() as ctx:
        ctx.prec = 50
        return {
            "price_before": str(price) if price is not None else None,
            "quantity_before": str(quantity) if quantity is not None else None,
            "factor": str(normalized_unit["factor"]),
            "price_after": str(price / normalized_unit["factor"])
            if price is not None
            else None,
            "quantity_after": str(quantity * normalized_unit["factor"])
            if quantity is not None
            else None,
            "decimal_policy": "decimal_precision_50; derived_values_as_text; no_float",
        }
