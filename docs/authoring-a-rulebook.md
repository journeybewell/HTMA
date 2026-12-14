# Authoring a rulebook

A rulebook is a YAML file under `rulebooks/<lab>/<version>.yaml`. The directory name and the file stem must match `rulebook.id` and `rulebook.version`.

Every pattern needs at least one citation with a title and a URL or a page locator. A rule with no citation does not load. Thresholds are data in the `when` block. The allowed shapes are `all`, `any`, `not`, a level or ratio comparison (`lt`, `lte`, `gt`, `gte`, `eq`, `neq`), an inclusive `between` band, and a reference to another pattern's status. Anything else is rejected. There is no way to run Python from a rule.

Decimal thresholds should be quoted strings (`"4.00"`) so they are not stored as binary floats.

Mark each ideal and ratio `verified` only when you have opened the source and it states that figure. Otherwise use `needs-source` and say where the number came from. `htma validate` prints those entries. Do not invent a threshold to fill a gap.

```bash
uv run htma validate rulebooks/arl/2024.1.yaml
uv run pytest
```

Pattern text must describe a measurement. The loader rejects second-person address and wording that tells the reader to take a supplement.

Optional `literature_notes` on a pattern are for `--literature-notes`. Each item needs `kind` (`association` or `approach`), `text`, and `citation`. The citation must already be in the file and must have a title, a URL, and an accessed date. The text must start with `ARL literature describes`, `ARL literature discusses`, or the same form for `Wilson` or `TEI`. Write only what you have just read on that page. Quote or closely paraphrase. Say what the source associates with the pattern, and which general nutritional approaches it discusses. Do not apply the words to a person, and do not copy a dose or an individualized diet, supplement, or protocol. If you cannot verify the page, leave the pattern without notes. The report lists those patterns.

Do not encode a cutoff that depends on sex. Until the expression language has a sex qualifier, that rule stays out of the file. A missing mineral must make the pattern indeterminate, not a guessed status.
