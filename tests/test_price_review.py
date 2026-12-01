from public_spending.analysis.price_review import review_comparisons, sample_signature


# Define o caso-base usado para testar a revisão da amostra e o recálculo da comparação.
def comparison():
    row = {
        "observation": "ufc",
        "item": "item-ufc",
        "price": 195,
        "priceExact": "195",
        "baselineExact": "173160",
        "deltaExact": "-99.89",
        "refCount": 2,
        "members": [
            {
                "id": code,
                "item": code,
                "purchase": code,
                "institution": code,
                "uf": "MG",
            }
            for code in ("a", "b")
        ],
    }
    records = {
        code: {
            "price_normalized_exact": price,
            "conversion_factor": factor,
            "supplier_id": code,
            "purchase_id": code,
        }
        for code, price, factor in (
            ("ufc", "195", "1"),
            ("a", "200", "0.001"),
            ("b", "346120", "0.001"),
        )
    }
    return row, records


def test_documented_conflict_recalculates_using_only_remaining_members():
    row, records = comparison()
    review_comparisons([row], [], records, {"b": {"note": "100 mL"}})
    assert (row["baseline"], row["mean"], row["delta"], row["refCount"]) == (
        200,
        200,
        -2.5,
        1,
    )
    assert row["members"][0]["convertedPrice"] == 200
    assert row["excludedMembers"][0]["id"] == "b"
    assert row["originalComparison"]["baselineExact"] == "173160"


def test_documented_conflict_with_no_references_suppresses_delta_and_median():
    row, records = comparison()
    row["members"].pop(0)
    review_comparisons([row], [], records, {"b": {"note": "100 mL"}})
    assert row["baseline"] is None and row["delta"] is None
    assert row["refCount"] == 0
    assert row["qualityReasons"] == ["missing_comparable_sample"]


def test_scale_guard_keeps_source_records_even_when_factors_are_equal():
    row, records = comparison()
    for record in records.values():
        record["conversion_factor"] = "1"
    records["b"]["price_normalized_exact"] = "19500"
    review_comparisons([row], [], records, {})
    assert row["baseline"] is None and row["delta"] is None
    assert row["qualityReasons"] == ["price_scale_review"]
    assert len(row["members"]) == 2
    assert "excludedMembers" not in row


# Usa uma amostra cuja mediana pode ocultar um valor discrepante entre seus membros.
def test_scale_guard_screens_members_even_when_median_is_near_target():
    row, records = comparison()
    row["members"].append(
        {"id": "c", "item": "c", "purchase": "c", "institution": "c", "uf": "CE"}
    )
    row["baselineExact"] = "200"
    records["c"] = {**records["a"], "price_normalized_exact": "190"}
    review_comparisons([row], [], records, {})
    assert row["baseline"] is None
    assert row["originalComparison"]["baselineExact"] == "200"


def test_history_suspends_both_medians_when_old_period_loses_its_reference():
    row, records = comparison()
    row["olderYear"] = "2024"
    row["members"][0]["periodRole"] = "newer"
    row["members"][1]["periodRole"] = "older"
    review_comparisons([], [row], records, {"b": {"note": "100 mL"}})
    assert row["price"] is None and row["baseline"] is None and row["delta"] is None
    assert row["newerCount"] == 1 and row["refCount"] == 0


def test_large_increase_requires_documentary_review_above_100_percent():
    for price, reviewed in (("400", False), ("400.01", True)):
        row, records = comparison()
        row["members"].pop()
        records["ufc"]["price_normalized_exact"] = price
        review_comparisons([row], [], records, {})
        assert ("qualityReasons" in row) is reviewed
        if reviewed:
            assert row["qualityReasons"] == ["large_increase_documentary_review"]
            assert row["delta"] is None and row["baseline"] is None
            assert row["originalComparison"]["deltaExact"] == "-99.89"


def test_documented_incompatibility_applies_only_to_the_named_pair():
    evidence = {"a": {"note": "Produtos distintos", "incompatibleWith": ["item-ufc"]}}
    row, records = comparison()
    row["members"].pop()
    review_comparisons([row], [], records, evidence)
    assert row["members"] == []
    assert row["excludedMembers"][0]["id"] == "a"

    other, records = comparison()
    other["item"] = "item-diferente"
    other["members"].pop()
    review_comparisons([other], [], records, evidence)
    assert len(other["members"]) == 1 and "excludedMembers" not in other


# Confere se a validação continua restrita à composição documentada da amostra.
def test_documentary_validation_requires_exact_unchanged_sample():
    row, records = comparison()
    row["id"] = "verified"
    row["members"].pop()
    row.update(delta=125, deltaExact="125")
    records["ufc"].update(price_original="450", price_normalized_exact="450")
    validated = {
        row["id"]: {
            "sample_sha256": sample_signature(row, records),
            "note": "mesma unidade",
            "sources": [{"label": "Termo", "url": "https://pncp.gov.br/"}],
        }
    }
    other = {**row, "members": [dict(row["members"][0])]}
    review_comparisons([row], [], records, {}, validated)
    assert row["delta"] == 125
    assert row["documentaryValidation"]["note"] == "mesma unidade"

    records["ufc"]["quantity"] = "4"
    review_comparisons([other], [], records, {}, validated)
    assert other["qualityReasons"] == ["large_increase_documentary_review"]
    assert "documentaryValidation" not in other
