"""Read the files of the repository, or of a copy of it, and the docstrings and comments of their code."""

import ast
import io
import json
import re
import tokenize
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from support.dataiku_stub import ROOT

TEST_FILES = sorted(ROOT.glob("tests/**/*.py"))
PYTHON_FILES = sorted([*ROOT.glob("python-lib/**/*.py"), *ROOT.glob("python-runnables/**/*.py"), *TEST_FILES])

# The parts of a text that repeat words as written elsewhere: code, or a quote.
QUOTED = re.compile(r'`[^`]*`|"[^"]*"')


def format_path(path: Path) -> str:
    """Return the path of a file from the root of the repository, for the id or the message of a test."""
    return path.relative_to(ROOT).as_posix()


def read_json(path: Path) -> Any:
    """Return the content of a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def remove_quotes(text: str) -> str:
    """Return a text on one line, without the parts it quotes."""
    return " ".join(QUOTED.sub("", text).split())


def python_texts(source: str) -> Iterator[tuple[int, str]]:
    """Yield the line and text of each docstring and comment of Python code. Comment lines in a row are one comment."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            docstring = ast.get_docstring(node, clean=False)
            if docstring:
                yield node.body[0].lineno, docstring
    comments: list[tuple[int, list[str]]] = []
    next_start = None
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            line, column = token.start
            fills_its_line = not token.line[:column].strip()
            if fills_its_line and token.start == next_start:
                comments[-1][1].append(token.string.lstrip("#"))
            else:
                comments.append((line, [token.string.lstrip("#")]))
            next_start = (line + 1, column) if fills_its_line else None
    for line, texts in comments:
        yield line, "".join(texts).strip()
