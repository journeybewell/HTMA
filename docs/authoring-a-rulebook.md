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

Do not encode a cutoff that depends on sex. Until the expression language has a sex qualifier, that rule stays out of the file. A missing mineral must make the pattern indeterminate, not a guessed status.
