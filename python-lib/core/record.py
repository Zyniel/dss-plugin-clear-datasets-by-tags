"""The run record: what every run has, whatever its macro.

The runner keeps it apart from the fields of the macro, and builds it once, at the end of the run: see core/runner.py.
The macro lays out its page with it, and recap/html.py shows its context line and its summary dataset from it.
"""

from typing import Any, NamedTuple, Optional

from core.options import SummaryOptions
from recap.dataset import SummaryDatasetResult
from recap.page import Banner


def round_duration(duration: Optional[float]) -> Optional[float]:
    """Return a duration in seconds as the recap gives it, rounded to the millisecond, or None when there is none."""
    return None if duration is None else round(duration, 3)


class Problem(NamedTuple):
    """A failure of the work, or of the summary dataset: core/problems.py builds it."""

    message: str  # For the log, the JSON recap and the message of a failed run.
    fails_run: bool  # Its choice in the form ends the run in error.
    banner: Banner  # How the recap of a run that goes on shows it.


class RunRecord(NamedTuple):
    """What every run has, whatever its macro: who ran which macro on which project, when, and how it ended."""

    run_id: str  # 32 hexadecimal digits, new for each run.
    macro_id: str  # The id of the macro: its folder in python-runnables.
    macro_label: str  # The name of the macro on the Macros page.
    project_key: str
    run_by: str  # The login of the user who ran it, or "" when DSS does not give it.
    started_at: str  # In UTC, such as "2026-11-02T19:10:00Z".
    duration: float  # The seconds of the work of the macro.
    summary_options: SummaryOptions  # The options of the "Summary" section, which the runner reads before the work.
    # How the run wrote its summary dataset, or None when the form asks for none.
    summary_dataset: Optional[SummaryDatasetResult]
    outcome: str  # OUTCOME_SUCCESS, OUTCOME_WARNING or OUTCOME_FAILED, of core/problems.py.
    problems: list[Problem]  # The failure of the work first, then the summary dataset.

    def all_options(self, options: dict[str, Any]) -> dict[str, Any]:
        """Return the options of the form of the run: those of the macro, then the "Summary" options.

        The JSON recap and the settings of the recap give them in this order.

        :param options: the options of the form of the macro, as the fields of the macro give them
        """
        return {**options, **self.summary_options}

    @property
    def written_summary_dataset(self) -> Optional[SummaryDatasetResult]:
        """Return how the run wrote its summary dataset, or None when the form asks for none or it was not written."""
        result = self.summary_dataset
        return result if result and not result["error"] else None
