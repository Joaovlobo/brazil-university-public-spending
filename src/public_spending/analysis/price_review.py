"""Revisão da apresentação comercial nas comparações exploratórias."""

import json
from decimal import Decimal, localcontext
from hashlib import sha256
from itertools import chain

from public_spending.analysis.disparities import median, percent

SCALE_LIMIT = 100
LARGE_INCREASE_LIMIT = 100


# Guarda uma versão numérica para o painel e uma representação decimal exata para a exportação.
def export_price(row, name, value):
    row[name] = float(value) if value is not None else None
    row[name + "Exact"] = format(value, "f") if value is not None else None


def normalized(observation):
    return Decimal(observation["price_normalized_exact"])


def sample_signature(row, observations):
    """Vincula o parecer ao preço, à unidade e à composição examinados."""
    links = [(m.get("periodRole", "reference"), m["id"]) for m in row["members"]]
    if "olderYear" not in row:
        links.append(("target", row["observation"]))
    fields = (
        "purchase_id",
        "item_id",
        "price_original",
        "price_type",
        "price_date",
        "quantity",
        "unit_original",
        "conversion_factor",
        "price_normalized_exact",
        "description_original",
        "brand_original",
    )
    sample = [
        [role, identifier, *(str(observations[identifier].get(key)) for key in fields)]
        for role, identifier in sorted(links)
    ]
    contents = json.dumps(sample, ensure_ascii=False, separators=(",", ":"))
    return sha256(contents.encode()).hexdigest()


def review_comparisons(external, history, observations, evidence, validations=None):
    """Conserva os valores de origem e limita o cálculo às amostras utilizáveis."""
    for row in chain(external, history):
        historical = "olderYear" in row
        target = observations[row["observation"]]
        factor = Decimal(target["conversion_factor"])
        usable = []
        excluded = []
        reasons = []
        target_review = (
            evidence.get(row["observation"], evidence.get(row["item"], {}))
            if not historical
            else {}
        )
        if target_review.get("incompatibleWith"):
            target_review = {}
        historical_items = {}
        if historical:
            historical_items = {
                role: {
                    member["item"]
                    for member in row["members"]
                    if member["periodRole"] == role
                }
                for role in ("older", "newer")
            }
        with localcontext() as context:
            context.prec = 50
            for member in row["members"]:
                record = observations[member["id"]]
                review = evidence.get(member["id"], evidence.get(member["item"]))
                # Um parecer específico só exclui o membro quando o item incompatível está no outro lado da comparação.
                if review and (incompatible := review.get("incompatibleWith")):
                    compared_items = (
                        historical_items[
                            "newer" if member["periodRole"] == "older" else "older"
                        ]
                        if historical
                        else {row["item"]}
                    )
                    if compared_items.isdisjoint(incompatible):
                        review = None
                if review:
                    member["unitReview"] = review
                    excluded.append(member)
                else:
                    usable.append((member, record))
                    member["convertedPrice"] = float(normalized(record) * factor)

            if target_review:
                row["unitReview"] = target_review
                reasons.append(
                    "documented_target_result"
                    if target_review.get("resultIssue")
                    else "documented_target_unit"
                )
            if excluded:
                row["excludedMembers"] = excluded
                row["members"] = [member for member, _ in usable]
            if historical:
                older = [
                    record
                    for member, record in usable
                    if member["periodRole"] == "older"
                ]
                newer = [
                    record
                    for member, record in usable
                    if member["periodRole"] == "newer"
                ]
                if excluded:
                    for prefix, records in (("ref", older), ("newer", newer)):
                        row[prefix + "Count"] = len(records)
                        row[prefix + "Purchases"] = len(
                            {r["purchase_id"] for r in records}
                        )
                reference = [normalized(r) for r in older]
                current = [normalized(r) for r in newer]
            else:
                if excluded:
                    row["refCount"] = len(usable)
                    row["refPurchases"] = len(
                        {member["purchase"] for member, _ in usable}
                    )
                    row["refSuppliers"] = len(
                        {
                            record["supplier_id"]
                            for _, record in usable
                            if record["supplier_id"]
                        }
                    )
                    row["institutions"] = sorted(
                        {member["institution"] for member, _ in usable}
                    )
                    row["refInstitutions"] = len(row["institutions"])
                    row["states"] = sorted(
                        {member["uf"] for member, _ in usable if member["uf"]}
                    )
                reference = [normalized(r) for _, r in usable]
                current = [normalized(target)]

            if not reference or not current:
                reasons.append("missing_comparable_sample")
            else:
                earlier, later = median(reference), median(current)
                # Aplica a validação documental quando o parecer corresponde à composição atual da amostra.
                validated = validations and validations.get(row["id"])
                if (
                    validated
                    and not reasons
                    and validated["sample_sha256"]
                    == sample_signature(row, observations)
                ):
                    row["documentaryValidation"] = {
                        key: validated[key] for key in ("note", "sources")
                    }
                else:
                    # Verifica a escala de todos os preços e, separadamente, o aumento entre medianas.
                    prices = reference + current
                    if max(prices) >= min(prices) * SCALE_LIMIT:
                        reasons.append("price_scale_review")
                    if (later - earlier) * 100 > earlier * LARGE_INCREASE_LIMIT:
                        reasons.append("large_increase_documentary_review")

            if not reasons and not excluded:
                continue

            # Preserva os valores anteriores ao recálculo ou à suspensão da diferença.
            row["originalComparison"] = {
                field: row[field]
                for field in (
                    "priceExact",
                    "baselineExact",
                    "deltaExact",
                    "refCount",
                )
            }
            if reasons:
                row["qualityReasons"] = reasons
                export_price(row, "baseline", None)
                export_price(row, "delta", None)
                if historical:
                    export_price(row, "price", None)
                else:
                    row["mean"] = None
                continue

            export_price(row, "baseline", earlier * factor)
            export_price(row, "delta", percent(later, earlier))
            if historical:
                export_price(row, "price", later * factor)
            else:
                row["mean"] = float(sum(reference) / len(reference) * factor)


# Resume os resultados das revisões para o relatório de publicação.
def review_counts(payload):
    return {
        section: {
            "usable": sum(row["delta"] is not None for row in payload[section]),
            "pending": sum(row["delta"] is None for row in payload[section]),
            "with_excluded_members": sum(
                bool(row.get("excludedMembers")) for row in payload[section]
            ),
        }
        for section in ("external", "history")
    }
