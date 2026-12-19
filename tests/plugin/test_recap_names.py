"""Tests that the names in the code use "recap" and "summary" as the glossary says.

A recap is what a run gives: the HTML recap and the JSON recap. "Summary" is only the summary dataset that it is saved
in, with its options, its columns and its rows, so the word never stands alone in a name. The coding standards give the
rule. These tests check the names in python-lib, python-runnables and tests, and that no comment or docstring there says
"summary" alone. A name, a comment or a docstring that is wrong only for what it says, such as save_recap() for the
function that writes the summary dataset, is left to the reviews.
"""

import ast
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

from support.files import PYTHON_FILES, format_path, python_texts, remove_quotes

# The words that follow "summary", in a name, a comment or a docstring. The error choices are those of "If the summary
# is not written".
ALLOWED_WORDS = ("dataset", "option", "options", "columns", "rows", "section", "params", "error_choices")
# What belongs to the summary dataset, so never follows "recap", alone or in the plural.
FORBIDDEN_WORDS = ("dataset", "row", "column", "option")
WRONG_WORDS = re.compile(
    rf"summary(?!_(?:{'|'.join(ALLOWED_WORDS)})(?:_|$))|summaries|recaps?_(?:{'|'.join(FORBIDDEN_WORDS)})s?(?:_|$)"
)
EXCEPTIONS = {
    "recap_dataset",  # A parameter of the forms: API names never change.
    "pytest_terminal_summary",  # A hook: pytest finds it by its name.
}
# "Summary" alone in a comment or a docstring, with the text around it.
WRONG_EXCERPT = re.compile(
    rf".{{0,30}}\bsummar(?:y(?! (?:{'|'.join(ALLOWED_WORDS).replace('_', ' ')})\b)|ies)\b.{{0,30}}", re.IGNORECASE
)
# Where a word starts in a name such as SummaryOptions.
WORD_START = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")


def breaks_the_rule(name: str) -> bool:
    """Tell whether a name uses "recap" or "summary" for something else than the glossary says."""
    return name not in EXCEPTIONS and bool(WRONG_WORDS.search(WORD_START.sub("_", name).lower()))


def find_wrong_excerpts(text: str) -> list[str]:
    """Return the parts of a comment or a docstring that say "summary" alone, with the text around them."""
    return WRONG_EXCERPT.findall(remove_quotes(text))


def python_names(source: str) -> Iterator[tuple[int, str]]:
    """Yield the line and text of each name of Python code: what it defines, imports, reads and passes by keyword."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            # Before Python 3.10, the names of an import have no line of their own.
            if isinstance(node, ast.ImportFrom) and node.module:
                yield node.lineno, node.module
            for alias in node.names:
                yield node.lineno, alias.name
                if alias.asname:
                    yield node.lineno, alias.asname
        elif isinstance(node, (ast.stmt, ast.expr, ast.excepthandler, ast.arg, ast.keyword)):
            for field in ("name", "id", "attr", "arg"):
                name = getattr(node, field, None)
                if isinstance(name, str):
                    yield node.lineno, name


@pytest.mark.parametrize(
    ("name", "wrong"),
    [
        pytest.param("build_recap_page", False, id="the recap"),
        pytest.param("json_recap", False, id="the JSON recap"),
        pytest.param("SummaryDatasetResult", False, id="the dataset, in a class"),
        pytest.param("COMMON_SUMMARY_COLUMNS", False, id="its columns, in a constant"),
        pytest.param("SUMMARY_ERROR_CHOICES", False, id="its error choices"),
        pytest.param("recap_dataset", False, id="a parameter of the forms"),
        pytest.param("summary", True, id="summary alone"),
        pytest.param("build_summary", True, id="summary last"),
        pytest.param("summary_written", True, id="summary with another word"),
        pytest.param("summary_options_of_the_summary", True, id="the second summary alone"),
        pytest.param("RecapRows", True, id="the rows of a recap, in a class"),
        pytest.param("write_recap_dataset", True, id="the dataset of a recap"),
        pytest.param("recap_datasets", True, id="the datasets of a recap"),
        pytest.param("json_summaries", True, id="summaries"),
    ],
)
def test_a_name_breaks_the_rule_when_it_mixes_the_recap_and_the_summary_dataset(name: str, wrong: bool) -> None:
    assert breaks_the_rule(name) is wrong


@pytest.mark.parametrize(
    ("text", "alone"),
    [
        pytest.param("Write the rows to the summary dataset.", False, id="the dataset"),
        pytest.param("The options of the\n    summary dataset.", False, id="the dataset, wrapped"),
        pytest.param('Read the "Summary" section.', False, id="quoted"),
        pytest.param('The choices of "If the\n    summary is not written".', False, id="quoted, wrapped"),
        pytest.param("Its HTML tag is `<summary>`.", False, id="code"),
        pytest.param("The JSON summary starts with the run id.", True, id="the JSON recap"),
        pytest.param("The macro gives its summary.", True, id="last"),
        pytest.param("The summaries of two runs.", True, id="summaries"),
    ],
)
def test_a_comment_breaks_the_rule_unless_it_names_the_summary_dataset(text: str, alone: bool) -> None:
    assert bool(find_wrong_excerpts(text)) is alone


def test_the_texts_are_the_docstrings_and_the_comments_with_their_lines_in_a_row_as_one() -> None:
    source = "\n".join(
        [
            '"""The first text."""',
            "# The second text, on the summary",
            "# dataset.",
            "",
            "# The third text.",
            "value = 1  # The fourth text.",
            "# The fifth text.",
        ]
    )

    assert list(python_texts(source)) == [
        (1, "The first text."),
        (2, "The second text, on the summary dataset."),
        (5, "The third text."),
        (6, "The fourth text."),
        (7, "The fifth text."),
    ]


def test_the_names_are_what_the_code_defines_imports_reads_and_passes() -> None:
    source = "\n".join(
        [
            "from zeroth import first as second",
            "def third(fourth: int) -> None:",
            '    """Its docstring."""',
            "    fifth = sixth.seventh(eighth=1)  # A comment.",
            "class Ninth: ...",
        ]
    )

    assert sorted(python_names(source)) == [
        (1, "first"),
        (1, "second"),
        (1, "zeroth"),
        (2, "fourth"),
        (2, "int"),
        (2, "third"),
        (4, "eighth"),
        (4, "fifth"),
        (4, "seventh"),
        (4, "sixth"),
        (5, "Ninth"),
    ]


@pytest.mark.parametrize("path", PYTHON_FILES, ids=format_path)
def test_no_name_in_the_code_breaks_the_rule(path: Path) -> None:
    names = sorted(set(python_names(path.read_text(encoding="utf-8"))))
    wrong = [f"{format_path(path)}:{line}: {name}" for line, name in names if breaks_the_rule(name)]
    assert not wrong, "\n".join(["these names break the rule of the coding standards:", *wrong])


@pytest.mark.parametrize("path", PYTHON_FILES, ids=format_path)
def test_no_comment_in_the_code_breaks_the_rule(path: Path) -> None:
    wrong = [
        f"{format_path(path)}:{line}: ...{context}..."
        for line, text in python_texts(path.read_text(encoding="utf-8"))
        for context in find_wrong_excerpts(text)
    ]
    assert not wrong, "\n".join(["these comments break the rule of the coding standards:", *wrong])
