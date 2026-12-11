"""Run a macro: do its work, save its recap, work out its outcome, log it, and return it as HTML.

run_to_end() runs a macro to its end and returns the finished run, with no HTML and without raising
RunFailedError: the tests read it. run_macro(), which runnable.py calls, is run_to_end(), then the end
of the log, then RunFailedError or the HTML recap.

This module does not import dataiku, so that it can be tested without DSS: runnable.py hands it the
API client, a way to open a dataset and the plugin settings.

Each run gets an outcome, SUCCESS, WARNING or FAILED, from its problems: see core/problems.py.
"""

import json
import logging
import time
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any, NamedTuple, Optional

from core.macro import MaintenanceMacro
from core.problems import (
    OUTCOME_FAILED,
    build_failure_message,
    build_problems,
    decide_outcome,
    log_problems,
    with_problems,
)
from recap.dataset import SummaryDatasetResult, write_recap_dataset
from recap.html import read_grid_cdn, render_recap_html
from recap.page import RecapPage
from recap.text import format_error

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


def save_recap(
    macro: MaintenanceMacro, recap: dict[str, Any], open_dataset: Callable[[str], Any]
) -> SummaryDatasetResult:
    """Write the recap to the summary dataset: the common columns, then those of the macro.

    A failure is reported, not raised: the work is already done.
    """
    name = recap["options"]["recap_dataset"]
    result = SummaryDatasetResult(name=name, rows_written=0, error="")
    try:
        run_values = [recap["run_id"], recap["started_at"], recap["macro"], recap["project_key"], recap["run_by"]]
        rows = [[*run_values, *values] for values in macro.build_recap_rows(recap)]
        dataset = open_dataset(name)
        result["rows_written"] = write_recap_dataset(
            dataset, COMMON_SUMMARY_COLUMNS + macro.summary_columns, rows, recap["options"]["recap_append"]
        )
        logger.info("Summary written to dataset %s: %d rows", name, result["rows_written"])
    except Exception as error:
        result["error"] = format_error(error)
        logger.error("The summary could not be written to dataset %s: %s", name, result["error"])
    return result


class FinishedRun(NamedTuple):
    """A run that went to its end: run_macro() logs it, then raises RunFailedError or returns it as HTML."""

    # What run() of the macro returned, with the fields every recap has, its problems and its outcome.
    recap: dict[str, Any]
    # What the macro shows, with the banners of the problems. Its JSON summary ends with the outcome and the problems.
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
    """Run a macro to its end: do its work, write its summary dataset, work out its outcome and build its page.

    It makes no HTML and does not raise RunFailedError: run_macro() does, after the end of the log.

    :param project: project handle from dataiku.api_client()
    :param open_dataset: returns a dataiku.Dataset of this project from its name, for the summary dataset
    :param run_by: the login of the user running the macro, from read_run_by()
    :raises ValueError: if the form is not valid, before anything changes
    :raises RunBlockedError: in a real run, if a blocker stops it, before anything changes
    """
    started_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    start_time = time.time()
    logger.info("%s | project %s | run by %s", macro.label, project_key, run_by or "unknown user")

    recap = macro.run(project, project_key, config, progress_callback)
    recap.update(
        run_id=uuid.uuid4().hex,
        macro=macro.id,
        macro_label=macro.label,
        project_key=project_key,
        run_by=run_by,
        started_at=started_at,
        duration=time.time() - start_time,
    )
    recap["recap_dataset_result"] = None
    if recap["options"]["recap_dataset"]:
        recap["recap_dataset_result"] = save_recap(macro, recap, open_dataset)
    # The outcome, once: the macro says what failed in its work, and the summary dataset is written or has failed.
    problems = build_problems(macro.describe_failures(recap), recap["options"], recap["recap_dataset_result"])
    recap.update(problems=problems, outcome=decide_outcome(problems))
    return FinishedRun(recap, with_problems(macro.build_recap_page(recap), recap))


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
    recap, page = run_to_end(macro, project, project_key, config, progress_callback, open_dataset, run_by)

    logger.info("Done in %.2f s: %s", recap["duration"], macro.describe_counts(recap))
    log_problems(recap, logger)
    # One line holds the whole recap, so that the run log alone tells what happened.
    logger.info("RECAP_JSON %s", json.dumps(page.summary, ensure_ascii=False))
    for handler in logging.getLogger().handlers:
        handler.flush()
    time.sleep(log_wait_seconds)

    if recap["outcome"] == OUTCOME_FAILED:
        raise RunFailedError(build_failure_message(recap))
    return render_recap_html(recap, page, grid_cdn)
