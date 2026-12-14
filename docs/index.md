# htma-patterns

`htma-patterns` reports hair tissue mineral patterns described in published laboratory literature. Each finding includes the comparison that fired and the citation for the rule.

The program does not name a disease in a person, and it does not recommend a supplement, a dose, a diet, or a protocol.

```bash
uv sync --all-extras --dev
uv run htma demo
```

The library call is three lines:

```python
from htma import evaluate, to_json

result = evaluate("fixtures/panels/appendix_d.json", "arl/2024.1")
print(to_json(result))
```

Code is MIT. Rulebook YAML is CC BY 4.0.
