"""Import the layer packages so the layout, and coverage, stay honest."""

import htma as htma_pkg
import htma.export
import htma.rulebook
from htma.cli.main import app
from htma.core.elements import canonical_symbol


def test_version_and_layers_import() -> None:
    assert htma_pkg.__version__ == "0.1.0a4"

    assert htma.export.__doc__
    assert htma.rulebook.__doc__
    assert app.info.no_args_is_help is True


def test_alias_table_covers_common_spellings() -> None:
    assert canonical_symbol("Calcium") == "Ca"
    assert canonical_symbol("potassium") == "K"
    assert canonical_symbol("sulphur") == "S"
    assert canonical_symbol("aluminium") == "Al"
    assert canonical_symbol("not-an-element") is None
