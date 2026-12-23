"""Tests of check.py, which runs the checks of the CI: its environment, its mode that runs only the tests, its output.

The tests jobs of the CI run that mode, one Python each. See docs/dev/development.md.
"""

import os
import subprocess
import sys
import threading
from typing import Any

import pytest

import check
from support.dataiku_stub import ROOT


def record_runs(
    monkeypatch: pytest.MonkeyPatch, returncode: int = 0, stdout: str = ""
) -> list[tuple[list[str], dict[str, Any]]]:
    """Stand in for every command that check.py runs, and return those commands, with their options.

    Each one ends with the return code and the output given: by default, it passes and prints nothing.
    """
    runs: list[tuple[list[str], dict[str, Any]]] = []

    def run(command: list[str], **options: Any) -> subprocess.CompletedProcess[str]:
        runs.append((command, options))
        return subprocess.CompletedProcess(command, returncode, stdout=stdout, stderr="")

    monkeypatch.setattr(subprocess, "run", run)
    return runs


@pytest.mark.parametrize(
    ("version", "command"),
    [
        # The environment of the project, which runs check.py: the Python of .python-version, that of DSS 13.
        ("3.9", [sys.executable, "-m", "pytest"]),
        # An environment of its own, so that the one of the project stays on the Python of DSS 13.
        ("3.13", ["uv", "run", "--isolated", "--locked", "--python", "3.13", "pytest"]),
    ],
)
def test_tests_on_a_python_runs_pytest_on_that_python_and_nothing_else(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], version: str, command: list[str]
) -> None:
    runs = record_runs(monkeypatch)

    exit_code = check.main(["--tests-on", version])

    assert exit_code == 0
    assert [command for command, _ in runs] == [command]
    assert capsys.readouterr().out == f"ok   pytest on Python {version}\n"


@pytest.mark.parametrize(
    ("last_line", "counts"),
    [
        pytest.param("===== 725 passed, 24 skipped in 12.34s =====", "725 passed, 24 skipped", id="passed and skipped"),
        pytest.param("===== 3 passed, 1 warning in 75.20s (0:01:15) =====", "3 passed, 1 warning", id="past a minute"),
    ],
)
def test_a_run_of_pytest_that_passes_prints_its_counts_next_to_ok(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], last_line: str, counts: str
) -> None:
    record_runs(monkeypatch, stdout=f"tests/core/test_options.py ....    [100%]\n\n{last_line}\n")

    check.main(["--tests-on", "3.13"])

    assert capsys.readouterr().out == f"ok   pytest on Python 3.13: {counts}\n"


def test_a_run_of_pytest_that_fails_prints_its_output_as_it_is(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    output = "FAILED tests/core/test_options.py::test_a_value\n===== 1 failed, 2 passed in 0.12s =====\n"
    record_runs(monkeypatch, returncode=1, stdout=output)

    exit_code = check.main(["--tests-on", "3.13"])

    assert exit_code == 1
    assert capsys.readouterr().out == f"FAIL pytest on Python 3.13\n{output}\n"


def test_the_tests_run_at_the_same_time_as_the_rest_and_the_results_show_in_order(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Each run of pytest, and ruff, the first of the rest, wait for one another: one after the other, they never meet.
    all_running = threading.Barrier(3, timeout=10)

    def run(command: list[str], **options: Any) -> subprocess.CompletedProcess[str]:
        if "pytest" in command or command[-2:] == ["check", "."]:
            all_running.wait()
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", run)

    assert check.main([]) == 0
    names = [each.name for each in check.list_checks(with_tests=True)]
    assert capsys.readouterr().out.splitlines() == [f"ok   {name}" for name in names]


def test_tests_on_a_python_that_the_checks_do_not_test_fails_with_the_versions_they_test() -> None:
    command = [sys.executable, str(ROOT / "check.py"), "--tests-on", "3.11"]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf-8", check=False)

    # The last line is the error of argparse, which quotes the versions or not, depending on the Python.
    error = result.stderr.splitlines()[-1].replace("'", "")
    assert result.returncode == 2
    assert error == "check.py: error: argument --tests-on: invalid choice: 3.11 (choose from 3.9, 3.13)"
    assert result.stdout == ""


@pytest.mark.parametrize(
    "variable",
    [
        # A shell without bytecode would pass a test that reads a __pycache__ folder by mistake: it fails on the CI.
        "PYTHONDONTWRITEBYTECODE",
        # With a config file, both runs of pytest would install the plugin on the same DSS at the same time.
        "DSS_INTEGRATION_CONFIG",
    ],
)
def test_the_checks_run_without_the_variables_that_the_ci_does_not_set(
    monkeypatch: pytest.MonkeyPatch, variable: str
) -> None:
    monkeypatch.setenv(variable, "1")
    runs = record_runs(monkeypatch)

    check.main([])

    assert runs
    for _, options in runs:
        assert variable not in options["env"]
        # The rest of the environment stays, such as PATH, which finds uv.
        assert options["env"]["PATH"] == os.environ["PATH"]
