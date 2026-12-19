"""Tests of the clearing: which datasets the macro selects, excludes and skips, and how it clears them."""

import logging
import re
from typing import Any

import pytest

from core.macro import MaintenanceMacro, RunBlockedError
from macros.clear_datasets_by_tags import CSV_MACRO, MACRO
from macros.clear_datasets_by_tags.clearing import (
    SKIP_EXTERNAL,
    SKIP_PARTITIONED,
    SKIP_SHARED,
    SKIP_STOPPED,
    SKIP_SUMMARY_DATASET,
    SKIP_WITHOUT_RECIPE,
    STATUS_CLEARED,
    STATUS_EXCLUDED,
    STATUS_FAILED,
    STATUS_SKIPPED,
    STATUS_WOULD_BE_CLEARED,
)
from macros.clear_datasets_by_tags.recap import SUMMARY_COLUMNS
from recap.page import TONE_MUTED
from support.fakes import FakeProject, make_dataset
from support.runs import row_of, run, status_of

REAL_RUN = {"simulate": False}
ALL_DATASETS = {"included_scope": "ALL_DATASETS"}


def notices_of(fields: dict[str, Any]) -> list[str]:
    """Return the notices in the fields of the macro, as texts."""
    return [str(notice) for notice in fields["notices"]]


# Selecting the datasets


def test_included_tags_select_the_datasets_carrying_any_of_them_by_default() -> None:
    project = FakeProject(
        [
            make_dataset("both", ["a", "other", "Stage:Raw"]),
            make_dataset("one", ["Stage:Raw"]),
            make_dataset("none", ["other"]),
        ]
    )
    config = {"included_tags": ["a", "Stage:Raw"], **REAL_RUN}

    fields = run(MACRO, project, config).fields

    assert [row["name"] for row in fields["datasets"]] == ["both", "one"]
    assert row_of(fields, "both")["included_tags"] == ["a", "Stage:Raw"]
    assert project.cleared == ["both", "one"]
    assert fields["scanned_count"] == 3


def test_all_included_tags_select_the_datasets_carrying_every_one() -> None:
    project = FakeProject([make_dataset("both", ["a", "Stage:Raw"]), make_dataset("one", ["Stage:Raw"])])
    config = {"included_tags": ["a", "Stage:Raw"], "included_match": "ALL", **REAL_RUN}

    fields = run(MACRO, project, config).fields

    assert [row["name"] for row in fields["datasets"]] == ["both"]
    assert project.cleared == ["both"]


@pytest.mark.parametrize("dataset_tag", ["TEMPORARY", "temporary2", "Stage", "Raw", "Stage:raw"])
def test_matching_is_exact_and_case_sensitive(dataset_tag: str) -> None:
    project = FakeProject([make_dataset("ds", [dataset_tag])])
    config = {"included_tags": ["temporary", "Stage:Raw"]}

    fields = run(MACRO, project, config).fields

    assert fields["datasets"] == []


def test_all_datasets_clears_every_dataset_except_the_excluded_ones() -> None:
    project = FakeProject(
        [make_dataset("untagged", []), make_dataset("other", ["x"]), make_dataset("gold", ["Stage:Gold", "x"])]
    )

    fields = run(MACRO, project, {"excluded_tags": ["Stage:Gold"], **ALL_DATASETS, **REAL_RUN}).fields

    assert project.cleared == ["other", "untagged"]
    gold = row_of(fields, "gold")
    assert (gold["status"], gold["detail"]) == (STATUS_EXCLUDED, "Has excluded tags")
    assert gold["excluded_tags"] == ["Stage:Gold"]


def test_all_datasets_without_excluded_tags_clears_every_dataset_the_rules_allow() -> None:
    project = FakeProject(
        [
            make_dataset("untagged", []),
            make_dataset("tagged", ["x"]),
            make_dataset("shared", []),
            make_dataset("external", [], managed=False),
            make_dataset("partitioned", [], partitioned=True),
            make_dataset("source", []),
            make_dataset("recap", []),
        ],
        shared={"shared": ["PROJ_B"]},
        without_recipe=["source"],
    )
    config = {"purge_shared": False, "recap_dataset": "recap", **ALL_DATASETS, **REAL_RUN}

    fields = run(MACRO, project, config).fields

    assert project.cleared == ["tagged", "untagged"]
    assert {row["name"]: row["skip_code"] for row in fields["datasets"] if row["status"] == STATUS_SKIPPED} == {
        "external": SKIP_EXTERNAL,
        "partitioned": SKIP_PARTITIONED,
        "recap": SKIP_SUMMARY_DATASET,
        "shared": SKIP_SHARED,
        "source": SKIP_WITHOUT_RECIPE,
    }
    assert fields["notices"] == []


@pytest.mark.parametrize(
    ("macro", "included"),
    [
        pytest.param(MACRO, {"included_tags": ["tmp", "Stage:Raw"]}, id="typed one by one"),
        pytest.param(CSV_MACRO, {"included_tags_text": "tmp, Stage:Raw"}, id="tag text"),
    ],
)
def test_all_datasets_ignores_the_included_tags_with_a_notice(
    macro: MaintenanceMacro, included: dict[str, Any]
) -> None:
    project = FakeProject([make_dataset("tmp", ["tmp"]), make_dataset("other", [])])

    fields = run(macro, project, {**included, **ALL_DATASETS, **REAL_RUN}).fields

    assert project.cleared == ["other", "tmp"]
    assert (fields["included_scope"], fields["included_tags"], fields["included_tag_counts"]) == (
        "ALL_DATASETS",
        [],
        {},
    )
    assert row_of(fields, "tmp")["included_tags"] == []
    assert notices_of(fields) == ['2 included tags ignored. "Include" is "All datasets": tmp, Stage:Raw.']
    assert fields["notices"][0].tone == TONE_MUTED


def test_an_excluded_dataset_is_never_cleared_even_when_included() -> None:
    project = FakeProject(
        [
            make_dataset("included_only", ["tmp"]),
            make_dataset("included_and_excluded", ["tmp", "keep"]),
            make_dataset("excluded_only", ["keep"]),
            make_dataset("neither", []),
        ]
    )

    fields = run(MACRO, project, {"included_tags": ["tmp"], "excluded_tags": ["keep"], **REAL_RUN}).fields

    assert project.cleared == ["included_only"]
    assert status_of(fields, "included_and_excluded") == STATUS_EXCLUDED
    assert [row["name"] for row in fields["datasets"]] == ["included_and_excluded", "included_only"]


def test_all_excluded_tags_exclude_only_the_datasets_carrying_every_one() -> None:
    project = FakeProject(
        [make_dataset("both", ["tmp", "k1", "k2"]), make_dataset("one", ["tmp", "k1"]), make_dataset("k2", ["k2"])]
    )
    config = {"included_tags": ["tmp"], "excluded_tags": ["k1", "k2"], "excluded_match": "ALL", **REAL_RUN}

    fields = run(MACRO, project, config).fields

    assert project.cleared == ["one"]
    assert status_of(fields, "both") == STATUS_EXCLUDED
    assert row_of(fields, "one")["excluded_tags"] == ["k1"]


def test_a_tag_in_both_lists_is_excluded_and_reported() -> None:
    project = FakeProject([make_dataset("input", ["Stage:Input"]), make_dataset("other", ["tmp"])])
    config = {"included_tags": ["Stage:Input"], "excluded_tags": ["Stage:Input"], **REAL_RUN}

    fields = run(MACRO, project, config).fields

    assert project.cleared == []
    assert status_of(fields, "input") == STATUS_EXCLUDED
    assert notices_of(fields) == ["1 tag is both included and excluded. It counts as excluded: Stage:Input."]


def test_several_tags_in_both_lists_are_named() -> None:
    project = FakeProject([make_dataset("ds", ["a", "b"])])

    fields = run(MACRO, project, {"included_tags": ["a", "b"], "excluded_tags": ["a", "b"]}).fields

    assert notices_of(fields) == ["2 tags are both included and excluded. They count as excluded: a, b."]


# The tag texts of the Clear Datasets by Tags (CSV) macro: see
# docs/adr/0007-a-macro-package-holds-a-macro-and-its-variants.md and
# docs/adr/0006-tag-text-follows-csv-and-refuses-what-a-recap-cannot-show.md.


def make_stage_project() -> FakeProject:
    """Return a project with raw datasets, one of them also gold, a temporary dataset and another one."""
    return FakeProject(
        [
            make_dataset("raw", ["Stage:Raw"]),
            make_dataset("raw_gold", ["Stage:Raw", "Stage:Gold"]),
            make_dataset("tmp", ["tmp"]),
            make_dataset("other", ["x"]),
        ]
    )


def without_run_fields(json_recap: dict[str, Any]) -> dict[str, Any]:
    """Return the JSON recap without the fields that change from one run or one macro to the next."""
    run_fields = ("run_id", "started_at", "duration_seconds", "macro")
    datasets = [
        {key: value for key, value in row.items() if key != "duration_seconds"} for row in json_recap["datasets"]
    ]
    return {**{key: value for key, value in json_recap.items() if key not in run_fields}, "datasets": datasets}


def without_durations(rows: list[list[str]]) -> list[list[str]]:
    """Return the rows of the macro in the summary dataset without the durations, which change from one run to the next.

    The runner writes the columns of every run, the macro included, before them: see the tests of the runner.
    """
    kept = [index for index, column in enumerate(SUMMARY_COLUMNS) if column != "clear_duration_seconds"]
    return [[row[index] for index in kept] for row in rows]


def test_a_tag_text_selects_and_excludes_as_the_same_tags_typed_one_by_one() -> None:
    # The two macros give the same fields, but for the macro: the JSON recap, the summary dataset and the HTML recap
    # are built from them.
    typed_one_by_one = {"included_tags": ["Stage:Raw", "tmp"], "excluded_tags": ["Stage:Gold"], **REAL_RUN}
    in_texts = {"included_tags_text": 'Stage:Raw\ntmp, "Stage:Raw"', "excluded_tags_text": "Stage:Gold", **REAL_RUN}
    project = make_stage_project()

    finished = run(CSV_MACRO, project, in_texts)
    finished_typed_one_by_one = run(MACRO, make_stage_project(), typed_one_by_one)
    fields, fields_typed_one_by_one = finished.fields, finished_typed_one_by_one.fields

    macro_ids = (finished.record.macro_id, finished_typed_one_by_one.record.macro_id)
    assert macro_ids == ("clear-datasets-by-tags-csv", "clear-datasets-by-tags")
    assert project.cleared == ["raw", "tmp"]
    assert status_of(fields, "raw_gold") == STATUS_EXCLUDED
    assert (fields["included_tags"], fields["included_tag_counts"]) == (
        ["Stage:Raw", "tmp"],
        {"Stage:Raw": 2, "tmp": 1},
    )
    assert (fields["excluded_tags"], fields["excluded_tag_counts"]) == (["Stage:Gold"], {"Stage:Gold": 1})
    assert without_run_fields(finished.page.json_recap) == without_run_fields(finished_typed_one_by_one.page.json_recap)
    rows = CSV_MACRO.build_summary_rows(fields)
    rows_typed_one_by_one = MACRO.build_summary_rows(fields_typed_one_by_one)
    assert without_durations(rows) == without_durations(rows_typed_one_by_one)


# The included tag tmp, in the form of each macro.
INCLUDED_TMP = [
    pytest.param(MACRO, {"included_tags": ["tmp"]}, id=MACRO.id),
    pytest.param(CSV_MACRO, {"included_tags_text": "tmp"}, id=CSV_MACRO.id),
]


@pytest.mark.parametrize(
    ("macro", "config"),
    [
        # As a scenario step saved by the form of 2.0.0-beta.
        pytest.param(
            MACRO,
            {"included_tags": ["tmp"], "included_tags_text": "", "excluded_tags_text": " "},
            id="empty tag texts in the Clear Datasets by Tags macro",
        ),
        pytest.param(
            MACRO,
            {"included_tags": ["tmp"], "included_tags_text": None, "excluded_tags_text": None},
            id="no tag texts in the Clear Datasets by Tags macro",
        ),
        pytest.param(
            CSV_MACRO,
            {"included_tags_text": "tmp", "included_tags": [], "excluded_tags": [""]},
            id="empty fields of tags typed one by one in the CSV variant",
        ),
        pytest.param(
            CSV_MACRO,
            {"included_tags_text": "tmp", "included_tags": None, "excluded_tags": None},
            id="no fields of tags typed one by one in the CSV variant",
        ),
    ],
)
def test_an_empty_tag_field_of_the_other_macro_passes(macro: MaintenanceMacro, config: dict[str, Any]) -> None:
    project = FakeProject([make_dataset("tmp", ["tmp"])])

    run(macro, project, {**config, **REAL_RUN})

    assert project.cleared == ["tmp"]


# The "Cat. Tags" lists, gone: see docs/adr/0005-category-tags-are-typed-not-picked-from-a-list.md.


@pytest.mark.parametrize(("macro", "tags"), INCLUDED_TMP)
@pytest.mark.parametrize("value", [[], [""], "", None])
def test_an_empty_cat_tags_parameter_saved_by_an_older_form_passes(
    macro: MaintenanceMacro, tags: dict[str, Any], value: Any
) -> None:
    project = FakeProject([make_dataset("tmp", ["tmp"])])
    config = {**tags, "included_category_tags": value, "excluded_category_tags": value, **REAL_RUN}

    run(macro, project, config)

    assert project.cleared == ["tmp"]


# A refused form: the messages are tested in tests/core/test_tags.py.


@pytest.mark.parametrize("simulate", [True, False])
@pytest.mark.parametrize(
    ("macro", "config", "message"),
    [
        # To clear every dataset except the excluded ones, "All datasets" must be chosen.
        pytest.param(
            MACRO, {"excluded_tags": ["Stage:Gold"]}, "Give at least one included tag", id="excluded tags only"
        ),
        pytest.param(
            CSV_MACRO,
            {"included_tags_text": "tmp", "excluded_tags_text": 'Stage:Raw, "Stage:Gold'},
            "the quote of tag 2 is not closed",
            id="broken tag text",
        ),
        pytest.param(
            CSV_MACRO,
            {"included_tags_text": "tmp, Stage:Gold\u200b", **ALL_DATASETS},
            "tag 2 holds an invisible character",
            id="broken tag text, hidden by All datasets",
        ),
        pytest.param(
            CSV_MACRO,
            {"included_tags_text": "tmp", "excluded_tags_text": ["Stage:Gold"]},
            "excluded_tags_text must be a text",
            id="tag text that is not a text",
        ),
        # Ignoring the excluded tags of the other form would clear the datasets they protect.
        pytest.param(
            MACRO,
            {"excluded_tags_text": "Stage:Gold", **ALL_DATASETS},
            'excluded_tags_text is a field of "Clear Datasets by Tags (CSV)"',
            id="tag text in the Clear Datasets by Tags macro",
        ),
        pytest.param(
            CSV_MACRO,
            {"included_tags_text": "tmp", "excluded_tags": ["Stage:Gold"]},
            'excluded_tags is a field of "Clear Datasets by Tags"',
            id="tags typed one by one in the CSV variant",
        ),
        # Ignoring the excluded category tags of a scenario would clear the datasets they protect.
        pytest.param(
            MACRO,
            {"included_tags": ["tmp"], "included_category_tags": ["Stage:Raw"]},
            "included_category_tags",
            id="included Cat. Tags",
        ),
        pytest.param(
            CSV_MACRO,
            {"excluded_category_tags": ["Stage:Gold"], **ALL_DATASETS},
            "excluded_category_tags",
            id="excluded Cat. Tags",
        ),
    ],
)
def test_a_refused_form_changes_nothing(
    macro: MaintenanceMacro, config: dict[str, Any], message: str, simulate: bool
) -> None:
    project = make_stage_project()

    with pytest.raises(ValueError, match=re.escape(message)):
        run(macro, project, {**config, "simulate": simulate})

    assert project.cleared == []


@pytest.mark.parametrize(
    ("macro", "tags"),
    [
        pytest.param(MACRO, {"excluded_tags": ["Stage:Gold"]}, id="the Clear Datasets by Tags macro"),
        pytest.param(
            CSV_MACRO, {"included_tags_text": 'tmp, "Stage:Gold'}, id="the Clear Datasets by Tags (CSV) macro"
        ),
    ],
)
def test_a_form_whose_tags_and_summary_section_are_both_not_valid_is_refused_for_its_summary_section(
    macro: MaintenanceMacro, tags: dict[str, Any]
) -> None:
    project = make_stage_project()

    # The runner reads the "Summary" section before the work, which reads the tags.
    with pytest.raises(ValueError, match=r"^The summary dataset must belong to this project, not to project OTHER\.$"):
        run(macro, project, {**tags, "recap_dataset": "OTHER.recap", **REAL_RUN})

    assert project.cleared == []


# Tags on no dataset


def test_tags_on_no_dataset_are_named_since_the_summary_dataset_has_no_row_for_them() -> None:
    project = FakeProject([make_dataset("ds", ["a"])])

    fields = run(MACRO, project, {"included_tags": ["a", "typo"], "excluded_tags": ["kep"]}).fields

    assert notices_of(fields) == ["2 tags are on no dataset. Included: typo. Excluded: kep."]


def test_a_category_tag_typed_with_a_typo_protects_nothing_and_is_named() -> None:
    # A simulation shows the typo: see docs/adr/0005-category-tags-are-typed-not-picked-from-a-list.md.
    project = FakeProject([make_dataset("raw", ["Stage:Raw"])])

    fields = run(MACRO, project, {"included_tags": ["Stage:Raw"], "excluded_tags": ["Stage: Raw", "stage:Raw"]}).fields

    assert status_of(fields, "raw") == STATUS_WOULD_BE_CLEARED
    assert notices_of(fields) == ["2 tags are on no dataset. Excluded: Stage: Raw, stage:Raw."]


def test_an_included_tag_on_no_dataset_is_named_when_nothing_is_selected() -> None:
    project = FakeProject([make_dataset("ds", ["a"])])

    fields = run(MACRO, project, {"included_tags": ["tpm"], "excluded_tags": ["kep"], **REAL_RUN}).fields

    assert notices_of(fields) == ["No dataset selected. Included tags on no dataset: tpm."]


def test_no_dataset_with_all_the_included_tags_selects_nothing_with_a_notice() -> None:
    project = FakeProject([make_dataset("one", ["a"]), make_dataset("other", ["b"])])

    fields = run(MACRO, project, {"included_tags": ["a", "b"], "included_match": "ALL"}).fields

    assert notices_of(fields) == ["No dataset selected. No dataset has all the included tags."]


def test_all_datasets_in_an_empty_project_selects_nothing_with_a_notice() -> None:
    fields = run(MACRO, FakeProject([]), {**ALL_DATASETS}).fields

    assert notices_of(fields) == ["No dataset selected. This project has no dataset."]


# Datasets that are never cleared


def test_datasets_shared_by_other_projects_are_never_handled() -> None:
    project = FakeProject(
        [make_dataset("foreign", ["a"], project_key="OTHER"), make_dataset("local", ["a"]), make_dataset("kept", ["k"])]
    )

    fields = run(MACRO, project, {"included_tags": ["a"], "excluded_tags": ["k"], **REAL_RUN}).fields

    assert project.cleared == ["local"]
    assert "foreign" not in [row["name"] for row in fields["datasets"]]
    assert fields["scanned_count"] == 2


def test_external_datasets_are_never_cleared_and_the_reason_names_the_connection() -> None:
    project = FakeProject([make_dataset("external", ["a"], managed=False)])

    fields = run(MACRO, project, {"included_tags": ["a"], **REAL_RUN}).fields

    assert project.cleared == []
    row = row_of(fields, "external")
    assert (row["status"], row["skip_code"]) == (STATUS_SKIPPED, SKIP_EXTERNAL)
    assert row["detail"] == "Is external (connection pg_prod)"


def test_a_dataset_without_the_managed_flag_counts_as_external() -> None:
    dataset = make_dataset("unknown", ["a"])
    del dataset["managed"]
    del dataset["params"]["connection"]
    project = FakeProject([dataset])

    fields = run(MACRO, project, {"included_tags": ["a"], **REAL_RUN}).fields

    assert project.cleared == []
    assert row_of(fields, "unknown")["detail"] == "Is external"  # No connection to name.


def test_the_summary_dataset_is_never_cleared_by_its_own_run() -> None:
    project = FakeProject([make_dataset("recap", []), make_dataset("data", []), make_dataset("kept", ["k"])])

    fields = run(MACRO, project, {"excluded_tags": ["k"], "recap_dataset": "recap", **ALL_DATASETS, **REAL_RUN}).fields

    assert project.cleared == ["data"]
    assert (row_of(fields, "recap")["skip_code"], row_of(fields, "recap")["detail"]) == (
        SKIP_SUMMARY_DATASET,
        "Is the summary dataset",
    )


# Datasets shared with other projects


def test_shared_datasets_are_skipped_when_the_option_is_unchecked() -> None:
    project = FakeProject([make_dataset("shared", ["a"]), make_dataset("local", ["a"])], shared={"shared": ["PROJ_B"]})
    config = {"included_tags": ["a"], "purge_shared": False, **REAL_RUN}

    fields = run(MACRO, project, config).fields

    assert project.cleared == ["local"]
    row = row_of(fields, "shared")
    assert (row["status"], row["skip_code"]) == (STATUS_SKIPPED, SKIP_SHARED)
    assert row["detail"] == 'Is shared with PROJ_B; "Clear shared datasets" is unchecked'
    assert fields["sharing_checked"] is True


@pytest.mark.parametrize("purge_shared", [None, True, "false", 0])
def test_shared_datasets_are_cleared_by_default_with_a_risk_naming_the_projects(purge_shared: Any) -> None:
    project = FakeProject([make_dataset("shared", ["a"])], shared={"shared": ["PROJ_C", "PROJ_B"]})
    config = {"included_tags": ["a"], **REAL_RUN}
    if purge_shared is not None:
        config["purge_shared"] = purge_shared

    fields = run(MACRO, project, config).fields

    assert project.cleared == ["shared"]
    row = row_of(fields, "shared")
    assert (row["is_shared"], row["shared_with"]) == (True, ["PROJ_B", "PROJ_C"])
    assert row["warnings"] == ["Shared with PROJ_B, PROJ_C: the projects using it can break"]


def test_sharing_is_shown_in_a_simulation() -> None:
    project = FakeProject([make_dataset("shared", ["a"])], shared={"shared": ["PROJ_B"]})

    fields = run(MACRO, project, {"included_tags": ["a"], "purge_shared": True}).fields

    assert status_of(fields, "shared") == STATUS_WOULD_BE_CLEARED
    assert row_of(fields, "shared")["warnings"] == ["Shared with PROJ_B: the projects using it can break"]


def test_a_real_run_of_an_editor_that_skips_shared_datasets_stops_since_they_cannot_be_found() -> None:
    project = FakeProject([make_dataset("ds", ["a"])], is_admin=False)

    with pytest.raises(
        RunBlockedError,
        match=(
            r'^Nothing was cleared\. Sharing not checked\. Check "Clear shared datasets", or ask a project '
            r"administrator to run the macro\. DSS said: Action forbidden, you are not admin of this project\.$"
        ),
    ):
        run(MACRO, project, {"included_tags": ["a"], "purge_shared": False, **REAL_RUN})

    assert project.cleared == []


def test_editors_who_check_the_option_clear_and_are_told_sharing_was_not_checked() -> None:
    project = FakeProject([make_dataset("shared", ["a"])], shared={"shared": ["PROJ_B"]}, is_admin=False)

    fields = run(MACRO, project, {"included_tags": ["a"], "purge_shared": True, **REAL_RUN}).fields

    assert project.cleared == ["shared"]
    assert fields["sharing_checked"] is False
    assert row_of(fields, "shared")["is_shared"] is None
    assert row_of(fields, "shared")["warnings"] == ["Sharing not checked: other projects may use it"]
    assert notices_of(fields) == [
        "Sharing not checked. Shared datasets are cleared too. "
        "DSS said: Action forbidden, you are not admin of this project."
    ]


def test_only_the_datasets_to_clear_say_that_the_sharing_was_not_checked() -> None:
    # A skipped or excluded dataset is never cleared: its sharing does not matter.
    datasets = [make_dataset("to_clear", ["a"]), make_dataset("external", ["a"], managed=False)]
    project = FakeProject([*datasets, make_dataset("kept", ["a", "keep"])], is_admin=False)

    fields = run(MACRO, project, {"included_tags": ["a"], "excluded_tags": ["keep"], "purge_shared": True}).fields

    warnings = {row["name"]: row["warnings"] for row in fields["datasets"]}
    assert warnings == {"external": [], "kept": [], "to_clear": ["Sharing not checked: other projects may use it"]}


def test_a_simulation_shows_why_a_real_run_would_stop() -> None:
    project = FakeProject([make_dataset("ds", ["a"])], is_admin=False)

    fields = run(MACRO, project, {"included_tags": ["a"], "purge_shared": False}).fields

    assert str(fields["blockers"][0]).startswith('Sharing not checked. Check "Clear shared datasets"')
    assert status_of(fields, "ds") == STATUS_WOULD_BE_CLEARED


def test_a_long_error_is_cut_in_the_notice_and_whole_in_the_log(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    error = "x" * 500
    project = FakeProject([make_dataset("ds", ["a"])], flow_error=RuntimeError(error))

    fields = run(MACRO, project, {"included_tags": ["a"], "purge_without_recipe": True}).fields

    assert notices_of(fields) == [
        f"Recipes not checked. Datasets with no recipe are cleared too. DSS said: {'x' * 200}..."
    ]
    assert f"Could not read the Flow: {error}" in caplog.messages


# Partitioned datasets


@pytest.mark.parametrize("purge_partitioned", [None, False, "true"])
def test_partitioned_datasets_are_skipped_unless_the_option_is_true(purge_partitioned: Any) -> None:
    project = FakeProject([make_dataset("partitioned", ["a"], partitioned=True)])
    config = {"included_tags": ["a"], **REAL_RUN}
    if purge_partitioned is not None:
        config["purge_partitioned"] = purge_partitioned

    fields = run(MACRO, project, config).fields

    assert project.cleared == []
    row = row_of(fields, "partitioned")
    assert row["skip_code"] == SKIP_PARTITIONED
    assert row["detail"] == 'Is partitioned by day, country; "Clear partitioned datasets" is unchecked'


def test_checked_partitioned_datasets_are_cleared_with_a_risk() -> None:
    project = FakeProject([make_dataset("partitioned", ["a"], partitioned=True)])

    fields = run(MACRO, project, {"included_tags": ["a"], "purge_partitioned": True, **REAL_RUN}).fields

    assert project.cleared == ["partitioned"]
    assert row_of(fields, "partitioned")["warnings"] == ["All partitions are cleared (partitioned by day, country)"]


# Datasets no recipe builds


def test_datasets_no_recipe_builds_are_skipped_by_default() -> None:
    project = FakeProject([make_dataset("source", ["a"]), make_dataset("built", ["a"])], without_recipe=["source"])

    fields = run(MACRO, project, {"included_tags": ["a"], **REAL_RUN}).fields

    assert project.cleared == ["built"]
    row = row_of(fields, "source")
    assert row["skip_code"] == SKIP_WITHOUT_RECIPE
    assert row["detail"] == 'Has no recipe; "Clear datasets with no recipe" is unchecked'
    assert row_of(fields, "built")["built_by_recipe"] is True


def test_checked_datasets_no_recipe_builds_are_cleared_with_a_risk() -> None:
    project = FakeProject([make_dataset("source", ["a"]), make_dataset("built", ["a"])], without_recipe=["source"])

    fields = run(MACRO, project, {"included_tags": ["a"], "purge_without_recipe": True, **REAL_RUN}).fields

    assert project.cleared == ["built", "source"]
    assert row_of(fields, "source")["warnings"] == ["No recipe builds it: its data cannot be rebuilt"]
    assert row_of(fields, "source")["built_by_recipe"] is False


def test_an_unreadable_flow_stops_a_real_run_by_default() -> None:
    project = FakeProject([make_dataset("ds", ["a"])], flow_error=RuntimeError("timeout"))

    with pytest.raises(
        RunBlockedError,
        match=(
            r'^Nothing was cleared\. Recipes not checked\. Check "Clear datasets with no recipe", or run the macro '
            r"again\. DSS said: timeout\.$"
        ),
    ):
        run(MACRO, project, {"included_tags": ["a"], **REAL_RUN})

    assert project.cleared == []


def test_an_unreadable_flow_is_a_notice_when_the_option_is_checked() -> None:
    project = FakeProject([make_dataset("ds", ["a"])], flow_error=RuntimeError("timeout"))

    fields = run(MACRO, project, {"included_tags": ["a"], "purge_without_recipe": True, **REAL_RUN}).fields

    assert project.cleared == ["ds"]
    assert fields["recipes_checked"] is False
    assert notices_of(fields) == ["Recipes not checked. Datasets with no recipe are cleared too. DSS said: timeout."]


# Excluded tags


def test_an_excluded_tag_on_no_dataset_does_not_stop_the_run_and_is_named() -> None:
    # On purpose, even with "All datasets": see docs/adr/0002-an-excluded-tag-on-no-dataset-is-only-a-notice.md.
    project = FakeProject([make_dataset("gold", ["Stage:Gold"]), make_dataset("other", [])])

    fields = run(MACRO, project, {"excluded_tags": ["NoInList", "Stage:Gold"], **ALL_DATASETS, **REAL_RUN}).fields

    assert project.cleared == ["other"]
    assert fields["excluded_tag_counts"] == {"NoInList": 0, "Stage:Gold": 1}
    assert fields["blockers"] == []
    assert notices_of(fields) == ["1 tag is on no dataset. Excluded: NoInList."]


def test_an_excluded_tag_counts_every_dataset_carrying_it_not_only_the_selected_ones() -> None:
    project = FakeProject([make_dataset("tmp", ["tmp"]), make_dataset("keep_only", ["keep"])])

    fields = run(MACRO, project, {"included_tags": ["tmp"], "excluded_tags": ["keep"], **REAL_RUN}).fields

    assert fields["blockers"] == []
    assert project.cleared == ["tmp"]


# Simulation


@pytest.mark.parametrize("simulate", [True, None, "false", 0])
def test_only_an_explicit_false_clears_data(simulate: Any) -> None:
    project = FakeProject([make_dataset("ds", ["a"])])

    fields = run(MACRO, project, {"included_tags": ["a"], "simulate": simulate}).fields

    assert project.cleared == []
    assert status_of(fields, "ds") == STATUS_WOULD_BE_CLEARED
    assert row_of(fields, "ds")["duration"] is None


def test_simulation_is_the_default_and_still_reports_skipped_datasets() -> None:
    project = FakeProject([make_dataset("ds", ["a"]), make_dataset("external", ["a"], managed=False)])

    fields = run(MACRO, project, {"included_tags": ["a"]}).fields

    assert project.cleared == []
    assert fields["simulate"] is True
    assert status_of(fields, "ds") == STATUS_WOULD_BE_CLEARED
    assert status_of(fields, "external") == STATUS_SKIPPED


@pytest.mark.parametrize(("simulate", "final_status"), [(True, STATUS_WOULD_BE_CLEARED), (False, STATUS_CLEARED)])
def test_the_log_gives_each_decision_in_the_same_words_in_both_modes(
    caplog: pytest.LogCaptureFixture, simulate: bool, final_status: str
) -> None:
    caplog.set_level(logging.INFO)
    project = FakeProject([make_dataset("ds", ["a"]), make_dataset("external", ["a"], managed=False)])

    fields = run(MACRO, project, {"included_tags": ["a"], "simulate": simulate}).fields

    # The decisions come before any clear: a real run never logs "Cleared (Simulate)".
    decisions = [message for message in caplog.messages if message.startswith("Decision for ")]
    assert decisions == [
        "Decision for ds: To clear - Has included tags",
        "Decision for external: Skipped - Is external (connection pg_prod)",
    ]
    assert status_of(fields, "ds") == final_status


def test_the_log_gives_the_risks_of_a_dataset_to_clear(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    project = FakeProject([make_dataset("ds", ["a"], partitioned=True)], without_recipe=["ds"])

    run(MACRO, project, {"included_tags": ["a"], "purge_partitioned": True, "purge_without_recipe": True})

    assert (
        "Decision for ds: To clear - Has included tags"
        " - risk: All partitions are cleared (partitioned by day, country)"
        " - risk: No recipe builds it: its data cannot be rebuilt"
    ) in caplog.messages


@pytest.mark.parametrize(
    ("config", "expected"),
    [
        ({"included_tags": ["a"]}, "Included tags (ANY): ['a'] | excluded tags (ANY): none"),
        ({"excluded_tags": ["k"], **ALL_DATASETS}, "All datasets | excluded tags (ANY): ['k']"),
    ],
)
def test_the_log_gives_the_selection(caplog: pytest.LogCaptureFixture, config: dict[str, Any], expected: str) -> None:
    caplog.set_level(logging.INFO)

    run(MACRO, FakeProject([]), config)

    assert expected in caplog.messages


def test_the_log_gives_the_options_of_the_form_after_the_summary_options(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    run(MACRO, FakeProject([]), {"included_tags": ["a"], "purge_shared": False, "recap_dataset": "recap"})

    option_lines = [message for message in caplog.messages if message.startswith(("Summary options: ", "Options: "))]
    assert option_lines == [
        "Summary options: {'recap_to_dataset': True, 'recap_dataset': 'recap', 'recap_append': True, "
        "'on_recap_error': 'CONTINUE'}",
        "Options: {'simulate': True, 'purge_shared': False, 'purge_partitioned': False, 'purge_without_recipe': False, "
        "'on_error': 'FAIL'}",
    ]


# Clearing and reporting


def test_a_failure_does_not_stop_the_following_datasets() -> None:
    project = FakeProject(
        [make_dataset(name, ["a"]) for name in ("d1", "d2", "d3", "d4")],
        clear_answers={"d2": RuntimeError("boom")},
    )
    progress: list[int] = []

    fields = run(MACRO, project, {"included_tags": ["a"], **REAL_RUN}, progress_callback=progress.append).fields

    assert project.cleared == ["d1", "d2", "d3", "d4"]
    assert status_of(fields, "d2") == STATUS_FAILED
    assert row_of(fields, "d2")["detail"] == "RuntimeError: boom"
    assert status_of(fields, "d3") == STATUS_CLEARED
    assert progress == [25, 50, 75, 100]
    for row in fields["datasets"]:
        assert row["duration"] >= 0


def test_a_failure_reported_in_the_response_counts_as_failed() -> None:
    failed_clear = {
        "fatal": True,
        "error": True,
        "success": False,
        "messages": [{"severity": "ERROR", "details": "Unable to clear data", "message": "Failed to drop data"}],
    }
    project = FakeProject([make_dataset("ds", ["a"])], clear_answers={"ds": failed_clear})

    fields = run(MACRO, project, {"included_tags": ["a"], **REAL_RUN}).fields

    assert status_of(fields, "ds") == STATUS_FAILED
    assert row_of(fields, "ds")["detail"] == "ERROR: Unable to clear data"


@pytest.mark.parametrize("flag", ["error", "fatal"])
def test_either_error_flag_counts_as_failed(flag: str) -> None:
    project = FakeProject([make_dataset("ds", ["a"])], clear_answers={"ds": {flag: True, "messages": []}})

    fields = run(MACRO, project, {"included_tags": ["a"], **REAL_RUN}).fields

    assert status_of(fields, "ds") == STATUS_FAILED
    assert row_of(fields, "ds")["detail"] == "DSS reported an error without any message."


def test_success_false_without_error_is_cleared_and_keeps_the_warnings_of_dss() -> None:
    answer = {"success": False, "messages": [{"severity": "WARNING", "message": "Table was already empty"}]}
    project = FakeProject([make_dataset("ds", ["a"])], clear_answers={"ds": answer})

    fields = run(MACRO, project, {"included_tags": ["a"], **REAL_RUN}).fields

    assert status_of(fields, "ds") == STATUS_CLEARED
    assert row_of(fields, "ds")["detail"] == "WARNING: Table was already empty"


@pytest.mark.parametrize("answer", [None, "done", ["a"], {"messages": ["not a message"]}])
def test_an_unexpected_answer_is_a_failure_and_the_run_goes_on(answer: Any) -> None:
    project = FakeProject([make_dataset("d1", ["a"]), make_dataset("d2", ["a"])], clear_answers={"d1": answer})

    fields = run(MACRO, project, {"included_tags": ["a"], **REAL_RUN}).fields

    assert status_of(fields, "d1") == STATUS_FAILED
    assert row_of(fields, "d1")["detail"].startswith("DSS answered in an unexpected way, check the dataset")
    assert status_of(fields, "d2") == STATUS_CLEARED


def test_no_selected_dataset_still_completes_the_progress() -> None:
    progress: list[int] = []
    project = FakeProject([make_dataset("ds", ["other"])])

    fields = run(MACRO, project, {"included_tags": ["a"], **REAL_RUN}, progress_callback=progress.append).fields

    assert fields["datasets"] == []
    assert progress == [100]


def test_the_run_says_which_macro_ran_and_how_the_lists_match() -> None:
    record, fields, _ = run(MACRO, FakeProject([]), {"excluded_tags": ["k"], **ALL_DATASETS})

    assert (record.macro_id, record.macro_label) == ("clear-datasets-by-tags", "Clear Datasets by Tags")
    assert (fields["included_scope"], fields["included_match"], fields["excluded_match"]) == (
        "ALL_DATASETS",
        "ANY",
        "ANY",
    )


# The detail of selected and excluded datasets


@pytest.mark.parametrize(
    ("config", "expected"),
    [
        ({"included_tags": ["a"], "excluded_tags": ["k"]}, {"in": "Has included tags", "both": "Has excluded tags"}),
        (
            {"included_tags": ["a"], "included_match": "ALL", "excluded_tags": ["k"], "excluded_match": "ALL"},
            {"in": "Has all included tags", "both": "Has all excluded tags"},
        ),
        ({"excluded_tags": ["k"], **ALL_DATASETS}, {"in": "", "both": "Has excluded tags"}),
    ],
)
def test_the_detail_says_why_a_dataset_is_selected_or_excluded(
    config: dict[str, Any], expected: dict[str, str]
) -> None:
    project = FakeProject([make_dataset("in", ["a"]), make_dataset("both", ["a", "k"])])

    fields = run(MACRO, project, config).fields

    assert {row["name"]: row["detail"] for row in fields["datasets"]} == expected


def test_after_a_clear_the_detail_keeps_the_reason_unless_dss_says_more() -> None:
    answer = {"messages": [{"severity": "WARNING", "message": "Table was already empty"}]}
    project = FakeProject(
        [make_dataset("quiet", ["a"]), make_dataset("talkative", ["a"])], clear_answers={"talkative": answer}
    )

    fields = run(MACRO, project, {"included_tags": ["a"], **REAL_RUN}).fields

    assert row_of(fields, "quiet")["detail"] == "Has included tags"
    assert row_of(fields, "talkative")["detail"] == "WARNING: Table was already empty"


# Stopping at the first error


def test_raise_exception_stops_the_clearing_at_the_first_failure() -> None:
    project = FakeProject(
        [make_dataset(name, ["a"]) for name in ("d1", "d2", "d3", "d4")],
        clear_answers={"d2": RuntimeError("boom")},
    )

    progress: list[int] = []
    config = {"included_tags": ["a"], "on_error": "STOP", **REAL_RUN}

    fields = run(MACRO, project, config, progress_callback=progress.append).fields

    assert project.cleared == ["d1", "d2"]
    assert [status_of(fields, name) for name in ("d1", "d2", "d3", "d4")] == [
        STATUS_CLEARED,
        STATUS_FAILED,
        STATUS_SKIPPED,
        STATUS_SKIPPED,
    ]
    assert (row_of(fields, "d3")["skip_code"], row_of(fields, "d3")["detail"]) == (
        SKIP_STOPPED,
        "Not tried: the run stopped",
    )
    assert progress == [25, 50, 75, 100]


def test_the_log_says_why_the_clearing_stops(caplog: pytest.LogCaptureFixture) -> None:
    project = FakeProject([make_dataset("d1", ["a"])], clear_answers={"d1": RuntimeError("boom")})

    run(MACRO, project, {"included_tags": ["a"], "on_error": "STOP", **REAL_RUN})

    assert 'The run stops at the first error, as "If an error occurs" asks' in caplog.messages


@pytest.mark.parametrize("on_error", ["CONTINUE", "FAIL"])
def test_the_other_choices_try_every_dataset(on_error: str) -> None:
    project = FakeProject(
        [make_dataset(name, ["a"]) for name in ("d1", "d2", "d3")], clear_answers={"d1": RuntimeError("boom")}
    )

    run(MACRO, project, {"included_tags": ["a"], "on_error": on_error, **REAL_RUN})

    assert project.cleared == ["d1", "d2", "d3"]


def test_no_sharing_risk_when_the_sharing_was_read() -> None:
    project = FakeProject([make_dataset("local", ["a"])])

    fields = run(MACRO, project, {"included_tags": ["a"]}).fields

    assert row_of(fields, "local")["warnings"] == []
