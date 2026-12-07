"""The folders of the macros in python-runnables, and the form of each macro, its runnable.json, as DSS reads it."""

from typing import Any

from support.dataiku_stub import RUNNABLES
from support.files import read_json

# The folders of python-runnables, one per macro, named after its id. The plugin tests check each one.
MACRO_FOLDERS = sorted(path.name for path in RUNNABLES.iterdir() if path.is_dir() and path.name != "__pycache__")


def read_form(macro_id: str) -> dict[str, Any]:
    """Return the runnable.json of a macro, from the id of the macro: its form, with its parameters."""
    form: dict[str, Any] = read_json(RUNNABLES / macro_id / "runnable.json")
    return form


def named_params(settings: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return the parameters of a form or of plugin.json by name, without the separators of the sections."""
    return {param["name"]: param for param in settings["params"] if "name" in param}
