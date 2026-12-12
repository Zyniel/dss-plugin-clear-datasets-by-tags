"""What the recap of "Clear Datasets by Tags" holds: the JSON recap, the summary dataset, the HTML page."""

from collections import Counter
from typing import Any, NamedTuple, Optional

from core.macro import WorkFailure
from core.project import format_projects
from core.record import RunRecord
from core.tags import INCLUDE_ALL_DATASETS, INCLUDE_LABEL, MATCH_CHOICES
from macros.clear_datasets_by_tags.clearing import (
    OPTION_DEFAULTS,
    OPTION_LABELS,
    RISK_SHARING_NOT_CHECKED,
    SKIP_STOPPED,
    STATUS_CLEARED,
    STATUS_EXCLUDED,
    STATUS_FAILED,
    STATUS_LABELS,
    STATUS_SKIPPED,
    STATUS_WOULD_BE_CLEARED,
    count_by_status,
)
from recap.dataset import format_flag
from recap.html import build_options
from recap.page import (
    ALL_STATUSES,
    COLUMN_LONG_TEXT,
    COLUMN_NUMBER,
    COLUMN_STATUS,
    COLUMN_TAGS,
    ICON_CHECK,
    ICON_CLOCK,
    ICON_CROSS,
    ICON_MINUS,
    ICON_WARNING,
    TONE_CAUTION,
    TONE_DANGER,
    TONE_MUTED,
    TONE_PENDING,
    TONE_SUCCESS,
    Banner,
    Chip,
    Column,
    Metric,
    RecapPage,
    Section,
    Status,
    Table,
)
from recap.text import format_count

# The columns of this macro, after the common columns that the runner writes. Every column is stored as text: see
# write_recap_dataset().
SUMMARY_COLUMNS = [
    "simulate",
    "dataset",
    "dataset_type",
    "status",
    "skip_code",
    "detail",
    "warnings",
    "included_tags",
    "excluded_tags",
    "is_shared",
    "shared_with",
    "built_by_recipe",
    "partition_dimensions",
    "clear_duration_seconds",
]

# The statuses of the table, failures first.
STATUSES = [
    Status(STATUS_FAILED, STATUS_LABELS[STATUS_FAILED], TONE_DANGER, ICON_CROSS),
    Status(STATUS_CLEARED, STATUS_LABELS[STATUS_CLEARED], TONE_SUCCESS, ICON_CHECK),
    Status(STATUS_WOULD_BE_CLEARED, STATUS_LABELS[STATUS_WOULD_BE_CLEARED], TONE_PENDING, ICON_CLOCK),
    Status(STATUS_SKIPPED, STATUS_LABELS[STATUS_SKIPPED], TONE_CAUTION, ICON_WARNING),
    Status(STATUS_EXCLUDED, STATUS_LABELS[STATUS_EXCLUDED], TONE_MUTED, ICON_MINUS),
]

COLUMNS = [
    Column("dataset", "Dataset", width=180, pinned=True),
    Column("status", "Status", COLUMN_STATUS, width=150),
    Column("detail", "Detail", COLUMN_LONG_TEXT, width=220, fill=True),
    Column("included_tags", "Included tags", COLUMN_TAGS, width=220),
    Column("excluded_tags", "Excluded tags", COLUMN_TAGS, width=170),
    Column("type", "Type", width=110),
    Column("duration", "Duration (s)", COLUMN_NUMBER, width=110),
]

# The statuses of a tag in the Tags table. A tag on no dataset first: it selects or excludes nothing, it may be a typo.
TAG_ON_NO_DATASET = "ON_NO_DATASET"
TAG_ON_DATASETS = "ON_DATASETS"
TAG_STATUSES = [
    Status(TAG_ON_NO_DATASET, "On no dataset", TONE_CAUTION, ICON_WARNING),
    Status(TAG_ON_DATASETS, "On datasets", TONE_SUCCESS, ICON_CHECK),
]

# The first columns of the Tags table. A column per figure of a status follows.
TAG_COLUMNS = [
    Column("tag", "Tag", width=150, pinned=True),
    Column("list", "List", width=85),
    Column("status", "Status", COLUMN_STATUS, width=135),
    Column("datasets", "Datasets", COLUMN_NUMBER, width=90),
]

TAGS_NOTE = (
    "Datasets: the datasets of the project with the tag. The other counts: the selected datasets with the tag, "
    "by status. A dataset can carry several tags, so these counts do not add up to the figures."
)

# The options of this macro shown in the recap, in the order of the form. Simulate has its banner.
SHOWN_OPTIONS = ["purge_shared", "purge_partitioned", "purge_without_recipe"]


class TagList(NamedTuple):
    """A list of tags of the form of the run, as its recap shows it: in the settings, and in the Tags table."""

    name: str  # "Included" or "Excluded", as the List column of the Tags table shows it.
    row_field: str  # The field of a dataset row with the tags of this list that the dataset carries.
    match: str  # A key of MATCH_CHOICES.
    tag_counts: dict[str, int]  # The datasets of the project with each tag, in the order of the form.
    highlight_unmatched: bool  # A tag on no dataset stands out in the settings.


def round_duration(duration: Any) -> Any:
    """Return a duration in seconds rounded to the millisecond, or None when nothing was cleared."""
    return None if duration is None else round(duration, 3)


def describe_counts(fields: dict[str, Any]) -> str:
    """Return the totals of the run for the log, for the statuses this kind of run can have."""
    counts = count_by_status(fields["datasets"])
    # A simulation clears nothing, so nothing fails. A real run marks nothing "Cleared (Simulate)".
    other_mode = {STATUS_CLEARED, STATUS_FAILED} if fields["simulate"] else {STATUS_WOULD_BE_CLEARED}
    totals = ", ".join(
        f"{count} {STATUS_LABELS[status].lower()}" for status, count in counts.items() if status not in other_mode
    )
    return f"{totals}, out of {len(fields['datasets'])} selected and {fields['scanned_count']} scanned datasets"


def build_summary(fields: dict[str, Any], record: RunRecord) -> dict[str, Any]:
    """Return the JSON recap of the macro: its fields as plain JSON data, in the order of its automation guide.

    The fields of the run record that sit among them, options with the "Summary" options, duration_seconds and
    recap_dataset, are here too. The runner adds the first five fields and the last two: see finish_page() of
    core/runner.py.
    """
    counts = count_by_status(fields["datasets"])
    return {
        "simulate": fields["simulate"],
        "options": record.all_options(fields["options"]),
        "included_scope": fields["included_scope"],
        "included_tags": fields["included_tags"],
        "included_match": fields["included_match"],
        "excluded_tags": fields["excluded_tags"],
        "excluded_match": fields["excluded_match"],
        "included_tag_counts": fields["included_tag_counts"],
        "excluded_tag_counts": fields["excluded_tag_counts"],
        "sharing_checked": fields["sharing_checked"],
        "recipes_checked": fields["recipes_checked"],
        "notices": [str(notice) for notice in fields["notices"]],
        "blockers": [str(blocker) for blocker in fields["blockers"]],
        "counts": {
            "scanned": fields["scanned_count"],
            "selected": len(fields["datasets"]),
            "cleared": counts[STATUS_CLEARED],
            "would_be_cleared": counts[STATUS_WOULD_BE_CLEARED],
            "failed": counts[STATUS_FAILED],
            "skipped": counts[STATUS_SKIPPED],
            "excluded": counts[STATUS_EXCLUDED],
        },
        "duration_seconds": round(record.duration, 3),
        "recap_dataset": record.summary_dataset,
        "datasets": [
            {
                "name": row["name"],
                "type": row["type"],
                "connection": row["connection"],
                "status": row["status"],
                "skip_code": row["skip_code"],
                "detail": row["detail"],
                "warnings": row["warnings"],
                "included_tags": row["included_tags"],
                "excluded_tags": row["excluded_tags"],
                "is_shared": row["is_shared"],
                "shared_with": row["shared_with"],
                "built_by_recipe": row["built_by_recipe"],
                "partition_dimensions": row["partition_dimensions"],
                "duration_seconds": round_duration(row["duration"]),
            }
            for row in fields["datasets"]
        ],
    }


def build_recap_rows(fields: dict[str, Any]) -> list[list[str]]:
    """Return one row per selected dataset, in the order of SUMMARY_COLUMNS."""
    rows = []
    for row in fields["datasets"]:
        shared_with = format_projects(row["shared_with"]) if row["is_shared"] else ""
        duration = "" if row["duration"] is None else f"{row['duration']:.3f}"
        rows.append(
            [
                format_flag(fields["simulate"]),
                row["name"],
                row["type"],
                row["status"],
                row["skip_code"],
                row["detail"],
                " | ".join(row["warnings"]),
                ", ".join(row["included_tags"]),
                ", ".join(row["excluded_tags"]),
                format_flag(row["is_shared"]),
                shared_with,
                format_flag(row["built_by_recipe"]),
                ", ".join(row["partition_dimensions"]),
                duration,
            ]
        )
    return rows


def describe_failures(fields: dict[str, Any]) -> Optional[WorkFailure]:
    """Return how many datasets could not be cleared and how to list them, or None. The runner decides the rest."""
    counts = count_by_status(fields["datasets"])
    failed, cleared = counts[STATUS_FAILED], counts[STATUS_CLEARED]
    if not failed:
        return None

    not_tried = sum(1 for row in fields["datasets"] if row["skip_code"] == SKIP_STOPPED)
    message = f"{failed} of {format_count(failed + cleared + not_tried, 'dataset')} failed"
    if cleared:
        message += f", {cleared} cleared"
    if not_tried:
        message += f", {not_tried} not tried"
    hint = f'Click "{STATUS_LABELS[STATUS_FAILED]}" to list {"it" if failed == 1 else "them"}.'
    return WorkFailure(f"{message}.", hint)


def build_risk_banners(fields: dict[str, Any]) -> list[Banner]:
    """Return the banner counting the datasets to clear that carry a risk. The table has their risks."""
    final_status = STATUS_WOULD_BE_CLEARED if fields["simulate"] else STATUS_CLEARED
    rows = [row for row in fields["datasets"] if row["status"] == final_status]
    risks = {
        "shared": [row["name"] for row in rows if row["is_shared"]],
        "partitioned": [row["name"] for row in rows if row["partition_dimensions"]],
        "with no recipe": [row["name"] for row in rows if row["built_by_recipe"] is False],
    }
    at_risk = len({name for names in risks.values() for name in names})
    if not at_risk:
        return []

    carry = "carries" if at_risk == 1 else "carry"
    if fields["simulate"]:
        title = f"{format_count(at_risk, 'dataset')} to clear {carry} a risk."
    else:
        title = f"{format_count(at_risk, 'cleared dataset')} {carry} a risk."
    counts = ", ".join(f"{len(names)} {risk}" for risk, names in risks.items() if names)
    return [Banner(TONE_CAUTION, title, f"{counts}.")]


def build_banners(fields: dict[str, Any]) -> list[Banner]:
    """Return the banners of this macro. The shared code adds the notices, the problems and the summary dataset."""
    banners = []
    if fields["simulate"]:
        simulate = OPTION_LABELS["simulate"]
        banners.append(Banner(TONE_PENDING, "Simulation, nothing was cleared.", f'Uncheck "{simulate}" to clear.'))
    banners.extend(
        Banner(TONE_DANGER, f"A real run would stop: {blocker.check} not checked.", blocker.text)
        for blocker in fields["blockers"]
    )
    return banners + build_risk_banners(fields)


def build_metrics(fields: dict[str, Any]) -> list[Metric]:
    """Return the headline figures of the macro. The runner adds the "Duration" figure after them."""
    counts = count_by_status(fields["datasets"])

    def status_metric(status: str) -> Metric:
        # Clicking the figure shows the datasets of this status: it has the label of the table.
        return Metric(STATUS_LABELS[status], str(counts[status]), status)

    metrics = []
    if fields["simulate"]:
        metrics.append(status_metric(STATUS_WOULD_BE_CLEARED))
    else:
        metrics.append(status_metric(STATUS_CLEARED))
        metrics.append(status_metric(STATUS_FAILED))
    metrics.append(status_metric(STATUS_SKIPPED))
    if fields["excluded_tags"]:
        metrics.append(status_metric(STATUS_EXCLUDED))
    metrics.append(Metric("Selected", str(len(fields["datasets"])), ALL_STATUSES))
    metrics.append(Metric("Scanned", str(fields["scanned_count"])))
    return metrics


def build_tag_lists(fields: dict[str, Any]) -> list[TagList]:
    """Return the lists of tags of the run: the included tags, unless it includes all datasets, then the excluded tags.

    An included tag on no dataset selects nothing: it stands out, it may be a typo.
    """
    tag_lists = []
    if fields["included_scope"] != INCLUDE_ALL_DATASETS:
        tag_lists.append(
            TagList("Included", "included_tags", fields["included_match"], fields["included_tag_counts"], True)
        )
    if fields["excluded_tags"]:
        tag_lists.append(
            TagList("Excluded", "excluded_tags", fields["excluded_match"], fields["excluded_tag_counts"], False)
        )
    return tag_lists


def build_tag_section(tag_list: TagList) -> Section:
    """Return a list of tags with how it matches. The Tags table has the number of datasets of each tag."""
    chips = [
        Chip(tag, TONE_CAUTION if tag_list.highlight_unmatched and not count else "")
        for tag, count in tag_list.tag_counts.items()
    ]
    note = f"(Matching {MATCH_CHOICES[tag_list.match]})"
    return Section(f"{tag_list.name} tags", note, chips, in_second_table=True)


def build_sections(fields: dict[str, Any]) -> list[Section]:
    """Return the included tags, or that the run includes all datasets, then the excluded tags."""
    sections = []
    if fields["included_scope"] == INCLUDE_ALL_DATASETS:
        sections.append(Section(INCLUDE_LABEL, text="All datasets of the project."))
    return sections + [build_tag_section(tag_list) for tag_list in build_tag_lists(fields)]


def build_table(fields: dict[str, Any]) -> Table:
    """Return the table of the selected datasets."""
    rows = [
        {
            "dataset": row["name"],
            "status": row["status"],
            # A notice already says that the sharing was not checked: each row does not repeat it.
            "detail": "; ".join(
                part for part in [row["detail"], *row["warnings"]] if part and part != RISK_SHARING_NOT_CHECKED
            ),
            "included_tags": row["included_tags"],
            "excluded_tags": row["excluded_tags"],
            "type": row["type"],
            "duration": round_duration(row["duration"]),
        }
        for row in fields["datasets"]
    ]
    if fields["included_scope"] == INCLUDE_ALL_DATASETS:
        empty_message = "This project has no dataset."
    else:
        empty_message = "No dataset of this project matches the included tags."
    return Table(
        title="Selected datasets",
        columns=COLUMNS,
        statuses=STATUSES,
        rows=rows,
        empty_message=empty_message,
        search_placeholder="Search datasets, tags, details",
        csv_file_name="clear-datasets-by-tags-recap.csv",
    )


def build_tag_table(fields: dict[str, Any], metrics: list[Metric]) -> Optional[Table]:
    """Return one row per tag of the form, or None if the form has no tag.

    A row gives the list of the tag, whether it is on a dataset of the project, how many, then the selected datasets
    with the tag in each status of the figures, from the dataset rows of the run. A count of 0 shows nothing.

    :param metrics: the figures of the run: a column follows each figure of a status, in their order
    """
    tag_lists = build_tag_lists(fields)
    if not tag_lists:
        return None

    statuses = [metric.status for metric in metrics if metric.status in STATUS_LABELS]
    selected: Counter[tuple[str, str, str]] = Counter(
        (tag_list.row_field, tag, row["status"])
        for row in fields["datasets"]
        for tag_list in tag_lists
        for tag in row[tag_list.row_field]
    )
    rows = []
    for tag_list in tag_lists:
        for tag, count in tag_list.tag_counts.items():
            row: dict[str, Any] = {
                "tag": tag,
                "list": tag_list.name,
                "status": TAG_ON_DATASETS if count else TAG_ON_NO_DATASET,
                "datasets": count,
            }
            row.update({status.lower(): selected[(tag_list.row_field, tag, status)] or None for status in statuses})
            rows.append(row)
    # Wide enough for the label and the icons of the header.
    status_columns = [
        Column(status.lower(), STATUS_LABELS[status], COLUMN_NUMBER, width=max(95, 8 * len(STATUS_LABELS[status]) + 20))
        for status in statuses
    ]
    return Table(
        title="Tags",
        columns=TAG_COLUMNS + status_columns,
        statuses=TAG_STATUSES,
        rows=rows,
        empty_message="The form has no tag.",
        search_placeholder="Search tags",
        csv_file_name="clear-datasets-by-tags-tags.csv",
        note=TAGS_NOTE,
    )


def build_recap_page(fields: dict[str, Any], record: RunRecord) -> RecapPage:
    """Return what the HTML recap shows: the selected datasets, and, if the form has tags, the Tags table."""
    metrics = build_metrics(fields)
    return RecapPage(
        banners=build_banners(fields),
        metrics=metrics,
        sections=build_sections(fields),
        table=build_table(fields),
        summary=build_summary(fields, record),
        options=build_options(
            record.all_options(fields["options"]),
            {name: OPTION_LABELS[name] for name in SHOWN_OPTIONS},
            OPTION_DEFAULTS,
        ),
        second_table=build_tag_table(fields, metrics),
    )
