"""Run a macro on a fake project through the shared runner, to its end, and read what it gives."""

from collections.abc import Callable
from typing import Any, Optional

from core.macro import MaintenanceMacro
from core.runner import FinishedRun, run_to_end
from recap.html import render_recap_html
from support.fakes import PROJECT_KEY, FakeProject, FakeRecapDataset


def run(
    macro: MaintenanceMacro,
    project: FakeProject,
    config: dict[str, Any],
    recap_dataset: Optional[FakeRecapDataset] = None,
    progress_callback: Callable[[int], None] = lambda _: None,
) -> FinishedRun:
    """Run a macro on the fake project as jdoe, and return the finished run: its recap and its page.

    :param recap_dataset: the summary dataset, when the form asks for one. None: an empty one
    :param progress_callback: called with the percentage of the work done, as DSS is
    """
    dataset = FakeRecapDataset() if recap_dataset is None else recap_dataset
    return run_to_end(macro, project, PROJECT_KEY, config, progress_callback, lambda _: dataset, run_by="jdoe")


def render(finished: FinishedRun) -> str:
    """Return the HTML recap of a finished run, as run_macro() returns it."""
    return render_recap_html(finished.recap, finished.page)


def row_of(recap: dict[str, Any], name: str) -> dict[str, Any]:
    """Return the recap row of a dataset."""
    rows: list[dict[str, Any]] = recap["datasets"]
    for row in rows:
        if row["name"] == name:
            return row
    raise AssertionError(f"{name} is not in the recap")


def status_of(recap: dict[str, Any], name: str) -> str:
    """Return the status of a dataset in the recap."""
    status: str = row_of(recap, name)["status"]
    return status
