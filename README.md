# htma-patterns

[![CI](https://github.com/journeybewell/HTMA/actions/workflows/ci.yml/badge.svg)](https://github.com/journeybewell/HTMA/actions/workflows/ci.yml)
[![Version](https://img.shields.io/github/v/tag/journeybewell/HTMA?label=version)](https://github.com/journeybewell/HTMA/releases/tag/v0.1.0)
[![Code license: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE)
[![Rulebooks: CC BY 4.0](https://img.shields.io/badge/rulebooks-CC%20BY%204.0-lightgrey)](LICENSE-RULEBOOKS)

`htma-patterns` reads a hair tissue mineral analysis (HTMA) panel and reports patterns described in published laboratory literature. Every finding carries the comparison that fired and the source it came from.

The tool reports a reading of a measurement under a named rulebook. It does not name a disease in a person, and it does not recommend a supplement, a dose, a diet, or a protocol. Hair mineral pattern names are interpretive frameworks. Some of them are contested. See `SCIENTIFIC_STATUS.md`.

Code is [MIT](LICENSE). Rulebook YAML is [CC BY 4.0](LICENSE-RULEBOOKS). The requirements are in `PRD.md`.

```mermaid
flowchart LR
  panel[Panel] --> rulebook[Rulebook]
  rulebook --> engine[Engine]
  engine --> json[JSON]
  engine --> html[HTML]
  engine --> fhir[FHIR]
```

## Five-minute quickstart

You need Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/journeybewell/HTMA.git
cd HTMA
uv sync --all-extras --dev
uv run htma demo
uv run htma evaluate fixtures/panels/appendix_d.json --rulebook arl/2024.1
uv run htma evaluate fixtures/panels/appendix_d.json --format html -o report.html
uv run htma evaluate fixtures/panels/appendix_d.json --format fhir
uv run htma validate rulebooks/arl/2024.1.yaml
uv run htma list-rulebooks
```

In a terminal, `demo` and `evaluate` print a text report. Piping the command, or passing `--format json`, prints JSON. `--format html` and `--format fhir` are the other forms. Under `arl/2024.1` the Appendix D panel is slow oxidation, not fast oxidation. The disclaimer is the first line. `validate` also prints ideals that are still marked `needs-source`.

Text and HTML round percent-of-ideal to a whole number. JSON keeps hundredths. Each threshold comparison states the margin, for example `Ca 98 is 2 below the 100 cutoff`. `--near-margin` defaults to `0.10`: a value within 10 percent of the cutoff is marked near threshold. That width is a project convention, not a laboratory tolerance, and it does not change present or absent.

The TEI oxidation rules are a two-ratio approximation at TEI's Ca/K 4.20 and Na/Mg 4.00 ideals. They are not TEI Fast 1-4 or Slow 1-4, which the 1989 and March-April 2020 newsletters name without numeric cutoffs. `fixtures/golden/susie_tei_difference.json` records a sample the laboratory calls Fast 4. The approximation calls it slow.

`--literature-notes` adds practitioner literature notes to text, HTML, and JSON. Each note is a cited paraphrase of what that source associates with the pattern and which general nutritional approaches it discusses. The section is for qualified practitioners. It is not a diagnosis of the person and it is not an individualized protocol. Patterns with no verified note are named in the output.

```bash
uv run htma evaluate fixtures/panels/appendix_d.json --format html -o report.html
uv run htma evaluate fixtures/panels/susie_sample_tei.json --rulebook tei/2020.1
uv run htma diff arl/2024.1 tei/2020.1 --panel fixtures/panels/ca_k_4_10.json
```

From Python:

```python
from htma import evaluate, to_json

result = evaluate("fixtures/panels/appendix_d.json", "arl/2024.1")
print(to_json(result))
```

## What a panel looks like

Minerals are JSON numbers in `mg_percent`, `ppm`, or `mg_per_g`. The engine stores milligrams percent (mg per 100 g of hair). `1 mg% = 10 ppm = 0.01 mg/g`. A partial panel is allowed: a pattern that needs a missing mineral is `indeterminate` rather than a crash. `htma validate panel.json --require potassium` names `minerals.potassium` when that value is absent.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success. Warnings may still be printed. |
| 1 | The panel or rulebook failed validation. |
| 2 | The command line was wrong. |
| 3 | The file or rulebook id was not found. |
| 4 | Reserved. |

## Development

```bash
make check
```

That runs ruff, mypy, import-linter, and pytest. GitHub Actions runs the same checks on Python 3.11 and 3.12.

Shipped rulebooks: `arl/2024.1` (eight patterns), `tei/2020.1`, and `tei/1985-1993`. `uv run htma validate rulebooks/tei/2020.1.yaml` prints the level ideals that are still `needs-source`.

Compare two rulebooks, and one panel under both:

```bash
uv run htma diff arl/2024.1 tei/2020.1
uv run htma diff arl/2024.1 tei/2020.1 --panel fixtures/panels/appendix_d.json
uv run htma diff arl/2024.1 tei/2020.1 --panel fixtures/panels/ca_k_4_10.json --format json
```

The diff compares the encoded rules. On the TEI side that is the two-ratio approximation, not TEI Fast 1-4 or Slow 1-4. `--format html` writes the mineral chart. `--format fhir` writes a FHIR R4 collection bundle. Version 0.1.0.

