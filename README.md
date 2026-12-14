# htma-patterns

`htma-patterns` reads a hair tissue mineral analysis (HTMA) panel and reports patterns described in published laboratory literature. Every finding carries the comparison that fired and the source it came from.

The tool reports a reading of a measurement under a named rulebook. It does not identify a condition in a person, and it does not recommend a supplement, a dose, a diet, or a protocol. Hair mineral pattern names are interpretive frameworks. Some of them are contested.

Code is [MIT](LICENSE). Rulebook YAML is [CC BY 4.0](LICENSE-RULEBOOKS). The product requirements are in `PRD.md`.

## Install

Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --all-extras --dev
```

Panels are JSON. The engine stores minerals as milligrams percent (mg per 100 g of hair): `1 mg% = 10 ppm = 0.01 mg/g`. Factors live in `src/htma/core/units.py`.

```python
from decimal import Decimal
from htma import load_panel, to_mg_percent
from htma.models.units import Unit

panel, warnings = load_panel("panel.json")
print(panel.mg_percent("mineral")["Ca"])
print(to_mg_percent(Decimal("500"), Unit.PPM))  # 50 mg%
```

`make check` runs ruff, mypy, import-linter, and pytest.

The command-line quickstart (`htma demo`, `htma evaluate`) is added with the CLI milestone. Until then, use `load_panel`.
