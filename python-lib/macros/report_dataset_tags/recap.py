"""What the recap and the summary dataset of "Report Dataset Tags" hold: the JSON recap, the HTML page, the rows."""

from typing import Any, Optional

from core.macro import WorkFailure
from core.record import RunRecord
from macros.report_dataset_tags.report import (
    OPTION_DEFAULTS,
    OPTION_LABELS,
    STATUS_LABELS,
    STATUS_UNKNOWN,
    STATUS_UNTAGGED,
    STATUS_UNUSED,
    STATUS_USED,
)
from recap.html import build_options
from recap.page import (
    ALL_STATUSES,
    COLUMN_LONG_TEXT,
    COLUMN_NUMBER,
    COLUMN_STATUS,
    ICON_CHECK,
    ICON_CIRCLE,
    ICON_CROSS,
    ICON_WARNING,
    TONE_CAUTION,
    TONE_DANGER,
    TONE_MUTED,
    TONE_SUCCESS,
    Chip,
    Column,
    Metric,
    RecapPage,
    Section,
    Status,
    Table,
)
from recap.text import format_count, round_duration

# The columns of this macro, after the common columns that the runner writes: one row per tag and dataset. An unused
# tag has a row with no dataset, and a dataset with no tag has a row with no tag. Every column is stored as text: see
# write_summary_dataset().
SUMMARY_COLUMNS = [
    "tag",
    "tag_category",
    "tag_status",
    "dataset",
    "dataset_type",
]

# The rows of the datasets with no tag have an empty tag, so that no real tag can be taken for them.
NO_TAG = ""

# The statuses of the table, the ones to look at first.
STATUSES = [
    Status(STATUS_UNKNOWN, STATUS_LABELS[STATUS_UNKNOWN], TONE_DANGER, ICON_CROSS),
    Status(STATUS_UNTAGGED, STATUS_LABELS[STATUS_UNTAGGED], TONE_CAUTION, ICON_WARNING),
    Status(STATUS_UNUSED, STATUS_LABELS[STATUS_UNUSED], TONE_MUTED, ICON_CIRCLE),
    Status(STATUS_USED, STATUS_LABELS[STATUS_USED], TONE_SUCCESS, ICON_CHECK),
]

# "Aggregate by tag" checked: one row per tag, with its datasets.
COLUMNS_BY_TAG = [
    Column("tag", "Tag", width=200, pinned=True),
    Column("status", "Status", COLUMN_STATUS, width=120),
    Column("detail", "Detail", COLUMN_LONG_TEXT, width=200),
    Column("dataset_count", "Datasets", COLUMN_NUMBER, width=100),
    Column("datasets", "Dataset names", COLUMN_LONG_TEXT, width=280, fill=True),
    Column("category", "Category", width=140),
]

# "Aggregate by tag" unchecked: one row per tag and dataset, as in the summary dataset.
COLUMNS_BY_TAG_AND_DATASET = [
    Column("tag", "Tag", width=200, pinned=True),
    Column("status", "Status", COLUMN_STATUS, width=120),
    Column("dataset", "Dataset", width=200),
    Column("type", "Type", width=120),
    Column("category", "Category", width=140),
    Column("detail", "Detail", COLUMN_LONG_TEXT, width=220, fill=True),
]


def count_totals(fields: dict[str, Any]) -> dict[str, int]:
    """Return the totals of the run: datasets, tags, and tags per status."""
    statuses = [row["status"] for row in fields["tags"]]
    return {
        "datasets": fields["scanned_count"],
        "tagged": fields["scanned_count"] - len(fields["untagged_datasets"]),
        "untagged": len(fields["untagged_datasets"]),
        "tags": len(statuses),
        "used": statuses.count(STATUS_USED),
        "unknown": statuses.count(STATUS_UNKNOWN),
        "unused": statuses.count(STATUS_UNUSED),
    }


def describe_counts(fields: dict[str, Any]) -> str:
    """Return the totals of the run for the log."""
    counts = count_totals(fields)
    return (
        f"{counts['datasets']} datasets, {counts['untagged']} with no tag; {counts['tags']} tags: "
        f"{counts['used']} used, {counts['unknown']} unknown, {counts['unused']} unused"
    )


def build_json_recap(fields: dict[str, Any], record: RunRecord) -> dict[str, Any]:
    """Return the JSON recap of the macro: its fields as plain JSON data, in the order of its automation guide.

    The fields of the run record that sit among them, options with the "Summary" options, duration_seconds and
    recap_dataset, are here too. The runner adds the first five fields and the last two: see finish_page() of
    core/runner.py.
    """
    return {
        "options": record.all_options(fields["options"]),
        "categories_checked": fields["categories_checked"],
        "notices": [str(notice) for notice in fields["notices"]],
        "counts": count_totals(fields),
        "duration_seconds": round_duration(record.duration),
        "recap_dataset": record.summary_dataset,
        "tags": [
            {
                "tag": row["tag"],
                "category": row["category"],
                "status": row["status"],
                "detail": row["detail"],
                "dataset_count": len(row["datasets"]),
                "datasets": row["datasets"],
            }
            for row in fields["tags"]
        ],
        "untagged_datasets": fields["untagged_datasets"],
    }


def build_summary_rows(fields: dict[str, Any]) -> list[list[str]]:
    """Return the rows of the summary dataset, in the order of SUMMARY_COLUMNS."""
    types = fields["dataset_types"]
    rows = [
        [row["tag"], row["category"], row["status"], name, types.get(name, "")]
        for row in fields["tags"]
        for name in row["datasets"] or [""]
    ]
    rows.extend([NO_TAG, "", STATUS_UNTAGGED, name, types.get(name, "")] for name in fields["untagged_datasets"])
    return rows


def describe_failures(fields: dict[str, Any]) -> Optional[WorkFailure]:
    """Return None: this macro only reads, so nothing in its work can fail. Only the summary dataset can."""
    return None


def build_metrics(fields: dict[str, Any]) -> list[Metric]:
    """Return the headline figures of the macro: the tags by status, the datasets with no tag, then the facts.

    The runner adds the "Duration" figure after them.
    """
    counts = count_totals(fields)
    metrics = [
        Metric("Tags", str(counts["tags"]), ALL_STATUSES),
        Metric("Used", str(counts["used"]), STATUS_USED),
    ]
    if fields["categories_checked"]:
        metrics.append(Metric("Unknown", str(counts["unknown"]), STATUS_UNKNOWN))
    if fields["options"]["show_unused_tags"]:
        metrics.append(Metric("Unused", str(counts["unused"]), STATUS_UNUSED))
    return [
        *metrics,
        Metric("Untagged", str(counts["untagged"]), STATUS_UNTAGGED),
        Metric("Datasets", str(counts["datasets"])),
        Metric("Tagged", str(counts["tagged"])),
    ]


def build_category_chips(fields: dict[str, Any]) -> list[Chip]:
    """Return one chip per category on the datasets, with its tags and datasets. An unknown category stands out."""
    tags_by_category: dict[str, int] = {}
    datasets_by_category: dict[str, set[str]] = {}
    for row in fields["tags"]:
        if row["category"] and row["datasets"]:
            tags_by_category[row["category"]] = tags_by_category.get(row["category"], 0) + 1
            datasets_by_category.setdefault(row["category"], set()).update(row["datasets"])
    known = fields["known_categories"]  # None when the categories could not be read.
    return [
        Chip(
            f"{category}: {format_count(tags_by_category[category], 'tag')}, "
            f"{format_count(len(datasets_by_category[category]), 'dataset')}",
            TONE_CAUTION if known is not None and category not in known else "",
        )
        for category in sorted(tags_by_category, key=str.lower)
    ]


def build_sections(fields: dict[str, Any]) -> list[Section]:
    """Return the tag categories on the datasets."""
    category_chips = build_category_chips(fields)
    return [
        Section(
            "Tag categories", chips=category_chips, text="" if category_chips else "No category tag on the datasets."
        ),
    ]


def build_rows_by_tag(fields: dict[str, Any]) -> list[dict[str, Any]]:
    """Return one row per tag, and one row with an empty tag for the datasets with no tag.

    Dataset names are plain text.
    """
    rows = [
        {
            "tag": row["tag"],
            "status": row["status"],
            "detail": row["detail"],
            "dataset_count": len(row["datasets"]),
            "datasets": ", ".join(row["datasets"]),
            "category": row["category"],
        }
        for row in fields["tags"]
    ]
    if fields["untagged_datasets"]:
        rows.append(
            {
                "tag": NO_TAG,
                "status": STATUS_UNTAGGED,
                "detail": "Datasets with no tag",
                "dataset_count": len(fields["untagged_datasets"]),
                "datasets": ", ".join(fields["untagged_datasets"]),
                "category": "",
            }
        )
    return rows


def build_rows_by_tag_and_dataset(fields: dict[str, Any]) -> list[dict[str, Any]]:
    """Return one row per tag and dataset.

    An unused tag has a row with no dataset, and a dataset with no tag has a row with no tag.
    """
    types = fields["dataset_types"]
    rows = [
        {
            "tag": row["tag"],
            "status": row["status"],
            "dataset": name,
            "type": types.get(name, ""),
            "category": row["category"],
            "detail": row["detail"],
        }
        for row in fields["tags"]
        for name in row["datasets"] or [""]
    ]
    rows += [
        {
            "tag": NO_TAG,
            "status": STATUS_UNTAGGED,
            "dataset": name,
            "type": types.get(name, ""),
            "category": "",
            "detail": "No tag",
        }
        for name in fields["untagged_datasets"]
    ]
    return rows


def build_table(fields: dict[str, Any]) -> Table:
    """Return the table, with one row per tag, or one row per tag and dataset."""
    if fields["options"]["aggregate_by_tag"]:
        title, columns, rows = "Tags", COLUMNS_BY_TAG, build_rows_by_tag(fields)
    else:
        title, columns, rows = "Tags and datasets", COLUMNS_BY_TAG_AND_DATASET, build_rows_by_tag_and_dataset(fields)
    return Table(
        title=title,
        columns=columns,
        statuses=STATUSES,
        rows=rows,
        empty_message="This project has no dataset and no tag.",
        search_placeholder="Search tags, datasets, details",
        csv_file_name="report-dataset-tags-recap.csv",
    )


def build_recap_page(fields: dict[str, Any], record: RunRecord) -> RecapPage:
    """Return what the HTML recap shows."""
    return RecapPage(
        banners=[],
        metrics=build_metrics(fields),
        sections=build_sections(fields),
        table=build_table(fields),
        json_recap=build_json_recap(fields, record),
        options=build_options(record.all_options(fields["options"]), OPTION_LABELS, OPTION_DEFAULTS),
    )
