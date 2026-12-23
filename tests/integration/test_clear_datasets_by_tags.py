"""The Clear Datasets by Tags macro and its variant on a real DSS, as a DSS administrator.

Rows 9, 10, 11, 28 and 31 of docs/dev/verification.md.
"""

import re
from typing import Any

import pytest

from integration.dss import (
    CLEAR,
    CLEAR_CSV,
    ROW_COUNT,
    add_built_dataset,
    add_uploaded_dataset,
    count_rows,
    dss_error,
    row_of,
    run_macro,
)


def test_a_simulation_clears_nothing(scratch_project: Any, connection: str) -> None:
    add_built_dataset(scratch_project, "sales", ["tmp"], connection)

    recap = run_macro(scratch_project, CLEAR, {"included_tags": ["tmp"]})

    assert recap["simulate"] is True
    assert row_of(recap, "sales")["status"] == "WOULD_BE_CLEARED"
    assert count_rows(scratch_project, "sales") == ROW_COUNT


def test_a_real_run_clears_only_the_selected_datasets(scratch_project: Any, connection: str) -> None:
    add_built_dataset(scratch_project, "sales", ["tmp"], connection)
    add_built_dataset(scratch_project, "gold", ["keep"], connection)

    recap = run_macro(scratch_project, CLEAR, {"included_tags": ["tmp"], "simulate": False})

    assert recap["outcome"] == "SUCCESS"
    # The source datasets of the recipes have no tag: only "sales" is selected.
    assert [row["name"] for row in recap["datasets"]] == ["sales"]
    assert row_of(recap, "sales")["status"] == "CLEARED"
    assert count_rows(scratch_project, "sales") == 0
    assert count_rows(scratch_project, "gold") == ROW_COUNT


def test_an_uploaded_dataset_is_never_cleared(scratch_project: Any) -> None:
    add_uploaded_dataset(scratch_project, "upload", ["tmp"])

    config = {"included_tags": ["tmp"], "simulate": False, "purge_without_recipe": True}
    recap = run_macro(scratch_project, CLEAR, config)

    # DSS lists an uploaded dataset as not managed: the macro takes it as external.
    row = row_of(recap, "upload")
    assert (row["status"], row["skip_code"]) == ("SKIPPED", "EXTERNAL")
    assert count_rows(scratch_project, "upload") == ROW_COUNT


def test_all_datasets_without_excluded_tags_clears_every_managed_dataset(scratch_project: Any, connection: str) -> None:
    add_built_dataset(scratch_project, "sales", [], connection)

    recap = run_macro(scratch_project, CLEAR, {"included_scope": "ALL_DATASETS", "simulate": False})

    assert (recap["outcome"], recap["included_scope"]) == ("SUCCESS", "ALL_DATASETS")
    assert row_of(recap, "sales")["status"] == "CLEARED"
    # The uploaded source of the recipe is selected too, and skipped: DSS lists it as not managed.
    source = row_of(recap, "sales_source")
    assert (source["status"], source["skip_code"]) == ("SKIPPED", "EXTERNAL")
    assert count_rows(scratch_project, "sales") == 0
    assert count_rows(scratch_project, "sales_source") == ROW_COUNT


def test_all_datasets_keeps_the_excluded_datasets(scratch_project: Any, connection: str) -> None:
    add_built_dataset(scratch_project, "sales", ["tmp"], connection)
    add_built_dataset(scratch_project, "gold", ["keep"], connection)

    config = {"included_scope": "ALL_DATASETS", "excluded_tags": ["keep"], "simulate": False}
    recap = run_macro(scratch_project, CLEAR, config)

    assert row_of(recap, "sales")["status"] == "CLEARED"
    assert row_of(recap, "gold")["status"] == "EXCLUDED"
    assert count_rows(scratch_project, "sales") == 0
    assert count_rows(scratch_project, "gold") == ROW_COUNT


def test_only_excluded_tags_are_refused(scratch_project: Any, connection: str) -> None:
    add_built_dataset(scratch_project, "sales", [], connection)

    with pytest.raises(dss_error(), match='Give at least one included tag, or choose "All datasets" in "Include"'):
        run_macro(scratch_project, CLEAR, {"excluded_tags": ["keep"], "simulate": False})

    assert count_rows(scratch_project, "sales") == ROW_COUNT


# The "Cat. Tags" lists, gone: see docs/adr/0005-category-tags-are-typed-not-picked-from-a-list.md.


def test_a_category_tag_typed_in_the_form_tags_selects_and_excludes(scratch_project: Any, connection: str) -> None:
    add_built_dataset(scratch_project, "raw", ["Stage:Raw"], connection)
    add_built_dataset(scratch_project, "kept", ["Stage:Raw", "Stage:Keep"], connection)

    # The empty "Cat. Tags" lists, as a scenario step saved by 1.0.3, pass.
    config = {
        "included_tags": ["Stage:Raw"],
        "included_category_tags": [],
        "excluded_tags": ["Stage:Keep"],
        "excluded_category_tags": [],
        "simulate": False,
    }
    recap = run_macro(scratch_project, CLEAR, config)

    assert recap["outcome"] == "SUCCESS"
    assert row_of(recap, "raw")["status"] == "CLEARED"
    assert row_of(recap, "kept")["status"] == "EXCLUDED"
    assert count_rows(scratch_project, "raw") == 0
    assert count_rows(scratch_project, "kept") == ROW_COUNT


def test_a_cat_tags_parameter_with_a_tag_is_refused(scratch_project: Any, connection: str) -> None:
    add_built_dataset(scratch_project, "gold", ["Stage:Gold"], connection)

    config = {"included_scope": "ALL_DATASETS", "excluded_category_tags": ["Stage:Gold"], "simulate": False}
    message = 'excluded_category_tags ("Excluded Cat. Tags") is gone. Move its tags into "Excluded Tags": Stage:Gold.'
    with pytest.raises(dss_error(), match=re.escape(message)):
        run_macro(scratch_project, CLEAR, config)

    assert count_rows(scratch_project, "gold") == ROW_COUNT


# The tag texts of the Clear Datasets by Tags (CSV) macro: see
# docs/adr/0007-a-macro-package-holds-a-macro-and-its-variants.md
# and docs/adr/0006-tag-text-follows-csv-and-refuses-what-a-recap-cannot-show.md.


def test_tag_texts_select_and_exclude_datasets(scratch_project: Any, connection: str) -> None:
    add_built_dataset(scratch_project, "raw", ["Stage:Raw"], connection)
    add_built_dataset(scratch_project, "old", ["tmp, old"], connection)  # A tag that holds a comma.
    add_built_dataset(scratch_project, "kept", ["Stage:Raw", "keep"], connection)
    add_built_dataset(scratch_project, "other", ["other"], connection)

    config = {"included_tags_text": 'Stage:Raw\n"tmp, old"', "excluded_tags_text": "keep", "simulate": False}
    recap = run_macro(scratch_project, CLEAR_CSV, config)

    assert (recap["outcome"], recap["macro"]) == ("SUCCESS", "clear-datasets-by-tags-csv")
    assert (recap["included_tags"], recap["excluded_tags"]) == (["Stage:Raw", "tmp, old"], ["keep"])
    assert {row["name"]: row["status"] for row in recap["datasets"]} == {
        "raw": "CLEARED",
        "old": "CLEARED",
        "kept": "EXCLUDED",
    }
    assert [count_rows(scratch_project, name) for name in ["raw", "old", "kept", "other"]] == [
        0,
        0,
        ROW_COUNT,
        ROW_COUNT,
    ]


def test_a_broken_tag_text_is_refused(scratch_project: Any, connection: str) -> None:
    add_built_dataset(scratch_project, "gold", ["Stage:Gold"], connection)

    config = {"included_scope": "ALL_DATASETS", "excluded_tags_text": '"Stage:Gold', "simulate": False}
    message = '"Excluded Tags": the quote of tag 1 is not closed.'
    with pytest.raises(dss_error(), match=re.escape(message)):
        run_macro(scratch_project, CLEAR_CSV, config)

    assert count_rows(scratch_project, "gold") == ROW_COUNT


@pytest.mark.parametrize(
    ("macro", "tags", "message"),
    [
        pytest.param(
            CLEAR,
            {"excluded_tags_text": "Stage:Gold"},
            'excluded_tags_text is a field of "Clear Datasets by Tags (CSV)".',
            id="a tag text sent to the Clear Datasets by Tags macro, as a call of 2.0.0-beta does",
        ),
        pytest.param(
            CLEAR_CSV,
            {"excluded_tags": ["Stage:Gold"]},
            'excluded_tags is a field of "Clear Datasets by Tags".',
            id="a list sent to the Clear Datasets by Tags (CSV) macro",
        ),
    ],
)
def test_the_tags_of_the_other_macro_are_refused(
    scratch_project: Any, connection: str, macro: str, tags: dict[str, Any], message: str
) -> None:
    # Ignoring them would clear the dataset that their excluded tag protects.
    add_built_dataset(scratch_project, "gold", ["Stage:Gold"], connection)

    with pytest.raises(dss_error(), match=re.escape(message)):
        run_macro(scratch_project, macro, {**tags, "included_scope": "ALL_DATASETS", "simulate": False})

    assert count_rows(scratch_project, "gold") == ROW_COUNT
