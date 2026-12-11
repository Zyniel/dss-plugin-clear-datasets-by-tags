"""The folders of the macros in python-runnables, and the form of each macro, its runnable.json, as DSS reads it.

Also the form intro of each macro: the text that DSS shows at the top of its form, above its fields, and the parts of
it that only a real DSS renders, which the screenshot refresh checks.
"""

import re
from typing import Any, NamedTuple

from release import FORM_INTRO_FILE, GUIDE_LINK_START, GUIDE_LINK_VERSION, GUIDE_URL_PREFIX
from support.dataiku_stub import RUNNABLES
from support.files import read_json

# The folders of python-runnables, one per macro, named after its id. The plugin tests check each one.
MACRO_FOLDERS = sorted(path.name for path in RUNNABLES.iterdir() if path.is_dir() and path.name != "__pycache__")
# The file of a form intro, FORM_INTRO_FILE, is next to the runnable.json of its macro: DSS names it. The key of
# runnable.json that DSS reads first is never used, so that a form intro lives in one place. See docs/verification.md.
FORM_INTRO_KEY = "longDescription"
# The folders of the macros with a form intro of their own. DSS shows the tile text of the others at the top of their
# form.
FORM_INTRO_FOLDERS = [folder for folder in MACRO_FOLDERS if (RUNNABLES / folder / FORM_INTRO_FILE).is_file()]
# The guide link of a form intro, on a line of its own, which release.py rewrites: a guide of the repository, at the
# tag of a version. It is found with the patterns of release.py, so that the tests read each link that it rewrites.
GUIDE_LINK = re.compile(
    rf"^{re.escape(GUIDE_LINK_START)}(?P<url>{re.escape(GUIDE_URL_PREFIX)}(?P<version>{GUIDE_LINK_VERSION})/"
    rf'(?P<guide>[^"]+))">',
    re.M,
)
# A code span of a form intro, such as `<category>:<value>`: DSS shows what it holds as code, never as HTML.
CODE_SPAN = re.compile(r"`([^`]*)`")
# The fold of a form intro, closed when the form opens, and its title, on one line.
FOLD = re.compile(r"<details><summary>(?P<title>[^<\n]*)</summary>")


class FormIntroParts(NamedTuple):
    """The parts of a form intro that the screenshot refresh checks on DSS, as the form intro writes them."""

    fold_titles: list[str]  # Each fold is closed when the form opens.
    codes: list[str]  # What each code span holds, which DSS shows as code.
    guide_urls: list[str]  # The URL of each guide link.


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


def find_form_intro_parts(form_intro: str) -> FormIntroParts:
    """Return the parts of a form intro, in Markdown, that the screenshot refresh checks on DSS."""
    return FormIntroParts(
        fold_titles=[fold["title"] for fold in FOLD.finditer(form_intro)],
        codes=CODE_SPAN.findall(form_intro),
        guide_urls=[guide_link["url"] for guide_link in GUIDE_LINK.finditer(form_intro)],
    )


def read_label(macro_id: str) -> str:
    """Return the label of a macro: the name of its form, which its tile and the title of its dialog show."""
    label: str = read_form(macro_id)["meta"]["label"]
    return label


def read_tile_text(macro_id: str) -> str:
    """Return the tile text of a macro: the description of its form, which its tile on the Macros page shows."""
    tile_text: str = read_form(macro_id)["meta"]["description"]
    return tile_text


def first_sentence(text: str) -> str:
    """Return the first sentence of a text, up to its first full stop."""
    sentence = text.split(". ", 1)[0]
    return sentence if sentence.endswith(".") else f"{sentence}."
