"""Rótulos auditáveis de fornecimento para filtros e exibição."""

from decimal import Decimal

from public_spending.analysis.rules import search_text
from public_spending.analysis.units import PACKAGING, unit

BASE_LABELS = {
    "unit": "Unidade",
    "sheet": "Folha",
    "pair": "Par",
    "test": "Teste",
    "dose": "Dose",
}
CONTAINER_LABELS = {"BOTIJAO": "Botijão", "GALAO": "Galão", "SACHE": "Sachê"}
TEXT_LABELS = {
    "MBPS": "Mbps",
    "KILOMETRO RODADO": "Quilômetro rodado",
    "QUILOMETRO RODADO": "Quilômetro rodado",
    "METRO LINEAR": "Metro",
}


def decimal_label(amount: Decimal) -> str:
    text = format(amount, "f")
    return (text.rstrip("0").rstrip(".") if "." in text else text).replace(".", ",")


# Formata o conteúdo declarado de uma apresentação em um rótulo de leitura.
def content_label(base: str, amount: Decimal) -> str:
    if base == "kg":
        if amount >= 1:
            return f"{decimal_label(amount)} kg"
        if amount >= Decimal("0.001"):
            return f"{decimal_label(amount * 1_000)} g"
        return f"{decimal_label(amount * 1_000_000)} mg"
    if base == "l":
        return (
            f"{decimal_label(amount)} L"
            if amount >= 1
            else f"{decimal_label(amount * 1_000)} mL"
        )
    if base == "m":
        return (
            f"{decimal_label(amount)} m"
            if amount >= 1
            else f"{decimal_label(amount * 100)} cm"
        )
    single, plural = {
        "unit": ("unidade", "unidades"),
        "sheet": ("folha", "folhas"),
        "pair": ("par", "pares"),
        "test": ("teste", "testes"),
        "dose": ("dose", "doses"),
    }[base]
    return f"{decimal_label(amount)} {single if amount == 1 else plural}"


# Obtém o rótulo de exibição e a chave usada para reunir grafias da mesma unidade no painel.
def supply_unit_labels(row: dict) -> tuple[str | None, str | None]:
    original = row.get("unit_original")
    if not original or not original.strip():
        return None, None
    cleaned = " ".join(original.split())
    key = search_text(cleaned)
    status = row.get("unit_status")
    if status is None:
        # Evidence rows may provide only the original label.
        candidate = unit({"unit_original": cleaned})
        status = candidate["status"]
        row = {**candidate, "conversion_factor": candidate["factor"]}
    if status == "known":
        base = row["base_unit"]
        amount = Decimal(row["conversion_factor"])
        container = row["packaging"]
        if container == "bare_supply_unit":
            label = (
                BASE_LABELS.get(base)
                or {
                    "1 kg": "Quilograma",
                    "1 g": "Grama",
                    "1 mg": "Miligrama",
                    "1 L": "Litro",
                    "1 mL": "Mililitro",
                    "1 m": "Metro",
                    "1 cm": "Centímetro",
                }[content_label(base, amount)]
            )
            return label, label
        capacity = content_label(base, amount)
        label = (
            f"{CONTAINER_LABELS.get(container, container.capitalize())} de {capacity}"
        )
        # A generic package label can broaden navigation, while the observed
        # presentation remains distinct for identifying and comparing products.
        group = (
            f"Embalagem ou pacote de {capacity}"
            if container in {"EMBALAGEM", "PACOTE"}
            else label
        )
        return label, group
    label = TEXT_LABELS.get(key, cleaned.capitalize())
    if status == "unit_capacity_requires_review":
        label += " (a conferir)"
    elif key in PACKAGING:
        label += " (conteúdo não informado)"
    return label, label
