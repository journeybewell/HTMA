"""Canonical units for hair mineral mass fractions."""

from enum import StrEnum


class Unit(StrEnum):
    """Units the engine accepts. Internal arithmetic uses milligrams percent."""

    MG_PERCENT = "mg_percent"
    PPM = "ppm"
    MG_PER_G = "mg_per_g"
