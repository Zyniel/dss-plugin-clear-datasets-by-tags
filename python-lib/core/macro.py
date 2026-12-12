"""What every macro of the plugin provides, so that the shared code can run it and show its recap."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any, NamedTuple, Optional

from core.record import RunRecord
from recap.page import RecapPage


class RunBlockedError(Exception):
    """Raised when a blocker stops a real run, before anything changes."""


class WorkFailure(NamedTuple):
    """What failed in the work of a macro, as describe_failures() returns it."""

    # As counts, such as "1 of 3 datasets failed, 2 cleared.": for the banner, the log, the JSON recap and the
    # message of a failed run.
    message: str
    # What to do in the recap, such as 'Click "Failed" to list them.': only the banner shows it.
    hint: str = ""


class MaintenanceMacro(ABC):
    """A macro of the plugin. Each macro package defines a subclass, and one instance of it named MACRO.

    A package can also hold variants of its macro, which do the same work from another form, such as CSV_MACRO: see
    docs/adr/0007-a-macro-package-holds-a-macro-and-its-variants.md.

    run() returns the fields of the macro, a dict, with at least:

    - "options": the options of its form, with those of read_run_options() for a macro that changes data, but
      without the options of the "Summary" section: the runner reads them, and keeps them in the run record;
    - "notices": what the reader must know, the run went on, as a list of Banner.

    Its other fields are its own, such as "simulate" and "blockers" of the Clear Datasets by Tags macro.

    The runner adds nothing to these fields: it keeps what every run has in the run record, RunRecord of
    core/record.py. Each method receives the fields of the macro, and build_recap_page() the run record too.
    """

    id: str  # Its folder in python-runnables.
    label: str  # Its name on the Macros page, as in its runnable.json.
    # The columns of its summary dataset, after the common columns, COMMON_SUMMARY_COLUMNS of core/runner.py.
    summary_columns: list[str]

    @abstractmethod
    def run(
        self,
        project: Any,
        project_key: str,
        config: dict[str, Any],
        summary_dataset_name: Optional[str],
        progress_callback: Callable[[int], None],
    ) -> dict[str, Any]:
        """Do the work and return the fields of the macro.

        :param project: project handle from dataiku.api_client()
        :param config: values of the macro form
        :param summary_dataset_name: the summary dataset of the run, which the work leaves alone, or None when the
            form asks for none. The runner reads it in the "Summary" section of the form, before the work.
        :param progress_callback: called with the percentage of the work done
        :raises ValueError: if the rest of the form, after its "Summary" section, is not valid, before changing
            anything
        :raises RunBlockedError: in a real run, if a blocker stops it, before changing anything
        """

    @abstractmethod
    def describe_counts(self, fields: dict[str, Any]) -> str:
        """Return the totals of the run for the log, such as "2 cleared, 1 failed"."""

    @abstractmethod
    def build_recap_rows(self, fields: dict[str, Any]) -> list[list[str]]:
        """Return the rows of the summary dataset, as texts in the order of summary_columns.

        The runner writes the values of the common columns before them.
        """

    @abstractmethod
    def build_recap_page(self, fields: dict[str, Any], record: RunRecord) -> RecapPage:
        """Return what the HTML recap shows of the macro, with the JSON recap of the macro in its summary.

        The summary holds the fields of the macro as plain JSON data, in the order of its automation guide, with the
        fields of the run record that sit among them: "options", the options of the macro then the "Summary" options,
        as RunRecord.all_options() gives them, "duration_seconds" and "recap_dataset". The runner then adds to
        the page what every recap shows: see finish_page() of core/runner.py. It writes the summary on the RECAP_JSON
        line of the log, and the HTML recap holds it in a hidden block, for the API.
        """

    @abstractmethod
    def describe_failures(self, fields: dict[str, Any]) -> Optional[WorkFailure]:
        """Return what failed in the work, or None when nothing did. A macro that only reads returns None.

        The runner asks it once, after the summary dataset, and turns it into a problem of the run: see
        core/problems.py. It shows the failure in a red banner, logs it, and fails the run with it
        when "If an error occurs" asks to end the run in error. The runner handles the summary dataset
        itself.
        """
