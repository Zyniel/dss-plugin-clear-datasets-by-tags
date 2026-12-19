"""Tests of the recap and of the summary dataset: the JSON recap, the HTML page, the rows and the failure message.

The tests that run the macro run it to its end, with the runner: their recap has its outcome and its problems.
"""

import json
import re
from typing import Any

from core.macro import WorkFailure
from macros.clear_datasets_by_tags import MACRO
from macros.clear_datasets_by_tags.clearing import (
    STATUS_CLEARED,
    STATUS_EXCLUDED,
    STATUS_FAILED,
    STATUS_SKIPPED,
    STATUS_WOULD_BE_CLEARED,
)
from macros.clear_datasets_by_tags.recap import (
    COLUMNS,
    STATUSES,
    SUMMARY_COLUMNS,
    build_recap_page,
    build_summary_rows,
    describe_counts,
    describe_failures,
)
from recap.page import Option
from support.fakes import FakeProject, make_dataset
from support.pages import metric_value, read_json_recap
from support.runs import make_run_record, render, run

REAL_RUN = {"simulate": False}
LIST_IT = 'Click "Failed" to list it.'
LIST_THEM = 'Click "Failed" to list them.'


def make_row(name: str, status: str, **values: Any) -> dict[str, Any]:
    """Return the row of a dataset as the clearing gives it: an Oracle dataset, unless values say otherwise."""
    row = {
        "name": name,
        "type": "Oracle",
        "connection": "ora",
        "included_tags": ["a"],
        "excluded_tags": [],
        "is_shared": False,
        "shared_with": [],
        "built_by_recipe": True,
        "partition_dimensions": [],
        "status": status,
        "skip_code": "",
        "detail": "",
        "warnings": [],
        "duration": 1.23456,
    }
    row.update(values)
    return row


def make_fields(rows: list[dict[str, Any]], **values: Any) -> dict[str, Any]:
    """Return the fields of a real run with these dataset rows, as the macro gives them, unless values say otherwise."""
    fields = {
        "simulate": False,
        "options": {
            "simulate": False,
            "purge_shared": True,
            "purge_partitioned": False,
            "purge_without_recipe": False,
            "on_error": "FAIL",
        },
        "included_scope": "TAGS",
        "included_tags": ["a"],
        "included_match": "ANY",
        "excluded_tags": [],
        "excluded_match": "ANY",
        "included_tag_counts": {"a": 1},
        "excluded_tag_counts": {},
        "sharing_checked": True,
        "recipes_checked": True,
        "notices": [],
        "blockers": [],
        "scanned_count": 10,
        "datasets": rows,
    }
    fields.update(values)
    return fields


def recap_html(project: FakeProject, config: dict[str, Any]) -> str:
    """Run the macro on the fake project and return its HTML recap."""
    return render(run(MACRO, project, config))


# JSON recap and log


def test_the_json_recap_of_a_real_run_is_plain_json() -> None:
    project = FakeProject([make_dataset("ok", ["a"]), make_dataset("ext", ["a"], managed=False)], shared={"ok": ["B"]})
    page = run(MACRO, project, {"included_tags": ["a"], "purge_shared": True, **REAL_RUN}).page

    json_recap = json.loads(json.dumps(page.json_recap))

    assert json_recap["counts"] == {
        "scanned": 2,
        "selected": 2,
        "cleared": 1,
        "would_be_cleared": 0,
        "failed": 0,
        "skipped": 1,
        "excluded": 0,
    }
    assert json_recap["macro"] == "clear-datasets-by-tags"
    assert json_recap["run_by"] == "jdoe"
    assert json_recap["options"]["simulate"] is False
    assert (json_recap["included_scope"], json_recap["included_tags"]) == ("TAGS", ["a"])
    ok = json_recap["datasets"][1]
    assert (ok["name"], ok["status"], ok["shared_with"]) == ("ok", STATUS_CLEARED, ["B"])
    assert json_recap["datasets"][0]["skip_code"] == "EXTERNAL"


def test_the_json_recap_gives_the_notices_and_the_blockers_as_texts() -> None:
    project = FakeProject([make_dataset("ds", ["a"])], is_admin=False, flow_error=RuntimeError("timeout"))
    config = {"included_tags": ["a"], "purge_shared": False, "purge_without_recipe": True}
    page = run(MACRO, project, config).page

    json_recap = json.loads(json.dumps(page.json_recap))

    assert json_recap["notices"] == ["Recipes not checked. Datasets with no recipe are cleared too. DSS said: timeout."]
    assert json_recap["blockers"] == [
        'Sharing not checked. Check "Clear shared datasets", or ask a project administrator to run the macro. '
        "DSS said: Action forbidden, you are not admin of this project."
    ]


def test_describe_counts_for_the_log() -> None:
    fields = make_fields([make_row("ok", STATUS_CLEARED), make_row("ko", STATUS_FAILED)])

    assert describe_counts(fields) == (
        "1 cleared, 1 failed, 0 skipped, 0 excluded, out of 2 selected and 10 scanned datasets"
    )


def test_describe_counts_of_a_simulation_has_only_its_statuses() -> None:
    fields = make_fields([make_row("ds", STATUS_WOULD_BE_CLEARED), make_row("ext", STATUS_SKIPPED)], simulate=True)

    assert describe_counts(fields) == (
        "1 cleared (simulate), 1 skipped, 0 excluded, out of 2 selected and 10 scanned datasets"
    )


# Summary dataset


def test_the_summary_rows_hold_one_row_per_selected_dataset_in_the_column_order() -> None:
    fields = make_fields(
        [
            make_row("ok", STATUS_CLEARED, is_shared=True, shared_with=["B", "C"], warnings=["w1", "w2"]),
            make_row("unknown", STATUS_SKIPPED, is_shared=None, built_by_recipe=None, duration=None, skip_code="X"),
            make_row(
                "anon", STATUS_EXCLUDED, is_shared=True, shared_with=[], excluded_tags=["k1", "k2"], included_tags=[]
            ),
        ]
    )

    rows = build_summary_rows(fields)

    records = [dict(zip(SUMMARY_COLUMNS, row)) for row in rows]
    assert MACRO.summary_columns == SUMMARY_COLUMNS
    # The runner writes the columns of every run before them: see the tests of the runner.
    assert all(len(row) == len(SUMMARY_COLUMNS) for row in rows)
    assert SUMMARY_COLUMNS[0] == "simulate"
    assert records[0]["simulate"] == "false"
    assert records[0]["shared_with"] == "B, C"
    assert records[0]["warnings"] == "w1 | w2"
    assert records[0]["clear_duration_seconds"] == "1.235"
    assert (records[1]["is_shared"], records[1]["built_by_recipe"]) == ("", "")
    assert records[1]["clear_duration_seconds"] == ""
    assert records[2]["shared_with"] == "other projects"
    assert records[2]["excluded_tags"] == "k1, k2"


# Failures


def test_no_failure_when_everything_worked() -> None:
    assert describe_failures(make_fields([make_row("ok", STATUS_CLEARED)])) is None


def test_failures_count_the_datasets_to_clear_not_the_skipped_ones() -> None:
    fields = make_fields([make_row("ok", STATUS_CLEARED), make_row("ko", STATUS_FAILED), make_row("s", STATUS_SKIPPED)])

    assert describe_failures(fields) == WorkFailure("1 of 2 datasets failed, 1 cleared.", LIST_IT)


def test_failures_count_the_datasets_not_tried_after_a_stop() -> None:
    fields = make_fields(
        [
            make_row("ok", STATUS_CLEARED),
            make_row("ko", STATUS_FAILED),
            make_row("later1", STATUS_SKIPPED, skip_code="STOPPED"),
            make_row("later2", STATUS_SKIPPED, skip_code="STOPPED"),
        ]
    )

    assert describe_failures(fields) == WorkFailure("1 of 4 datasets failed, 1 cleared, 2 not tried.", LIST_IT)


def test_failures_leave_out_a_count_of_zero_and_use_the_singular_for_one() -> None:
    fields = make_fields([make_row("ko", STATUS_FAILED)])
    assert describe_failures(fields) == WorkFailure("1 of 1 dataset failed.", LIST_IT)
    fields = make_fields([make_row("ko", STATUS_FAILED), make_row("later", STATUS_SKIPPED, skip_code="STOPPED")])
    assert describe_failures(fields) == WorkFailure("1 of 2 datasets failed, 1 not tried.", LIST_IT)


def test_failures_never_name_the_datasets_however_many_they_are() -> None:
    fields = make_fields([make_row(f"ko{index:03d}", STATUS_FAILED) for index in range(180)])

    assert describe_failures(fields) == WorkFailure("180 of 180 datasets failed.", LIST_THEM)


def test_a_run_that_goes_on_after_a_failed_dataset_shows_the_warning_outcome_and_its_problem() -> None:
    project = FakeProject(
        [make_dataset(name, ["a"]) for name in ("ok1", "ok2", "ko1", "ko2")],
        clear_answers={"ko1": RuntimeError("boom"), "ko2": RuntimeError("boom")},
    )

    html = recap_html(project, {"included_tags": ["a"], "on_error": "CONTINUE", **REAL_RUN})

    # The runner shows the failures in a red banner: the counts in bold, then how to list them.
    assert (
        '<div class="dtp-banner dtp-banner-danger"><strong>2 of 4 datasets failed, 2 cleared.</strong> '
        f"{LIST_THEM}</div>"
    ) in html
    json_recap = read_json_recap(html)
    assert (json_recap["outcome"], json_recap["problems"]) == ("WARNING", ["2 of 4 datasets failed, 2 cleared."])


# HTML page


def test_recap_gives_the_metrics_of_a_real_run() -> None:
    project = FakeProject(
        [
            make_dataset("ok1", ["a"]),
            make_dataset("ok2", ["a"]),
            make_dataset("ko", ["a"]),
            make_dataset("ext", ["a"], managed=False),
            make_dataset("other", ["b"]),
        ],
        clear_answers={"ko": RuntimeError("boom")},
    )

    html = recap_html(project, {"included_tags": ["a"], **REAL_RUN})

    assert metric_value(html, "Cleared") == "2"
    assert metric_value(html, "Failed") == "1"
    assert metric_value(html, "Skipped") == "1"
    assert metric_value(html, "Selected") == "4"
    assert metric_value(html, "Scanned") == "5"
    assert re.match(r"\d+\.\d\d s$", metric_value(html, "Duration"))
    # The figures with a status, then the facts: the duration of the run last.
    labels = ["Cleared", "Failed", "Skipped", "Selected", "Scanned", "Duration"]
    assert re.findall(r'<span class="dtp-metric-label">([^<]*)</span>', html) == labels
    assert "Simulation, nothing was cleared" not in html


def test_a_simulation_says_nothing_was_cleared() -> None:
    html = recap_html(FakeProject([make_dataset("ds", ["a"])]), {"included_tags": ["a"]})

    assert (
        '<div class="dtp-banner dtp-banner-pending"><strong>Simulation, nothing was cleared.</strong> '
        'Uncheck "Simulate" to clear.</div>'
    ) in html
    assert metric_value(html, "Cleared (Simulate)") == "1"
    assert 'dtp-metric-label">Cleared<' not in html


def test_a_simulation_shows_the_same_label_in_the_table_and_the_grid() -> None:
    html = recap_html(FakeProject([make_dataset("ds", ["a"])]), {"included_tags": ["a"]})

    table = html[html.index("<table>") :]
    assert "Cleared (Simulate)</span></td>" in table
    # The cells, the filter and the CSV export of the grid all take the label from these statuses.
    found = re.search(r"var statuses = (.*);$", html, re.MULTILINE)
    assert found
    statuses = json.loads(found.group(1))
    assert statuses[STATUS_WOULD_BE_CLEARED]["label"] == "Cleared (Simulate)"
    assert statuses[STATUS_CLEARED]["label"] == "Cleared"


def test_a_simulation_shows_why_a_real_run_would_stop() -> None:
    project = FakeProject([make_dataset("ds", ["a"])], is_admin=False)

    html = recap_html(project, {"included_tags": ["a"], "purge_shared": False})

    assert (
        '<div class="dtp-banner dtp-banner-danger"><strong>A real run would stop: sharing not checked.</strong> '
        'Check "Clear shared datasets", or ask a project administrator to run the macro. DSS said: '
    ) in html


def test_a_simulation_gives_one_banner_per_reason_to_stop() -> None:
    project = FakeProject([make_dataset("ds", ["a"])], is_admin=False, flow_error=RuntimeError("timeout"))

    html = recap_html(project, {"included_tags": ["a"], "purge_shared": False})

    assert "<strong>A real run would stop: sharing not checked.</strong>" in html
    assert (
        "<strong>A real run would stop: recipes not checked.</strong> "
        'Check "Clear datasets with no recipe", or run the macro again. DSS said: timeout.</div>'
    ) in html


def test_a_simulation_counts_the_datasets_to_clear_that_carry_a_risk() -> None:
    project = FakeProject(
        [
            make_dataset("shared", ["a"]),
            make_dataset("partitioned", ["a"], partitioned=True),
            make_dataset("both", ["a"], partitioned=True),
            make_dataset("source", ["a"]),
            make_dataset("plain", ["a"]),
        ],
        shared={"shared": ["PROJ_B"], "both": ["PROJ_B"]},
        without_recipe=["source"],
    )
    config = {"included_tags": ["a"], "purge_partitioned": True, "purge_without_recipe": True}

    html = recap_html(project, config)

    # "both" counts in shared and in partitioned, but as one dataset.
    assert (
        '<div class="dtp-banner"><strong>4 datasets to clear carry a risk.</strong> '
        "2 shared, 2 partitioned, 1 with no recipe.</div>"
    ) in html


def test_a_real_run_counts_only_the_cleared_datasets_that_carry_a_risk() -> None:
    project = FakeProject(
        [make_dataset("shared", ["a"]), make_dataset("shared_ko", ["a"])],
        shared={"shared": ["PROJ_B"], "shared_ko": ["PROJ_B"]},
        clear_answers={"shared_ko": RuntimeError("boom")},
    )

    html = recap_html(project, {"included_tags": ["a"], "on_error": "CONTINUE", **REAL_RUN})

    assert '<div class="dtp-banner"><strong>1 cleared dataset carries a risk.</strong> 1 shared.</div>' in html


def test_a_skipped_dataset_carries_no_risk() -> None:
    project = FakeProject([make_dataset("ds", ["a"], partitioned=True)])

    html = recap_html(project, {"included_tags": ["a"]})

    assert "a risk." not in html


def test_excluded_datasets_are_counted_and_listed() -> None:
    project = FakeProject([make_dataset("gold", ["keep"]), make_dataset("tmp", [])])

    html = recap_html(project, {"included_scope": "ALL_DATASETS", "excluded_tags": ["keep"]})

    assert metric_value(html, "Excluded") == "1"
    assert '<span class="dtp-status"><svg class="dtp-muted"' in html
    assert "</svg>Excluded</span></td>" in html
    assert "All datasets of the project." in html
    assert '<span class="dtp-setting">Included tags' not in html


def test_the_table_row_joins_the_detail_and_the_risks() -> None:
    project = FakeProject(
        [make_dataset("ds", ["a"], partitioned=True)],
        clear_answers={"ds": {"messages": [{"severity": "WARNING", "message": "slow"}]}},
    )
    page = run(MACRO, project, {"included_tags": ["a"], "purge_partitioned": True, **REAL_RUN}).page

    row = page.table.rows[0]

    assert row["detail"] == "WARNING: slow; All partitions are cleared (partitioned by day, country)"
    assert (row["dataset"], row["status"], row["included_tags"], row["type"]) == ("ds", "CLEARED", ["a"], "PostgreSQL")
    assert row["duration"] >= 0


def test_the_table_does_not_repeat_on_each_row_that_the_sharing_was_not_checked() -> None:
    project = FakeProject([make_dataset("ds", ["a"])], is_admin=False)
    _, fields, page = run(MACRO, project, {"included_tags": ["a"]})

    assert page.table.rows[0]["detail"] == "Has included tags"
    # The summary dataset and the JSON recap keep it: each of their rows stands alone.
    risk = "Sharing not checked: other projects may use it"
    assert dict(zip(SUMMARY_COLUMNS, build_summary_rows(fields)[0]))["warnings"] == risk
    assert page.json_recap["datasets"][0]["warnings"] == [risk]


def test_every_status_and_column_of_the_table_is_known() -> None:
    assert {status.code for status in STATUSES} == {"CLEARED", "WOULD_BE_CLEARED", "FAILED", "SKIPPED", "EXCLUDED"}
    assert STATUSES[0].code == STATUS_FAILED  # Failures first.
    page = run(MACRO, FakeProject([make_dataset("ds", ["a"])]), {"included_tags": ["a"]}).page
    assert set(page.table.rows[0]) == {column.field for column in COLUMNS}


def test_nothing_selected_shows_a_message() -> None:
    html = recap_html(FakeProject([make_dataset("ds", ["other"])]), {"included_tags": ["a"]})

    # The view of the selected datasets has no table. The Tags view has one, with the tag on no dataset.
    assert '-table-1"><p>No dataset of this project matches the included tags.</p></div>' in html
    assert (
        '<div class="dtp-banner"><strong>No dataset selected.</strong> Included tags on no dataset: a.</div>'
    ) in html


def test_all_datasets_in_an_empty_project_shows_a_message() -> None:
    html = recap_html(FakeProject([]), {"included_scope": "ALL_DATASETS"})

    assert "This project has no dataset." in html


def test_an_included_tag_on_no_dataset_stands_out_and_the_match_is_shown() -> None:
    project = FakeProject([make_dataset("ds", ["a", "keep"])])
    config = {"included_tags": ["a", "typo"], "excluded_tags": ["keep", "NoInList"], "excluded_match": "ALL"}

    html = recap_html(project, config)

    assert '<span class="dtp-setting">Included tags <span class="dtp-note">(Matching Any)</span>: ' in html
    assert '<span class="dtp-setting">Excluded tags <span class="dtp-note">(Matching All)</span>: ' in html
    # Without their counts: the Tags view has them.
    assert '<span class="dtp-tag">a</span>' in html
    assert '<span class="dtp-tag dtp-tag-caution">typo</span>' in html
    assert '<span class="dtp-tag">keep</span>' in html
    assert '<span class="dtp-tag">NoInList</span>' in html
    assert "<strong>2 tags are on no dataset.</strong> Included: typo. Excluded: NoInList.</div>" in html
    assert "would stop" not in html


def test_the_tags_table_counts_the_selected_datasets_of_each_tag_by_status() -> None:
    rows = [
        make_row("d1", STATUS_CLEARED, included_tags=["a", "b"]),
        make_row("d2", STATUS_FAILED, included_tags=["a"]),
        make_row("d3", STATUS_EXCLUDED, included_tags=["b"], excluded_tags=["keep"]),
    ]
    fields = make_fields(
        rows,
        included_tags=["a", "b", "typo"],
        included_tag_counts={"a": 2, "b": 3, "typo": 0},
        excluded_tags=["keep"],
        excluded_tag_counts={"keep": 4},
    )

    tags = build_recap_page(fields, make_run_record()).second_table

    assert tags is not None
    assert tags.title == "Tags"
    # Datasets: of the project. Then one column per figure of a status, in the order of the figures.
    headers = ["Tag", "List", "Status", "Datasets", "Cleared", "Failed", "Skipped", "Excluded"]
    assert [column.header for column in tags.columns] == headers
    none = {"cleared": None, "failed": None, "skipped": None, "excluded": None}
    assert tags.rows == [
        {"tag": "a", "list": "Included", "status": "ON_DATASETS", "datasets": 2, **none, "cleared": 1, "failed": 1},
        {"tag": "b", "list": "Included", "status": "ON_DATASETS", "datasets": 3, **none, "cleared": 1, "excluded": 1},
        {"tag": "typo", "list": "Included", "status": "ON_NO_DATASET", "datasets": 0, **none},
        {"tag": "keep", "list": "Excluded", "status": "ON_DATASETS", "datasets": 4, **none, "excluded": 1},
    ]
    # The tags on no dataset first: one may be a typo.
    assert [status.label for status in tags.statuses] == ["On no dataset", "On datasets"]
    assert "do not add up to the figures" in tags.note
    assert tags.csv_file_name == "clear-datasets-by-tags-tags.csv"


def test_the_tags_table_of_a_simulation_counts_the_datasets_to_clear() -> None:
    fields = make_fields([make_row("d1", STATUS_WOULD_BE_CLEARED)], simulate=True)

    tags = build_recap_page(fields, make_run_record()).second_table

    assert tags is not None
    assert [column.header for column in tags.columns][4:] == ["Cleared (Simulate)", "Skipped"]
    assert tags.rows == [
        {"tag": "a", "list": "Included", "status": "ON_DATASETS", "datasets": 1, "would_be_cleared": 1, "skipped": None}
    ]


def test_the_tags_table_lists_the_tags_of_the_form_only() -> None:
    every_dataset = {"included_scope": "ALL_DATASETS", "included_tags": [], "included_tag_counts": {}}

    assert build_recap_page(make_fields([], **every_dataset), make_run_record()).second_table is None
    fields = make_fields([], **every_dataset, excluded_tags=["keep"], excluded_tag_counts={"keep": 0})
    tags = build_recap_page(fields, make_run_record()).second_table
    assert tags is not None
    assert [(row["tag"], row["list"]) for row in tags.rows] == [("keep", "Excluded")]


def test_a_notice_is_shown() -> None:
    project = FakeProject([make_dataset("ds", ["a"])], is_admin=False)

    html = recap_html(project, {"included_tags": ["a"]})

    assert '<div class="dtp-banner"><strong>Sharing not checked.</strong> ' in html


def test_the_options_say_which_are_not_at_the_defaults_of_the_form() -> None:
    config = {"included_tags": ["a"], "purge_shared": True, "purge_partitioned": True, "recap_dataset": "recap"}

    page = run(MACRO, FakeProject([make_dataset("ds", ["a"])]), config).page

    # In the order of the form. "Simulate" is not one: it has its banner.
    assert page.options == [
        Option("Clear shared datasets", "yes"),
        Option("Clear partitioned datasets", "yes", changed=True),
        Option("Clear datasets with no recipe", "no"),
        Option("If an error occurs", "Continue, run ends in error"),
        Option("Summary dataset", "recap, earlier runs kept", changed=True),
        Option("If the summary is not written", "Continue"),
    ]
    assert [section.title for section in page.sections] == ["Included tags"]


def test_the_json_recap_has_the_fields_of_the_automation_guide_in_their_order() -> None:
    config = {"included_tags": ["a"], "recap_dataset": "recap"}
    finished = run(MACRO, FakeProject([make_dataset("ds", ["a"])]), config)

    json_recap = read_json_recap(render(finished))

    # The runner writes the first five fields and the last two: its tests check their values. The macro writes the
    # others, among them two fields of the run record.
    assert list(json_recap) == [
        *("run_id", "macro", "project_key", "run_by", "started_at", "simulate", "options", "included_scope"),
        *("included_tags", "included_match", "excluded_tags", "excluded_match"),
        *("included_tag_counts", "excluded_tag_counts", "sharing_checked", "recipes_checked", "notices", "blockers"),
        *("counts", "duration_seconds", "recap_dataset", "datasets", "outcome", "problems"),
    ]
    # The options of the form of the macro, then the "Summary" options, which the run record holds.
    assert list(json_recap["options"]) == [
        *("simulate", "purge_shared", "purge_partitioned", "purge_without_recipe", "on_error"),
        *("recap_to_dataset", "recap_dataset", "recap_append", "on_recap_error"),
    ]
    assert json_recap["duration_seconds"] == round(finished.record.duration, 3)
    assert json_recap["recap_dataset"] == {"name": "recap", "rows_written": 1, "error": ""}


def test_free_text_of_the_project_is_escaped() -> None:
    attack = "<script>alert(1)</script>{{constructor}}"
    dataset = make_dataset(attack, [attack], managed=False)
    dataset["type"] = attack
    dataset["params"]["connection"] = attack

    html = render(run(MACRO, FakeProject([dataset]), {"included_tags": [attack]}))

    assert "<script>alert(1)" not in html
    assert "alert" not in html[html.rindex("<script>") :]
