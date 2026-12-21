"""Run a macro: read its "Summary" section, do its work, save its recap, work out its outcome, log it, return its HTML.

run_to_end() runs a macro to its end and returns the finished run, with no HTML and without raising
RunFailedError: the tests read it. run_macro(), which runnable.py calls, is run_to_end(), then the end
of the log, then RunFailedError or the HTML recap.

This module does not import dataiku, so that it can be tested without DSS: runnable.py hands it the
API client, a way to open a dataset and the plugin settings.

The runner keeps what every run has in the run record, RunRecord of core/record.py, apart from the
fields of the macro, to which it adds nothing. Each run gets an outcome, SUCCESS, WARNING or FAILED,
from its problems: see core/problems.py.
"""

import json
import logging
import time
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any, NamedTuple, Optional

from core.macro import MaintenanceMacro
from core.options import SummaryOptions, read_summary_options
from core.problems import (
    OUTCOME_FAILED,
    build_failure_message,
    build_problems,
    decide_outcome,
    log_problems,
)
from core.record import RunRecord
from recap.dataset import SummaryDatasetResult, write_summary_dataset
from recap.html import read_grid_cdn, render_recap_html
from recap.page import Banner, Metric, RecapPage
from recap.text import format_duration, format_error

logger = logging.getLogger(__name__)

# The first columns of every summary dataset, filled by the runner: the columns of the macro follow. They are API names,
# which scenarios read: they never change.
COMMON_SUMMARY_COLUMNS = ["run_id", "run_started_at", "macro", "project_key", "run_by"]


class RunFailedError(Exception):
    """Raised at the end of a run when a problem asks to end the run in error.

    That is a failure in the work with "If an error occurs" set to "Continue, run ends in error" or
    "Raise exception", or a summary dataset that could not be written with "If the summary is not
    written" set to "Fail the run". See core/problems.py.
    """


def read_run_by(client: Any) -> str:
    """Return the login of the user running the macro, or "" if DSS does not give it."""
    try:
        return str(client.get_auth_info().get("authIdentifier") or "")
    except Exception as error:
        logger.warning("Could not read who runs the macro: %s", error)
        return ""


def save_to_summary_dataset(
    macro: MaintenanceMacro,
    fields: dict[str, Any],
    run_values: list[str],
    summary_options: SummaryOptions,
    open_dataset: Callable[[str], Any],
) -> Optional[SummaryDatasetResult]:
    """Save the rows of the recap in the summary dataset, if the form asks for one.

    Each row has the values of the common columns, then those of the macro. A failure is reported, not raised: the work
    is already done.

    :param fields: what run() of the macro returned
    :param run_values: the values of the common columns, in the order of COMMON_SUMMARY_COLUMNS
    :returns: how the summary dataset was written, or None when the form asks for none
    """
    name = summary_options["recap_dataset"]
    if not name:
        return None
    result = SummaryDatasetResult(name=name, rows_written=0, error="")
    try:
        rows = [[*run_values, *values] for values in macro.build_summary_rows(fields)]
        dataset = open_dataset(name)
        result["rows_written"] = write_summary_dataset(
            dataset, COMMON_SUMMARY_COLUMNS + macro.summary_columns, rows, summary_options["recap_append"]
        )
        logger.info("Summary written to dataset %s: %d rows", name, result["rows_written"])
    except Exception as error:
        result["error"] = format_error(error)
        logger.error("The summary could not be written to dataset %s: %s", name, result["error"])
    return result


def finish_page(page: RecapPage, record: RunRecord, notices: list[Banner]) -> RecapPage:
    """Return the page of the macro with what every recap shows, as docs/recap-design.md lists it.

    The notices show after the banners of the macro of their colour, and the banners of the problems after the
    notices: recap/html.py sorts them. The "Duration" figure comes after the figures of the macro. The JSON recap
    starts with the first five fields of every JSON recap, from the run record, and ends with the outcome and the
    problems: the RECAP_JSON line of the log and the hidden block of the HTML hold it.

    :param notices: the notices of the run, from the fields of the macro
    """
    return page._replace(
        metrics=[*page.metrics, Metric("Duration", format_duration(record.duration))],
        notices=notices,
        problem_banners=[problem.banner for problem in record.problems],
        json_recap={
            "run_id": record.run_id,
            "macro": record.macro_id,
            "project_key": record.project_key,
            "run_by": record.run_by,
            "started_at": record.started_at,
            **page.json_recap,
            "outcome": record.outcome,
            "problems": [problem.message for problem in record.problems],
        },
    )


class FinishedRun(NamedTuple):
    """A run that went to its end: run_macro() logs it, then raises RunFailedError or returns it as HTML."""

    record: RunRecord  # What every run has, whatever its macro.
    fields: dict[str, Any]  # What run() of the macro returned: the runner adds nothing to it.
    # What the macro shows, with what every recap shows: see finish_page().
    page: RecapPage


def run_to_end(
    macro: MaintenanceMacro,
    project: Any,
    project_key: str,
    config: dict[str, Any],
    progress_callback: Callable[[int], None],
    open_dataset: Callable[[str], Any],
    run_by: str = "",
) -> FinishedRun:
    """Run a macro to its end: read its "Summary" section, do its work, write its summary dataset, build its page.

    The outcome is worked out once, after the summary dataset.

    It makes no HTML and does not raise RunFailedError: run_macro() does, after the end of the log.

    :param project: project handle from dataiku.api_client()
    :param open_dataset: returns a dataiku.Dataset of this project from its name, for the summary dataset
    :param run_by: the login of the user running the macro, from read_run_by()
    :raises ValueError: if the form is not valid, before anything changes: its "Summary" section before the work, the
        rest in the work
    :raises RunBlockedError: in a real run, if a blocker stops it, before anything changes
    """
    run_id = uuid.uuid4().hex
    started_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    start_time = time.time()
    logger.info("%s | project %s | run by %s", macro.label, project_key, run_by or "unknown user")
    # Before the work, for every macro: no macro reads this section, so none can forget it and fail after its work.
    summary_options = read_summary_options(config, project_key)
    logger.info("Summary options: %s", summary_options)

    summary_dataset_name = summary_options["recap_dataset"]
    fields = macro.run(project, project_key, config, summary_dataset_name, progress_callback)
    duration = time.time() - start_time
    # The run record does not exist yet: it needs the outcome, which needs the result of the summary dataset. The JSON
    # recap gives these values too, in an order and under names of its own: see finish_page().
    run_values = [run_id, started_at, macro.id, project_key, run_by]
    summary_dataset = save_to_summary_dataset(macro, fields, run_values, summary_options, open_dataset)
    # The outcome, once: the macro says what failed in its work, and the summary dataset is written or has failed.
    problems = build_problems(macro.describe_failures(fields), fields["options"], summary_dataset, summary_options)
    record = RunRecord(
        run_id=run_id,
        macro_id=macro.id,
        macro_label=macro.label,
        project_key=project_key,
        run_by=run_by,
        started_at=started_at,
        duration=duration,
        summary_options=summary_options,
        summary_dataset=summary_dataset,
        outcome=decide_outcome(problems),
        problems=problems,
    )
    page = finish_page(macro.build_recap_page(fields, record), record, fields["notices"])
    return FinishedRun(record, fields, page)


def run_macro(
    macro: MaintenanceMacro,
    client: Any,
    project_key: str,
    config: dict[str, Any],
    progress_callback: Callable[[int], None],
    open_dataset: Callable[[str], Any],
    log_wait_seconds: float = 0.0,
    plugin_config: Optional[dict[str, Any]] = None,
) -> str:
    """Run a macro to its end, log the end of the run, and return its HTML recap.

    :param client: client from dataiku.api_client(), acting as the user who runs the macro
    :param open_dataset: returns a dataiku.Dataset of this project from its name, for the summary dataset
    :param log_wait_seconds: pause after the last log line. DSS stops reading the log of a macro as
        soon as it returns, and a DSS 13.4.4 run lost the long RECAP_JSON line that way.
    :param plugin_config: the plugin settings, with the AG Grid a recap opened outside DSS loads
    :raises ValueError: if the form is not valid, before anything changes
    :raises RunBlockedError: in a real run, if a blocker stops it, before anything changes
    :raises RunFailedError: after the run, if a problem asks to end the run in error
    """
    run_by = read_run_by(client)
    # Read first: a setting that is ignored gets its WARNING early in the log, not after the last line DSS reads.
    grid_cdn = read_grid_cdn(plugin_config)
    project = client.get_project(project_key)
    record, fields, page = run_to_end(macro, project, project_key, config, progress_callback, open_dataset, run_by)

    logger.info("Done in %.2f s: %s", record.duration, macro.describe_counts(fields))
    log_problems(record, logger)
    # One line holds the whole recap, so that the run log alone tells what happened.
    logger.info("RECAP_JSON %s", json.dumps(page.json_recap, ensure_ascii=False))
    for handler in logging.getLogger().handlers:
        handler.flush()
    time.sleep(log_wait_seconds)

    if record.outcome == OUTCOME_FAILED:
        raise RunFailedError(build_failure_message(record))
    return render_recap_html(record, page, grid_cdn)
