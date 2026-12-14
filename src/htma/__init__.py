"""htma-patterns public API.

Evaluate a panel in three lines::

    from htma import evaluate, to_json
    result = evaluate("panel.json", "arl/2024.1")
    print(to_json(result))
"""

from pathlib import Path

from htma._version import __version__
from htma.core.check import RulebookError
from htma.core.engine import run
from htma.core.jsonutil import dumps
from htma.core.panel import PanelError, load_panel
from htma.models.issues import Issue
from htma.models.panel import Panel
from htma.models.results import EvaluationResult
from htma.models.rulebook import Rulebook
from htma.rulebook.load import load_rulebook

__all__ = [
    "EvaluationResult",
    "Panel",
    "PanelError",
    "Rulebook",
    "RulebookError",
    "__version__",
    "evaluate",
    "load_panel",
    "load_rulebook",
    "to_json",
]


def evaluate(
    panel: Panel | str | Path,
    rulebook: Rulebook | str | Path = "arl/2024.1",
) -> EvaluationResult:
    """Evaluate ``panel`` under ``rulebook``. Paths are loaded; models are used as given."""
    warnings: list[Issue] = []
    loaded: Panel
    if isinstance(panel, Panel):
        loaded = panel
    else:
        loaded, warnings = load_panel(panel)
    book = rulebook if isinstance(rulebook, Rulebook) else load_rulebook(rulebook)
    return run(loaded, book, panel_warnings=warnings)


def to_json(result: EvaluationResult) -> str:
    """Canonical JSON for an evaluation result, including a trailing newline."""
    return dumps(result)
