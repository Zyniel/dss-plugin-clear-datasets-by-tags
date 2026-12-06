"""Clear the data of the datasets that match tag rules.

A run has two steps. Step 1 decides what to do with each dataset, before clearing anything, so that
any reason to stop is found while nothing is cleared yet. Step 2 clears the datasets, one by one.
"""

import logging
import time
from collections.abc import Callable
from typing import Any, NamedTuple, Optional, TypedDict

from core.macro import RunBlockedError
from core.options import (
    ON_ERROR_STOP,
    RUN_OPTION_LABELS,
    describe_unchecked,
    read_checkbox,
    read_recap_options,
    read_run_options,
)
from core.project import (
    format_projects,
    list_project_datasets,
    read_datasets_without_recipe,
    read_shared_datasets,
)
from core.tags import (
    INCLUDE_ALL_DATASETS,
    INCLUDE_CHOICES,
    INCLUDE_LABEL,
    TagFields,
    TaggedDataset,
    TagRules,
    count_datasets_with_tag,
    describe_match,
    read_tag_rules,
    refuse_tag_fields_of_another_form,
    select_datasets,
    tags_in_both,
)
from recap.page import TONE_CAUTION, TONE_MUTED, Banner
from recap.text import describe_dss_error, format_count, format_error

logger = logging.getLogger(__name__)

# Between step 1 and step 2 only: step 2 clears the dataset, or marks it WOULD_BE_CLEARED in a
# simulation. No recap has this status.
STATUS_TO_CLEAR = "TO_CLEAR"
TO_CLEAR_LABEL = "To clear"

# The statuses a run ends with.
STATUS_CLEARED = "CLEARED"
STATUS_WOULD_BE_CLEARED = "WOULD_BE_CLEARED"
STATUS_FAILED = "FAILED"
STATUS_SKIPPED = "SKIPPED"
STATUS_EXCLUDED = "EXCLUDED"
STATUS_LABELS = {
    STATUS_CLEARED: "Cleared",
    STATUS_WOULD_BE_CLEARED: "Cleared (Simulate)",
    STATUS_FAILED: "Failed",
    STATUS_SKIPPED: "Skipped",
    STATUS_EXCLUDED: "Excluded",
}

# Why a dataset is skipped, for the readers of the summary dataset and of the JSON recap.
SKIP_SUMMARY_DATASET = "RECAP_DATASET"
SKIP_EXTERNAL = "EXTERNAL"
SKIP_SHARED = "SHARED"
SKIP_PARTITIONED = "PARTITIONED"
SKIP_WITHOUT_RECIPE = "WITHOUT_RECIPE"
SKIP_STOPPED = "STOPPED"  # Not tried: "If an error occurs" is "Raise exception", and a clear failed before.

# A risk of each dataset to clear when the sharing cannot be read. A notice says it once in the recap.
RISK_SHARING_NOT_CHECKED = "Sharing not checked: other projects may use it"

# Default value and label of the options of this macro, as in its form. A test checks that the form
# agrees. The options of the "Run" and "Summary" sections are in core/options.py. The parameter names
# keep the word purge (purge_shared, purge_partitioned, purge_without_recipe): scenarios and API calls
# use them, and the options of the JSON recap too. Everywhere else, it is clear.
OPTION_DEFAULTS = {
    "simulate": True,
    "purge_shared": True,
    "purge_partitioned": False,
    "purge_without_recipe": False,
}
OPTION_LABELS = {
    "simulate": "Simulate",
    "purge_shared": "Clear shared datasets",
    "purge_partitioned": "Clear partitioned datasets",
    "purge_without_recipe": "Clear datasets with no recipe",
}


class TagForm(NamedTuple):
    """Where the form of a macro of this package gives its tags, and the macro of the other fields.

    Clear Datasets by Tags has the fields where tags are typed one by one, and its variant Clear Datasets by Tags (CSV)
    the tag texts. Each refuses a value in the fields of the other one: see
    docs/adr/0007-a-macro-package-holds-a-macro-and-its-variants.md.
    """

    fields: TagFields
    other_fields: TagFields
    other_macro_label: str  # The macro whose form has the other fields, as the Macros page names it.


class Blocker(NamedTuple):
    """Why a real run stops before clearing anything. A simulation shows it."""

    check: str  # What could not be checked, in lower case, such as "sharing".
    text: str  # What to do, then the error of DSS.

    def __str__(self) -> str:
        """Return the whole message, for the JSON recap, the log and the message of the blocked run."""
        return f"{self.check.capitalize()} not checked. {self.text}"


class DatasetRow(TypedDict):
    """A selected dataset, and what the run does with it: step 1 decides, step 2 clears it or marks it.

    The field warnings holds its risks. It keeps its name, as the column of the summary dataset and the
    field of the JSON recap do: their readers use them.
    """

    name: str
    type: str
    connection: str
    included_tags: list[str]
    excluded_tags: list[str]
    is_shared: Optional[bool]  # None when the sharing could not be read.
    shared_with: list[str]
    built_by_recipe: Optional[bool]  # None when the Flow could not be read.
    partition_dimensions: list[str]
    status: str
    skip_code: str  # A SKIP_* code for a skipped dataset, else "".
    detail: str
    warnings: list[str]  # The risks of clearing it.
    duration: Optional[float]  # The seconds the clear took. None when it was not tried.


def read_options(config: dict[str, Any], project_key: str) -> dict[str, Any]:
    """Return the options of the form.

    Any value that is not a real true or false gives the default: a simulation, shared datasets
    cleared, partitioned and recipe-less datasets skipped, and the earlier runs kept in the summary
    dataset.

    :raises ValueError: if the summary dataset belongs to another project, or if none is picked while checked
    """
    options = {name: read_checkbox(config, name, default) for name, default in OPTION_DEFAULTS.items()}
    options.update(read_run_options(config))
    options.update(read_recap_options(config, project_key))
    return options


def decide(
    tagged: TaggedDataset,
    rules: TagRules,
    options: dict[str, Any],
    shared_datasets: Optional[dict[str, list[str]]],
    datasets_without_recipe: Optional[set[str]],
) -> DatasetRow:
    """Decide what to do with one selected dataset, and why. Nothing is cleared here.

    A dataset to clear gets the status TO_CLEAR: step 2 clears it, or marks it WOULD_BE_CLEARED in a simulation.
    The detail says why it is selected, excluded or skipped.
    """
    dataset = tagged.dataset
    name = dataset["name"]
    connection = (dataset.get("params") or {}).get("connection") or ""
    dimensions = [
        dimension.get("name", "") for dimension in (dataset.get("partitioning") or {}).get("dimensions") or []
    ]

    is_shared = None if shared_datasets is None else name in shared_datasets
    shared_with = (shared_datasets or {}).get(name, [])
    built_by_recipe = None if datasets_without_recipe is None else name not in datasets_without_recipe

    row: DatasetRow = {
        "name": name,
        "type": dataset.get("type") or "",
        "connection": connection,
        "included_tags": tagged.included_tags,
        "excluded_tags": tagged.excluded_tags,
        "is_shared": is_shared,
        "shared_with": shared_with,
        "built_by_recipe": built_by_recipe,
        "partition_dimensions": dimensions,
        "status": STATUS_TO_CLEAR,
        "skip_code": "",
        # With "All datasets", there is no included tag and nothing to say.
        "detail": describe_match("included", rules.included_match) if rules.included_tags else "",
        "warnings": [],
        "duration": None,
    }

    def skip(code: str, reason: str) -> DatasetRow:
        row["status"], row["skip_code"], row["detail"] = STATUS_SKIPPED, code, reason
        return row

    if tagged.is_excluded:
        row["status"], row["detail"] = STATUS_EXCLUDED, describe_match("excluded", rules.excluded_match)
        return row
    if name == options["recap_dataset"]:
        return skip(SKIP_SUMMARY_DATASET, "Is the summary dataset")
    if dataset.get("managed") is not True:
        # DSS does not manage the data of an external dataset, so it is never cleared.
        return skip(SKIP_EXTERNAL, f"Is external (connection {connection})" if connection else "Is external")
    if is_shared and not options["purge_shared"]:
        unchecked = describe_unchecked(OPTION_LABELS["purge_shared"])
        return skip(SKIP_SHARED, f"Is shared with {format_projects(shared_with)}; {unchecked}")
    if dimensions and not options["purge_partitioned"]:
        unchecked = describe_unchecked(OPTION_LABELS["purge_partitioned"])
        return skip(SKIP_PARTITIONED, f"Is partitioned by {', '.join(dimensions)}; {unchecked}")
    if built_by_recipe is False and not options["purge_without_recipe"]:
        return skip(SKIP_WITHOUT_RECIPE, f"Has no recipe; {describe_unchecked(OPTION_LABELS['purge_without_recipe'])}")

    # To clear: the risks the reader may not expect.
    if is_shared:
        row["warnings"].append(f"Shared with {format_projects(shared_with)}: the projects using it can break")
    if is_shared is None:
        row["warnings"].append(RISK_SHARING_NOT_CHECKED)
    if dimensions:
        row["warnings"].append(f"All partitions are cleared (partitioned by {', '.join(dimensions)})")
    if built_by_recipe is False:
        row["warnings"].append("No recipe builds it: its data cannot be rebuilt")
    return row


def read_clear_response(response: Any) -> tuple[str, str]:
    """Return the status and the messages of DSS after a clear.

    clear() does not raise when DSS cannot clear the data: the HTTP call still succeeds and only the
    response says so. Do not read "success" here: it is also false after a clear that worked, when
    DSS has no message to give.

    :raises TypeError: if the response is not a dict
    """
    if not isinstance(response, dict):
        raise TypeError(f"unexpected answer {str(response)[:200]!r}")

    messages = []
    for message in response.get("messages") or []:
        text = message.get("details") or message.get("message") or ""
        severity = message.get("severity") or ""
        if text:
            messages.append(f"{severity}: {text}" if severity else text)
    detail = " | ".join(messages)

    if response.get("error") or response.get("fatal"):
        return STATUS_FAILED, detail or "DSS reported an error without any message."
    return STATUS_CLEARED, detail


def clear_dataset(project: Any, dataset_name: str) -> tuple[str, str, float]:
    """Clear one dataset. A failure is reported, not raised, so the run can go on with the next datasets.

    :returns: the status, the messages of DSS or the error, and the duration in seconds
    """
    start_time = time.time()
    try:
        response = project.get_dataset(dataset_name).clear()
    except Exception as error:
        return STATUS_FAILED, format_error(error), time.time() - start_time
    duration = time.time() - start_time

    logger.info("Clear response for dataset %s: %s", dataset_name, response)
    try:
        status, detail = read_clear_response(response)
    except Exception as error:
        return STATUS_FAILED, f"DSS answered in an unexpected way, check the dataset: {error}", duration
    return status, detail, duration


def count_by_status(rows: list[DatasetRow]) -> dict[str, int]:
    """Return the number of datasets per status, with every status present."""
    counts = dict.fromkeys(STATUS_LABELS, 0)
    for row in rows:
        counts[row["status"]] += 1
    return counts


def describe_row(row: DatasetRow) -> str:
    """Return the status of a dataset with its detail and risks, for the log."""
    label = TO_CLEAR_LABEL if row["status"] == STATUS_TO_CLEAR else STATUS_LABELS[row["status"]]
    text = f"{row['name']}: {label}"
    if row["detail"]:
        text += f" - {row['detail']}"
    for risk in row["warnings"]:
        text += f" - risk: {risk}"
    return text


def format_tags_are(count: int) -> str:
    """Return "1 tag is" or "2 tags are", to start a sentence."""
    return f"{format_count(count, 'tag')} {'is' if count == 1 else 'are'}"


def build_tag_notices(
    rules: TagRules,
    included_tag_counts: dict[str, int],
    excluded_tag_counts: dict[str, int],
    selected_count: int,
) -> list[Banner]:
    """Return the notices about the tags of the form. They name the tags: no row of the summary dataset can."""
    notices = []

    ignored = rules.ignored_included_tags
    if ignored:
        all_datasets = INCLUDE_CHOICES[INCLUDE_ALL_DATASETS]
        notices.append(
            Banner(
                TONE_MUTED,
                f"{format_count(len(ignored), 'included tag')} ignored.",
                f'"{INCLUDE_LABEL}" is "{all_datasets}": {", ".join(ignored)}.',
            )
        )

    in_both = tags_in_both(rules)
    if in_both:
        they_count = "It counts" if len(in_both) == 1 else "They count"
        notices.append(
            Banner(
                TONE_CAUTION,
                f"{format_tags_are(len(in_both))} both included and excluded.",
                f"{they_count} as excluded: {', '.join(in_both)}.",
            )
        )

    included_on_no_dataset = [tag for tag, count in included_tag_counts.items() if not count]
    excluded_on_no_dataset = [tag for tag, count in excluded_tag_counts.items() if not count]
    if not selected_count:
        if included_on_no_dataset:
            reason = f"Included tags on no dataset: {', '.join(included_on_no_dataset)}."
        elif rules.include == INCLUDE_ALL_DATASETS:
            reason = "This project has no dataset."
        else:
            reason = "No dataset has all the included tags."
        notices.append(Banner(TONE_CAUTION, "No dataset selected.", reason))
    elif included_on_no_dataset or excluded_on_no_dataset:
        # A typo in an excluded tag protects nothing: the datasets it should keep are cleared. Only a
        # notice, on purpose: see docs/adr/0002-an-excluded-tag-on-no-dataset-is-only-a-notice.md.
        tag_lists = []
        if included_on_no_dataset:
            tag_lists.append(f"Included: {', '.join(included_on_no_dataset)}.")
        if excluded_on_no_dataset:
            tag_lists.append(f"Excluded: {', '.join(excluded_on_no_dataset)}.")
        count = len(included_on_no_dataset) + len(excluded_on_no_dataset)
        notices.append(Banner(TONE_CAUTION, f"{format_tags_are(count)} on no dataset.", " ".join(tag_lists)))
    return notices


def run_clearing(
    project: Any,
    project_key: str,
    config: dict[str, Any],
    progress_callback: Callable[[int], None],
    tag_form: TagForm,
) -> dict[str, Any]:
    """Clear the selected datasets and return what the recap needs.

    :param project: project handle from dataiku.api_client()
    :param project_key: key of this project
    :param config: values of the macro form
    :param progress_callback: called with the percentage of datasets processed
    :param tag_form: where the form of the macro gives its tags
    :raises ValueError: if the form is not valid, or gives a value in the tag fields of the other macro, before
        clearing anything
    :raises RunBlockedError: in a real run, if a blocker stops it, before clearing anything
    """
    refuse_tag_fields_of_another_form(config, tag_form.fields, tag_form.other_fields, tag_form.other_macro_label)
    rules = read_tag_rules(config, tag_form.fields)
    options = read_options(config, project_key)
    simulate = options["simulate"]

    logger.info("%s", "Simulation, nothing is cleared" if simulate else "Real run, data is cleared")
    if rules.include == INCLUDE_ALL_DATASETS:
        included = INCLUDE_CHOICES[INCLUDE_ALL_DATASETS]
    else:
        included = f"Included tags ({rules.included_match}): {rules.included_tags}"
    logger.info("%s | excluded tags (%s): %s", included, rules.excluded_match, rules.excluded_tags or "none")
    logger.info("Options: %s", options)

    # Step 1: decide what to do with each dataset, before clearing anything.
    project_datasets = list_project_datasets(project, project_key)
    notices: list[Banner] = []  # What the reader must know. The run goes on.
    blockers: list[Blocker] = []  # Why a real run stops before clearing anything. A simulation shows them.

    shared_datasets: Optional[dict[str, list[str]]] = None
    try:
        shared_datasets = read_shared_datasets(project)
    except Exception as error:
        logger.warning("Could not read the datasets shared with other projects: %s", error)
        if options["purge_shared"]:
            text = f"Shared datasets are cleared too. {describe_dss_error(error)}"
            notices.append(Banner(TONE_CAUTION, "Sharing not checked.", text))
        else:
            label = OPTION_LABELS["purge_shared"]
            action = f'Check "{label}", or ask a project administrator to run the macro.'
            blockers.append(Blocker("sharing", f"{action} {describe_dss_error(error)}"))

    datasets_without_recipe: Optional[set[str]] = None
    try:
        datasets_without_recipe = read_datasets_without_recipe(project)
    except Exception as error:
        logger.warning("Could not read the Flow: %s", error)
        if options["purge_without_recipe"]:
            text = f"Datasets with no recipe are cleared too. {describe_dss_error(error)}"
            notices.append(Banner(TONE_CAUTION, "Recipes not checked.", text))
        else:
            label = OPTION_LABELS["purge_without_recipe"]
            action = f'Check "{label}", or run the macro again.'
            blockers.append(Blocker("recipes", f"{action} {describe_dss_error(error)}"))

    included_tag_counts = {tag: count_datasets_with_tag(project_datasets, tag) for tag in rules.included_tags}
    excluded_tag_counts = {tag: count_datasets_with_tag(project_datasets, tag) for tag in rules.excluded_tags}

    rows = [
        decide(tagged, rules, options, shared_datasets, datasets_without_recipe)
        for tagged in select_datasets(project_datasets, rules)
    ]
    rows.sort(key=lambda row: row["name"])
    notices += build_tag_notices(rules, included_tag_counts, excluded_tag_counts, len(rows))

    for row in rows:
        logger.info("Decision for %s", describe_row(row))
    for notice in notices:
        logger.warning("%s", notice)
    for blocker in blockers:
        logger.warning("A real run stops here: %s", blocker)

    if blockers and not simulate:
        raise RunBlockedError("Nothing was cleared. " + " ".join(str(blocker) for blocker in blockers))

    # Step 2: clear the datasets, one after the other. A simulation only marks them. With "Raise
    # exception", the first failure stops the clearing: the datasets after it are not tried, and the
    # runner ends the run in error.
    stopped = False
    for position, row in enumerate(rows, start=1):
        if row["status"] == STATUS_TO_CLEAR:
            if simulate:
                row["status"] = STATUS_WOULD_BE_CLEARED
            elif stopped:
                row["status"], row["skip_code"] = STATUS_SKIPPED, SKIP_STOPPED
                row["detail"] = "Not tried: the run stopped"
            else:
                row["status"], detail, row["duration"] = clear_dataset(project, row["name"])
                # A message from DSS or an error says more than why the dataset was selected.
                row["detail"] = detail or row["detail"]
                logger.info("[%d/%d] %s, in %.2f s", position, len(rows), describe_row(row), row["duration"])
                if row["status"] == STATUS_FAILED and options["on_error"] == ON_ERROR_STOP:
                    stopped = True
                    logger.error('The run stops at the first error, as "%s" asks', RUN_OPTION_LABELS["on_error"])
        progress_callback(position * 100 // len(rows))

    if not rows:
        progress_callback(100)

    return {
        "simulate": simulate,
        "options": options,
        "included_scope": rules.include,
        "included_tags": rules.included_tags,
        "included_match": rules.included_match,
        "excluded_tags": rules.excluded_tags,
        "excluded_match": rules.excluded_match,
        "included_tag_counts": included_tag_counts,
        "excluded_tag_counts": excluded_tag_counts,
        "sharing_checked": shared_datasets is not None,
        "recipes_checked": datasets_without_recipe is not None,
        "notices": notices,
        "blockers": blockers,
        "scanned_count": len(project_datasets),
        "datasets": rows,
    }
