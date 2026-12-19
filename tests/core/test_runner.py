"""Tests of the shared runner, with a minimal macro.

First the finished run that run_to_end() returns: its run record, the fields of the macro, its summary dataset, its
outcome and its page. Then what run_macro() adds: the end of the log, the error of a failed run, and the HTML recap.
"""

import json
import logging
import re
from typing import Any, Optional

import pytest

from core.macro import RunBlockedError
from core.record import Problem
from core.runner import RunFailedError, run_macro
from recap.page import TONE_CAUTION, TONE_DANGER, TONE_MUTED, TONE_PENDING, Banner
from support.fakes import (
    PROJECT_KEY,
    FakeClient,
    FakeProject,
    FakeSummaryDataset,
    make_dataset,
    make_unwritable_summary_dataset,
)
from support.pages import read_banner_titles, read_json_recap
from support.runs import render, run
from support.sample_macro import MACRO

# What the sample macro and the runner say when d2 fails, or when the summary dataset r cannot be written.
FAILED_D2 = "Failed: d2."
SUMMARY_DATASET_NOT_WRITTEN = "Summary not written to dataset r. DSS said: OSError: disk full."


def make_project() -> FakeProject:
    """Return a project with two datasets, d1 and d2."""
    return FakeProject([make_dataset("d1", []), make_dataset("d2", [])])


def run_with(
    project: FakeProject,
    config: dict[str, Any],
    summary_dataset: Optional[FakeSummaryDataset] = None,
    client: Optional[FakeClient] = None,
    plugin_config: Optional[dict[str, Any]] = None,
) -> str:
    """Run the sample macro with run_macro() and return its HTML recap. Checks which summary dataset it opens."""
    opened: list[str] = []

    def open_dataset(name: str) -> FakeSummaryDataset:
        opened.append(name)
        assert summary_dataset is not None, "no summary dataset expected"
        return summary_dataset

    html = run_macro(
        MACRO,
        client or FakeClient(project),
        PROJECT_KEY,
        config,
        lambda _: None,
        open_dataset,
        plugin_config=plugin_config,
    )
    wanted = config.get("recap_dataset") if config.get("recap_to_dataset") is not False else None
    assert opened == ([wanted] if wanted else [])
    return html


def logged_json_recap(caplog: pytest.LogCaptureFixture) -> dict[str, Any]:
    """Return the JSON recap of the RECAP_JSON line of the log. Fails the test unless there is exactly one."""
    lines = [record.getMessage() for record in caplog.records if record.getMessage().startswith("RECAP_JSON ")]
    assert len(lines) == 1
    json_recap: dict[str, Any] = json.loads(lines[0][len("RECAP_JSON ") :])
    return json_recap


# The finished run: its run record, the fields of the macro and its summary dataset


def test_the_run_record_says_which_macro_ran_who_ran_it_when_and_how_long() -> None:
    progress: list[int] = []

    record = run(MACRO, FakeProject([make_dataset("ds", [])]), {}, progress_callback=progress.append).record

    assert (record.macro_id, record.macro_label, record.project_key) == ("sample-macro", "Sample Macro", "TEST")
    assert record.run_by == "jdoe"
    assert re.fullmatch(r"[0-9a-f]{32}", record.run_id)
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", record.started_at)
    assert record.duration >= 0
    assert record.summary_dataset is None  # The form asks for none.
    assert (record.outcome, record.problems) == ("SUCCESS", [])
    assert progress == [100]


def test_the_run_record_says_how_the_run_wrote_its_summary_dataset() -> None:
    record = run(MACRO, make_project(), {"recap_dataset": "r"}, FakeSummaryDataset()).record

    assert record.summary_dataset == {"name": "r", "rows_written": 2, "error": ""}
    assert (record.outcome, record.problems) == ("SUCCESS", [])


def test_the_run_record_keeps_the_summary_options() -> None:
    config = {"recap_dataset": "r", "recap_append": False, "on_recap_error": "FAIL"}

    record = run(MACRO, make_project(), config, FakeSummaryDataset()).record

    assert record.summary_options == {
        "recap_to_dataset": True,
        "recap_dataset": "r",
        "recap_append": False,
        "on_recap_error": "FAIL",
    }


@pytest.mark.parametrize(
    ("config", "message"),
    [
        ({"recap_dataset": "OTHER.r"}, "The summary dataset must belong to this project, not to project OTHER."),
        ({"recap_to_dataset": True, "recap_dataset": ""}, 'Pick a summary dataset, or uncheck "Write to a dataset".'),
    ],
    ids=["dataset of another project", "no dataset picked"],
)
def test_a_summary_section_that_is_not_valid_is_refused_and_the_work_never_runs(
    config: dict[str, Any], message: str
) -> None:
    progress: list[int] = []
    summary_dataset = FakeSummaryDataset()

    # The sample macro does not read the "Summary" section: the runner does, before the work.
    with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
        run(MACRO, make_project(), config, summary_dataset, progress.append)

    assert progress == []  # The sample macro reports its progress at the end of its work.
    assert (summary_dataset.schema, summary_dataset.rows) == ([], [])


def test_the_summary_options_are_logged_on_a_line_of_their_own_before_the_work(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)

    run(MACRO, make_project(), {"recap_dataset": "r", "recap_append": False}, FakeSummaryDataset())

    # Right after the line that says who runs which macro on which project.
    start = caplog.messages.index("Sample Macro | project TEST | run by jdoe")
    assert caplog.messages[start + 1] == (
        "Summary options: {'recap_to_dataset': True, 'recap_dataset': 'r', 'recap_append': False, "
        "'on_recap_error': 'CONTINUE'}"
    )


def test_the_runner_adds_nothing_to_the_fields_of_the_macro() -> None:
    config = {"fail": ["d2"], "on_error": "CONTINUE", "recap_dataset": "r"}

    fields = run(MACRO, make_project(), config, make_unwritable_summary_dataset()).fields

    # What run() of the sample macro returns, and nothing else: the run record holds the rest.
    assert list(fields) == ["options", "banners", "notices", "datasets"]
    assert fields["options"] == {"on_error": "CONTINUE"}  # The options of its form, without the "Summary" options.


def test_the_summary_dataset_gets_the_columns_of_every_run_then_those_of_the_macro() -> None:
    summary_dataset = FakeSummaryDataset()

    record = run(MACRO, make_project(), {"recap_dataset": "r"}, summary_dataset).record

    columns = ["run_id", "run_started_at", "macro", "project_key", "run_by", "dataset", "status"]
    assert [column["name"] for column in summary_dataset.schema] == columns
    run_values = [record.run_id, record.started_at, "sample-macro", "TEST", "jdoe"]
    assert summary_dataset.rows == [[*run_values, "d1", "DONE"], [*run_values, "d2", "DONE"]]


def test_the_summary_dataset_keeps_the_earlier_runs() -> None:
    summary_dataset = FakeSummaryDataset()

    run(MACRO, FakeProject([make_dataset("ds", [])]), {"recap_dataset": "r"}, summary_dataset)
    run(MACRO, FakeProject([make_dataset("ds", [])]), {"recap_dataset": "r"}, summary_dataset)

    assert len(summary_dataset.rows) == 2
    assert summary_dataset.rows[0][0] != summary_dataset.rows[1][0]


def test_unchecking_write_the_recap_to_a_dataset_ignores_the_dataset_picked_before() -> None:
    summary_dataset = FakeSummaryDataset()
    config = {"recap_to_dataset": False, "recap_dataset": "r"}

    record = run(MACRO, FakeProject([make_dataset("ds", [])]), config, summary_dataset).record

    assert record.summary_dataset is None
    assert (summary_dataset.schema, summary_dataset.rows) == ([], [])


# The finished run: its outcome, from its problems and their choices in the form


@pytest.mark.parametrize(
    ("config", "summary_dataset_written", "outcome"),
    [
        pytest.param({"on_error": "FAIL", "on_recap_error": "FAIL"}, True, "SUCCESS", id="no problem"),
        pytest.param({"fail": ["d2"]}, True, "FAILED", id="failed work, by default"),
        pytest.param({"fail": ["d2"], "on_error": "CONTINUE"}, True, "WARNING", id="failed work, Continue"),
        pytest.param({"fail": ["d2"], "on_error": "FAIL"}, True, "FAILED", id="failed work, Continue in error"),
        pytest.param({"fail": ["d2"], "on_error": "STOP"}, True, "FAILED", id="failed work, Raise exception"),
        pytest.param({}, False, "WARNING", id="summary dataset not written, by default"),
        pytest.param({"on_recap_error": "FAIL"}, False, "FAILED", id="summary dataset not written, Fail the run"),
        pytest.param({"on_error": "FAIL"}, False, "WARNING", id="summary dataset not written, the work fails on error"),
        pytest.param({"fail": ["d2"], "on_error": "CONTINUE"}, False, "WARNING", id="both, Continue"),
        pytest.param({"fail": ["d2"], "on_error": "FAIL"}, False, "FAILED", id="both, the work fails the run"),
        pytest.param(
            {"fail": ["d2"], "on_error": "CONTINUE", "on_recap_error": "FAIL"},
            False,
            "FAILED",
            id="both, the summary dataset fails the run",
        ),
        pytest.param(
            {"fail": ["d2"], "on_error": "FAIL", "on_recap_error": "FAIL"}, False, "FAILED", id="both fail the run"
        ),
    ],
)
def test_the_outcome_comes_from_the_problems_and_their_choices_in_the_form(
    config: dict[str, Any], summary_dataset_written: bool, outcome: str
) -> None:
    summary_dataset = FakeSummaryDataset() if summary_dataset_written else make_unwritable_summary_dataset()

    finished = run(MACRO, make_project(), {**config, "recap_dataset": "r"}, summary_dataset)

    assert finished.record.outcome == outcome
    assert finished.page.json_recap["outcome"] == outcome


def test_a_run_with_no_problem_has_the_outcome_success_and_no_banner() -> None:
    finished = run(MACRO, make_project(), {"on_error": "FAIL", "on_recap_error": "FAIL"})

    assert (finished.record.outcome, finished.record.problems) == ("SUCCESS", [])
    assert finished.page.problem_banners == []
    assert finished.page.json_recap["problems"] == []
    assert "dtp-banner" not in render(finished).split("</style>")[1]  # No banner at all.


@pytest.mark.parametrize("config", [{}, {"recap_dataset": "r"}], ids=["no summary dataset", "a summary dataset"])
def test_a_failed_work_gives_one_problem_with_or_without_a_summary_dataset(config: dict[str, Any]) -> None:
    finished = run(MACRO, make_project(), {"fail": ["d2"], "on_error": "CONTINUE", **config})

    # The banner of the problem: the message of the macro in bold, then its hint.
    banner = Banner(TONE_DANGER, FAILED_D2, 'Click "Failed".')
    assert finished.record.problems == [Problem(FAILED_D2, False, banner)]
    assert finished.page.problem_banners == [banner]
    assert finished.page.json_recap["problems"] == [FAILED_D2]


def test_a_summary_dataset_not_written_is_a_problem_and_keeps_its_data() -> None:
    summary_dataset = FakeSummaryDataset(["customer_id"], [["c1"]])

    finished = run(MACRO, FakeProject([make_dataset("ds", [])]), {"recap_dataset": "r"}, summary_dataset)

    [problem] = finished.record.problems
    assert problem.message.startswith("Summary not written to dataset r. DSS said: ValueError: ")
    assert not problem.fails_run
    assert (problem.banner.tone, problem.banner.title) == (TONE_CAUTION, "Summary not written.")
    assert problem.banner.text.startswith("Dataset r. DSS said: ValueError: ")
    assert summary_dataset.rows == [["c1"]]


def test_both_problems_are_listed_the_work_first() -> None:
    config = {"fail": ["d2"], "on_error": "CONTINUE", "recap_dataset": "r"}

    finished = run(MACRO, make_project(), config, make_unwritable_summary_dataset())

    assert [problem.message for problem in finished.record.problems] == [FAILED_D2, SUMMARY_DATASET_NOT_WRITTEN]
    assert [banner.tone for banner in finished.page.problem_banners] == [TONE_DANGER, TONE_CAUTION]


# The finished run: its page


def test_the_json_recap_starts_with_the_run_record_and_ends_with_the_outcome_and_the_problems() -> None:
    finished = run(MACRO, make_project(), {"fail": ["d2"], "on_error": "CONTINUE"})

    json_recap, record = finished.page.json_recap, finished.record
    # The sample macro lays out only its datasets: the runner writes the first five fields and the last two.
    first_five = ["run_id", "macro", "project_key", "run_by", "started_at"]
    assert list(json_recap) == [*first_five, "datasets", "outcome", "problems"]
    assert [json_recap[key] for key in first_five] == [record.run_id, "sample-macro", "TEST", "jdoe", record.started_at]
    assert (json_recap["outcome"], json_recap["problems"]) == ("WARNING", [FAILED_D2])


def test_the_runner_adds_to_the_page_the_notices_the_problem_banners_and_the_duration_last() -> None:
    config = {
        "banners": [(TONE_CAUTION, "Yellow banner of the macro.")],
        "notices": [(TONE_MUTED, "Grey notice."), (TONE_CAUTION, "Yellow notice.")],
        "fail": ["d2"],
        "on_error": "CONTINUE",
        "recap_dataset": "r",
    }

    page = run(MACRO, make_project(), config, make_unwritable_summary_dataset()).page

    assert page.banners == [Banner(TONE_CAUTION, "Yellow banner of the macro.")]
    assert page.notices == [Banner(TONE_MUTED, "Grey notice."), Banner(TONE_CAUTION, "Yellow notice.")]
    assert [banner.title for banner in page.problem_banners] == [FAILED_D2, "Summary not written."]
    # The figure of the sample macro, then the duration of the run: a fact, with no status.
    assert [(metric.label, metric.status) for metric in page.metrics] == [("Datasets", "ALL"), ("Duration", "")]
    assert re.fullmatch(r"\d+\.\d\d s", page.metrics[-1].value)


def test_the_banners_show_in_the_order_of_the_design_of_a_recap() -> None:
    config = {
        "banners": [(TONE_CAUTION, "Yellow banner of the macro."), (TONE_PENDING, "Blue banner of the macro.")],
        "notices": [(TONE_MUTED, "Grey notice."), (TONE_CAUTION, "Yellow notice.")],
        "fail": ["d2"],
        "on_error": "CONTINUE",
        "recap_dataset": "r",
    }

    html = render(run(MACRO, make_project(), config, make_unwritable_summary_dataset()))

    # By colour: blue, red, yellow, grey. In a colour: the banners of the macro, the notices, then the problems.
    assert read_banner_titles(html) == [
        "Blue banner of the macro.",
        FAILED_D2,
        "Yellow banner of the macro.",
        "Yellow notice.",
        "Summary not written.",
        "Grey notice.",
    ]


# What run_macro() adds: who runs the macro, and the end of the log


def test_the_run_returns_the_html_recap_and_logs_the_same_json_recap(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    html = run_with(FakeProject([make_dataset("ds", [])]), {"recap_dataset": "r"}, FakeSummaryDataset())

    assert "Sample Macro · Project TEST · Run by jdoe" in html
    assert "<strong>Summary written.</strong> 1 row in dataset r." in html
    json_recap = logged_json_recap(caplog)
    assert (json_recap["datasets"], json_recap["outcome"]) == ([{"name": "ds", "status": "DONE"}], "SUCCESS")
    assert read_json_recap(html) == json_recap


def test_the_log_ends_with_the_totals_the_problems_the_outcome_then_the_json_recap(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    config = {"fail": ["d2"], "on_error": "CONTINUE", "recap_dataset": "r"}

    run_with(make_project(), config, make_unwritable_summary_dataset())

    end = [(record.levelname, record.getMessage()) for record in caplog.records][-5:]
    assert re.fullmatch(r"Done in \d+\.\d\d s: 2 datasets", end[0][1])
    assert end[1:4] == [
        ("WARNING", f"Problem: {FAILED_D2}"),
        ("WARNING", f"Problem: {SUMMARY_DATASET_NOT_WRITTEN}"),
        ("INFO", "Outcome: WARNING"),
    ]
    assert end[4][1].startswith("RECAP_JSON ")


def test_a_problem_that_fails_the_run_is_logged_as_an_error_and_the_log_keeps_the_recap(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)

    with pytest.raises(RunFailedError):
        run_with(make_project(), {"fail": ["d2"], "on_error": "FAIL"})

    json_recap = logged_json_recap(caplog)
    assert (len(json_recap["datasets"]), json_recap["outcome"]) == (2, "FAILED")
    assert ("ERROR", f"Problem: {FAILED_D2}") in [(record.levelname, record.getMessage()) for record in caplog.records]


def test_the_run_goes_on_when_dss_does_not_say_who_runs_it() -> None:
    project = FakeProject([make_dataset("ds", [])])

    html = run_with(project, {}, client=FakeClient(project, auth_error=RuntimeError("no auth")))

    assert "Run by unknown user" in html


# What run_macro() adds: the message of a failed run


def test_a_failed_work_fails_the_run_by_default() -> None:
    with pytest.raises(RunFailedError, match=r"^Failed: d2\. Details in the run log\.$"):
        run_with(make_project(), {"fail": ["d2"]})


@pytest.mark.parametrize("on_error", ["FAIL", "STOP"])
def test_a_failed_work_fails_the_run_when_the_form_asks_for_it(on_error: str) -> None:
    with pytest.raises(RunFailedError, match=r"^Failed: d2\. Details in the run log\.$"):
        run_with(make_project(), {"fail": ["d2"], "on_error": on_error})


def test_a_failed_run_points_to_the_summary_dataset_when_it_was_written() -> None:
    config = {"fail": ["d2"], "on_error": "FAIL", "recap_dataset": "r"}

    with pytest.raises(RunFailedError, match=r"^Failed: d2\. Details in the summary dataset r\.$"):
        run_with(make_project(), config, FakeSummaryDataset())


def test_on_recap_error_fail_fails_the_run() -> None:
    config = {"on_recap_error": "FAIL", "recap_dataset": "r"}

    message = r"^Summary not written to dataset r\. DSS said: OSError: disk full\. Details in the run log\.$"
    with pytest.raises(RunFailedError, match=message):
        run_with(FakeProject([make_dataset("ds", [])]), config, make_unwritable_summary_dataset())


def test_both_problems_make_one_message_the_work_first() -> None:
    config = {"fail": ["d2"], "on_error": "FAIL", "on_recap_error": "FAIL", "recap_dataset": "r"}

    with pytest.raises(
        RunFailedError,
        match=(
            r"^Failed: d2\. Summary not written to dataset r\. DSS said: OSError: disk full\. "
            r"Details in the run log\.$"
        ),
    ):
        run_with(make_project(), config, make_unwritable_summary_dataset())


def test_a_failed_run_message_also_gives_the_problems_that_do_not_fail_it() -> None:
    config = {"fail": ["d2"], "on_error": "CONTINUE", "on_recap_error": "FAIL", "recap_dataset": "r"}

    with pytest.raises(RunFailedError, match=r"^Failed: d2\. Summary not written"):
        run_with(make_project(), config, make_unwritable_summary_dataset())


def test_fail_the_run_returns_the_recap_when_everything_worked() -> None:
    html = run_with(FakeProject([make_dataset("ds", [])]), {"on_error": "FAIL"})

    assert "Sample Macro · Project TEST" in html


def test_a_blocked_run_writes_no_recap(caplog: pytest.LogCaptureFixture) -> None:
    # The docs say so: only the message of the run says why it stopped.
    caplog.set_level(logging.INFO)
    summary_dataset = FakeSummaryDataset()

    with pytest.raises(RunBlockedError):
        run_with(FakeProject([make_dataset("ds", [])]), {"stop": True, "recap_dataset": "r"}, summary_dataset)

    assert (summary_dataset.schema, summary_dataset.rows) == ([], [])
    assert not [record for record in caplog.records if record.getMessage().startswith("RECAP_JSON ")]


# What run_macro() adds: the AG Grid of the plugin settings


def test_the_plugin_settings_choose_the_ag_grid_of_a_downloaded_recap() -> None:
    settings = {"ag_grid_url": "https://repo.example.com/ag-grid.js", "ag_grid_integrity": ""}

    html = run_with(FakeProject([make_dataset("ds", [])]), {}, plugin_config=settings)

    assert '"url": "https://repo.example.com/ag-grid.js"' in html


def test_an_ignored_ag_grid_setting_is_logged_before_the_work(caplog: pytest.LogCaptureFixture) -> None:
    # DSS stops reading the log when the macro returns: a WARNING after the RECAP_JSON line can be lost.
    caplog.set_level(logging.INFO)
    settings = {"ag_grid_url": "file:///tmp/ag-grid.js"}

    html = run_with(FakeProject([make_dataset("ds", [])]), {}, plugin_config=settings)

    messages = [record.getMessage() for record in caplog.records]
    ignored = next(i for i, message in enumerate(messages) if message.startswith("AG Grid URL of the plugin settings"))
    assert ignored < next(i for i, message in enumerate(messages) if message.startswith("Sample Macro | project"))
    assert '"url": ""' in html
