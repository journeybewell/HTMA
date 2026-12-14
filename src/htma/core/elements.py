"""Canonical element symbols and the aliases a panel may use.

The alias table is a spelling map, not a set of reference values.
"""

from __future__ import annotations

# Symbols the engine knows. A panel key outside this table is an error.
SYMBOLS: frozenset[str] = frozenset(
    {
        "Ca",
        "Mg",
        "Na",
        "K",
        "P",
        "Fe",
        "Cu",
        "Mn",
        "Zn",
        "Cr",
        "Se",
        "B",
        "Co",
        "Mo",
        "S",
        "Li",
        "Ni",
        "Pb",
        "Hg",
        "Cd",
        "As",
        "Al",
    }
)

_NAMES: dict[str, str] = {
    "Ca": "calcium",
    "Mg": "magnesium",
    "Na": "sodium",
    "K": "potassium",
    "P": "phosphorus",
    "Fe": "iron",
    "Cu": "copper",
    "Mn": "manganese",
    "Zn": "zinc",
    "Cr": "chromium",
    "Se": "selenium",
    "B": "boron",
    "Co": "cobalt",
    "Mo": "molybdenum",
    "S": "sulfur",
    "Li": "lithium",
    "Ni": "nickel",
    "Pb": "lead",
    "Hg": "mercury",
    "Cd": "cadmium",
    "As": "arsenic",
    "Al": "aluminum",
}

ALIASES: dict[str, str] = {symbol.lower(): symbol for symbol in SYMBOLS}
ALIASES["aluminium"] = "Al"
ALIASES["sulfur"] = "S"
ALIASES["sulphur"] = "S"
for _symbol, _name in _NAMES.items():
    ALIASES[_name] = _symbol


def canonical_symbol(name: str) -> str | None:
    """Return the element symbol for a panel key, or None when it is unknown."""
    return ALIASES.get(name.strip().lower())
