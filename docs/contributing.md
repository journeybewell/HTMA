# Contributing

A change to a threshold, an ideal, or a rule needs a citation that states the new value, a short note of which laboratory convention it belongs to, and review by a second person. Edits without a citation are not merged.

Run `make check` before opening a pull request. That is ruff, mypy in strict mode, import-linter, and pytest. Coverage of the package stays above 90 percent. The evaluation core must not import the CLI, the YAML loader, or the HTML or FHIR renderers.

Add a fixture that makes the pattern present and another that makes it absent. Keep the disclaimer in the output. Do not add supplement doses or second-person findings.

Rulebook YAML is CC BY 4.0. Code is MIT.
