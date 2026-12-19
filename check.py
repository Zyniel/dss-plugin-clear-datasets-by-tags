"""Run the checks of the CI, and print the output of those that fail.

Run it with `uv run python check.py`. The CI and the release workflows call it too, so that the checks and the
Python versions of the tests are the same everywhere. `--no-tests` skips the tests. `--tests-on 3.13` runs only the
tests, on Python 3.13: each tests job of the CI runs it with its Python. `--help` lists the Python versions.
"""

import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple, Optional

# The paths are relative to this file, so that the script works from any folder.
ROOT = Path(__file__).resolve().parent

# The Python of DSS 13, given by .python-version: the environment of the project, which runs this script, is on it.
DSS_PYTHON = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
# The newer one shows the code keeps working after a DSS upgrade.
NEWER_PYTHON = "3.13"
# The tests run on each of them, in this order.
TESTED_PYTHONS = [DSS_PYTHON, NEWER_PYTHON]
# The environment variables that a shell can have and the CI has not. The checks run without them, as on the CI.
VARIABLES_NOT_ON_THE_CI = {
    # The shell of a coding agent sets it. Without the __pycache__ folders that Python writes on the CI, a test that
    # reads one by mistake would pass here.
    "PYTHONDONTWRITEBYTECODE",
    # It makes pytest run the integration tests: both runs of pytest would install the plugin on one DSS at once.
    "DSS_INTEGRATION_CONFIG",
}
# The last line of pytest, such as "=== 725 passed, 24 skipped in 12.34s ===", or "in 75.20s (0:01:15) ===" past a
# minute: its counts come before the duration.
PYTEST_LAST_LINE = re.compile(r"=* *(?P<counts>.+?) in [0-9.]+s\b")


class Check(NamedTuple):
    """A check: its name, the command that runs it from the root of the repository, and whether it runs pytest."""

    name: str
    command: list[str]
    runs_pytest: bool = False


def list_checks(with_tests: bool) -> list[Check]:
    """Return the checks, in the order the CI runs them."""
    python = sys.executable
    checks = [
        Check("ruff", [python, "-m", "ruff", "check", "."]),
        Check("ruff format", [python, "-m", "ruff", "format", "--check", "."]),
        Check("mypy", [python, "-m", "mypy"]),
    ]
    # The runnables all have the same file name, so mypy checks them one at a time.
    for runnable in sorted(ROOT.glob("python-runnables/*/runnable.py")):
        path = runnable.relative_to(ROOT).as_posix()
        checks.append(Check(f"mypy {path}", [python, "-m", "mypy", path]))
    checks.append(Check("plugin zip", [python, "build_plugin_zip.py"]))
    if with_tests:
        checks.extend(build_tests_check(version) for version in TESTED_PYTHONS)
    return checks


def build_tests_check(version: str) -> Check:
    """Return the check that runs the tests on a Python of TESTED_PYTHONS."""
    if version == DSS_PYTHON:
        command = [sys.executable, "-m", "pytest"]
    else:
        # --isolated leaves the environment of the project on the Python of DSS 13.
        command = ["uv", "run", "--isolated", "--locked", "--python", version, "pytest"]
    return Check(f"pytest on Python {version}", command, runs_pytest=True)


def find_pytest_counts(output: str) -> Optional[str]:
    """Return the counts of tests that the last line of pytest gives, such as "725 passed, 24 skipped", or None."""
    lines = output.strip().splitlines()
    match = PYTEST_LAST_LINE.match(lines[-1]) if lines else None
    return match.group("counts") if match else None


def run_command(command: list[str]) -> subprocess.CompletedProcess[str]:
    """Run the command of a check, and return how it ended, with its output."""
    env = {name: value for name, value in os.environ.items() if name not in VARIABLES_NOT_ON_THE_CI}
    return subprocess.run(command, cwd=ROOT, env=env, capture_output=True, encoding="utf-8", errors="replace")


def print_result(check: Check, result: subprocess.CompletedProcess[str]) -> bool:
    """Print the name of the check and whether it passed, and its output if it failed. Return True if it passed.

    The line of a run of pytest that passed also gives the counts of its tests, so that its result is at hand without
    running pytest again.
    """
    passed = result.returncode == 0
    line = f"{'ok  ' if passed else 'FAIL'} {check.name}"
    counts = find_pytest_counts(result.stdout) if passed and check.runs_pytest else None
    print(f"{line}: {counts}" if counts else line, flush=True)
    if not passed:
        print(result.stdout + result.stderr, flush=True)
    return passed


def run_checks(checks: list[Check]) -> bool:
    """Run the checks, even after one fails, and print their results in their order. Return True if all passed.

    The runs of pytest, the last and the longest, run at the same time as the rest. The rest run one after the other:
    the runs of mypy share a cache.
    """
    runs_of_pytest = [check for check in checks if check.runs_pytest]
    with ThreadPoolExecutor() as pool:
        results_of_pytest = pool.map(run_command, [check.command for check in runs_of_pytest])
        passed = [print_result(check, run_command(check.command)) for check in checks if not check.runs_pytest]
        passed += [print_result(check, result) for check, result in zip(runs_of_pytest, results_of_pytest)]
    return all(passed)


def main(argv: Optional[list[str]] = None) -> int:
    """Run the checks that the arguments ask for, and return 1 if one failed.

    :param argv: the arguments of the command line, without the name of the script. By default, those of `sys.argv`.
    """
    parser = argparse.ArgumentParser(description="Run the checks of the CI.")
    tests_options = parser.add_mutually_exclusive_group()
    tests_options.add_argument("--no-tests", action="store_true", help="skip the tests")
    tests_options.add_argument(
        "--tests-on",
        choices=TESTED_PYTHONS,
        metavar="PYTHON",
        help=f"run only the tests, on this Python: {' or '.join(TESTED_PYTHONS)}",
    )
    args = parser.parse_args(argv)
    checks = [build_tests_check(args.tests_on)] if args.tests_on else list_checks(with_tests=not args.no_tests)
    return 0 if run_checks(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
