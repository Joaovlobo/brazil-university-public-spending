import pytest

from public_spending.analysis.unit_labels import supply_unit_labels


# Cada caso compara o texto publicado, o rótulo exibido e o grupo usado no filtro do painel.
@pytest.mark.parametrize(
    ("original", "label", "group"),
    [
        (" litro  ", "Litro", "Litro"),
        ("LITRO", "Litro", "Litro"),
        ("QUILOGRAMA", "Quilograma", "Quilograma"),
        ("kg", "Quilograma", "Quilograma"),
        ("Grama", "Grama", "Grama"),
        ("Par 2,00 UN", "Par", "Par"),
        ("Embalagem 250,00 G", "Embalagem de 250 g", "Embalagem ou pacote de 250 g"),
        ("pacote 250g", "Pacote de 250 g", "Embalagem ou pacote de 250 g"),
        ("Pacote 0,25 KG", "Pacote de 250 g", "Embalagem ou pacote de 250 g"),
        ("Pacote 250 ML", "Pacote de 250 mL", "Embalagem ou pacote de 250 mL"),
        ("Caixa 250 g", "Caixa de 250 g", "Caixa de 250 g"),
        ("Frasco 1000 ML", "Frasco de 1 L", "Frasco de 1 L"),
        ("Frasco 1 L", "Frasco de 1 L", "Frasco de 1 L"),
        (
            "FRASCO",
            "Frasco (conteúdo não informado)",
            "Frasco (conteúdo não informado)",
        ),
        (None, None, None),
    ],
)
def test_supply_unit_labels(original, label, group):
    assert supply_unit_labels({"unit_original": original}) == (label, group)


# A capacidade estruturada permite exibir o volume que faltava no texto original da unidade.
def test_supply_unit_uses_structured_content_when_available():
    assert supply_unit_labels(
        {
            "unit_original": "FRASCO",
            "unit_status": "known",
            "packaging": "FRASCO",
            "base_unit": "l",
            "conversion_factor": "0.05",
        }
    ) == ("Frasco de 50 mL", "Frasco de 50 mL")


# Quando os dados de apresentação divergem, o rótulo mantém a indicação de conferência pendente.
def test_conflicting_unit_fields_are_kept_for_review():
    label, group = supply_unit_labels(
        {
            "unit_original": "Pacote 250 g",
            "unit_status": "unit_capacity_requires_review",
        }
    )
    assert label == group == "Pacote 250 g (a conferir)"
