"""Select the datasets of a project by tag rules.

The tag rules of a macro form start with "Include", the parameter included_scope:

- TAGS: the datasets with the included tags. At least one included tag is needed;
- ALL_DATASETS: every dataset of the project. The included tags are ignored.

Then come two lists, included and excluded, of two fields each:

- the form tags, in the fields of TAGS_ONE_BY_ONE or of TAG_TEXTS, as the form has them: included_tags and
  excluded_tags, typed one by one, or included_tags_text and excluded_tags_text, tag texts separated by commas or
  line breaks. A category tag is typed as DSS writes it, "<category>:<value>";
- included_match, excluded_match: ANY or ALL.

Among the selected datasets, the ones matching the excluded tags are excluded. Without excluded tags,
none is excluded.

The parameter included_scope, and the field of the JSON recap, keep the word scope: scenarios and API
calls use them. Everywhere else, it is Include.
"""

import unicodedata
from collections.abc import Sequence
from typing import Any, NamedTuple

# How a list of tags matches a dataset: when it carries any of them, or all of them. The choices of
# "Included tags match" and "Excluded tags match" in the form. A test checks the form.
MATCH_ANY = "ANY"
MATCH_ALL = "ALL"
MATCH_CHOICES = {MATCH_ANY: "Any", MATCH_ALL: "All"}

# Which datasets "Include" selects, with the label and the choices of the form. A test checks the form.
INCLUDE_TAGS = "TAGS"
INCLUDE_ALL_DATASETS = "ALL_DATASETS"
INCLUDE_LABEL = "Include"
INCLUDE_CHOICES = {INCLUDE_TAGS: "Datasets with the included tags", INCLUDE_ALL_DATASETS: "All datasets"}

# The labels of the fields of the form tags, the same in both forms. A test checks the forms.
INCLUDED_TAGS_LABEL = "Included Tags"
EXCLUDED_TAGS_LABEL = "Excluded Tags"

# The Unicode categories of the characters that a recap cannot show, refused in a tag text: a tag that looks right
# would match no dataset. Control characters, such as a tab or a line break, format characters, such as a zero-width
# space, and the line and paragraph separators.
INVISIBLE_CATEGORIES = ("Cc", "Cf", "Zl", "Zp")
# The invisible characters that a paste brings most, by name, for the refusal of a tag text that holds one.
INVISIBLE_CHARACTER_NAMES = {"\t": "a tab", "\n": "a line break", "\r": "a line break"}


class TagField(NamedTuple):
    """A field of a form where the included or the excluded form tags are given: its parameter and its label."""

    name: str
    label: str
    # A tag text, of type TEXTAREA, where commas or line breaks separate the tags. Else a field where tags are typed
    # one by one, of type STRINGS.
    is_text: bool


class TagFields(NamedTuple):
    """The fields where a form gives its included and its excluded tags."""

    included: TagField
    excluded: TagField


# The fields of the form tags, typed one by one or as tag texts: a form has one of the two. A test checks the forms.
# The parameter names stay for good: scenarios and API calls use them.
TAGS_ONE_BY_ONE = TagFields(
    TagField("included_tags", INCLUDED_TAGS_LABEL, is_text=False),
    TagField("excluded_tags", EXCLUDED_TAGS_LABEL, is_text=False),
)
TAG_TEXTS = TagFields(
    TagField("included_tags_text", INCLUDED_TAGS_LABEL, is_text=True),
    TagField("excluded_tags_text", EXCLUDED_TAGS_LABEL, is_text=True),
)


class TagForm(NamedTuple):
    """Where the form of a macro gives its tags, and the macro whose form has the other fields.

    The Clear Datasets by Tags macro has the fields of TAGS_ONE_BY_ONE, and its variant, the Clear Datasets by Tags
    (CSV) macro, those of TAG_TEXTS. Each refuses a value in the fields of the other one: see
    docs/adr/0007-a-macro-package-holds-a-macro-and-its-variants.md.
    """

    fields: TagFields
    other_fields: TagFields
    other_macro_label: str  # The macro whose form has the other fields, as the Macros page names it.


class GoneTagList(NamedTuple):
    """A "Cat. Tags" list, gone in 2.0.0-beta: its label in the forms of 1.0.3, and the field that takes its tags."""

    gone_label: str
    new_label: str


# The "Cat. Tags" lists, by parameter. A call that still sends a tag in one is refused: see
# docs/adr/0005-category-tags-are-typed-not-picked-from-a-list.md.
GONE_CATEGORY_TAG_LISTS = {
    "included_category_tags": GoneTagList("Included Cat. Tags", INCLUDED_TAGS_LABEL),
    "excluded_category_tags": GoneTagList("Excluded Cat. Tags", EXCLUDED_TAGS_LABEL),
}


class TagRules(NamedTuple):
    """The tag rules of the form: "Include", then the included and excluded tags, and how each matches."""

    included_tags: list[str]  # Empty with INCLUDE_ALL_DATASETS.
    included_match: str
    excluded_tags: list[str]
    excluded_match: str
    include: str = INCLUDE_TAGS
    # The included tags of the form that "All datasets" ignores. The form hides them, but keeps their values: the
    # macro tells the user. A list, or the empty default: a list default would be shared by every TagRules.
    ignored_included_tags: Sequence[str] = ()


class TaggedDataset(NamedTuple):
    """A selected dataset, with the tags of each list it carries."""

    dataset: dict[str, Any]
    included_tags: list[str]
    excluded_tags: list[str]
    is_excluded: bool


def read_tag_field(config: dict[str, Any], key: str) -> list[str]:
    """Return the tags of one field of the form where tags are typed one by one, trimmed, without empty tags.

    They are compared with the tags of the datasets as DSS stores them: exact and case-sensitive.
    """
    values = config.get(key) or []
    if isinstance(values, str):
        values = [values]  # Without this, the loop below would go through its letters.
    return [tag for tag in (str(value or "").strip() for value in values) if tag]


def split_tag_text(text: str, label: str) -> list[str]:
    """Return the entries of a tag text, in order, empty ones included.

    Commas and line breaks separate the entries. A double quote at the start of an entry opens a quoted entry,
    where a comma is text and "" is one quote. Outside quotes, the spaces around an entry are trimmed. Inside
    quotes, nothing is. An invisible character is refused wherever it is, before any trimming.

    :param label: the label of the field, for the message of a refusal
    :raises ValueError: if a quote is not closed, if text other than spaces follows a closing quote, or if a tag
        holds an invisible character, with the place of the tag
    """
    entries: list[str] = []
    entry = ""
    in_quotes = False
    quoted = False  # The entry was between quotes, now closed: its text is kept as it is.

    def tag_number() -> int:
        # The place of the tag being read, as the user counts the tags: empty entries do not count.
        return len([previous for previous in entries if previous]) + 1

    position = 0
    while position < len(text):
        char = text[position]
        if in_quotes and char == '"':
            if text[position + 1 : position + 2] == '"':
                entry += '"'
                position += 1
            else:
                in_quotes = False
        elif not in_quotes and char in ",\r\n":
            entries.append(entry if quoted else entry.strip())
            entry, quoted = "", False
            if text[position : position + 2] == "\r\n":
                position += 1
        elif unicodedata.category(char) in INVISIBLE_CATEGORIES:
            name = INVISIBLE_CHARACTER_NAMES.get(char, "an invisible character")
            raise ValueError(f'"{label}": tag {tag_number()} holds {name} (U+{ord(char):04X}).')
        elif in_quotes:
            entry += char
        elif quoted:
            if not char.isspace():
                raise ValueError(f'"{label}": tag {tag_number()} has text after its closing quote.')
        elif char == '"' and not entry.strip():
            entry, in_quotes, quoted = "", True, True
        else:
            entry += char
        position += 1
    if in_quotes:
        raise ValueError(f'"{label}": the quote of tag {tag_number()} is not closed.')
    entries.append(entry if quoted else entry.strip())
    return entries


def read_tag_text(config: dict[str, Any], field: TagField) -> list[str]:
    """Return the tags of a tag text of the form, the text field where commas or line breaks separate the tags.

    See docs/adr/0006-tag-text-follows-csv-and-refuses-what-a-recap-cannot-show.md.

    :raises ValueError: if the value is not a text, such as a list sent by an API call, or if the tag text is broken,
        or if a tag holds an invisible character, with its label and the place of the tag
    """
    text = config.get(field.name)
    if text is None:
        text = ""
    if not isinstance(text, str):
        raise ValueError(f"{field.name} must be a text, not {text!r}.")
    return [tag for tag in split_tag_text(text, field.label) if tag]


def read_form_tags(config: dict[str, Any], field: TagField) -> list[str]:
    """Return the form tags of a field, typed one by one or in a tag text, without duplicates.

    :raises ValueError: if a tag text is not a text, or is broken: see read_tag_text()
    """
    tags = read_tag_text(config, field) if field.is_text else read_tag_field(config, field.name)
    return list(dict.fromkeys(tags))


def holds_value(config: dict[str, Any], field: TagField) -> bool:
    """Tell whether a field of the form holds a value: a tag typed one by one, or a text that is not blank.

    A value of another type in a tag text, such as a list sent by an API call, is a value too.
    """
    if not field.is_text:
        return bool(read_tag_field(config, field.name))
    value = config.get(field.name)
    return bool(value.strip()) if isinstance(value, str) else bool(value)


def refuse_tag_fields_of_another_form(config: dict[str, Any], tag_form: TagForm) -> None:
    """Refuse a value in the tag fields of the form of the other macro, which this form does not have.

    Ignoring it would clear the datasets that its excluded tags protect. An empty value passes, such as the empty
    tag text that a scenario step saved: see docs/adr/0007-a-macro-package-holds-a-macro-and-its-variants.md.

    :param tag_form: the tag fields of this form, and those of the other macro
    :raises ValueError: if a field of the other form holds a value, with the macro that reads it and the field of
        this form that takes its tags
    """
    for other_field, field in zip(tag_form.other_fields, tag_form.fields):
        if holds_value(config, other_field):
            raise ValueError(
                f'{other_field.name} is a field of "{tag_form.other_macro_label}". Run that macro, or move its tags '
                f'into "{field.label}".'
            )


def refuse_category_tag_lists(config: dict[str, Any]) -> None:
    """Refuse a tag in a "Cat. Tags" list, which the form no longer has.

    Ignoring it would clear the datasets that its excluded tags protected. An empty list, which the forms of 1.0.3
    saved, passes.

    :raises ValueError: if a "Cat. Tags" list holds a tag, with the field that takes its tags
    """
    for name, gone in GONE_CATEGORY_TAG_LISTS.items():
        tags = list(dict.fromkeys(read_tag_field(config, name)))
        if tags:
            raise ValueError(
                f'{name} ("{gone.gone_label}") is gone. Move its tags into "{gone.new_label}": {", ".join(tags)}.'
            )


def read_match(config: dict[str, Any], key: str) -> str:
    """Return how a list of tags matches. Missing, it matches any tag, as the form does by default.

    :raises ValueError: if the value is neither ANY nor ALL
    """
    match = config.get(key) or MATCH_ANY
    if match not in (MATCH_ANY, MATCH_ALL):
        raise ValueError(f"{key} must be {MATCH_ANY} or {MATCH_ALL}, not {match!r}.")
    return str(match)


def read_include(config: dict[str, Any]) -> str:
    """Return which datasets "Include" selects. Missing, the datasets with the included tags, as the form does.

    :raises ValueError: if the value is neither TAGS nor ALL_DATASETS
    """
    include = config.get("included_scope") or INCLUDE_TAGS
    if not isinstance(include, str) or include not in INCLUDE_CHOICES:
        raise ValueError(f"included_scope must be {INCLUDE_TAGS} or {INCLUDE_ALL_DATASETS}, not {include!r}.")
    return include


def read_tag_rules(config: dict[str, Any], fields: TagFields) -> TagRules:
    """Return the tag rules: which datasets "Include" selects, the included and excluded tags, and how each matches.

    With "All datasets", the included tags are ignored, and kept in ignored_included_tags. A tag in both
    lists does not stop the run: the excluded tags still apply, which is the safe side. See tags_in_both().

    :param fields: the fields where the form gives its tags: TAGS_ONE_BY_ONE or TAG_TEXTS
    :raises ValueError: if a "Cat. Tags" list holds a tag, if "Include" or a match is not one of its choices, if
        "Include" asks for the included tags and there is none, or if a tag text is not a text or is broken, even a
        hidden one
    """
    refuse_category_tag_lists(config)
    include = read_include(config)
    # Read even when "All datasets" ignores them, so that a broken tag text is refused, hidden or not.
    included_tags = read_form_tags(config, fields.included)
    ignored_included_tags: Sequence[str] = ()
    if include == INCLUDE_ALL_DATASETS:
        included_tags, ignored_included_tags = [], included_tags
    elif not included_tags:
        all_datasets = INCLUDE_CHOICES[INCLUDE_ALL_DATASETS]
        raise ValueError(f'Give at least one included tag, or choose "{all_datasets}" in "{INCLUDE_LABEL}".')
    return TagRules(
        included_tags,
        read_match(config, "included_match"),
        read_form_tags(config, fields.excluded),
        read_match(config, "excluded_match"),
        include,
        ignored_included_tags,
    )


def matches(dataset_tags: list[str], tags: list[str], match: str) -> bool:
    """Tell whether a dataset carries any of the tags, or all of them."""
    if match == MATCH_ALL:
        return all(tag in dataset_tags for tag in tags)
    return any(tag in dataset_tags for tag in tags)


def describe_match(kind: str, match: str) -> str:
    """Return why a dataset matches a list of tags, such as "Has included tags" or "Has all excluded tags"."""
    return f"Has all {kind} tags" if match == MATCH_ALL else f"Has {kind} tags"


def tags_in_both(rules: TagRules) -> list[str]:
    """Return the tags in both lists. They are excluded: the macro tells the user to check the lists."""
    return [tag for tag in rules.included_tags if tag in rules.excluded_tags]


def count_datasets_with_tag(datasets: list[dict[str, Any]], tag: str) -> int:
    """Return the number of datasets carrying this tag."""
    return sum(1 for dataset in datasets if tag in (dataset.get("tags") or []))


def is_included(dataset_tags: list[str], rules: TagRules) -> bool:
    """Tell whether "Include" selects a dataset: always with "All datasets", else if it matches the included tags."""
    if rules.include == INCLUDE_ALL_DATASETS:
        return True
    # An empty list selects nothing. matches() would select every dataset with ALL: all([]) is true.
    return bool(rules.included_tags) and matches(dataset_tags, rules.included_tags, rules.included_match)


def select_datasets(datasets: list[dict[str, Any]], rules: TagRules) -> list[TaggedDataset]:
    """Return the datasets "Include" selects, in the order given.

    An excluded dataset is returned too, with is_excluded set, so that the recap can list it.
    """
    selected = []
    for dataset in datasets:
        dataset_tags = dataset.get("tags") or []
        if not is_included(dataset_tags, rules):
            continue
        is_excluded = bool(rules.excluded_tags) and matches(dataset_tags, rules.excluded_tags, rules.excluded_match)
        selected.append(
            TaggedDataset(
                dataset,
                [tag for tag in dataset_tags if tag in rules.included_tags],
                [tag for tag in dataset_tags if tag in rules.excluded_tags],
                is_excluded,
            )
        )
    return selected
