from public_spending.analysis.price_review import review_comparisons


# Prepara uma comparação com dois preços de referência e os dados de origem para recalcular a
# amostra.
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


# Confirma que a exclusão por conflito de unidade muda o cálculo, mas conserva a mediana anterior
# para auditoria.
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


# Sem membros válidos, a comparação conserva o estado pendente e perde os valores calculados.
def test_documented_conflict_with_no_references_suppresses_delta_and_median():
    row, records = comparison()
    row["members"].pop(0)
    review_comparisons([row], [], records, {"b": {"note": "100 mL"}})
    assert row["baseline"] is None and row["delta"] is None
    assert row["refCount"] == 0
    assert row["qualityReasons"] == ["missing_comparable_sample"]


# Uma diferença de escala pode motivar revisão mesmo com fatores de conversão idênticos.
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


# Uma mediana próxima ao preço da UFC pode esconder um valor extremo entre os membros da amostra.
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


# A comparação histórica precisa de observações nos dois períodos para publicar as medianas e a
# variação.
def test_history_suspends_both_medians_when_old_period_loses_its_reference():
    row, records = comparison()
    row["olderYear"] = "2024"
    row["members"][0]["periodRole"] = "newer"
    row["members"][1]["periodRole"] = "older"
    review_comparisons([], [row], records, {"b": {"note": "100 mL"}})
    assert row["price"] is None and row["baseline"] is None and row["delta"] is None
    assert row["newerCount"] == 1 and row["refCount"] == 0
