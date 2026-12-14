"""CLI entry point. The commands are added in the CLI milestone.

Importing this module must stay valid so the console script has a target
during packaging. Invoking it before the commands exist is a usage error.
"""

import typer

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help=(
        "Report hair tissue mineral patterns described in published literature. "
        "This tool does not identify disease or recommend supplements."
    ),
)
