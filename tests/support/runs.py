"""Run a macro on a fake project through the shared runner, to its end, and read what it gives, or make a run record."""

from collections.abc import Callable
from typing import Any, Optional

from core.macro import MaintenanceMacro
from core.options import SummaryOptions
from core.problems import OUTCOME_SUCCESS
from core.record import RunRecord
from core.runner import FinishedRun, run_to_end
from recap.html import render_recap_html
from support.fakes import PROJECT_KEY, FakeProject, FakeSummaryDataset


def run(
    macro: MaintenanceMacro,
    project: FakeProject,
    config: dict[str, Any],
    summary_dataset: Optional[FakeSummaryDataset] = None,
    progress_callback: Callable[[int], None] = lambda _: None,
) -> FinishedRun:
    """Run a macro on the fake project as jdoe, and return the finished run: its run record, its fields and its page.

    :param summary_dataset: the summary dataset, when the form asks for one. None: an empty one
    :param progress_callback: called with the percentage of the work done
    """
    dataset = FakeSummaryDataset() if summary_dataset is None else summary_dataset
    return run_to_end(macro, project, PROJECT_KEY, config, progress_callback, lambda _: dataset, run_by="jdoe")


def make_run_record(**values: Any) -> RunRecord:
    """Return the run record of a run of the sample macro on the fake project by jdoe, unless values say otherwise.

    Its "Summary" options are those of a form left at its defaults: no summary dataset.
    """
    record = RunRecord(
        run_id="r1",
        macro_id="sample-macro",
        macro_label="Sample Macro",
        project_key=PROJECT_KEY,
        run_by="jdoe",
        started_at="2026-11-02T19:10:00Z",
        duration=90.0,
        summary_options=SummaryOptions(
            recap_to_dataset=False, recap_dataset=None, recap_append=True, on_recap_error="CONTINUE"
        ),
        summary_dataset=None,
        outcome=OUTCOME_SUCCESS,
        problems=[],
    )
    return record._replace(**values)


def render(finished: FinishedRun) -> str:
    """Return the HTML recap of a finished run, as run_macro() returns it."""
    return render_recap_html(finished.record, finished.page)


def row_of(fields: dict[str, Any], name: str) -> dict[str, Any]:
    """Return the row of a dataset in the fields of a macro.

    :raises AssertionError: if the fields have no row of that dataset, which fails the test
    """
    rows: list[dict[str, Any]] = fields["datasets"]
    for row in rows:
        if row["name"] == name:
            return row
    raise AssertionError(f"{name} is not in the fields of the macro")


def status_of(fields: dict[str, Any], name: str) -> str:
    """Return the status of a dataset in the fields of a macro."""
    status: str = row_of(fields, name)["status"]
    return status
