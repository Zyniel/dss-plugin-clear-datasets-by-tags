"""Read the files of the repository, or of a copy of it."""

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

# What a text writes as it is elsewhere: code, or a quote.
QUOTED = re.compile(r'`[^`]*`|"[^"]*"')


def format_path(path: Path) -> str:
    """Return the path of a file from the root of the repository, for the id or the message of a test."""
    return path.relative_to(ROOT).as_posix()


def read_json(path: Path) -> Any:
    """Return the content of a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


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
