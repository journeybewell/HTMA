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

| `extremes.four_lows` | `framework` | ARL's all-four-low article: calcium, magnesium, sodium, and potassium each below ideal. |
| `extremes.four_highs` | `framework` | Lawrence Wilson's four-highs article, using the same four numbers as the ARL ideals. No ARL page with this definition was found. |
| `structure.calcium_shell` | `framework` | ARL: hair calcium above or close to 100 mg%. The rule uses greater than or equal to 100 because the page gives no width for "close to". Wilson's later 165 mg% (women) / 155 mg% (men), and Eck's above 200 mg%, are different published figures. The sex-specific pair is not encoded. |
| `ans.sympathetic_dominance` | `framework` | ARL: a high hair sodium/potassium ratio. The rule uses greater than the rulebook Na/K ideal. A potassium cutoff of 4 was not on the page that was checked. |
| `structure.bowl` | `framework` | Lawrence Wilson: Ca/Mg greater than about 9.5 and Na/K less than 2.5. The rule uses 9.5 and 2.5. |

Trace Elements oxidation rules in this project are a two-ratio approximation. They reuse ARL's two-ratio form at TEI's published ratio ideals (Ca/K 4.20 and Na/Mg 4.00 in both TEI files). They are not TEI Fast 1-4 or Slow 1-4 typing. The September-October 1989 newsletter describes Type 1 from the four levels versus ideal. The March-April 2020 newsletter names Fast and Slow types 2 through 4 and does not publish numeric cutoffs. `fixtures/golden/susie_tei_difference.json` records a TEI sample the laboratory labels Fast 4 with sympathetic dominance. Both TEI rulebooks call that panel slow oxidation under the approximation. ARL also calls sympathetic dominance present.

A finding marked near threshold is within a configurable fraction of its cutoff. The default is 10 percent of the absolute cutoff (`--near-margin 0.10`). That width is a project convention. No source used here publishes it. Present and absent do not change. ARL's calcium shell page says "above or close to 100 mg%" and gives no width, so 98 mg% stays absent and is flagged near threshold at the default.

`--literature-notes` is off unless requested. When on, present patterns can include two kinds of sentence: what the cited page associates with the pattern, and which general nutritional approaches that page discusses. The wording is "ARL literature describes/discusses" or "Wilson literature describes/discusses". Notes are for qualified practitioners. They are not applied to the person as a diagnosis, and they omit doses and individualized instructions. Checked 2026-12-14 against the citation URL on each note.

Patterns with no verified literature note, and why:

| Rulebook | Pattern | Why it is omitted |
|---|---|---|
| `tei/2020.1` and `tei/1985-1993` | `oxidation.fast`, `oxidation.slow`, `oxidation.mixed` | The encoded rule is a two-ratio approximation. The 1989 and March-April 2020 newsletters name Fast 1-4 and Slow 1-4 and do not publish numeric cutoffs or a nutritional program for this approximation. ARL's oxidation-page diet is for the ARL cutoffs, so it is not copied onto the TEI rules. |

`tei/1985-1993` level means are Table 1 of the June/July 1993 newsletter (calcium 42, iron 2.8, manganese 0.15). The PRD's older column says iron 2.2 and manganese 1.5; the table is what this file uses. `tei/2020.1` ratio ideals are the Nov-Dec 2010 newsletter. Its level ideals are the PRD's 2020 column and are marked `needs-source`.

Ideals marked `needs-source` were not confirmed on a live primary page during authoring. Evaluation output repeats that warning.
