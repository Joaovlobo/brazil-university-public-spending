from decimal import Decimal

import pytest
from test_consolidation import canonical

from public_spending.analysis.disparities import (
    compare_universities,
    compare_years,
    median,
    percent,
)


# A diferença percentual usa a referência como base. Valores iguais dão 0% e uma base zero é
# inválida.
def test_percent_is_excess_not_price_ratio_and_uses_decimal():
    assert percent(Decimal("400"), Decimal("100")) == 300
    assert percent(Decimal("50"), Decimal("100")) == -50
    assert percent(Decimal("1.10"), Decimal("1.10")) == 0
    assert median([Decimal("3"), Decimal("9")]) == 6
    with pytest.raises(ValueError):
        percent(Decimal(100), Decimal(0))


def test_external_mean_median_and_sample_do_not_mix_years_or_hospitals():
    t = canonical()
    a = {
        **canonical("r1", "reference"),
        "price_type": "homologado",
        "price_normalized_exact": "10",
    }
    b = {
        **a,
        "observation_id": "r2",
        "purchase_id": "another-purchase",
        "price_normalized_exact": "20",
    }
    c = {**a, "observation_id": "r3", "price_normalized_exact": "300"}
    # Inclui dois valores fora do escopo para demonstrar que eles ficam fora da média, da mediana
    # e da amostra.
    hospital = {**a, "scope": "hospital_or_ebserh", "price_normalized_exact": "0.01"}
    other_year = {**a, "analysis_year": "2024", "price_normalized_exact": "0.02"}
    rows, members = compare_universities([t], [a, b, c, hospital, other_year])
    row = rows[0]
    assert row["reference_count"] == 3 and len(members) == 3
    assert row["reference_median_in_target_unit_exact"] == Decimal(20)
    assert row["above_median_pct_exact"] == 400
    assert row["reference_mean_in_target_unit_exact"] == Decimal(110)
    assert row["above_mean_pct_exact"] < 0


# Uma divergência de apresentação ou descrição já impede formar o par de comparação.
def test_different_supply_sizes_and_descriptions_are_not_merged():
    t = canonical()
    ref = {**canonical("r1", "reference"), "price_type": "homologado"}
    assert not compare_universities([t], [{**ref, "packaging_content_key": "24"}])[0]
    assert not compare_universities(
        [t], [{**ref, "description_original": "Outro produto"}]
    )[0]


# Confere a conversão das duas medianas anuais para a unidade de fornecimento do ano posterior.
def test_history_compares_annual_medians_in_a_common_supply_unit():
    old = canonical("a")
    old.update(
        analysis_year="2024",
        unit_original="Quilograma",
        base_unit="kg",
        conversion_factor="1",
        price_normalized_exact="10",
    )
    newer = {
        **old,
        "observation_id": "b",
        "analysis_year": "2025",
        "unit_original": "Grama",
        "conversion_factor": "0.001",
        "price_normalized_exact": "20",
    }
    other = {**newer, "observation_id": "c", "price_normalized_exact": "40"}
    rows, members = compare_years([old, newer, other])
    assert len(rows) == 1 and len(members) == 3
    assert rows[0]["older_median_in_newer_unit_exact"] == Decimal("0.01")
    assert rows[0]["newer_median_in_newer_unit_exact"] == Decimal("0.03")
    assert rows[0]["change_pct_exact"] == 200
    assert rows[0]["unit_label_changed"] is True
