"""Revisão da apresentação comercial nas comparações exploratórias."""

from decimal import Decimal, localcontext
from itertools import chain

from public_spending.analysis.disparities import median, percent

SCALE_LIMIT = 100


def export_price(row, name, value):
    row[name] = float(value) if value is not None else None
    row[name + "Exact"] = format(value, "f") if value is not None else None


def normalized(observation):
    return Decimal(observation["price_normalized_exact"])


def review_comparisons(external, history, observations, evidence):
    """Conserva os valores de origem e limita o cálculo às amostras utilizáveis."""
    for row in chain(external, history):
        historical = "olderYear" in row
        target = observations[row["observation"]]
        factor = Decimal(target["conversion_factor"])
        usable = []
        excluded = []
        reasons = []
        target_review = evidence.get(row["item"]) if not historical else None
        with localcontext() as context:
            context.prec = 50
            for member in row["members"]:
                record = observations[member["id"]]
                review = evidence.get(member["item"])
                if review:
                    member["unitReview"] = review
                    excluded.append(member)
                else:
                    usable.append((member, record))
                    member["convertedPrice"] = float(normalized(record) * factor)

            if target_review:
                row["unitReview"] = target_review
                reasons.append("documented_target_unit")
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
                prices = reference + current
                if max(prices) >= min(prices) * SCALE_LIMIT:
                    reasons.append("price_scale_review")

            if not reasons and not excluded:
                continue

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

            earlier, later = median(reference), median(current)
            export_price(row, "baseline", earlier * factor)
            export_price(row, "delta", percent(later, earlier))
            if historical:
                export_price(row, "price", later * factor)
            else:
                row["mean"] = float(sum(reference) / len(reference) * factor)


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
