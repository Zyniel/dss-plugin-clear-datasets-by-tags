"""Read the files of the repository, or of a copy of it."""

import json
from pathlib import Path
from typing import Any

from support.dataiku_stub import ROOT

TEST_FILES = sorted(ROOT.glob("tests/**/*.py"))
PYTHON_FILES = sorted([*ROOT.glob("python-lib/**/*.py"), *ROOT.glob("python-runnables/**/*.py"), *TEST_FILES])


def format_path(path: Path) -> str:
    """Return the path of a file from the root of the repository, for the id or the message of a test."""
    return path.relative_to(ROOT).as_posix()


def read_json(path: Path) -> Any:
    """Return the content of a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))
