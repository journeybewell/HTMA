"""Self-contained HTML report. No network assets."""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from htma.models.results import EvaluationResult

_ENV = Environment(
    loader=FileSystemLoader(Path(__file__).resolve().parent / "templates"),
    autoescape=select_autoescape(["html", "xml"]),
)


def render_html(result: EvaluationResult) -> str:
    """Render a printable report. The mineral bar chart is a later milestone."""
    template = _ENV.get_template("report.html.j2")
    return template.render(result=result)
