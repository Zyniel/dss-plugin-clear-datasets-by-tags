"""Tests that the docs, the notes of the next release, the code and the tests name each macro as the glossary says.

The glossary says "the <name> macro", and "the Clear Datasets by Tags plugin", never a name alone. These tests check
the docs for developers, the notes of the next release, the alt texts of the README, the comments and docstrings of
python-lib, python-runnables and tests, and the ids that the tests give their cases, which pytest prints. The rest of
the README, docs/admin-guide.md and the guides of docs/macros are left to the reviews, and the notes of released
versions never change.
"""

import ast
import io
import re
import tokenize
from collections.abc import Iterable, Iterator
from pathlib import Path

import pytest

import release
from support.dataiku_stub import ROOT
from support.files import read_json
from support.forms import MACRO_FOLDERS, read_label

PLUGIN_NAME = read_json(ROOT / "plugin.json")["meta"]["label"]
MACRO_NAMES = {read_label(folder) for folder in MACRO_FOLDERS}
# The longest first, so that "Clear Datasets by Tags (CSV)" is found whole.
NAMES_PATTERN = re.compile(
    "|".join(re.escape(name) for name in sorted(MACRO_NAMES | {PLUGIN_NAME}, key=len, reverse=True))
)
# Where a name stands as written elsewhere: code, or a quote.
QUOTED = re.compile(r'`[^`]*`|"[^"]*"')
# The alt text of an image, in HTML or in Markdown: what a screen reader says in place of the image.
ALT_TEXT = re.compile(r'alt="([^"]*)"|!\[([^\]]*)\]')

# The README, but its alt texts, and the guides for admins and users, left to the reviews, and the CHANGELOG, whose
# notes of the next release have their own test.
UNCHECKED_DOCS = {
    ROOT / "README.md",
    ROOT / "CHANGELOG.md",
    ROOT / "docs" / "admin-guide.md",
    *ROOT.glob("docs/macros/**/*.md"),
}
DEVELOPER_DOCS = sorted(
    path
    for path in [*ROOT.glob("*.md"), *ROOT.glob(".github/*.md"), *ROOT.glob("docs/**/*.md")]
    if path not in UNCHECKED_DOCS
)
TEST_FILES = sorted(ROOT.glob("tests/**/*.py"))
PYTHON_FILES = sorted([*ROOT.glob("python-lib/**/*.py"), *ROOT.glob("python-runnables/**/*.py"), *TEST_FILES])
# The calls that give a test case its id, with their keyword: a string, or a list of strings for parametrize.
ID_KEYWORDS = {"pytest.param": "id", "pytest.mark.parametrize": "ids"}


def format_path(path: Path) -> str:
    """Return the path of a file from the root of the repository, as the id of its test."""
    return path.relative_to(ROOT).as_posix()


def find_names_alone(text: str) -> list[str]:
    """Return, with its context, each name not written "the <name> macro", or "the <name> plugin" for the plugin."""
    text = " ".join(QUOTED.sub("", text).split())
    found = []
    for match in NAMES_PATTERN.finditer(text):
        nouns = (" macro", " plugin") if match.group() == PLUGIN_NAME else (" macro",)
        if not (text[: match.start()].lower().endswith("the ") and text[match.end() :].startswith(nouns)):
            found.append(text[max(0, match.start() - 30) : match.end() + 30])
    return found


def markdown_lines(text: str) -> Iterator[tuple[int, str]]:
    """Yield the number and text of each line of Markdown, but its headings and its code blocks."""
    in_code = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_code = not in_code
        elif not in_code and not line.lstrip().startswith("#"):
            yield number, line


def python_texts(path: Path) -> Iterator[tuple[int, str]]:
    """Yield the line and text of each docstring and comment of a Python file."""
    source = path.read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            docstring = ast.get_docstring(node, clean=False)
            if docstring:
                yield node.body[0].lineno, docstring
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            yield token.start[0], token.string


def param_ids(source: str) -> Iterator[tuple[int, str]]:
    """Yield the line and text of each id that Python code gives a test case as a string, in a call of ID_KEYWORDS."""
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        name = ID_KEYWORDS.get(ast.unparse(node.func))
        if name is None:
            continue
        for keyword in node.keywords:
            if keyword.arg == name:
                values = keyword.value.elts if isinstance(keyword.value, (ast.List, ast.Tuple)) else [keyword.value]
                for value in values:
                    if isinstance(value, ast.Constant) and isinstance(value.value, str):
                        yield value.lineno, value.value


def alt_texts(text: str) -> Iterator[tuple[int, str]]:
    """Yield the line and the alt text of each image of a Markdown text, in HTML or in Markdown."""
    for number, line in markdown_lines(text):
        for html, markdown in ALT_TEXT.findall(line):
            yield number, html or markdown


def describe_names_alone(texts: Iterable[tuple[int, str]]) -> list[str]:
    """Return "line <n>: <context>" for each name alone in the texts."""
    return [f"line {number}: ...{context}..." for number, text in texts for context in find_names_alone(text)]


@pytest.mark.parametrize(
    ("text", "alone"),
    [
        pytest.param("Run the Clear Datasets by Tags macro.", False, id="macro"),
        pytest.param("Its variant, the Clear Datasets by Tags (CSV) macro, takes text.", False, id="variant"),
        pytest.param("The Report Dataset Tags macros of two projects.", False, id="macros"),
        pytest.param("Install the Clear Datasets by Tags plugin.", False, id="plugin"),
        pytest.param('Select "Report Dataset Tags", or `Clear Datasets by Tags`.', False, id="quoted"),
        pytest.param("A docstring of the Clear Datasets\n    by Tags macro.", False, id="wrapped"),
        pytest.param("The variant Clear Datasets by Tags (CSV) takes text.", True, id="variant alone"),
        pytest.param("A run of Report Dataset Tags.", True, id="macro alone"),
        pytest.param("The Report Dataset Tags plugin.", True, id="a macro as the plugin"),
        pytest.param("The variant **Clear Datasets by Tags (CSV)** takes text.", True, id="bold"),
        pytest.param("See [Report Dataset Tags](docs/report.md).", True, id="link"),
    ],
)
def test_a_name_is_alone_unless_it_is_the_name_macro_or_quoted(text: str, alone: bool) -> None:
    assert bool(find_names_alone(text)) is alone


def test_the_ids_of_the_test_cases_are_the_strings_of_pytest_param_and_parametrize() -> None:
    source = "\n".join(
        [
            '@pytest.mark.parametrize("value", [1, 2], ids=["Report Dataset Tags", "two"])',
            '@pytest.mark.parametrize("path", PATHS, ids=lambda path: path.name)',
            "def test_a_value(value: int, path: Path) -> None: ...",
            'CASES = [pytest.param(1, id="Clear Datasets by Tags"), pytest.param(2), make_case(id="no test id")]',
        ]
    )

    assert sorted(param_ids(source)) == [(1, "Report Dataset Tags"), (1, "two"), (4, "Clear Datasets by Tags")]


@pytest.mark.parametrize("path", DEVELOPER_DOCS, ids=format_path)
def test_the_docs_for_developers_name_each_macro_as_the_glossary_says(path: Path) -> None:
    assert describe_names_alone(markdown_lines(path.read_text(encoding="utf-8"))) == []


def test_the_alt_texts_of_the_readme_name_each_macro_as_the_glossary_says() -> None:
    texts = list(alt_texts((ROOT / "README.md").read_text(encoding="utf-8")))

    assert texts
    assert describe_names_alone(texts) == []


def test_the_notes_of_the_next_release_name_each_macro_as_the_glossary_says() -> None:
    notes = release.changelog_section(release.read_changelog(ROOT), release.UNRELEASED) or ""
    assert describe_names_alone(markdown_lines(notes)) == []


@pytest.mark.parametrize("path", PYTHON_FILES, ids=format_path)
def test_the_comments_and_docstrings_name_each_macro_as_the_glossary_says(path: Path) -> None:
    assert describe_names_alone(python_texts(path)) == []


@pytest.mark.parametrize("path", TEST_FILES, ids=format_path)
def test_the_ids_of_the_test_cases_name_each_macro_as_the_glossary_says(path: Path) -> None:
    assert describe_names_alone(param_ids(path.read_text(encoding="utf-8"))) == []
