# Product Requirements Document
## htma-patterns — An Open, Citable Interpretation Engine for Hair Tissue Mineral Analysis

| Field | Value |
|---|---|
| **Document status** | Draft v1.0 — for review |
| **Author** | Kelley |
| **Date** | 14 December 2026 |
| **Product name (working)** | `htma-patterns` |
| **CLI binary** | `htma` |
| **Repository** | `github.com/<owner>/htma-patterns` |
| **License (code)** | MIT |
| **License (rulebook content)** | CC BY 4.0 |
| **Target first release** | v0.1.0 (MVP) — Q1 2027 |

---

## 1. Executive summary

`htma-patterns` is an open-source, deterministic rules engine that reads a Hair Tissue Mineral Analysis (HTMA) panel and reports the metabolic patterns described in the published functional-nutrition literature — oxidation type, calcium shell, four lows, sympathetic dominance, and others — with a citation attached to every conclusion.

The core insight is that HTMA interpretation is currently locked inside proprietary lab PDFs and individual practitioner expertise. The interpretive logic exists in public articles, lab newsletters, and self-published books, but it has never been encoded as auditable, testable, versioned software. Different laboratories publish different reference ideals and different thresholds for the same named pattern — Analytical Research Labs (ARL) and Trace Elements, Inc. (TEI) disagree on the calcium ideal by a factor of 1.5 and on the calcium/potassium balance point by 5% — yet no tool exists to represent both conventions side by side and show where a given panel would be interpreted differently.

The product addresses this with three deliberate design commitments:

1. **Rulebooks are data, not code.** Every threshold, ideal value, and ratio definition lives in a versioned YAML file attributed to a specific laboratory and era. Adding a new lab convention is a pull request against a data file, not a fork of the engine.
2. **Every finding carries its evidence and its citation.** The engine reports not just "calcium shell present" but which comparison fired, against which threshold, under which rulebook version, citing which source.
3. **The tool interprets; it does not diagnose or prescribe.** Output is framed as "patterns described in the literature," never as a clinical conclusion, and never as a supplement or dosing recommendation.

The project is scoped to be buildable by a single developer in roughly eight to ten working weeks of part-time effort, with a v0.1.0 that is genuinely useful rather than a demo.

---

## 2. Problem statement

### 2.1 The practitioner problem

A functional diagnostic nutrition practitioner (FDN-P) receiving an HTMA report performs interpretation by hand. They hold a printed chart, compare roughly twenty-one mineral values against an ideal band, compute five to eight ratios mentally or on a calculator, and then pattern-match against a body of knowledge learned in certification and refined through mentorship.

This produces four concrete frictions:

- **Non-reproducibility.** Two trained practitioners looking at the same panel can name different patterns, particularly at threshold boundaries. There is no way to audit why one reading was chosen over another.
- **Opaque provenance.** When a practitioner tells a client "your calcium shell indicates psychological withdrawal," the chain from published source to that statement is invisible. Clients increasingly ask for it.
- **Convention confusion.** A panel interpreted under ARL conventions can read differently under TEI conventions. A practitioner who switches labs, or who inherits a client with an older report, has no tooling to reconcile the difference.
- **No interoperability.** HTMA results live in PDFs. They cannot flow into any health record, cannot be trended programmatically, and cannot be validated by any downstream system.

### 2.2 The software problem

As of December 2026 there is no open-source project that encodes HTMA interpretation logic. Searches of GitHub surface hydroponic nutrient calculators, generic lab-PDF-to-FHIR converters, and mineralogy tools — but nothing that models the ratio-based interpretive frameworks of functional hair analysis. Meanwhile the general "lab report to structured data" space is saturated with mature projects, meaning that building yet another PDF parser would add little value. The unoccupied ground is interpretation, not extraction.

### 2.3 Why this is worth building now

Three enabling conditions have converged:

- LOINC publishes hair-specimen codes for the relevant analytes, including a **Trace elements panel - Hair** (LOINC 76770-7), so a standards-based representation is possible today without inventing a vocabulary.
- The interpretive literature is publicly documented and citable, including lab-published newsletters and reference tables.
- Practitioners are actively publishing their own workflows and interpretation notes, indicating demand for tooling and willingness to engage with it.

---

## 3. Goals and non-goals

### 3.1 Goals

| ID | Goal | Rationale |
|---|---|---|
| G1 | Encode at least eight named HTMA patterns as declarative, citation-backed rules | Demonstrates the core thesis: interpretation is representable as data |
| G2 | Support at least three distinct rulebook versions representing real lab conventions | Enables the differentiation feature (convention diffing) |
| G3 | Emit a machine-readable, provenance-complete finding set | Makes output auditable and testable |
| G4 | Export valid FHIR R4 for mineral observations | Interoperability contribution; resume-relevant |
| G5 | Be installable and runnable in under five minutes by a developer unfamiliar with the domain | Adoption floor |
| G6 | Ship a synthetic test corpus covering every pattern | Proves correctness without requiring real patient data |
| G7 | Establish a contribution process a non-programmer domain expert can use | Long-term sustainability |

### 3.2 Non-goals (explicitly out of scope for v1)

| ID | Non-goal | Reason |
|---|---|---|
| N1 | Diagnosing any condition | Regulatory and ethical boundary; see §12 |
| N2 | Recommending supplements, dosages, or protocols | Same boundary; the literature's supplement guidance is not what this tool encodes |
| N3 | Parsing lab PDFs or OCR | Saturated problem space; input is structured JSON by design |
| N4 | Storing patient data or running as a multi-tenant service | Local-first, stateless by design |
| N5 | Interpreting blood, stool, saliva, or urine panels | HTMA only in v1; the architecture should not preclude it |
| N6 | Validating the clinical accuracy of HTMA itself | Out of scope; the project encodes published frameworks, it does not adjudicate them |
| N7 | Mobile applications | Not a differentiator |
| N8 | User accounts, billing, or any commercial surface | Open source project |

---

## 4. Success metrics

Success is measured at 90 days post-v0.1.0 and 180 days.

| Metric | 90-day target | 180-day target | Measurement |
|---|---|---|---|
| GitHub stars | 75 | 250 | Repository |
| Unique external contributors with merged PRs | 3 | 10 | Git history |
| Rulebooks contributed by non-maintainers | 1 | 3 | `rulebooks/` directory |
| Pattern coverage | 8 | 14 | Catalog count |
| Issues closed / opened ratio | ≥ 1.0 | ≥ 1.2 | Issue tracker |
| Practitioner pilot participants | 3 | 8 | Manual tracking |
| Documented downstream uses (blog posts, integrations, citations) | 2 | 6 | Manual tracking |
| Time-to-first-successful-evaluation for a new developer | < 5 min | < 5 min | User testing |

Deliberately excluded as vanity metrics: raw download counts, lines of code, commit frequency.

---

## 5. Users and personas

### P1 — The functional practitioner (primary)

**Profile.** Certified FDN-P or similar, runs a solo or small-group practice, orders HTMA through ARL or TEI, interprets results manually, is comfortable with software but does not write code.

**Needs.** Reproducible interpretation. A citation they can show a client. A way to compare a current panel against a previous one without re-deriving everything by hand.

**Constraint.** Will not use a command line. Needs either a hosted demo or a practitioner-facing wrapper. This is why the web renderer (§10.7) matters despite being "just" a demo.

**Success looks like.** She pastes a panel into the demo, gets a clean chart and a list of patterns with sources, and recognizes the output as matching her own manual reading.

### P2 — The health-tech developer (secondary, adoption engine)

**Profile.** Builds digital health products, evaluates open-source components, cares about license clarity and data quality.

**Needs.** A library with a clean API, typed models, deterministic output, and no legal ambiguity about the rulebook content.

**Success looks like.** He imports the package, evaluates a fixture, and the output schema is self-explanatory.

### P3 — The domain expert contributor (sustainability)

**Profile.** Experienced practitioner or researcher with deep HTMA knowledge, moderate technical comfort, willing to contribute threshold corrections and missing patterns.

**Needs.** A contribution path that does not require understanding the engine internals — edit a YAML file, add a citation, open a PR.

**Success looks like.** She corrects a threshold in a rulebook, the test suite tells her whether the change broke anything, and her PR merges.

### P4 — The curious client (edge)

**Profile.** Health-engaged individual who has their own HTMA report and wants to understand it.

**Needs.** Plain-language explanations. Not served directly in v1 — the tool is practitioner-facing — but the web renderer should not be actively hostile to them.

---

## 6. Scope

### 6.1 In scope for v0.1.0

- Python library, CLI, and JSON schemas
- Structured panel input (JSON) with a documented schema
- Unit normalization (mg% primary, ppm and mg/g supported)
- Ratio computation for a defined ratio set
- Declarative rule engine evaluating patterns against a rulebook
- Three shipped rulebooks: ARL current, TEI 2020, TEI 1985–1993
- Eight named patterns
- Evidence and citation tracking in output
- Rulebook diffing
- FHIR R4 export of observations
- Static HTML report renderer with the classic chart
- Synthetic test fixture generator and golden-file test suite
- Documentation site content in `/docs`

### 6.2 In scope for v0.2.0 and beyond

- Additional patterns (target fourteen total)
- Trend comparison across multiple panels for one subject
- Additional rulebooks (other labs, practitioner-defined)
- Plugin interface for third-party pattern packs
- Optional TypeScript port or WASM build
- GI-MAP and other modality rulebooks under the same architecture

### 6.3 Explicitly deferred

- Anything requiring real patient data
- Hosted multi-user service
- Interpretation of non-HTMA modalities
- Any form of clinical recommendation

---

## 7. Domain primer (for engineers)

This section exists so an engineer with no health background can read the rest of the document. It is not medical guidance.

**What HTMA measures.** A hair sample is analyzed for its mineral content. Results are conventionally reported in **milligrams percent (mg%)**, meaning milligrams of mineral per 100 grams of hair. Roughly twenty-one elements are typically reported: macro minerals (calcium, magnesium, sodium, potassium, phosphorus), trace minerals (iron, copper, manganese, zinc, chromium, selenium, boron, cobalt, molybdenum, sulfur, lithium, nickel), and toxic metals (lead, mercury, cadmium, arsenic, aluminum).

**Why ratios.** The interpretive framework holds that individual mineral levels are less meaningful than their relationships. A calcium value of 60 is read differently depending on magnesium. Consequently the literature defines a small set of canonical ratios, each with a published ideal value, and interpretations are largely statements about ratios and about patterns formed by combinations of levels and ratios.

**Core ratios and ideals.**

| Ratio | Common name | ARL ideal | TEI ideal |
|---|---|---|---|
| Ca/Mg | Blood sugar / lifestyle ratio | 6.67 | 7.00 (2010) |
| Ca/K | Thyroid ratio | 4.00 | 4.20 |
| Na/Mg | Adrenal ratio | 4.17 | 4.00 |
| Na/K | Vitality ratio | 2.50 | 2.40 |
| Zn/Cu | — | 8.00 | 8.00 |
| Ca/P | — | 2.50 | — |
| Fe/Cu | — | — | 1.12 (older) / 0.90 |

**Oxidation typing.** The central concept. A subject is classified into fast, slow, or mixed oxidation based on two ratios:

- **Fast** — Ca/K below 4.00 **and** Na/Mg above 4.17
- **Slow** — Ca/K above 4.00 **and** Na/Mg below 4.17
- **Mixed** — one ratio on each side

The lower the Ca/K or the higher the Na/Mg, the faster the rate. Very slow is sometimes delineated at Ca/K above 10 with Na/Mg below 1.

**Why this matters for design.** Note that the definitions are threshold pairs with an AND relationship, that the thresholds differ by laboratory, and that "mixed" is defined as the complement. This is precisely the kind of logic that is trivial to encode and impossible to audit when it lives in someone's head. It is also why a naive hardcoded implementation would fail: the thresholds are not universal constants, they are lab-specific conventions with publication dates.

**A necessary caveat.** Hair mineral analysis as a clinical tool is contested in mainstream medicine, and specific interpretive constructs — notably "hidden copper toxicity" — are practitioner frameworks rather than validated findings. The project must encode these frameworks faithfully and attribute them honestly, without implying they are established fact. See §12.3.

---

## 8. Conceptual model

Five concepts carry the whole design. Understanding these is sufficient to understand the product.

### 8.1 Panel

A **Panel** is the input: a set of mineral measurements from one hair sample for one subject, plus minimal metadata (collection date, lab identifier if known, units, optional subject sex and age band). A panel is immutable once constructed.

### 8.2 Rulebook

A **Rulebook** is a versioned, attributed bundle of interpretive knowledge. It contains three things:

- **Ideals** — the reference values that levels are compared against
- **Ratio definitions** — which ratios exist and what their ideal values are
- **Pattern rules** — the named patterns and the logical conditions that detect them

A rulebook is bound to a specific laboratory and a specific era. `arl/2024.1` and `tei/2020.1` are distinct rulebooks even where they agree, because attribution requires that agreement be explicit rather than assumed.

### 8.3 Pattern

A **Pattern** is a named, clinically-flavored construct from the literature — "Fast Oxidation," "Calcium Shell," "Four Lows." A pattern has an identifier, a human name, a plain-language description, a severity *classification*, and one or more rules that detect it.

Critically, a pattern is not a diagnosis. It is a label the literature applies to a configuration of measurements.

### 8.4 Finding

A **Finding** is the output of evaluating one pattern rule against one panel. It records whether the pattern is present, absent, or indeterminate (insufficient data), together with the specific comparisons that produced that result and the citations supporting the rule.

### 8.5 Citation

A **Citation** is a structured reference — source title, author or organization, URL, publication or access date, and optionally a page or section locator. Every rule must carry at least one. A rule without a citation fails validation and cannot be loaded.

---

## 9. Functional requirements

Requirements are numbered for traceability. Each carries acceptance criteria in Given/When/Then form where the behavior is non-obvious.

### 9.1 Panel ingestion

**FR-1.1** The system shall accept a panel as a JSON document conforming to the published Panel schema (§11.1).

**FR-1.2** The system shall validate input against the schema and reject malformed panels with an error identifying every offending field, not merely the first.

> *Given* a panel missing the `potassium` value
> *When* validation runs
> *Then* the error lists `minerals.potassium` as missing and does not raise a generic parse exception.

**FR-1.3** The system shall accept mineral values in any of three supported units — `mg_percent`, `ppm`, and `mg_per_g` — and normalize internally to a single canonical unit.

**FR-1.4** The system shall reject a panel containing values in mixed units unless each value carries its own unit annotation.

**FR-1.5** The system shall accept partial panels. Missing minerals shall not cause evaluation failure; instead, patterns depending on missing minerals shall be reported with status `indeterminate`.

**FR-1.6** The system shall reject physically implausible values (negative, or exceeding a documented sanity ceiling per mineral) with a warning-level diagnostic rather than a hard failure, because laboratories have been known to report extreme values such as calcium above 1000 mg%.

### 9.2 Unit normalization

**FR-2.1** The system shall convert between `mg_percent`, `ppm`, and `mg_per_g` losslessly within floating-point tolerance.

**FR-2.2** The system shall document and test the conversion factors explicitly. The relationship `1 mg% = 10 ppm = 0.01 mg/g` shall be encoded in a single source of truth with dedicated unit tests.

**FR-2.3** The system shall preserve the original reported value and unit alongside the normalized value in all outputs, so that a report can display what the lab actually printed.

> *Rationale:* LOINC expresses hair mineral mass content as mg/g, while HTMA reports conventionally use mg%, a factor-of-100 difference. Silent unit errors here would be catastrophic and invisible.

### 9.3 Ratio computation

**FR-3.1** The system shall compute all ratios defined in the active rulebook.

**FR-3.2** Ratio definitions shall be data, not code — each ratio specifies a numerator, denominator, ideal value, and optional accepted range.

**FR-3.3** The system shall compute and report a percentage-of-ideal for each ratio, because the literature routinely expresses ratio findings this way.

**FR-3.4** The system shall suppress ratio computation when either constituent mineral is absent, and mark dependent patterns indeterminate.

**FR-3.5** The system shall guard against division by zero and report a diagnostic rather than raising.

### 9.4 Rule evaluation

**FR-4.1** The system shall evaluate every pattern rule in the active rulebook against the normalized panel.

**FR-4.2** The rule expression language shall be declarative and closed — it shall not permit arbitrary code execution, file access, network access, or host language evaluation.

**FR-4.3** The system shall support the following expression primitives: level comparison against a constant, level comparison against a rulebook ideal, ratio comparison against a constant, ratio comparison against the rulebook ideal, band membership, and the boolean combinators `all`, `any`, `not`.

**FR-4.4** The system shall support compound patterns whose conditions reference other patterns' results, with a documented evaluation order and cycle detection.

**FR-4.5** The system shall produce, for every evaluated rule, a structured evidence record listing each primitive comparison, the operand values used, and the boolean outcome.

> *Given* a panel with Ca/K of 3.2 and Na/Mg of 3.9
> *When* the fast-oxidation rule evaluates
> *Then* evidence records `Ca_K lt 4.00 → true` and `Na_Mg gt 4.17 → false`
> *And* the finding status is `absent`.

**FR-4.6** Evaluation shall be deterministic and order-independent: the same panel and rulebook shall always produce byte-identical output.

**FR-4.7** The system shall complete evaluation of a 25-pattern rulebook against a 21-mineral panel in under 50 milliseconds on commodity hardware.

### 9.5 Rulebook management

**FR-5.1** Rulebooks shall be distributed as YAML files in a documented directory structure, with one directory per laboratory.

**FR-5.2** Each rulebook shall declare an identifier, human name, semantic version, effective date, source attribution, and default unit convention.

**FR-5.3** The system shall validate rulebooks on load, rejecting any that reference undefined minerals, undefined ratios, malformed expressions, or missing citations.

**FR-5.4** The system shall support explicit rulebook selection by identifier and version.

**FR-5.5** The system shall support discovery of all bundled rulebooks with their metadata.

**FR-5.6** The system shall refuse to load a rulebook whose declared schema version is newer than the engine supports, with an actionable error message.

### 9.6 Rulebook diffing

**FR-6.1** The system shall produce a structured diff between any two rulebooks, reporting per-pattern presence, per-threshold changes, per-ideal changes, and per-ratio-definition changes.

**FR-6.2** The system shall, given a panel and two rulebooks, report every pattern whose status differs between them.

> *Given* a panel with Ca/K of 4.10
> *When* diffed between `arl/2024.1` (threshold 4.00) and `tei/2020.1` (threshold 4.20)
> *Then* the diff reports that Fast Oxidation is present under ARL and absent under TEI, with both threshold values cited.

**FR-6.3** The diff output shall be available in both human-readable text and structured JSON.

**FR-6.4** The diff shall distinguish between a threshold change, an ideal value change, and a rule logic change, because these carry different interpretive weight.

### 9.7 Provenance and citation

**FR-7.1** Every pattern rule shall carry at least one citation; a rule with none shall fail rulebook validation.

**FR-7.2** Every finding in output shall include the full citation objects for its governing rule, not merely citation identifiers.

**FR-7.3** The system shall record, for each finding, the rulebook identifier and version used, and a content hash of the rulebook file, so that any historical output can be traced to the exact knowledge it was derived from.

**FR-7.4** The system shall emit a machine-readable `disclaimer` field in every output document, containing a fixed, versioned disclaimer string.

### 9.8 FHIR export

**FR-8.1** The system shall export a panel and its interpretation as a FHIR R4 `Bundle` containing one `DiagnosticReport` and one `Observation` per reported mineral.

**FR-8.2** Each mineral `Observation` shall carry a LOINC code where a code for that analyte in a hair specimen exists, with a documented fallback to a project-local code system where none does.

**FR-8.3** Each `Observation` shall populate `referenceRange` from the rulebook ideals where the rulebook defines a range, respecting the FHIR constraint that a reference range must carry at least a low, a high, or text.

**FR-8.4** The system shall place pattern findings in `DiagnosticReport.conclusion` as human-readable text and in `DiagnosticReport.conclusionCode` using project-local codes, since no standard terminology exists for these constructs.

**FR-8.5** The emitted bundle shall validate against the FHIR R4 specification using an available validator, and the test suite shall assert this.

**FR-8.6** The system shall not fabricate patient identity. Subject fields shall be limited to what the panel provides; the export shall use an anonymous or pseudonymous subject reference.

### 9.9 Report rendering

**FR-9.1** The system shall render a self-contained static HTML report from a panel and finding set, with no external network dependencies.

**FR-9.2** The report shall display each mineral value against its rulebook ideal band, in the visual idiom familiar to HTMA practitioners — a horizontal bar per mineral with an ideal marker.

**FR-9.3** The report shall display the canonical ratios with ideal, measured, and percentage-of-ideal.

**FR-9.4** The report shall list every present pattern with its plain-language description and its citations, rendered as clickable links.

**FR-9.5** The report shall display the disclaimer prominently, above the findings.

**FR-9.6** The report shall be legible when printed to PDF and shall not rely on color alone to convey meaning, for accessibility.

**FR-9.7** The report shall indicate which rulebook and version produced it.

### 9.10 Command line interface

**FR-10.1** The CLI shall provide an `evaluate` command accepting a panel path and optional rulebook selection, with output format selection among `json`, `html`, and `fhir`.

**FR-10.2** The CLI shall provide a `diff` command for rulebook comparison.

**FR-10.3** The CLI shall provide a `validate` command for rulebook and panel validation.

**FR-10.4** The CLI shall provide a `list-rulebooks` command.

**FR-10.5** The CLI shall provide a `demo` command that evaluates a bundled example panel so that a new user can see real output without sourcing their own data.

**FR-10.6** All CLI commands shall exit with a documented, stable exit code scheme.

### 9.11 Python library API

**FR-11.1** The library shall expose a single primary entry point suitable for the common case, requiring no more than three lines of code to evaluate a panel.

**FR-11.2** The library shall expose typed models for Panel, Rulebook, Finding, and Citation, with full type annotations.

**FR-11.3** The library shall not require network access for any operation.

**FR-11.4** The library shall support Python 3.11 and later.

### 9.12 Testing and fixtures

**FR-12.1** The system shall include a fixture generator that synthesizes panels designed to trigger each pattern, and panels designed to sit precisely on threshold boundaries.

**FR-12.2** The test suite shall include golden-file tests asserting exact output for a defined set of fixtures.

**FR-12.3** The test suite shall include property-based tests asserting invariants: that scaling all mineral values by a constant preserves ratio-based findings, that adding a mineral never removes an unrelated finding, and that evaluation is order-independent.

**FR-12.4** The test suite shall assert that every shipped rulebook validates, that every pattern has at least one fixture exercising both its present and absent state, and that every citation URL resolves to a non-error response in a scheduled non-blocking check.

**FR-12.5** Test coverage of the engine core shall exceed 90%.

---

## 10. Rule DSL specification

This is the most consequential design decision in the product. The DSL must be expressive enough for the domain, restrictive enough to be safe, and readable enough for a non-programmer to review.

### 10.1 Design principles

- **Declarative only.** No loops, no variables, no functions, no side effects.
- **Closed vocabulary.** Only the primitives listed in FR-4.3 exist. Anything else is a validation error.
- **Assertions, not procedures.** A rule states a condition; it does not describe steps.
- **Citation-mandatory.** Capability without provenance is rejected at load time.

### 10.2 Minimal complete example

```yaml
schema_version: "1.0"

rulebook:
  id: arl
  name: "Analytical Research Labs"
  version: "2024.1"
  effective_from: "2024-01-01"
  units: mg_percent
  attribution: "Reference ideals and interpretive conventions as published by Analytical Research Labs"
  citations:
    - id: arl-oxidation
      title: "Oxidation – Types"
      publisher: "Analytical Research Labs"
      url: "https://arltma.com/newsletters/oxidation-types/"
      accessed: "2026-12-14"

ideals:
  Ca: 40
  Mg: 6
  Na: 25
  K: 10
  Cu: 2.5
  Zn: 20
  P: 16
  Fe: 3.5
  Mn: 0.04

ratios:
  Ca_Mg:
    numerator: Ca
    denominator: Mg
    ideal: 6.67
  Ca_K:
    numerator: Ca
    denominator: K
    ideal: 4.00
  Na_Mg:
    numerator: Na
    denominator: Mg
    ideal: 4.17
  Na_K:
    numerator: Na
    denominator: K
    ideal: 2.50
  Zn_Cu:
    numerator: Zn
    denominator: Cu
    ideal: 8.00

patterns:
  - id: oxidation.fast
    name: "Fast Oxidation"
    category: oxidation
    severity: notable
    description: >
      A configuration the literature associates with an alarm stage of stress,
      characterized by elevated thyroid and adrenal activity. Defined by a
      calcium/potassium ratio below the balance point together with a
      sodium/magnesium ratio above it.
    when:
      all:
        - ratio: Ca_K
          op: lt
          value: 4.00
        - ratio: Na_Mg
          op: gt
          value: 4.17
    citations: [arl-oxidation]
```

### 10.3 Expression grammar

```
expression  := "all" ":" list
             | "any" ":" list
             | "not" ":" expression
             | comparison
             | derived

comparison  := level_cmp | ratio_cmp | band
level_cmp   := { "level": ELEMENT, "op": OP, "value": NUMBER }
             | { "level": ELEMENT, "op": OP, "ideal": true }
ratio_cmp   := { "ratio": RATIO_ID, "op": OP, "value": NUMBER }
             | { "ratio": RATIO_ID, "op": OP, "ideal": true }
band        := { "level": ELEMENT, "between": [NUMBER, NUMBER] }
derived     := { "pattern": PATTERN_ID, "status": "present" | "absent" }

OP          := "lt" | "lte" | "gt" | "gte" | "eq" | "neq"
```

### 10.4 Semantics

- `all` is logical conjunction; empty list is invalid.
- `any` is logical disjunction; empty list is invalid.
- `not` negates a single expression.
- `ideal: true` compares against the rulebook's ideal for that element or ratio, enabling a rule to be expressed in relative terms so that it survives a change of reference convention.
- A comparison against a missing mineral evaluates to `indeterminate`, not `false`. Indeterminate propagates: `all` with an indeterminate child and no false child is indeterminate; `any` with an indeterminate child and no true child is indeterminate; `not` of indeterminate is indeterminate.
- `derived` references another pattern and inherits its status. Cycles are a validation error.

### 10.5 Pattern severity taxonomy

Deliberately avoided: "critical," "severe," "urgent." These are clinical judgments the tool has no standing to make. The allowed values are:

| Value | Meaning |
|---|---|
| `informational` | A descriptive observation the literature notes without emphasis |
| `notable` | A pattern the literature treats as a significant finding worth addressing |
| `significant` | A pattern the literature treats as indicating substantial imbalance |

The mapping from literature language to these values is a documented editorial judgment, recorded in the rule's `severity_basis` field with a citation.

### 10.6 Naming conventions

- Pattern IDs are dot-delimited, lowercase, and namespaced by category: `oxidation.fast`, `copper.hidden`, `structure.calcium_shell`, `extremes.four_lows`.
- IDs are permanent. Renaming requires a deprecated alias.
- Display names are title case and match the literature's naming where the literature is consistent.

---

## 11. Data models

### 11.1 Panel schema

```json
{
  "schema_version": "1.0",
  "panel_id": "urn:uuid:8f14e45f-ceea-467f-a8c1-1a2b3c4d5e6f",
  "collected_on": "2026-11-02",
  "units": "mg_percent",
  "lab": { "name": "Analytical Research Labs", "code": "arl" },
  "subject": { "sex": "female", "age_band": "40-49" },
  "minerals": {
    "Ca": 98.0,
    "Mg": 4.0,
    "Na": 11.0,
    "K": 6.0,
    "Fe": 1.0,
    "Cu": 3.8,
    "Mn": 0.020,
    "Zn": 14.0,
    "Cr": 0.030,
    "Se": 0.061,
    "P": 10.0
  },
  "toxic_metals": {
    "Pb": 0.12,
    "Hg": 0.004
  },
  "provenance": {
    "source": "manual_entry",
    "entered_by": "practitioner"
  }
}
```

Notes on field semantics:

- `subject.sex` is optional but materially affects some pattern thresholds — the calcium shell threshold differs by sex in at least one published convention. When absent, sex-dependent rules report `indeterminate` rather than guessing.
- `subject.age_band` is optional and reserved for future use; v1 does not vary thresholds by age.
- `lab` is informational only. The rulebook is selected explicitly, never inferred from lab, because a lab may have multiple historical conventions.
- `minerals` keys are canonical element symbols. A documented alias table maps common variants (`Calcium`, `Ca`, `calcium`) to canonical form.

### 11.2 Finding schema

```json
{
  "pattern_id": "oxidation.fast",
  "name": "Fast Oxidation",
  "status": "absent",
  "severity": "notable",
  "rulebook": { "id": "arl", "version": "2024.1", "content_hash": "sha256:..." },
  "evidence": [
    {
      "expr": { "ratio": "Ca_K", "op": "lt", "value": 4.00 },
      "actual": 16.33,
      "result": false
    },
    {
      "expr": { "ratio": "Na_Mg", "op": "gt", "value": 4.17 },
      "actual": 2.75,
      "result": false
    }
  ],
  "citations": [
    {
      "id": "arl-oxidation",
      "title": "Oxidation – Types",
      "publisher": "Analytical Research Labs",
      "url": "https://arltma.com/newsletters/oxidation-types/",
      "accessed": "2026-12-14"
    }
  ]
}
```

**FR-11.5** Status shall be one of `present`, `absent`, `indeterminate`. No other values.

### 11.3 Evaluation result envelope

```json
{
  "schema_version": "1.0",
  "engine_version": "0.1.0",
  "panel_id": "urn:uuid:...",
  "rulebook": { "id": "arl", "version": "2024.1", "content_hash": "sha256:..." },
  "normalized": { "units": "mg_percent", "minerals": { "Ca": 98.0 } },
  "ratios": [
    { "id": "Ca_Mg", "value": 24.5, "ideal": 6.67, "percent_of_ideal": 367.3 }
  ],
  "findings": [],
  "diagnostics": [],
  "disclaimer": {
    "version": "1.0",
    "text": "This output describes patterns as defined in published literature..."
  }
}
```

---

## 12. Safety, ethics, and regulatory positioning

This section is not boilerplate. It constrains the product's behavior and is a hard requirement.

### 12.1 What the tool must never do

- State or imply a diagnosis
- Recommend a supplement, dose, dietary protocol, or treatment
- Rank subjects, score health, or predict outcomes
- Present a pattern as a fact about a person rather than a reading of a measurement
- Operate on data without emitting the disclaimer

### 12.2 Language standards

Output copy shall use descriptive, attributed constructions:

- Correct: "The literature describes this configuration as fast oxidation."
- Correct: "Pattern present under Analytical Research Labs conventions, v2024.1."
- Incorrect: "You are a fast oxidizer."
- Incorrect: "This indicates adrenal exhaustion."
- Incorrect: "Supplement with magnesium."

Every pattern `description` field shall be reviewed against these standards during the rulebook review process. A lint rule in CI shall flag prohibited phrasings, including second-person address and imperative verbs directed at the reader.

### 12.3 Honest framing of contested constructs

Several encoded constructs are not established clinical findings. "Hidden copper toxicity" in particular is described in the literature as a practitioner interpretation, and hair analysis generally has limited validation as a clinical tool. The project shall:

- Include a `SCIENTIFIC_STATUS.md` documenting, construct by construct, what is well-documented, what is contested, and what is explicitly an interpretive framework
- Attach a `status` annotation to each pattern: `documented`, `contested`, or `framework`
- Surface that annotation in output, so a consumer can filter to only well-documented patterns

This is a credibility requirement, not a legal formality. A project that encodes contested frameworks while implying they are settled would deserve the criticism it received.

### 12.4 Regulatory posture

The project is a software library, not a medical device. It makes no diagnostic claims, is not marketed for clinical decision-making, and ships with a disclaimer to that effect. The README, documentation, and PyPI description shall state this plainly. The project shall not use the terms "diagnose," "treat," "cure," or "clinical decision support" in its own description of itself.

### 12.5 Data handling

The library performs no telemetry, no analytics, no network calls during evaluation, and stores nothing. Panels are processed in memory. The hosted demo, if operated, shall process in the browser or discard immediately and shall display a notice to that effect.

### 12.6 Contribution governance

A rule change — threshold, ideal, or logic — requires: a citation supporting the change, a description of the source's own convention, and review by a second contributor. Changes without citations are closed without merge, politely and with an explanation of the standard.

---

## 13. Pattern catalog for v0.1.0

Eight patterns ship in the MVP. Thresholds below reflect published conventions and are recorded here for scope definition; each must be re-sourced and cited during rulebook authoring, and where sources conflict the conflict is preserved as separate rulebook entries rather than resolved.

| ID | Name | Detection logic (summary) | Known threshold divergence |
|---|---|---|---|
| `oxidation.fast` | Fast Oxidation | Ca/K < 4.00 AND Na/Mg > 4.17 | Ca/K 4.00 (ARL) vs 4.20 (TEI); Na/Mg 4.17 (ARL) vs 4.00 (TEI) |
| `oxidation.slow` | Slow Oxidation | Ca/K > 4.00 AND Na/Mg < 4.17 | Same balance points as above |
| `oxidation.mixed` | Mixed Oxidation | One ratio on each side of its balance point | Same |
| `extremes.four_lows` | Four Lows | Ca < 40 AND Mg < 6 AND Na < 25 AND K < 10 | Ideals vary: TEI Ca 60 or 63 depending on era |
| `extremes.four_highs` | Four Highs | All four electrolyte values above ideal | Same |
| `structure.calcium_shell` | Calcium Shell | Ca above the shell threshold | 200 (Eck original), 170, or 165 female / 155 male depending on source; ARL describes it from ~100 |
| `ans.sympathetic_dominance` | Sympathetic Dominance | K ≤ 4.00, or slow oxidation with elevated Na/K | K ≤ 4 consistent; Na/K cutoff described variously as 3 to 4; Ca/Mg > 9.5 as severity modifier |
| `structure.bowl` | Bowl Pattern | Ca/Mg > 9.5 AND Na/K < 2.50 | Modest variation in both cutoffs across sources |

Patterns deliberately deferred to v0.2: hidden copper (multi-indicator composite, requires a scoring model), step up/step down, coming alive, trying too hard (composite of calcium shell and sympathetic dominance — will ship as the first test of `derived` expressions), and additional single-level and composite patterns.

The calcium shell case is instructive and should be treated as the reference example for how to handle conflict. Four distinct thresholds are published by different authorities. Rather than picking one, the project ships multiple rulebooks and lets the diff feature make the disagreement legible. That is the product's thesis in miniature.

---

## 14. Architecture

### 14.1 Component overview

```
┌─────────────────────────────────────────────────────┐
│  Input layer                                        │
│  JSON panel → schema validation → normalization     │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│  Knowledge layer                                    │
│  YAML rulebook → validation → content hash          │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│  Evaluation core                                    │
│  ratio computation → expression tree → findings     │
│  (pure, deterministic, no I/O)                      │
└──────────────────────┬──────────────────────────────┘
                       │
      ┌────────────────┼────────────────┐
      ▼                ▼                ▼
  JSON output     FHIR export      HTML render
```

### 14.2 Technology choices

| Concern | Choice | Rationale |
|---|---|---|
| Language | Python 3.11+ | Domain-appropriate, contributor-accessible, strong typing support |
| Models | Pydantic v2 | Validation, serialization, and schema generation from one definition |
| CLI | Typer | Thin wrapper over Click; good help output; low ceremony |
| YAML | ruamel.yaml | Preserves comments and ordering, which matters for human-edited rulebooks |
| Templating | Jinja2 | HTML report rendering |
| Testing | pytest, Hypothesis | Standard; property-based testing is a requirement |
| Linting | ruff, mypy | Fast, strict |
| Docs | MkDocs Material | Simple, static, good for a documentation-as-product project |
| Packaging | uv + hatchling | Modern, fast, reproducible |

### 14.3 Layering rule

The evaluation core shall not import from the I/O, CLI, FHIR, or rendering layers. This is enforced by an import-linter check in CI. The core must be usable as a pure function: panel plus rulebook in, findings out.

### 14.4 Directory structure

```
htma-patterns/
├── src/htma/
│   ├── __init__.py
│   ├── models/          # Pydantic models
│   ├── core/            # normalization, ratios, evaluation — pure
│   ├── rulebook/        # loading, validation, hashing
│   ├── export/          # fhir, html
│   └── cli/
├── rulebooks/
│   ├── arl/2024.1.yaml
│   ├── tei/2020.1.yaml
│   └── tei/1985-1993.yaml
├── fixtures/
│   ├── panels/
│   └── golden/
├── tests/
├── docs/
│   ├── domain-primer.md
│   ├── authoring-a-rulebook.md
│   ├── scientific-status.md
│   └── contributing.md
├── SCIENTIFIC_STATUS.md
├── PRD.md
├── README.md
├── LICENSE
└── pyproject.toml
```

### 14.5 Extension model

v1 supports extension by rulebook, not by plugin. A third party who wants new patterns writes a rulebook. v0.2 may add a plugin interface for pattern packs that need behavior beyond the DSL's expressiveness; that interface is deliberately not designed yet, because designing it before real extensibility pressure exists would produce the wrong abstraction.

---

## 15. Milestones

Estimates assume part-time effort of roughly ten to twelve hours per week.

| Milestone | Scope | Est. | Exit criteria |
|---|---|---|---|
| **M0 — Foundations** | Repo scaffolding, models, panel schema, unit normalization with tests, CI | 1 wk | A panel validates and normalizes; CI green |
| **M1 — Ratio engine** | Ratio computation, percentage-of-ideal, missing-data handling | 1 wk | All defined ratios computed correctly against hand-checked fixtures |
| **M2 — Expression engine** | DSL parser, validator, evaluator, evidence capture | 2 wks | Every primitive has unit tests; determinism test passes |
| **M3 — First rulebook** | ARL 2024.1 with three oxidation patterns, fully cited | 1 wk | Rulebook validates; three patterns detect correctly on fixtures |
| **M4 — CLI** | evaluate, validate, list-rulebooks, demo | 1 wk | A new user reaches output in under five minutes |
| **M5 — Remaining patterns** | Five more patterns; TEI rulebooks | 1.5 wks | Eight patterns, three rulebooks, all cited |
| **M6 — Diffing** | Rulebook diff, panel-under-two-rulebooks diff | 1 wk | Diff produces the documented worked example correctly |
| **M7 — Rendering** | HTML report with chart, accessible and printable | 1 wk | Report legible in print; passes contrast checks |
| **M8 — FHIR export** | DiagnosticReport + Observations, validation in CI | 1 wk | Bundle validates against FHIR R4 |
| **M9 — Hardening** | Property tests, fixtures for every pattern, docs, SCIENTIFIC_STATUS | 1.5 wks | Coverage > 90%; docs complete; v0.1.0 tagged |

**Total: approximately 11 weeks.** M0 through M4 constitute a coherent early release (~6 weeks) if a milestone checkpoint is wanted for a public launch before the full v0.1.0.

---

## 16. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Source material is paywalled or link-rots, leaving citations unverifiable | Medium | High | Prefer stable published sources; archive citation snapshots; scheduled link checks; cite publication date and access date |
| Domain experts dispute encoded thresholds publicly | Medium | Medium | The multi-rulebook design turns dispute into a contribution path; document that disagreement is expected and representable |
| Project is read as medical advice and attracts criticism | Medium | High | Disclaimer in every artifact; language linting; SCIENTIFIC_STATUS.md; explicit non-goals; careful project description |
| Scope creep into PDF parsing or other modalities | High | Medium | Non-goals are explicit; v1 input is JSON only by decision, not by omission |
| DSL proves too weak for later patterns | Medium | Medium | DSL is versioned; schema_version gate; extension model considered for v0.2 |
| Low adoption because practitioners don't use CLIs | High | Medium | Web renderer and demo path; early practitioner pilots; consider a hosted demo |
| Single-maintainer bus factor | Medium | High | Documentation-as-product discipline; contribution guide; governance doc; small, reviewable PRs |
| Legal concern about redistributing lab-published reference values | Low | Medium | Facts and reference values are generally not copyrightable, but attribution is given regardless; content licensed CC BY; no lab trademarks used in project branding |

---

## 17. Open questions

1. **Should the FHIR export use LOINC 76770-7 (Trace elements panel - Hair) as the DiagnosticReport code?** Likely yes, but the panel's member codes may not align with HTMA conventions, and the mismatch needs investigation before committing.
2. **How should sex-dependent thresholds be modeled?** A `sex` qualifier on a comparison is the obvious answer, but it adds DSL surface area. Deferring to v0.2 and marking sex-dependent rules indeterminate is the conservative path.
3. **Is a separate code system or a FHIR CodeSystem resource the right home for pattern codes?** A published CodeSystem in the repository would be more standards-friendly than a local identifier scheme.
4. **Should percentage-of-ideal be part of the core output or a rendering concern?** It is in the literature's idiom, which argues for core.
5. **What is the right threshold for "very slow" oxidation, and does it belong in v1?** Sources describe Ca/K above 10 with Na/Mg below 1; including it would make nine patterns.
6. **Should the project publish a hosted read-only demo?** Strong adoption argument; adds operational and liability surface. Deferred pending pilot feedback.

---

## 18. Appendices

### 18.1 Appendix A — Reference values by convention

Confirmed from published sources; to be re-verified and cited per rulebook during authoring.

| Element | ARL ideal | TEI ideal (2020) | TEI ideal (older) |
|---|---|---|---|
| Calcium | 40 | 63 | 42 (1985–1993); 60 (2008+) |
| Magnesium | 6 | 5.35 | 6 |
| Sodium | 25 | 18.5 | 24 |
| Potassium | 10 | 12.5 | 10 |
| Copper | 2.5 | 1.65 | 2.5 |
| Zinc | 20 | 15.5 | 20 |
| Phosphorus | 16 | 15.5 | 16 |
| Iron | 3.5 | 1.5 | 2.2 |
| Manganese | 0.04 | 0.062 | 1.5 (older figures vary widely by source) |
| Chromium | — | 0.05 | 0.8 |
| Selenium | — | 0.08 | 0.08 |
| Boron | — | 0.415 | 0.15 |
| Cobalt | — | 0.0025 | 0.005 |
| Molybdenum | — | 0.005 | 0.004 |
| Sulfur | — | 4721 | 2845 |
| Lithium | — | 0.0035 | 0.004 |

Values in mg% unless noted. This table demonstrates precisely why rulebooks must be versioned: TEI's calcium ideal has moved from 42 to 60 to 63 across four decades, meaning a 2005 report and a 2025 report are not comparable against a single reference.

### 18.2 Appendix B — LOINC mapping status

| Analyte | LOINC code | Description | Status |
|---|---|---|---|
| Magnesium | 16172-9 | Magnesium [Mass/mass] in Hair | Confirmed |
| Magnesium | 17237-9 | Magnesium [Moles/mass] in Hair | Confirmed |
| Calcium | 50836-6 | Calcium [Moles/mass] in Hair | Confirmed (molar; mass/mass variant to be located) |
| Aluminum | 5573-1 | Aluminum [Mass/mass] in Hair | Confirmed |
| Boron | 77178-2 | Boron [Mass/mass] in Hair | Confirmed |
| Panel | 76770-7 | Trace elements panel - Hair | Confirmed |
| Sodium, Potassium, Copper, Zinc, Phosphorus, Iron, Manganese, Chromium, Selenium, Cobalt, Molybdenum, Sulfur, Lithium, Lead, Mercury, Cadmium, Arsenic | — | — | To be sourced via LOINC search during M8 |

The existence of a standard hair-specimen panel is a meaningful finding for this project: it means the interoperability contribution is real rather than theoretical, and the FHIR export can be built on published terminology rather than invented codes.

### 18.3 Appendix C — Glossary

| Term | Definition |
|---|---|
| **ARL** | Analytical Research Labs, a hair analysis laboratory whose reference conventions are widely used |
| **TEI** | Trace Elements, Inc., another hair analysis laboratory with distinct reference conventions |
| **HTMA** | Hair Tissue Mineral Analysis |
| **mg%** | Milligrams per 100 grams of hair; the conventional HTMA reporting unit |
| **Oxidation rate** | A metabolic typing construct derived from two mineral ratios |
| **Four lows** | A pattern in which all four electrolyte minerals fall below their ideals |
| **Calcium shell** | A pattern defined by an elevated hair calcium value |
| **Rulebook** | A versioned, attributed bundle of ideals, ratio definitions, and pattern rules |
| **Finding** | The result of evaluating one pattern against one panel |
| **Indeterminate** | A finding status used when required data is missing |

### 18.4 Appendix D — Worked example

Panel (mg%): Ca 98.0, Mg 4.0, Na 11.0, K 6.0, Zn 14.0, Cu 3.8, P 10.0

Ratios: Ca/Mg = 24.50; Ca/K = 16.33; Na/Mg = 2.75; Na/K = 1.83; Zn/Cu = 3.68

Against `arl/2024.1`:

- **Fast oxidation** — Ca/K 16.33 < 4.00 is false; Na/Mg 2.75 > 4.17 is false → **absent**
- **Slow oxidation** — Ca/K 16.33 > 4.00 is true; Na/Mg 2.75 < 4.17 is true → **present**
- **Four lows** — Ca 98.0 < 40 is false → **absent**
- **Calcium shell** — Ca 98.0; under ARL's description of a shell from approximately 100, this sits at the boundary; under the 170 threshold it is absent → **rulebook-dependent, and this is exactly the divergence the diff feature exists to surface**
- **Bowl** — Ca/Mg 24.50 > 9.50 is true; Na/K 1.83 < 2.50 is true → **present**
- **Sympathetic dominance** — K 6.0 ≤ 4.00 is false; slow oxidation present with Na/K 1.83 above 3 is false → **absent**

This example is deliberately chosen because it produces a clean slow-oxidation profile, a bowl pattern, and one genuinely ambiguous case, making it a good first fixture.

---

*End of document.*
