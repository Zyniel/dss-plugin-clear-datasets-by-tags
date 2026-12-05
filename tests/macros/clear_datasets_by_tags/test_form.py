"""Tests of the macro form, runnable.json: its parameters agree with the code."""

from core.tags import (
    EXCLUDED_TAGS_LABEL,
    INCLUDE_ALL_DATASETS,
    INCLUDE_CHOICES,
    INCLUDE_LABEL,
    INCLUDE_TAGS,
    INCLUDED_TAGS_LABEL,
    MATCH_ANY,
    MATCH_CHOICES,
    TAG_TEXTS,
)
from macros.clear_datasets_by_tags import MACRO
from macros.clear_datasets_by_tags.clearing import OPTION_DEFAULTS, OPTION_LABELS
from support.forms import named_params, read_form

# The parameters of the form, top to bottom.
INCLUDED_TAG_PARAMS = ["included_tags", "included_tags_text", "included_match"]
TAG_PARAMS = ["included_scope", *INCLUDED_TAG_PARAMS, "excluded_tags", "excluded_tags_text", "excluded_match"]
OPTION_PARAMS = ["simulate", "purge_shared", "purge_partitioned", "purge_without_recipe"]
COMMON_PARAMS = ["on_error", "recap_to_dataset", "recap_dataset", "recap_append", "on_recap_error"]


def test_the_parameters_in_their_order() -> None:
    form = read_form(MACRO.id)

    assert list(named_params(form)) == TAG_PARAMS + OPTION_PARAMS + COMMON_PARAMS
    assert form["params"][0]["name"] == "included_scope"  # "Include" and the tags come first, in no section.
    assert form["permissions"] == ["WRITE_CONF"]


def test_each_field_of_tags_typed_one_by_one_starts_from_its_own_empty_list() -> None:
    # A DSS form once sent a tag picked in one field in both: each field gets its own default.
    params = named_params(read_form(MACRO.id))

    for name in ["included_tags", "excluded_tags"]:
        assert (params[name]["type"], params[name]["defaultValue"]) == ("STRINGS", [])


def test_the_form_tags_have_the_labels_of_the_code() -> None:
    # The refusal of a "Cat. Tags" parameter names the field that takes its tags, by the label of the code.
    params = named_params(read_form(MACRO.id))

    assert params["included_tags"]["label"] == INCLUDED_TAGS_LABEL
    assert params["excluded_tags"]["label"] == EXCLUDED_TAGS_LABEL


def test_the_form_tags_say_how_to_write_a_category_tag() -> None:
    params = named_params(read_form(MACRO.id))
    category_tag_hint = "A category tag is written <category>:<value>, such as Stage:Raw."

    assert params["included_tags"]["description"] == f"Tags of the datasets to clear. {category_tag_hint}"
    assert params["excluded_tags"]["description"] == f"Datasets with these tags are never cleared. {category_tag_hint}"


def test_each_tag_text_is_a_text_area_with_the_label_of_the_code_and_the_visibility_of_its_list() -> None:
    # The refusal of a broken tag text names it by the label of the code.
    params = named_params(read_form(MACRO.id))
    description = 'Separated by commas. Put a tag that holds a comma between double quotes: "a,b".'

    for list_name, tag_text in TAG_TEXTS.items():
        param = params[tag_text.name]
        assert (param["type"], param["label"], param["description"]) == ("TEXTAREA", tag_text.label, description)
        assert param.get("visibilityCondition") == params[list_name].get("visibilityCondition"), list_name


def test_each_match_list_has_the_choices_of_the_code() -> None:
    # "Any" and "All", as the user guide and the recap say them: the label of the list names the tags.
    params = named_params(read_form(MACRO.id))

    for name in ["included_match", "excluded_match"]:
        expected = [{"value": value, "label": label} for value, label in MATCH_CHOICES.items()]
        assert params[name]["selectChoices"] == expected, name
        assert params[name]["defaultValue"] == MATCH_ANY, name


def test_option_defaults_and_labels_match_the_code() -> None:
    params = named_params(read_form(MACRO.id))

    for option, default in OPTION_DEFAULTS.items():
        assert params[option]["defaultValue"] is default, option
    for option, label in OPTION_LABELS.items():
        assert params[option]["label"] == label, option


def test_include_has_the_choices_of_the_code_and_hides_the_included_tags() -> None:
    params = named_params(read_form(MACRO.id))
    scope = params["included_scope"]

    assert (scope["type"], scope["label"], scope["defaultValue"], scope["mandatory"]) == (
        "SELECT",
        INCLUDE_LABEL,
        INCLUDE_TAGS,
        True,
    )
    assert scope["selectChoices"] == [{"value": value, "label": label} for value, label in INCLUDE_CHOICES.items()]
    # "!=": a form without the value, such as one DSS remembered before "Include" existed, still shows the tags.
    for name in INCLUDED_TAG_PARAMS:
        assert params[name]["visibilityCondition"] == f"model.included_scope != '{INCLUDE_ALL_DATASETS}'", name
