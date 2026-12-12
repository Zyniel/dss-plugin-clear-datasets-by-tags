"""Tests of the report: which tags are used, unknown or unused, and which datasets have no tag."""

import logging
from typing import Any

import pytest

from macros.report_dataset_tags import MACRO
from macros.report_dataset_tags.report import (
    OPTION_DEFAULTS,
    STATUS_UNKNOWN,
    STATUS_UNUSED,
    STATUS_USED,
    describe_unknown_tag,
    read_options,
    split_category_tag,
)
from support.fakes import FakeProject, make_dataset
from support.runs import run

CATEGORIES = {"Stage": ["Raw", "Clean"], "Owner": ["Ops"]}


def tag_rows(fields: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return the tag rows in the fields of the macro, by tag."""
    return {row["tag"]: row for row in fields["tags"]}


def test_each_tag_lists_the_datasets_carrying_it() -> None:
    project = FakeProject(
        [make_dataset("b", ["tmp", "Stage:Raw"]), make_dataset("a", ["tmp"]), make_dataset("c", [])],
        tag_categories=CATEGORIES,
    )
    progress: list[int] = []

    fields = run(MACRO, project, {}, progress_callback=progress.append).fields

    rows = tag_rows(fields)
    assert [row["tag"] for row in fields["tags"]] == ["Stage:Raw", "tmp"]
    assert (rows["tmp"]["status"], rows["tmp"]["datasets"], rows["tmp"]["category"]) == (STATUS_USED, ["a", "b"], "")
    assert (rows["Stage:Raw"]["category"], rows["Stage:Raw"]["datasets"]) == ("Stage", ["b"])
    assert fields["untagged_datasets"] == ["c"]
    assert fields["scanned_count"] == 3
    assert progress == [100]


def test_a_tag_twice_on_a_dataset_counts_once() -> None:
    fields = run(MACRO, FakeProject([make_dataset("a", ["tmp", "tmp"])]), {}).fields

    assert tag_rows(fields)["tmp"]["datasets"] == ["a"]


def test_datasets_shared_by_other_projects_are_left_out() -> None:
    project = FakeProject([make_dataset("local", ["a"]), make_dataset("foreign", ["b"], project_key="OTHER")])

    fields = run(MACRO, project, {"show_unused_tags": False}).fields

    assert [row["tag"] for row in fields["tags"]] == ["a"]
    assert fields["scanned_count"] == 1


# Unknown category tags


@pytest.mark.parametrize(
    ("tag", "expected"),
    [
        ("Stage:Raw", ""),
        ("tmp", ""),
        ("Stage:Rwa", "Category Stage has no tag Rwa"),
        ("Stgae:Raw", "No tag category Stgae"),
    ],
)
def test_check_category_tag(tag: str, expected: str) -> None:
    assert describe_unknown_tag(tag, {"Stage": {"Raw", "Clean"}}) == expected


@pytest.mark.parametrize(
    ("tag", "expected"),
    [("Stage:Raw", ("Stage", "Raw")), ("tmp", ("", "tmp")), ("a:b:c", ("a", "b:c")), (":x", ("", "x"))],
)
def test_split_category_tag(tag: str, expected: tuple[str, str]) -> None:
    assert split_category_tag(tag) == expected


def test_a_category_tag_the_categories_do_not_know_is_unknown() -> None:
    project = FakeProject([make_dataset("a", ["Stage:Rwa", "Stgae:Raw", "Stage:Clean"])], tag_categories=CATEGORIES)

    fields = run(MACRO, project, {}).fields

    rows = tag_rows(fields)
    assert (rows["Stage:Rwa"]["status"], rows["Stage:Rwa"]["detail"]) == (
        STATUS_UNKNOWN,
        "Category Stage has no tag Rwa",
    )
    assert (rows["Stgae:Raw"]["status"], rows["Stgae:Raw"]["detail"]) == (STATUS_UNKNOWN, "No tag category Stgae")
    assert rows["Stage:Clean"]["status"] == STATUS_USED
    assert fields["categories_checked"] is True
    assert fields["known_categories"] == ["Owner", "Stage"]
    assert fields["notices"] == []


def test_without_admin_rights_the_categories_are_not_checked_and_the_recap_says_so() -> None:
    project = FakeProject([make_dataset("a", ["Stage:Rwa"])], tag_categories=CATEGORIES, is_instance_admin=False)

    fields = run(MACRO, project, {}).fields

    assert tag_rows(fields)["Stage:Rwa"]["status"] == STATUS_USED
    assert fields["categories_checked"] is False
    assert fields["known_categories"] is None
    assert [str(notice) for notice in fields["notices"]] == [
        "Category tags not checked. Only DSS administrators can read the categories. "
        "DSS said: Action forbidden, you are not admin."
    ]


# Unused tags


def test_a_tag_of_the_project_list_on_no_dataset_is_unused() -> None:
    project = FakeProject([make_dataset("a", ["tmp"])], project_tags=["tmp", "old", "Stage:Gold"])

    fields = run(MACRO, project, {}).fields

    rows = tag_rows(fields)
    assert [row["tag"] for row in fields["tags"]] == ["old", "Stage:Gold", "tmp"]
    assert (rows["old"]["status"], rows["old"]["datasets"]) == (STATUS_UNUSED, [])
    assert rows["old"]["detail"] == "In the project tag list, on no dataset"
    assert rows["Stage:Gold"]["status"] == STATUS_UNUSED  # Unused, even if its category is unknown.


def test_unused_tags_can_be_left_out() -> None:
    project = FakeProject([make_dataset("a", ["tmp"])], project_tags=["tmp", "old"], tags_error=RuntimeError("no"))

    fields = run(MACRO, project, {"show_unused_tags": False}).fields

    assert [row["tag"] for row in fields["tags"]] == ["tmp"]
    assert fields["notices"] == []  # The project tag list is not even read.


def test_an_unreadable_project_tag_list_is_a_notice() -> None:
    project = FakeProject([make_dataset("a", ["tmp"])], tags_error=RuntimeError("timeout"))

    fields = run(MACRO, project, {}).fields

    assert [row["tag"] for row in fields["tags"]] == ["tmp"]
    assert [str(notice) for notice in fields["notices"]] == [
        "Unused tags not listed. The project tag list could not be read. DSS said: timeout."
    ]


# Options


def test_options_show_unused_tags_and_aggregate_by_tag_by_default() -> None:
    options = read_options({})

    assert options["show_unused_tags"] is OPTION_DEFAULTS["show_unused_tags"] is True
    assert options["aggregate_by_tag"] is OPTION_DEFAULTS["aggregate_by_tag"] is True


def test_the_options_of_the_form_leave_the_summary_options_to_the_runner() -> None:
    options = read_options({"recap_dataset": "recap", "recap_append": False})

    assert options == {"show_unused_tags": True, "aggregate_by_tag": True}


@pytest.mark.parametrize("option", ["show_unused_tags", "aggregate_by_tag"])
@pytest.mark.parametrize("value", [None, "false", 0])
def test_only_a_real_false_unchecks_an_option(option: str, value: Any) -> None:
    assert read_options({option: value})[option] is True


def test_the_log_gives_the_options_of_the_form_after_the_summary_options(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    run(MACRO, FakeProject([]), {"aggregate_by_tag": False, "recap_dataset": "recap"})

    option_lines = [message for message in caplog.messages if message.startswith(("Summary options: ", "Options: "))]
    assert option_lines == [
        "Summary options: {'recap_to_dataset': True, 'recap_dataset': 'recap', 'recap_append': True, "
        "'on_recap_error': 'CONTINUE'}",
        "Options: {'show_unused_tags': True, 'aggregate_by_tag': False}",
    ]


def test_the_macro_returns_no_blockers_since_it_changes_nothing() -> None:
    fields = run(MACRO, FakeProject([make_dataset("a", ["tmp"])]), {}).fields

    assert "blockers" not in fields


def test_not_aggregated_reports_the_same_tags() -> None:
    project = FakeProject([make_dataset("a", ["tmp"]), make_dataset("b", [])])

    aggregated = run(MACRO, project, {}).fields
    not_aggregated = run(MACRO, project, {"aggregate_by_tag": False}).fields

    assert not_aggregated["options"]["aggregate_by_tag"] is False
    assert not_aggregated["tags"] == aggregated["tags"]  # Only the table of the recap changes.
