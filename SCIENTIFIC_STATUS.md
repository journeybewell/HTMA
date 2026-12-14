# Scientific status

This file records what kind of claim each shipped pattern is. It is a reading of the cited sources, not a clinical appraisal of hair analysis.

Hair tissue mineral analysis is used by Analytical Research Labs as an interpretive system. The oxidation labels below are that laboratory's framework. This project encodes the published definitions and does not treat them as established findings about a person.

| Pattern | Status | Why |
|---|---|---|
| `oxidation.fast` | `framework` | ARL's own article defines it as a hair Ca/K ratio less than 4.00 and a hair Na/Mg ratio greater than 4.17, and associates the configuration with an alarm stage of stress. The page attributes the construct to George Watson's metabolic typing and to Paul Eck's hair-ratio adaptation. |
| `oxidation.slow` | `framework` | Same article: Ca/K greater than 4.00 and Na/Mg less than 4.17, associated there with a resistance or exhaustion stage of stress. |
| `oxidation.mixed` | `framework` | Same article: the two crossed strict inequalities. A ratio equal to 4.00 or 4.17 is outside those clauses. |

Source checked 2026-12-14: [Oxidation Types](https://arltma.com/oxidation-types/).

`severity: notable` on all three is an editorial mapping. ARL presents oxidation type as a primary classification. The `severity_basis` field on each rule says so. The allowed severities are `informational`, `notable`, and `significant`. Words such as critical or urgent are not used.

Ideals marked `needs-source` in `rulebooks/arl/2024.1.yaml` are figures from the product requirements that were not confirmed on a live primary page during authoring. Evaluation output repeats that warning. They are not used by the three oxidation rules.
