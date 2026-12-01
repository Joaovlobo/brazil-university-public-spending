"""Conversões estritas: ausência, nulo e zero continuam distintos no bruto."""

from datetime import datetime
from decimal import Decimal, InvalidOperation, localcontext
from typing import Any


# Converte valores numéricos válidos para Decimal com a precisão adotada pelo pipeline.
def decimal_value(value: Any) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("booleano não é valor monetário")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("decimal malformado") from exc
    if not result.is_finite() or result < 0:
        raise ValueError("decimal negativo ou não finito")
    with localcontext() as context:
        context.prec = 50
        if result >= Decimal("1e30") or result != result.quantize(
            Decimal("0.00000001")
        ):
            raise ValueError("decimal fora da precisão decimal128(38,8)")
    return result


# Padroniza a data para o formato ISO quando a entrada pode ser interpretada.
def iso_date(value: Any) -> str | None:
    if value is None:
        return None
    # Preserve explicit offset or lack of offset; never assume a timezone.
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).isoformat()
