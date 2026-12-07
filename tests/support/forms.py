"""The folders of the macros in python-runnables, and the form of each macro, its runnable.json, as DSS reads it.

Also the form intro of each macro: the text that DSS shows at the top of its form, above its fields.
"""

import re
from typing import Any

from release import GUIDE_URL_PREFIX
from support.dataiku_stub import RUNNABLES
from support.files import read_json

# The folders of python-runnables, one per macro, named after its id. The plugin tests check each one.
MACRO_FOLDERS = sorted(path.name for path in RUNNABLES.iterdir() if path.is_dir() and path.name != "__pycache__")
# The file of a form intro, next to the runnable.json of its macro: DSS names it. The key of runnable.json that DSS
# reads first is never used, so that a form intro lives in one place. See docs/verification.md.
FORM_INTRO_FILE = "long-description.md"
FORM_INTRO_KEY = "longDescription"
# The folders of the macros with a form intro of their own. DSS shows the tile text of the others at the top of their
# form.
FORM_INTRO_FOLDERS = [folder for folder in MACRO_FOLDERS if (RUNNABLES / folder / FORM_INTRO_FILE).is_file()]
# The guide link of a form intro, on a line of its own, which release.py rewrites: a guide of the repository, at the
# tag of a version.
GUIDE_LINK = re.compile(
    rf'^<p><a href="(?P<url>{re.escape(GUIDE_URL_PREFIX)}(?P<version>[^/"]+)/(?P<guide>[^"]+))">', re.M
)
# A code span of a form intro, such as `<category>:<value>`: DSS shows what it holds as code, never as HTML.
CODE_SPAN = re.compile(r"`([^`]*)`")
# The fold of a form intro, closed when the form opens, and its title, on one line.
FOLD = re.compile(r"<details><summary>(?P<title>[^<\n]*)</summary>")


def read_form(macro_id: str) -> dict[str, Any]:
    """Return the runnable.json of a macro, from the id of the macro: its form, with its parameters."""
    form: dict[str, Any] = read_json(RUNNABLES / macro_id / "runnable.json")
    return form


def named_params(settings: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return the parameters of a form or of plugin.json by name, without the separators of the sections."""
    return {param["name"]: param for param in settings["params"] if "name" in param}


def read_form_intro(macro_id: str) -> str:
    """Return the form intro of a macro as DSS picks it, in Markdown.

    That is the longDescription of its form, else its long-description.md, else its tile text.
    """
    form = read_form(macro_id)
    path = RUNNABLES / macro_id / FORM_INTRO_FILE
    if FORM_INTRO_KEY in form:
        intro: str = form[FORM_INTRO_KEY]
        return intro
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return read_tile_text(macro_id)


def read_tile_text(macro_id: str) -> str:
    """Return the tile text of a macro: the description of its form, which its tile on the Macros page shows."""
    tile_text: str = read_form(macro_id)["meta"]["description"]
    return tile_text


def first_sentence(text: str) -> str:
    """Return the first sentence of a text, up to its first full stop."""
    sentence = text.split(". ", 1)[0]
    return sentence if sentence.endswith(".") else f"{sentence}."
