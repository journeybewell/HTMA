"""Shared decimal parsing and rounding.

Published HTMA ratios in the worked example (PRD Appendix D) are shown to the
hundredth. Comparisons use that same rounded value, so evidence cannot say
4.17 while the comparison saw 4.171.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

HUNDREDTH = Decimal("0.01")


def as_decimal(value: object) -> Decimal | None:
    """Accept int, Decimal, or a numeric string. Reject bools, floats, and NaN.

    Floats are rejected so a rulebook cannot silently pick up binary error.
    Write decimals as strings.
    """
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, Decimal):
        number = value
    elif isinstance(value, int):
        number = Decimal(value)
    elif isinstance(value, str):
        try:
            number = Decimal(value)
        except InvalidOperation:
            return None
    else:
        return None
    if not number.is_finite():
        return None
    return number


def hundredths(value: Decimal) -> Decimal:
    """Round half up to two decimal places."""
    return value.quantize(HUNDREDTH, rounding=ROUND_HALF_UP)
