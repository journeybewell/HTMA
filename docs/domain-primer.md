# Domain primer

This page is for engineers. It is not guidance for a person reading their own lab report.

A hair sample is measured for mineral content. HTMA reports usually use milligrams percent: milligrams of mineral per 100 grams of hair. The engine also accepts ppm and mg/g and converts them. One milligram percent equals 10 ppm and equals 0.01 mg/g.

Interpretation in the Analytical Research Labs literature is mostly about ratios. The oxidation patterns in `arl/2024.1` use two of them:

- Fast: calcium/potassium less than 4.00 and sodium/magnesium greater than 4.17
- Slow: calcium/potassium greater than 4.00 and sodium/magnesium less than 4.17
- Mixed: one of the two crossed pairs of those same strict inequalities

A ratio that lands on 4.00 or 4.17 matches none of those clauses. The numbers come from ARL's oxidation article, linked from the rulebook. Trace Elements publishes different ratio ideals (Ca/K 4.2 and Na/Mg 4 in its 2010 newsletter). The TEI rulebooks apply those ideals in the same two-ratio form. That is an approximation. It is not TEI Fast 1-4 or Slow 1-4. The 1989 and March-April 2020 newsletters name those types and do not publish the numeric cutoffs. `htma diff` still shows where the two-ratio thresholds differ, including a Ca/K of 4.10, which is fast under the TEI approximation and not under ARL.

The other ARL patterns in this release are four lows (all four macros below ideal), four highs (all four above ideal), a calcium shell at 100 mg%, sympathetic dominance as a sodium/potassium ratio above its ideal, and a bowl (Ca/Mg above 9.5 and Na/K below 2.5). Sex-specific shell cutoffs are not evaluated.

The HTML report draws one bar per mineral with an ideal tick and the words below, at, or above ideal. The FHIR export is a collection bundle: one DiagnosticReport coded as LOINC 76770-7 and one Observation per mineral, in mg/g.
