"""Tests of selecting datasets by tags: "Include", the two lists of the form, any or all."""

import re
from typing import Any

import pytest

from core.tags import (
    INCLUDE_ALL_DATASETS,
    INCLUDE_TAGS,
    MATCH_ALL,
    MATCH_ANY,
    TAG_TEXTS,
    TAGS_ONE_BY_ONE,
    TagForm,
    TagRules,
    describe_match,
    holds_value,
    matches,
    read_tag_rules,
    refuse_tag_fields_of_another_form,
    select_datasets,
    tags_in_both,
)
from support.fakes import make_dataset

# Reading the form


def test_tags_are_trimmed_and_deduplicated() -> None:
    config = {"included_tags": [" a ", "a", "Stage:Raw", "", "Stage:Raw ", None]}
    assert read_tag_rules(config, TAGS_ONE_BY_ONE).included_tags == ["a", "Stage:Raw"]


def test_a_single_text_is_one_tag_and_not_its_letters() -> None:
    assert read_tag_rules({"included_tags": "purge"}, TAGS_ONE_BY_ONE).included_tags == ["purge"]


def test_both_lists_are_read_with_how_they_match() -> None:
    config = {
        "included_tags": ["a", "Stage:Raw"],
        "included_match": "ALL",
        "excluded_tags": ["k", "Stage:Gold"],
    }

    assert read_tag_rules(config, TAGS_ONE_BY_ONE) == TagRules(
        ["a", "Stage:Raw"], MATCH_ALL, ["k", "Stage:Gold"], MATCH_ANY
    )


def test_an_empty_excluded_list_excludes_nothing() -> None:
    assert read_tag_rules({"included_tags": ["a"]}, TAGS_ONE_BY_ONE).excluded_tags == []


@pytest.mark.parametrize(
    "config",
    [
        {},
        {"included_tags": ["", " "]},
        {"excluded_tags": ["Stage:Gold"]},  # Excluded tags alone never select every other dataset.
        {"included_scope": INCLUDE_TAGS, "excluded_tags": ["k"]},
    ],
)
def test_the_included_tags_need_at_least_one_tag(config: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match=r'^Give at least one included tag, or choose "All datasets" in "Include"\.$'):
        read_tag_rules(config, TAGS_ONE_BY_ONE)


@pytest.mark.parametrize("value", [None, ""])
def test_include_defaults_to_the_included_tags(value: Any) -> None:
    assert read_tag_rules({"included_scope": value, "included_tags": ["a"]}, TAGS_ONE_BY_ONE).include == INCLUDE_TAGS


@pytest.mark.parametrize("value", ["all", "ALL", "TAGS ", 1, ["ALL_DATASETS"]])
def test_include_is_tags_or_all_datasets(value: Any) -> None:
    with pytest.raises(ValueError, match="included_scope must be TAGS or ALL_DATASETS"):
        read_tag_rules({"included_scope": value, "included_tags": ["a"]}, TAGS_ONE_BY_ONE)


def test_all_datasets_needs_no_tag() -> None:
    rules = read_tag_rules({"included_scope": INCLUDE_ALL_DATASETS}, TAGS_ONE_BY_ONE)

    assert rules == TagRules([], MATCH_ANY, [], MATCH_ANY, INCLUDE_ALL_DATASETS, [])


def test_all_datasets_ignores_the_included_tags_and_names_them() -> None:
    # The form hides the included tags with "All datasets", but still sends their values.
    config = {
        "included_scope": INCLUDE_ALL_DATASETS,
        "included_tags": ["a", "Stage:Raw"],
        "excluded_tags": ["a"],
    }

    rules = read_tag_rules(config, TAGS_ONE_BY_ONE)

    assert (rules.included_tags, rules.excluded_tags) == ([], ["a"])
    assert rules.ignored_included_tags == ["a", "Stage:Raw"]
    assert tags_in_both(rules) == []


def test_no_included_tag_is_ignored_with_the_included_tags() -> None:
    assert read_tag_rules({"included_tags": ["a"]}, TAGS_ONE_BY_ONE).ignored_included_tags == ()


def test_a_tag_in_both_lists_does_not_stop_reading_the_form() -> None:
    rules = read_tag_rules({"included_tags": ["Stage:Raw"], "excluded_tags": ["Stage:Raw"]}, TAGS_ONE_BY_ONE)

    assert rules.included_tags == rules.excluded_tags == ["Stage:Raw"]
    assert tags_in_both(rules) == ["Stage:Raw"]


@pytest.mark.parametrize("value", ["any", "both", 1])
def test_a_match_is_any_or_all(value: Any) -> None:
    with pytest.raises(ValueError, match="included_match must be ANY or ALL"):
        read_tag_rules({"included_tags": ["a"], "included_match": value}, TAGS_ONE_BY_ONE)


# The "Cat. Tags" lists, gone: see docs/adr/0005-category-tags-are-typed-not-picked-from-a-list.md.


@pytest.mark.parametrize(
    ("config", "message"),
    [
        pytest.param(
            {"included_tags": ["tmp"], "included_category_tags": ["Stage:Raw", "Owner:ops", "Stage:Raw"]},
            'included_category_tags ("Included Cat. Tags") is gone. Move its tags into "Included Tags": '
            "Stage:Raw, Owner:ops.",
            id="included",
        ),
        pytest.param(
            {"included_scope": INCLUDE_ALL_DATASETS, "excluded_category_tags": ["Stage:Gold"]},
            'excluded_category_tags ("Excluded Cat. Tags") is gone. Move its tags into "Excluded Tags": Stage:Gold.',
            id="excluded",
        ),
    ],
)
def test_a_cat_tags_parameter_with_a_tag_is_refused_with_the_field_that_takes_its_tags(
    config: dict[str, Any], message: str
) -> None:
    with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
        read_tag_rules(config, TAGS_ONE_BY_ONE)


# Reading a tag text: see docs/adr/0006-tag-text-follows-csv-and-refuses-what-a-recap-cannot-show.md.


def read_excluded_tag_text(text: Any) -> list[str]:
    """Return the excluded tags that a tag text gives, alone in a form with "All datasets"."""
    config = {"included_scope": INCLUDE_ALL_DATASETS, "excluded_tags_text": text}
    return read_tag_rules(config, TAG_TEXTS).excluded_tags


@pytest.mark.parametrize(
    ("text", "tags"),
    [
        pytest.param("a, b ,c", ["a", "b", "c"], id="commas separate and the spaces around a tag are trimmed"),
        pytest.param("a\nb", ["a", "b"], id="line breaks separate: a pasted column"),
        pytest.param("a\r\nb\r\n", ["a", "b"], id="line breaks pasted from Windows separate"),
        pytest.param("a\rb", ["a", "b"], id="a carriage return alone separates"),
        pytest.param("a,,b,", ["a", "b"], id="empty entries are dropped"),
        pytest.param('a, "b,c", d', ["a", "b,c", "d"], id="double quotes hold a tag with a comma"),
        pytest.param('""', [], id="an empty quoted tag is dropped"),
        pytest.param('"say ""hi"""', ['say "hi"'], id="two double quotes inside quotes are one"),
        pytest.param('" padded "', [" padded "], id="nothing is trimmed inside quotes"),
        pytest.param('"a" , b', ["a", "b"], id="spaces after a closing quote are allowed"),
        pytest.param('ab"c', ['ab"c'], id="a quote inside a tag is text"),
        pytest.param("a;b", ["a;b"], id="semicolons do not separate"),
        pytest.param("“a,b”", ["“a", "b”"], id="curly quotes are not quotes"),
    ],
)
def test_a_tag_text_gives_its_tags(text: str, tags: list[str]) -> None:
    assert read_excluded_tag_text(text) == tags


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param('a, "keep, temp', '"Excluded Tags": the quote of tag 2 is not closed.', id="an unclosed quote"),
        pytest.param(
            '"a"b', '"Excluded Tags": tag 1 has text after its closing quote.', id="text after a closing quote"
        ),
        pytest.param(
            "keep\ttemp", '"Excluded Tags": tag 1 holds a tab (U+0009).', id="a tab: a pasted spreadsheet row"
        ),
        pytest.param(
            'a, "b\nc"', '"Excluded Tags": tag 2 holds a line break (U+000A).', id="a line break inside quotes"
        ),
        pytest.param(
            'a, "b\r\nc"',
            '"Excluded Tags": tag 2 holds a line break (U+000D).',
            id="a line break from Windows inside quotes, named by its first character",
        ),
        pytest.param("keep\t, temp", '"Excluded Tags": tag 1 holds a tab (U+0009).', id="a tab at the end of a tag"),
        pytest.param(
            '"keep"\t, temp', '"Excluded Tags": tag 1 holds a tab (U+0009).', id="a tab after a closing quote"
        ),
        pytest.param(
            "a, b\u2028c",
            '"Excluded Tags": tag 2 holds an invisible character (U+2028).',
            id="a line separator",
        ),
        pytest.param(
            "a, b\u200bc",
            '"Excluded Tags": tag 2 holds an invisible character (U+200B).',
            id="a zero-width space",
        ),
    ],
)
def test_a_broken_tag_text_is_refused_with_the_field_and_the_place_of_the_tag(text: str, message: str) -> None:
    # A broken quote would give one form tag on no dataset, so nothing would be excluded.
    with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
        read_excluded_tag_text(text)


def test_a_form_reads_only_its_own_tag_fields() -> None:
    config = {
        "included_tags": ["a"],
        "included_tags_text": "b",
        "excluded_tags": ["k"],
        "excluded_tags_text": "Stage:Gold",
    }

    one_by_one = read_tag_rules(config, TAGS_ONE_BY_ONE)
    texts = read_tag_rules(config, TAG_TEXTS)

    assert (one_by_one.included_tags, one_by_one.excluded_tags) == (["a"], ["k"])
    assert (texts.included_tags, texts.excluded_tags) == (["b"], ["Stage:Gold"])


def test_a_tag_text_drops_its_duplicates() -> None:
    config = {"included_tags_text": "Stage:Raw, b\nStage:Raw", "excluded_tags_text": "k\nStage:Gold, k"}

    rules = read_tag_rules(config, TAG_TEXTS)

    assert (rules.included_tags, rules.excluded_tags) == (["Stage:Raw", "b"], ["k", "Stage:Gold"])


def test_the_included_tag_text_needs_at_least_one_tag() -> None:
    with pytest.raises(ValueError, match=r'^Give at least one included tag, or choose "All datasets" in "Include"\.$'):
        read_tag_rules({"included_tags_text": " , ", "excluded_tags_text": "k"}, TAG_TEXTS)


def test_all_datasets_ignores_the_included_tag_text_and_names_its_tags() -> None:
    config = {"included_scope": INCLUDE_ALL_DATASETS, "included_tags_text": "a, Stage:Raw, a"}

    rules = read_tag_rules(config, TAG_TEXTS)

    assert rules.included_tags == []
    assert rules.ignored_included_tags == ["a", "Stage:Raw"]


def test_a_broken_included_tag_text_is_refused_even_when_all_datasets_hides_it() -> None:
    config = {"included_scope": INCLUDE_ALL_DATASETS, "included_tags_text": '"keep'}

    with pytest.raises(ValueError, match=r'^"Included Tags": the quote of tag 1 is not closed\.$'):
        read_tag_rules(config, TAG_TEXTS)


@pytest.mark.parametrize("key", ["included_tags_text", "excluded_tags_text"])
@pytest.mark.parametrize("value", [["a", "b"], 1, True, {"a": "b"}])
def test_a_tag_text_that_is_not_a_text_is_refused(key: str, value: Any) -> None:
    # An API call may send a list, as for the lists of tags.
    config = {"included_scope": INCLUDE_ALL_DATASETS, key: value}

    with pytest.raises(ValueError, match=f"^{re.escape(f'{key} must be a text, not {value!r}.')}$"):
        read_tag_rules(config, TAG_TEXTS)


@pytest.mark.parametrize("value", [None, ""])
def test_an_empty_tag_text_gives_no_tag(value: Any) -> None:
    assert read_excluded_tag_text(value) == []


# The tag fields of the other form: see docs/adr/0007-a-macro-package-holds-a-macro-and-its-variants.md.


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(["k"], True, id="a tag"),
        pytest.param("k", True, id="a text, one tag"),
        pytest.param([], False, id="an empty list"),
        pytest.param(["", " "], False, id="blank tags"),
        pytest.param(None, False, id="none"),
    ],
)
def test_a_field_of_tags_typed_one_by_one_holds_a_value_when_it_holds_a_tag(value: Any, expected: bool) -> None:
    assert holds_value({"excluded_tags": value}, TAGS_ONE_BY_ONE.excluded) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param("k", True, id="a tag"),
        pytest.param('"keep', True, id="a broken text"),
        pytest.param(",", True, id="a text with no tag"),
        pytest.param(["k"], True, id="a list"),
        pytest.param("", False, id="an empty text"),
        pytest.param(" \n ", False, id="a blank text"),
        pytest.param([], False, id="an empty list"),
        pytest.param(None, False, id="none"),
    ],
)
def test_a_tag_text_holds_a_value_when_it_is_not_blank(value: Any, expected: bool) -> None:
    assert holds_value({"excluded_tags_text": value}, TAG_TEXTS.excluded) is expected


@pytest.mark.parametrize(
    ("config", "tag_form", "message"),
    [
        pytest.param(
            {"included_tags": ["tmp"], "excluded_tags_text": "Stage:Gold"},
            TagForm(TAGS_ONE_BY_ONE, TAG_TEXTS, "Other Macro"),
            'excluded_tags_text is a field of "Other Macro". Run that macro, or move its tags into "Excluded Tags".',
            id="a tag text in a form of tags typed one by one",
        ),
        pytest.param(
            {"included_tags_text": "tmp", "included_tags": ["Stage:Raw"]},
            TagForm(TAG_TEXTS, TAGS_ONE_BY_ONE, "Other Macro"),
            'included_tags is a field of "Other Macro". Run that macro, or move its tags into "Included Tags".',
            id="tags typed one by one in a form of tag texts",
        ),
    ],
)
def test_a_tag_field_of_another_form_with_a_value_is_refused_with_the_macro_that_reads_it(
    config: dict[str, Any], tag_form: TagForm, message: str
) -> None:
    with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
        refuse_tag_fields_of_another_form(config, tag_form)


@pytest.mark.parametrize("value", ["", None])
def test_an_empty_tag_field_of_another_form_passes(value: Any) -> None:
    # A scenario step saved by the form of 2.0.0-beta holds an empty tag text.
    config = {"included_tags": ["tmp"], "included_tags_text": value, "excluded_tags_text": value}

    refuse_tag_fields_of_another_form(config, TagForm(TAGS_ONE_BY_ONE, TAG_TEXTS, "Other Macro"))


# Matching


@pytest.mark.parametrize(
    ("dataset_tags", "match", "expected"),
    [
        (["a"], MATCH_ANY, True),
        (["a"], MATCH_ALL, False),
        (["b", "a", "x"], MATCH_ALL, True),
        (["x"], MATCH_ANY, False),
    ],
)
def test_matches_any_or_all_tags(dataset_tags: list[str], match: str, expected: bool) -> None:
    assert matches(dataset_tags, ["a", "b"], match) is expected


@pytest.mark.parametrize("dataset_tag", ["TEMPORARY", "temporary2", "Stage", "Raw", "Stage:raw"])
def test_matching_is_exact_and_case_sensitive(dataset_tag: str) -> None:
    assert not matches([dataset_tag], ["temporary", "Stage:Raw"], MATCH_ANY)


def test_describe_match() -> None:
    assert describe_match("included", MATCH_ANY) == "Has included tags"
    assert describe_match("excluded", MATCH_ALL) == "Has all excluded tags"


# Selecting


def test_included_tags_select_and_excluded_tags_flag() -> None:
    datasets = [
        make_dataset("included_only", ["tmp", "other"]),
        make_dataset("both", ["keep", "tmp"]),
        make_dataset("neither", ["other"]),
    ]
    rules = TagRules(["tmp"], MATCH_ANY, ["keep"], MATCH_ANY)

    selected = select_datasets(datasets, rules)

    assert [(tagged.dataset["name"], tagged.is_excluded) for tagged in selected] == [
        ("included_only", False),
        ("both", True),
    ]
    assert (selected[1].included_tags, selected[1].excluded_tags) == (["tmp"], ["keep"])


@pytest.mark.parametrize(
    ("excluded_tags", "expected"),
    [([], [("untagged", False), ("gold", False)]), (["Stage:Gold"], [("untagged", False), ("gold", True)])],
)
def test_all_datasets_selects_every_dataset(excluded_tags: list[str], expected: list[tuple[str, bool]]) -> None:
    datasets = [make_dataset("untagged", []), make_dataset("gold", ["Stage:Gold"])]

    selected = select_datasets(datasets, TagRules([], MATCH_ANY, excluded_tags, MATCH_ANY, INCLUDE_ALL_DATASETS))

    assert [(tagged.dataset["name"], tagged.is_excluded) for tagged in selected] == expected


@pytest.mark.parametrize("match", [MATCH_ANY, MATCH_ALL])
def test_an_empty_included_list_selects_nothing(match: str) -> None:
    # all([]) is true: without this rule, ALL would select every dataset.
    datasets = [make_dataset("untagged", []), make_dataset("tagged", ["a"])]

    assert select_datasets(datasets, TagRules([], match, [], MATCH_ANY)) == []


def test_all_excluded_tags_exclude_only_the_datasets_carrying_every_one() -> None:
    datasets = [make_dataset("both", ["k1", "k2"]), make_dataset("one", ["k1"])]

    selected = select_datasets(datasets, TagRules([], MATCH_ANY, ["k1", "k2"], MATCH_ALL, INCLUDE_ALL_DATASETS))

    assert [tagged.is_excluded for tagged in selected] == [True, False]
