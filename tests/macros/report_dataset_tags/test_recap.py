"""Tests of the recap and of the summary dataset: the JSON recap, the HTML page and the rows.

The tests run the macro to its end, with the runner: their recap has its outcome and its problems.
"""

import json
from typing import Any, Optional

from core.runner import FinishedRun
from macros.report_dataset_tags import MACRO
from macros.report_dataset_tags.recap import (
    COLUMNS_BY_TAG,
    COLUMNS_BY_TAG_AND_DATASET,
    NO_TAG,
    SUMMARY_COLUMNS,
    build_summary_rows,
    describe_counts,
    describe_failures,
)
from recap.page import COLUMN_TAGS, Option
from support.fakes import FakeProject, make_dataset, make_unwritable_summary_dataset
from support.pages import metric_value, read_json_recap
from support.runs import render, run

CATEGORIES = {"Stage": ["Raw", "Clean"]}


def make_run(config: Optional[dict[str, Any]] = None, **project_values: Any) -> FinishedRun:
    """Return a run on four datasets, two with no tag, one with an unknown category tag."""
    project = FakeProject(
        [
            make_dataset("a", ["tmp", "Stage:Raw"]),
            make_dataset("b", ["Stage:Rwa"]),
            make_dataset("c", []),
            make_dataset("d", []),
        ],
        project_tags=["tmp", "Stage:Raw", "Stage:Rwa", "old"],
        tag_categories=CATEGORIES,
        **project_values,
    )
    return run(MACRO, project, config or {})


def test_the_json_recap_is_plain_json_with_the_counts() -> None:
    json_recap = json.loads(json.dumps(make_run().page.json_recap))

    assert json_recap["counts"] == {
        "datasets": 4,
        "tagged": 2,
        "untagged": 2,
        "tags": 4,
        "used": 2,
        "unknown": 1,
        "unused": 1,
    }
    assert json_recap["macro"] == "report-dataset-tags"
    assert json_recap["untagged_datasets"] == ["c", "d"]
    assert json_recap["tags"][0] == {
        "tag": "old",
        "category": "",
        "status": "UNUSED",
        "detail": "In the project tag list, on no dataset",
        "dataset_count": 0,
        "datasets": [],
    }


def test_describe_counts_for_the_log() -> None:
    assert describe_counts(make_run().fields) == "4 datasets, 2 with no tag; 4 tags: 2 used, 1 unknown, 1 unused"


def test_the_summary_rows_hold_one_row_per_tag_and_dataset() -> None:
    fields = make_run().fields

    rows_by_column = [dict(zip(SUMMARY_COLUMNS, row)) for row in build_summary_rows(fields)]

    assert MACRO.summary_columns == SUMMARY_COLUMNS
    assert [(r["tag"], r["tag_category"], r["tag_status"], r["dataset"]) for r in rows_by_column] == [
        ("old", "", "UNUSED", ""),
        ("Stage:Raw", "Stage", "USED", "a"),
        ("Stage:Rwa", "Stage", "UNKNOWN", "b"),
        ("tmp", "", "USED", "a"),
        ("", "", "UNTAGGED", "c"),
        ("", "", "UNTAGGED", "d"),
    ]
    assert rows_by_column[1]["dataset_type"] == "PostgreSQL"
    assert rows_by_column[0]["dataset_type"] == ""


def test_nothing_in_the_work_of_a_macro_that_only_reads_can_fail() -> None:
    assert describe_failures(make_run().fields) is None


def test_the_table_has_a_row_per_tag_and_one_for_the_datasets_with_no_tag() -> None:
    table = make_run().page.table

    assert [row["tag"] for row in table.rows] == ["old", "Stage:Raw", "Stage:Rwa", "tmp", ""]
    assert NO_TAG == ""  # No real tag can be taken for this row.
    assert table.rows[-1] == {
        "tag": NO_TAG,
        "status": "UNTAGGED",
        "detail": "Datasets with no tag",
        "dataset_count": 2,
        "datasets": "c, d",  # Plain text, not chips.
        "category": "",
    }
    assert table.columns == COLUMNS_BY_TAG
    assert all(set(row) == {column.field for column in COLUMNS_BY_TAG} for row in table.rows)
    assert [status.code for status in table.statuses] == ["UNKNOWN", "UNTAGGED", "UNUSED", "USED"]


def test_not_aggregated_the_table_has_a_row_per_tag_and_dataset() -> None:
    table = make_run({"aggregate_by_tag": False}).page.table

    assert table.title == "Tags and datasets"
    assert table.columns == COLUMNS_BY_TAG_AND_DATASET
    assert [(row["tag"], row["dataset"], row["status"]) for row in table.rows] == [
        ("old", "", "UNUSED"),
        ("Stage:Raw", "a", "USED"),
        ("Stage:Rwa", "b", "UNKNOWN"),
        ("tmp", "a", "USED"),
        (NO_TAG, "c", "UNTAGGED"),
        (NO_TAG, "d", "UNTAGGED"),
    ]
    assert table.rows[1] == {
        "tag": "Stage:Raw",
        "status": "USED",
        "dataset": "a",
        "type": "PostgreSQL",
        "category": "Stage",
        "detail": "",
    }
    assert table.rows[-1]["detail"] == "No tag"
    assert all(set(row) == {column.field for column in COLUMNS_BY_TAG_AND_DATASET} for row in table.rows)


def test_dataset_names_are_never_shown_as_chips() -> None:
    for columns in [COLUMNS_BY_TAG, COLUMNS_BY_TAG_AND_DATASET]:
        assert COLUMN_TAGS not in [column.kind for column in columns]


def test_the_html_recap_gives_the_figures_categories_and_options() -> None:
    html = render(make_run())

    assert "Report Dataset Tags · Project TEST · Run by jdoe" in html
    assert [metric_value(html, label) for label in ["Datasets", "Tagged", "Untagged"]] == ["4", "2", "2"]
    assert [metric_value(html, label) for label in ["Tags", "Used", "Unknown", "Unused"]] == ["4", "2", "1", "1"]
    assert '<span class="dtp-metric" data-status="UNTAGGED">' in html
    assert '<span class="dtp-tag">Stage: 2 tags, 2 datasets</span>' in html
    assert "<dt>Show unused tags</dt><dd>yes</dd>" in html
    table = html[html.index("<table>") : html.index("</table>")]
    assert '<td class="dtp-wrap">c, d</td>' in table  # Dataset names as plain text.
    assert "dtp-tag" not in table
    assert "Simulation" not in html


def test_the_figures_of_the_tags_come_first_then_the_datasets_with_no_tag() -> None:
    page = make_run().page

    # The strip reads "4 Tags | 2 Used | 1 Unknown | 1 Unused | 2 Untagged", then "4 Datasets · 2 Tagged · Duration".
    labels = ["Tags", "Used", "Unknown", "Unused", "Untagged", "Datasets", "Tagged", "Duration"]
    assert [metric.label for metric in page.metrics] == labels


def test_the_options_say_which_are_not_at_the_defaults_of_the_form() -> None:
    page = make_run({"aggregate_by_tag": False}).page

    assert page.options == [
        Option("Show unused tags", "yes"),
        Option("Aggregate by tag", "no", changed=True),
        Option("Summary dataset", "none"),
    ]
    assert [section.title for section in page.sections] == ["Tag categories"]


def test_an_unknown_category_stands_out_and_unchecked_figures_are_hidden() -> None:
    project = FakeProject([make_dataset("a", ["Stgae:Raw"])], tag_categories=CATEGORIES)

    html = render(run(MACRO, project, {"show_unused_tags": False}))

    assert '<span class="dtp-tag dtp-tag-caution">Stgae: 1 tag, 1 dataset</span>' in html
    assert 'dtp-metric-label">Unused' not in html

    html = render(run(MACRO, FakeProject([make_dataset("a", ["x"])], is_instance_admin=False), {}))
    assert 'dtp-metric-label">Unknown' not in html
    assert "No category tag on the datasets." in html
    assert '<div class="dtp-banner"><strong>Category tags not checked.</strong> ' in html


def test_a_project_with_no_dataset_and_no_tag_shows_a_message() -> None:
    html = render(run(MACRO, FakeProject([]), {}))

    assert "<p>This project has no dataset and no tag.</p>" in html


def test_a_summary_dataset_not_written_shows_the_warning_outcome_and_its_problem() -> None:
    project = FakeProject([make_dataset("a", ["tmp"])])

    html = render(run(MACRO, project, {"recap_dataset": "recap"}, make_unwritable_summary_dataset()))

    # The runner shows it in a yellow banner: what failed in bold, then the dataset and the error of DSS.
    assert (
        '<div class="dtp-banner"><strong>Summary not written.</strong> '
        "Dataset recap. DSS said: OSError: disk full.</div>"
    ) in html
    json_recap = read_json_recap(html)
    assert (json_recap["outcome"], json_recap["problems"]) == (
        "WARNING",
        ["Summary not written to dataset recap. DSS said: OSError: disk full."],
    )


def test_the_json_recap_has_the_fields_of_the_automation_guide_in_their_order() -> None:
    finished = make_run({"recap_dataset": "recap"})

    json_recap = read_json_recap(render(finished))

    # The runner writes the first five fields and the last two: its tests check their values. The macro writes the
    # others, among them two fields of the run record.
    assert list(json_recap) == [
        *("run_id", "macro", "project_key", "run_by", "started_at", "options", "categories_checked", "notices"),
        *("counts", "duration_seconds", "recap_dataset", "tags", "untagged_datasets", "outcome", "problems"),
    ]
    # The options of the form of the macro, then the "Summary" options, which the run record holds.
    assert list(json_recap["options"]) == [
        *("show_unused_tags", "aggregate_by_tag"),
        *("recap_to_dataset", "recap_dataset", "recap_append", "on_recap_error"),
    ]
    assert json_recap["duration_seconds"] == round(finished.record.duration, 3)
    assert json_recap["recap_dataset"] == {"name": "recap", "rows_written": 6, "error": ""}
