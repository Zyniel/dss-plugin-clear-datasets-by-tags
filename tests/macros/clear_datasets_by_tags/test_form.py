"""Tests of the forms of the macro and of its variant: their parameters agree with the code, their form intros.

The form intro of each form, its long-description.md, says how to write the tags once, at the top of the form. The
descriptions of the tag rules and of "If an error occurs" are one sentence.
"""

import pytest

from core.tags import (
    INCLUDE_ALL_DATASETS,
    INCLUDE_CHOICES,
    INCLUDE_LABEL,
    INCLUDE_TAGS,
    MATCH_ANY,
    MATCH_CHOICES,
    TAG_TEXTS,
    TAGS_ONE_BY_ONE,
)
from macros.clear_datasets_by_tags import CSV_MACRO, MACRO
from macros.clear_datasets_by_tags.clearing import OPTION_DEFAULTS, OPTION_LABELS
from macros.clear_datasets_by_tags.macro import ClearDatasetsByTagsMacro
from support.forms import FORM_INTRO_FOLDERS, find_form_intro_parts, named_params, read_form, read_form_intro

MACROS = pytest.mark.parametrize("macro", [MACRO, CSV_MACRO], ids=lambda macro: macro.id)
# The parameters of the forms after the tags, top to bottom.
OPTION_PARAMS = ["simulate", "purge_shared", "purge_partitioned", "purge_without_recipe"]
COMMON_PARAMS = ["on_error", "recap_to_dataset", "recap_dataset", "recap_append", "on_recap_error"]
# The first line of each form intro: the first sentence of the tile text, then "Simulate first."
FORM_INTRO_START = (
    "Clears the data of the datasets with the included tags, or of all datasets, except the excluded ones. "
    "**Simulate first.**"
)
# How the form intros say to write the tags.
HOW_TO_WRITE_A_CATEGORY_TAG = "A category tag is written `<category>:<value>`, such as `Stage:Raw`."
HOW_TO_TYPE_THE_TAGS = "**Tags:** type each tag, then press Enter."
HOW_TO_WRITE_A_TAG_TEXT = (
    "**Tags:** separated by commas or line breaks, such as a pasted column. "
    'Put a tag that holds a comma between double quotes: `"a,b"`.'
)
# The title of the fold of each form intro, which holds the longer rules and the guide link.
FOLD_TITLE = "How the macro chooses"
# What a field description never says: how to write the tags, which the form intro says once.
HOW_TO_WRITE_THE_TAGS_WORDS = ["<category>", "comma", "line break", "quote", "Enter"]


def included_tag_params_of(macro: ClearDatasetsByTagsMacro) -> list[str]:
    """Return the parameters of the included tags of the form of a macro, top to bottom."""
    return [macro.tag_form.fields.included.name, "included_match"]


@MACROS
def test_the_parameters_in_their_order(macro: ClearDatasetsByTagsMacro) -> None:
    form = read_form(macro.id)
    excluded_tag_params = [macro.tag_form.fields.excluded.name, "excluded_match"]
    tag_params = ["included_scope", *included_tag_params_of(macro), *excluded_tag_params]

    assert list(named_params(form)) == tag_params + OPTION_PARAMS + COMMON_PARAMS
    assert form["params"][0]["name"] == "included_scope"  # "Include" and the tags come first, in no section.
    assert form["permissions"] == ["WRITE_CONF"]


def test_the_macro_gives_its_tags_one_by_one_and_its_variant_as_tag_texts() -> None:
    assert (MACRO.tag_form.fields, CSV_MACRO.tag_form.fields) == (TAGS_ONE_BY_ONE, TAG_TEXTS)
    assert (MACRO.tag_form.other_macro_label, CSV_MACRO.tag_form.other_macro_label) == (CSV_MACRO.label, MACRO.label)


@MACROS
def test_the_form_tags_have_the_type_and_the_labels_of_the_code(macro: ClearDatasetsByTagsMacro) -> None:
    # The refusals name the fields by the labels of the code.
    params = named_params(read_form(macro.id))

    for field in macro.tag_form.fields:
        param = params[field.name]
        assert (param["type"], param["label"]) == ("TEXTAREA" if field.is_text else "STRINGS", field.label)


def test_each_field_of_tags_typed_one_by_one_starts_from_its_own_empty_list() -> None:
    # A DSS form once sent a tag picked in one field in both: each field gets its own default.
    params = named_params(read_form(MACRO.id))

    for field in TAGS_ONE_BY_ONE:
        assert params[field.name]["defaultValue"] == [], field.name


@MACROS
def test_the_form_starts_with_its_own_form_intro_that_says_to_simulate_first(macro: ClearDatasetsByTagsMacro) -> None:
    assert macro.id in FORM_INTRO_FOLDERS
    assert read_form_intro(macro.id).splitlines()[0] == FORM_INTRO_START


def test_the_form_intro_says_to_press_enter_after_each_tag_and_how_to_write_a_category_tag() -> None:
    assert f"{HOW_TO_TYPE_THE_TAGS} {HOW_TO_WRITE_A_CATEGORY_TAG}" in read_form_intro(MACRO.id).splitlines()


def test_the_form_intro_of_the_tag_texts_says_how_to_separate_and_quote_the_tags_and_write_a_category_tag() -> None:
    assert f"{HOW_TO_WRITE_A_TAG_TEXT} {HOW_TO_WRITE_A_CATEGORY_TAG}" in read_form_intro(CSV_MACRO.id).splitlines()


@MACROS
def test_the_form_intro_has_one_fold_how_the_macro_chooses(macro: ClearDatasetsByTagsMacro) -> None:
    # Written as the README refresh reads it, which checks that DSS shows this fold closed.
    assert find_form_intro_parts(read_form_intro(macro.id)).fold_titles == [FOLD_TITLE]


def test_the_form_intros_differ_only_in_how_to_give_the_tags() -> None:
    # The same fold, "How the macro chooses", with the same link to the user guide, which covers the variant.
    lines, csv_lines = (read_form_intro(macro.id).splitlines() for macro in (MACRO, CSV_MACRO))

    assert len(lines) == len(csv_lines)
    assert [line for line, csv_line in zip(lines, csv_lines) if line != csv_line] == [
        f"{HOW_TO_TYPE_THE_TAGS} {HOW_TO_WRITE_A_CATEGORY_TAG}"
    ]


@MACROS
def test_the_tag_rules_and_the_run_option_have_one_sentence_descriptions(macro: ClearDatasetsByTagsMacro) -> None:
    params = named_params(read_form(macro.id))
    fields = macro.tag_form.fields
    names = ["included_scope", fields.included.name, fields.excluded.name, "on_error"]

    assert {name: params[name]["description"] for name in names} == {
        "included_scope": "The excluded tags still apply.",
        fields.included.name: "Tags of the datasets to clear.",
        fields.excluded.name: "Datasets with these tags are never cleared.",
        "on_error": '"Raise exception" stops at the first failed clear.',
    }


@MACROS
def test_no_field_description_says_how_to_write_the_tags(macro: ClearDatasetsByTagsMacro) -> None:
    # The form intro says them once, at the top of the form.
    descriptions = [param.get("description", "") for param in read_form(macro.id)["params"]]

    assert [text for text in descriptions if any(word in text for word in HOW_TO_WRITE_THE_TAGS_WORDS)] == []


@MACROS
def test_each_match_list_has_the_choices_of_the_code(macro: ClearDatasetsByTagsMacro) -> None:
    # "Any" and "All", as the user guide and the recap say them: the label of the list names the tags.
    params = named_params(read_form(macro.id))

    for name in ["included_match", "excluded_match"]:
        expected = [{"value": value, "label": label} for value, label in MATCH_CHOICES.items()]
        assert params[name]["selectChoices"] == expected, name
        assert params[name]["defaultValue"] == MATCH_ANY, name


@MACROS
def test_option_defaults_and_labels_match_the_code(macro: ClearDatasetsByTagsMacro) -> None:
    params = named_params(read_form(macro.id))

    for option, default in OPTION_DEFAULTS.items():
        assert params[option]["defaultValue"] is default, option
    for option, label in OPTION_LABELS.items():
        assert params[option]["label"] == label, option


@MACROS
def test_include_has_the_choices_of_the_code_and_hides_the_included_tags(macro: ClearDatasetsByTagsMacro) -> None:
    params = named_params(read_form(macro.id))
    scope = params["included_scope"]

    assert (scope["type"], scope["label"], scope["defaultValue"], scope["mandatory"]) == (
        "SELECT",
        INCLUDE_LABEL,
        INCLUDE_TAGS,
        True,
    )
    assert scope["selectChoices"] == [{"value": value, "label": label} for value, label in INCLUDE_CHOICES.items()]
    # "!=": a form without the value, such as one DSS remembered before "Include" existed, still shows the tags.
    for name in included_tag_params_of(macro):
        assert params[name]["visibilityCondition"] == f"model.included_scope != '{INCLUDE_ALL_DATASETS}'", name
