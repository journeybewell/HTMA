"""Unit conversion. One table is the source of truth for the factors.

Milligrams percent means milligrams of analyte per 100 grams of hair, which
is how Analytical Research Labs describes the unit in its sample report
(laboratory notes: "milligrams percent (mg%) or milligrams per 100 grams of
hair"). From that definition:

* 1 mg% = 1 mg / 100 g = 10 mg / 1000 g = 10 ppm
* 1 mg% = 0.01 mg/g, so 1 mg/g = 100 mg%

ppm here means mg/kg, the mass-fraction parts-per-million used by laboratories.
The factors are exact Decimals. The ARL FAQ page that restates the ppm factor
returned HTTP 404 on 2026-12-14, so this module cites the definition and the
arithmetic rather than that page.

Values above 100,000 mg% exceed the mass of the sample (100 g of analyte per
100 g of hair) and are flagged. That ceiling is a mass-fraction bound, not a
published reference range. Calcium above 1,000 mg% stays under it.
"""

from decimal import Decimal

from htma.models.units import Unit

# Multiply a reported value by this factor to obtain mg%.
TO_MG_PERCENT: dict[Unit, Decimal] = {
    Unit.MG_PERCENT: Decimal("1"),
    Unit.PPM: Decimal("0.1"),
    Unit.MG_PER_G: Decimal("100"),
}

MASS_FRACTION_CEILING_MG_PERCENT = Decimal("100000")

UNIT_ALIASES: dict[str, Unit] = {
    "mg_percent": Unit.MG_PERCENT,
    "mg%": Unit.MG_PERCENT,
    "mgpercent": Unit.MG_PERCENT,
    "ppm": Unit.PPM,
    "mg_per_g": Unit.MG_PER_G,
    "mg/g": Unit.MG_PER_G,
}


def parse_unit(text: str) -> Unit | None:
    """Map a unit token to the enum. Comparison is case-insensitive."""
    return UNIT_ALIASES.get(text.strip().lower())


def to_mg_percent(value: Decimal, unit: Unit) -> Decimal:
    """Convert a reported value into canonical milligrams percent."""
    return value * TO_MG_PERCENT[unit]


def from_mg_percent(value: Decimal, unit: Unit) -> Decimal:
    """Convert canonical milligrams percent back into a reporting unit."""
    return value / TO_MG_PERCENT[unit]
