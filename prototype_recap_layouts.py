# ruff: noqa
"""PROTOTYPE, throwaway, never shipped: compares layouts of the HTML recap of a run.

Question: what should the recap look like, so that the figures stay on one line and the options take less
room, without losing what a reader needs to see?

Each variant takes the RecapPage that the real code builds, from real runs of the macros on fake projects,
and lays it out its own way. The variants and their CSS live only in this file. The real recap is
python-lib/recap/html.py: this file does not change it.

Run:  uv run python prototype_recap_layouts.py
Open: dist/prototype-recap-layouts.html (it needs the internet, for AG Grid and the font of DSS)
"""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "python-lib"), str(ROOT / "tests")]

from core.options import ON_ERROR_CONTINUE  # noqa: E402
from core.problems import add_summary_dataset_problem, with_problems  # noqa: E402
from core.runner import run_recap, save_recap  # noqa: E402
from macros.clear_datasets_by_tags import MACRO as CLEAR  # noqa: E402
from macros.report_dataset_tags import MACRO as REPORT  # noqa: E402
from recap.html import (  # noqa: E402
    BANNER_ORDER,
    STYLE,
    build_run_banners,
    escape_text,
    read_grid_cdn,
    render_banner,
    render_chip,
    render_grid_script,
    render_recap_html,
    render_table,
)
from recap.page import (  # noqa: E402
    ALL_STATUSES,
    COLUMN_NUMBER,
    COLUMN_STATUS,
    ICON_CHECK,
    ICON_WARNING,
    TONE_CAUTION,
    TONE_SUCCESS,
    Chip,
    Column,
    Metric,
    RecapPage,
    Section,
    Status,
    Table,
)
from recap.text import format_started_at  # noqa: E402
from support.fakes import PROJECT_KEY, FakeProject, FakeRecapDataset, make_dataset  # noqa: E402

OUTPUT = ROOT / "dist" / "prototype-recap-layouts.html"

# ---------------------------------------------------------------------------------------------------------------
# Scenarios: real runs of the macros on fake projects.
# ---------------------------------------------------------------------------------------------------------------


class Scenario:
    """A run to lay out: its recap, its page, and the option chips a run with the default options shows."""

    def __init__(
        self, key: str, name: str, macro: Any, project: FakeProject, tags: dict, options: dict, duration: float = 0.0
    ) -> None:
        self.key = key
        self.name = name
        self.recap, self.page = run(macro, project, {**tags, **options}, duration)
        # The default value of each option. The options of the summary dataset show only with a summary dataset:
        # their defaults come from a second run that has one, the name of the dataset from the first.
        self.defaults: dict[str, str] = {}
        with_summary = {"recap_to_dataset": True, "recap_dataset": "any"}
        for config in (tags, {**tags, **with_summary}):
            for chip in options_section(run(macro, project, config, duration)[1]).chips:
                key, _, value = chip.text.partition(": ")
                self.defaults.setdefault(key, value)
        self.load_description(macro)

    def is_changed(self, chip_text: str) -> bool:
        """Return whether an option chip, "label: value", shows another value than the default."""
        key, _, value = chip_text.partition(": ")
        return self.defaults.get(key) != value

    def load_description(self, macro: Any) -> None:
        """Read the description of the macro, shown under the title of the DSS dialog."""
        meta = json.loads((ROOT / "python-runnables" / macro.id / "runnable.json").read_text(encoding="utf-8"))
        self.description = meta["meta"]["description"]


def run(macro: Any, project: FakeProject, config: dict, duration: float) -> tuple[dict, RecapPage]:
    """Run a macro as core/runner.py does, and return its recap and its page with the problems."""
    recap = run_recap(macro, project, PROJECT_KEY, config, lambda _: None, run_by="admin")
    recap.update(project_key="SALES", started_at="2026-12-06T11:26:50Z")
    if duration:
        recap["duration"] = duration
    if recap["options"]["recap_dataset"]:
        recap["recap_dataset_result"] = save_recap(macro, recap, lambda _name: FakeRecapDataset())
        add_summary_dataset_problem(recap)
    return recap, with_problems(macro.build_recap_page(recap), recap)


def demo_datasets() -> list[dict]:
    """The SALES project of the README screenshots."""
    return [
        make_dataset("customers_upload", [], managed=False),
        make_dataset("orders_upload", ["Stage:Raw"], managed=False),
        make_dataset("crm_extract", ["temporary", "Stage:Raw"], managed=False),
        make_dataset("raw_customers", ["temporary", "Stage:Raw"]),
        make_dataset("raw_orders", ["temporary", "Stage:Raw"]),
        make_dataset("orders_prepared", ["temporary", "Stage:Prepared"]),
        make_dataset("orders_by_month", ["temporary", "keep", "Stage:Ouput"]),
        make_dataset("sales_report", ["Stage:Output"]),
        make_dataset("country_lookup", ["temporary", "Owner:Finance"]),
        make_dataset("manual_targets", ["temporary"]),
        make_dataset("web_logs", ["temporary"], partitioned=True),
    ]


def build_scenarios() -> list[Scenario]:
    """Return the runs the variants are judged on: from the README demo to the densest recaps."""
    simulation = Scenario(
        "simulation",
        "Simulation, README demo (6 figures)",
        CLEAR,
        FakeProject(
            demo_datasets(), shared={"country_lookup": ["FINANCE"]}, without_recipe=["manual_targets", "web_logs"]
        ),
        {"included_tags": ["temporary"], "excluded_tags": ["keep"]},
        {},
    )

    real_datasets = [make_dataset(f"source_{index:02d}", ["Stage:Raw"], managed=index % 3 != 0) for index in range(30)]
    real_datasets += [
        make_dataset(name, tags, managed=managed, partitioned=partitioned)
        for name, tags, managed, partitioned in [
            ("stg_orders", ["temporary"], True, False),
            ("stg_customers", ["temporary"], True, False),
            ("stg_payments", ["temporary"], True, False),
            ("stg_refunds", ["temporary"], True, False),
            ("stg_invoices", ["temporary"], True, False),
            ("tmp_join_orders_customers", ["scratch"], True, False),
            ("tmp_dedup_customers", ["scratch"], True, False),
            ("tmp_country_lookup", ["scratch", "Stage:Prepared"], True, False),
            ("web_logs_daily", ["temporary"], True, True),
            ("clickstream_hourly", ["temporary"], True, True),
            ("tmp_scores", ["scratch"], True, False),
            ("crm_extract", ["temporary"], False, False),
            ("erp_extract", ["temporary"], False, False),
            ("manual_targets", ["scratch"], True, False),
            ("orders_by_month", ["temporary", "keep"], True, False),
            ("customer_360", ["scratch", "keep"], True, False),
        ]
    ]
    real = Scenario(
        "real",
        "Real run, failures and a summary dataset (7 figures)",
        CLEAR,
        FakeProject(
            real_datasets,
            shared={"tmp_country_lookup": ["FINANCE", "MARKETING"]},
            without_recipe=["manual_targets"],
            clear_answers={
                "stg_payments": RuntimeError("Connection refused: pg_prod is not reachable"),
                "stg_refunds": RuntimeError("Permission denied for table stg_refunds"),
            },
        ),
        {"included_tags": ["temporary", "scratch", "tmp_old"], "excluded_tags": ["keep", "golden"]},
        {
            "simulate": False,
            "purge_partitioned": True,
            "on_error": ON_ERROR_CONTINUE,
            "recap_to_dataset": True,
            "recap_dataset": "clear_runs",
            "recap_append": True,
        },
        duration=74.6,
    )

    included = [
        "tmp",
        "scratch",
        "staging",
        "Stage:Raw",
        "Stage:Prepared",
        "sandbox",
        "test",
        "poc",
        "draft",
        "backup_2025",
        "export_old",
        "cache",
        "intermediate",
        "tmp_old",
    ]
    excluded = ["keep", "golden", "pii_audit", "Owner:Finance", "contract"]
    many = [
        make_dataset(
            f"ds_{index:02d}_{included[index % 13]}",
            [included[index % 13]] + ([excluded[index % 5]] if index % 7 == 0 else []),
        )
        for index in range(40)
    ]
    tags = Scenario(
        "tags",
        "Simulation, 14 included and 5 excluded tags (CSV variant)",
        CLEAR,
        FakeProject(many),
        {"included_tags": included, "excluded_tags": excluded, "included_match": "ANY"},
        {"purge_partitioned": True},
    )

    prefixes = ["tmp", "scratch", "staging", "sandbox", "test", "poc", "draft", "backup", "export", "cache", "wip"]
    suffixes = ["", "_2024", "_2025", "_old", "_marketing", "_finance_reporting"]
    lots_included = [prefix + suffix for suffix in suffixes for prefix in prefixes][:60]
    lots_included += ["Stage:Raw", "Stage:Prepared", "Owner:Data Engineering", "Lifecycle:Expired"]
    lots_excluded = [
        "keep",
        "golden",
        "pii",
        "contract",
        "certified",
        "Owner:Finance",
        "Owner:Legal",
        "prod_feed",
        "regulatory_2025",
        "sla_gold",
        "audit_trail",
        "do_not_delete",
        "customer_master",
        "reference_data",
        "ml_training_set",
        "Stage:Output",
        "Lifecycle:Retained",
        "gdpr_hold",
        "board_reporting",
        "keep_until_2027",
    ]
    # The last 6 included and the last 3 excluded tags are on no dataset.
    lots = [
        make_dataset(
            f"{lots_included[index % 58].split(':')[-1].lower().replace(' ', '_')}_{index:03d}",
            [lots_included[index % 58]] + ([lots_excluded[(index // 9) % 18]] if index % 9 == 0 else []),
            partitioned=index % 23 == 0,
        )
        for index in range(150)
    ]
    many = Scenario(
        "many",
        "Simulation, 64 included and 20 excluded tags",
        CLEAR,
        FakeProject(lots),
        {"included_tags": lots_included, "excluded_tags": lots_excluded, "included_match": "ANY"},
        {"purge_partitioned": True},
    )

    report = Scenario(
        "report",
        "Report Dataset Tags (8 figures)",
        REPORT,
        FakeProject(
            demo_datasets(),
            tag_categories={"Stage": ["Raw", "Prepared", "Output"]},
            project_tags=sorted({tag for dataset in demo_datasets() for tag in dataset["tags"]} | {"archive"}),
        ),
        {},
        {"aggregate_by_tag": True},
    )
    return [simulation, real, tags, many, report]


# ---------------------------------------------------------------------------------------------------------------
# Pieces the variants share.
# ---------------------------------------------------------------------------------------------------------------


def options_section(page: RecapPage) -> Section:
    """Return the Options section of a page."""
    return next(section for section in page.sections if section.title == "Options")


def other_sections(page: RecapPage) -> list[Section]:
    """Return the sections that are not the options: the tags, or the tag categories."""
    return [section for section in page.sections if section.title != "Options"]


def all_banners(recap: dict, page: RecapPage) -> str:
    """Return the HTML of the banners, in the order of the real recap."""
    banners = sorted(
        [*page.banners, *build_run_banners(recap), *page.problem_banners],
        key=lambda banner: BANNER_ORDER.index(banner.tone),
    )
    return "".join(render_banner(banner) for banner in banners)


def context(recap: dict, extra: str = "") -> str:
    """Return the context line: macro, project, who ran it and when, then any extra text."""
    parts = [
        escape_text(recap["macro_label"]),
        f"Project {escape_text(recap['project_key'])}",
        f"Run by {escape_text(recap['run_by'] or 'unknown user')}",
        f"Started {escape_text(format_started_at(recap['started_at']))}",
    ]
    if extra:
        parts.append(extra)
    return f'<p class="dtp-context">{" · ".join(parts)}</p>'


def tone_of(metric: Metric, page: RecapPage) -> str:
    """Return the colour of a figure: its own, or the one of its status in the table."""
    tones = {status.code: status.tone for status in page.table.statuses}
    return metric.tone or tones.get(metric.status, "")


def figure(metric: Metric, page: RecapPage, inner: str, extra_class: str = "") -> str:
    """Return a figure the grid script can filter on: class dtp-metric with data-status, as in the real recap."""
    status = f' data-status="{escape_text(metric.status)}"' if metric.status else ""
    classes = " ".join(part for part in ["dtp-metric", extra_class] if part)
    return f'<span class="{classes}"{status}>{inner}</span>'


def number(metric: Metric, page: RecapPage) -> str:
    """Return the value of a figure, in its colour."""
    tone = tone_of(metric, page)
    return f'<b class="{"dtp-" + tone if tone else ""}">{escape_text(metric.value)}</b>'


def split_bar(page: RecapPage, css_class: str) -> str:
    """Return a thin bar of the share of each status, when the statuses add up to the "all" figure."""
    status_metrics = [metric for metric in page.metrics if metric.status and metric.status != ALL_STATUSES]
    all_metric = next((metric for metric in page.metrics if metric.status == ALL_STATUSES), None)
    total = sum(int(metric.value) for metric in status_metrics)
    if not all_metric or not total or total != int(all_metric.value):
        return ""
    parts = "".join(
        f'<span class="proto-fill-{tone_of(metric, page) or "muted"}" style="flex: {metric.value}" '
        f'title="{escape_text(metric.label)}: {escape_text(metric.value)}"></span>'
        for metric in status_metrics
        if int(metric.value)
    )
    return f'<div class="{css_class}" aria-hidden="true">{parts}</div>'


def chips(section: Section, limit: int = 0) -> str:
    """Return the chips of a section, or its text. With a limit, the chips after it become "+N more"."""
    if not section.chips:
        return escape_text(section.text)
    shown = section.chips[:limit] if limit else section.chips
    more = len(section.chips) - len(shown)
    html = "".join(render_chip(chip) for chip in shown)
    if more:
        html += f'<span class="proto-more">+{more} more</span>'
    return html


def matching(section: Section) -> str:
    """Return "Any" or "All" from the note "(Matching Any)" of a tag section, or ""."""
    return section.note.strip("()").replace("Matching ", "")


def option_rows(scenario: Scenario, key_tag: str, value_tag: str) -> str:
    """Return each option as a key and a value. An option that is not at its default stands out."""
    rows = []
    for chip in options_section(scenario.page).chips:
        key, _, value = chip.text.partition(": ")
        changed = ' class="proto-changed"' if scenario.is_changed(chip.text) else ""
        rows.append(
            f"<{key_tag}>{escape_text(key)}</{key_tag}><{value_tag}{changed}>{escape_text(value)}</{value_tag}>"
        )
    return "".join(rows)


def tag_rows(scenario: Scenario, key_tag: str, value_tag: str) -> str:
    """Return each tag section as a key, with how it matches, and its chips."""
    rows = []
    for section in other_sections(scenario.page):
        match = f" <small>{escape_text(matching(section))}</small>" if section.note else ""
        rows.append(
            f"<{key_tag}>{escape_text(section.title)}{match}</{key_tag}><{value_tag}>{chips(section)}</{value_tag}>"
        )
    return "".join(rows)


def table_parts(page: RecapPage) -> tuple[str, str]:
    """Return the title of the table and the rest of it, so that a variant can put something between them."""
    return split_table(page.table)


def split_table(table: Table) -> tuple[str, str]:
    """Return the title of a table and the rest of it: the static table and the JSON block of its rows."""
    html = render_table(table)
    marker = '<div class="dtp-static-table">'
    if marker not in html:
        return "", html
    title, rest = html.split(marker, 1)
    return title, marker + rest


def wrap(root_id: str, css_class: str, page: RecapPage, body: str) -> str:
    """Return the root of a recap with its body, then the real grid script."""
    return (
        f'<div class="dtp-recap {css_class}" id="{root_id}" ng-non-bindable>{body}</div>'
        f"{render_grid_script(root_id, page.table, read_grid_cdn(None))}"
    )


# ---------------------------------------------------------------------------------------------------------------
# The Tags view of the table (G and H).
# ---------------------------------------------------------------------------------------------------------------

TAG_COUNT = re.compile(r" \(\d+\)$")
TAG_UNUSED = Status("UNUSED", "On no dataset", TONE_CAUTION, ICON_WARNING)
TAG_USED = Status("USED", "On datasets", TONE_SUCCESS, ICON_CHECK)


def tags_table(scenario: Scenario) -> Table:
    """Return one row per tag of the form: its list, whether it is on a dataset, and its datasets by status.

    The datasets by status come from the rows of the dataset table, so they need no new call to DSS.
    """
    page, recap = scenario.page, scenario.recap
    figure_statuses = {metric.status for metric in page.metrics}
    shown = [status for status in page.table.statuses if status.code in figure_statuses]
    by_tag: dict = defaultdict(Counter)
    for row in page.table.rows:
        for list_name, field in (("Included", "included_tags"), ("Excluded", "excluded_tags")):
            for tag in row.get(field) or []:
                by_tag[(list_name, tag)][row["status"]] += 1
    rows = []
    for list_name, counts in (("Included", recap["included_tag_counts"]), ("Excluded", recap["excluded_tag_counts"])):
        for tag, count in counts.items():
            row = {
                "tag": tag,
                "list": list_name,
                "status": TAG_USED.code if count else TAG_UNUSED.code,
                "datasets": count,
            }
            for status in shown:
                row[f"n_{status.code}"] = by_tag[(list_name, tag)].get(status.code) or None
            rows.append(row)
    rows.sort(key=lambda row: row["status"] != TAG_UNUSED.code)
    columns = [
        Column("tag", "Tag", width=150, pinned=True),
        Column("list", "List", width=85),
        Column("status", "Status", COLUMN_STATUS, width=140),
        Column("datasets", "Datasets", COLUMN_NUMBER, width=95),
    ] + [
        Column(f"n_{status.code}", status.label, COLUMN_NUMBER, width=max(90, 8 * len(status.label) + 30))
        for status in shown
    ]
    return Table("Tags", columns, [TAG_UNUSED, TAG_USED], rows, "No tag in the form.", "Search tags", "tags.csv")


def tag_names(section: Section, root_id: str, limit: int = 6) -> str:
    """Return the tags of a section as chips, without their counts, capped; "+N more" opens the Tags view."""
    shown = section.chips[:limit]
    html = "".join(render_chip(Chip(TAG_COUNT.sub("", chip.text), chip.tone)) for chip in shown)
    more = len(section.chips) - len(shown)
    if more:
        html += f'<label class="pt-more" for="{root_id}-view-tags">+{more} more</label>'
    return html or escape_text(section.text)


def linked_tag_rows(scenario: Scenario, root_id: str) -> str:
    """Return each tag section as a key and its capped tag names, for a key-value list."""
    rows = []
    for section in other_sections(scenario.page):
        match = f" <small>{escape_text(matching(section))}</small>" if section.note else ""
        rows.append(f"<dt>{escape_text(section.title)}{match}</dt><dd>{tag_names(section, root_id)}</dd>")
    return "".join(rows)


def views(scenario: Scenario, root_id: str) -> str:
    """Return the table as two views, "Selected datasets" and "Tags", switched by radio buttons: no script needed."""
    page = scenario.page
    tags = tags_table(scenario)
    _, datasets_html = table_parts(page)
    _, tags_html = split_table(tags)
    note = (
        '<p class="pt-note">A dataset can carry several tags, so these counts do not add up to the figures. '
        "Each count is the number of datasets with the tag.</p>"
    )
    return (
        '<div class="pt-views">'
        f'<input type="radio" class="pt-radio pt-r-datasets" name="{root_id}-view" id="{root_id}-view-datasets" checked>'
        f'<input type="radio" class="pt-radio pt-r-tags" name="{root_id}-view" id="{root_id}-view-tags">'
        '<div class="pt-switch">'
        f'<label class="pt-l-datasets" for="{root_id}-view-datasets">{escape_text(page.table.title)}'
        f" <b>{len(page.table.rows)}</b></label>"
        f'<label class="pt-l-tags" for="{root_id}-view-tags">Tags <b>{len(tags.rows)}</b></label>'
        "</div>"
        f'<div class="pt-view pt-view-datasets">{datasets_html}</div>'
        f'<div class="pt-view pt-view-tags" id="{root_id}-tags">{note}{tags_html}</div>'
        "</div>"
    )


def wrap_with_views(root_id: str, css_class: str, scenario: Scenario, body: str) -> str:
    """Return the root of a recap with two views, the grid script of each, and a script for the figures.

    The grid script of the datasets takes the whole recap, for the figures; the one of the tags only its view.
    Clicking a figure shows the datasets view again, since the figures filter the datasets.
    """
    back = (
        "<script>(function () { var root = document.getElementById(%s); var radio = document.getElementById(%s);"
        ' Array.prototype.forEach.call(root.querySelectorAll(".dtp-metric[data-status]"), function (metric) {'
        ' metric.addEventListener("click", function () { radio.checked = true; }); }); })();</script>'
    ) % (json.dumps(root_id), json.dumps(root_id + "-view-datasets"))
    return (
        wrap(root_id, css_class + " proto-views", scenario.page, body)
        + render_grid_script(f"{root_id}-tags", tags_table(scenario), read_grid_cdn(None))
        + back
    )


# ---------------------------------------------------------------------------------------------------------------
# The variants.
# ---------------------------------------------------------------------------------------------------------------


def variant_current(scenario: Scenario, root_id: str) -> str:
    """0: the recap as shipped, from the real code."""
    recap = {**scenario.recap, "run_id": root_id.replace("dtp-recap-", "")}
    return render_recap_html(recap, scenario.page)


def strip(page: RecapPage) -> str:
    """Return the figures as one segmented bar, the facts on its right, and the thin bar of the split under it."""
    filters = [metric for metric in page.metrics if metric.status]
    facts = [metric for metric in page.metrics if not metric.status]
    segments = "".join(
        figure(metric, page, f"{number(metric, page)} {escape_text(metric.label)}") for metric in filters
    )
    fact_text = " · ".join(f"<b>{escape_text(m.value)}</b> {escape_text(m.label)}" for m in facts)
    return (
        f'<div class="pa-strip"><div class="pa-segs" data-figs>{segments}</div>'
        f'<div class="pa-facts">{fact_text}</div></div>' + split_bar(page, "pa-bar")
    )


def folded_settings(scenario: Scenario, views_root: str = "") -> str:
    """Return the settings folded into one line: the tags, and only the options changed from their defaults.

    Clicking the line shows every setting as a key-value list. With views_root, the tags show without their
    counts, which the Tags view of the table gives, and "+N more" opens that view.
    """
    page = scenario.page
    summary_parts = []
    for section in other_sections(page):
        match = f" ({escape_text(matching(section))})" if section.note else ""
        tags = tag_names(section, views_root) if views_root else chips(section, 6)
        summary_parts.append(f'<span class="pb-item">{escape_text(section.title)}{match}: {tags}</span>')
    changed = [chip for chip in options_section(page).chips if scenario.is_changed(chip.text)]
    if changed:
        changed_html = "".join(
            f'<span class="dtp-tag proto-changed-chip">{escape_text(c.text)}</span>' for c in changed
        )
        summary_parts.append(f'<span class="pb-item">Options changed: {changed_html}</span>')
    else:
        summary_parts.append('<span class="pb-item">Options: all at their defaults</span>')
    return (
        '<details class="pb-settings"><summary><span class="pb-summary">'
        + "".join(summary_parts)
        + '</span></summary><dl class="pb-kv">'
        + (linked_tag_rows(scenario, views_root) if views_root else tag_rows(scenario, "dt", "dd"))
        + option_rows(scenario, "dt", "dd")
        + "</dl></details>"
    )


def variant_strip(scenario: Scenario, root_id: str) -> str:
    """A: the same order, made compact. The figures are one segmented bar, the settings labelled rows."""
    page = scenario.page
    settings = f'<span class="pa-key">Options</span><span>{chips(options_section(page))}</span>' + tag_rows(
        scenario, 'span class="pa-key"', "span"
    ).replace('</span class="pa-key">', "</span>")
    title, table = table_parts(page)
    body = (
        context(scenario.recap)
        + all_banners(scenario.recap, page)
        + strip(page)
        + f'<div class="pa-settings">{settings}</div>'
        + title
        + table
    )
    return wrap(root_id, "proto-a", page, body)


def variant_strip_folded(scenario: Scenario, root_id: str) -> str:
    """E: A's one-line strip of figures, then B's settings folded into one line."""
    page = scenario.page
    title, table = table_parts(page)
    body = (
        context(scenario.recap)
        + all_banners(scenario.recap, page)
        + strip(page)
        + folded_settings(scenario)
        + title
        + table
    )
    return wrap(root_id, "proto-a proto-fold", page, body)


def headline(scenario: Scenario) -> tuple[str, str]:
    """Return the figures of the run as one sentence, each number a filter, and the facts as a second line."""
    page = scenario.page
    by_key = {metric.status or metric.label: metric for metric in page.metrics}
    words = {"Cleared (Simulate)": "would be cleared"}

    def link(metric: Metric, text: str = "") -> str:
        label = text or words.get(metric.label, metric.label.lower())
        return figure(metric, page, f"{number(metric, page)} {escape_text(label)}", "pb-fig")

    def listing(items: list[str]) -> str:
        return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

    statuses = [metric for metric in page.metrics if metric.status and metric.status != ALL_STATUSES]
    all_metric = by_key.get(ALL_STATUSES)
    facts = [metric for metric in page.metrics if not metric.status]
    if scenario.recap["macro"] == CLEAR.id:
        sentence = f"Of {link(all_metric, 'selected datasets')}, {listing([link(m) for m in statuses])}."
        scanned = by_key["Scanned"]
        sub = f"{escape_text(scanned.value)} datasets scanned in {escape_text(by_key['Duration'].value)}."
        return sentence, sub
    tag_statuses = [metric for metric in statuses if metric.label != "Untagged"]
    untagged = by_key.get("UNTAGGED") or next(metric for metric in statuses if metric.label == "Untagged")
    sentence = (
        f"Of {link(all_metric, 'tags')}, {listing([link(m) for m in tag_statuses])}. "
        f"{link(untagged, 'datasets have no tag')}."
    )
    sub = " · ".join(f"{escape_text(m.value)} {escape_text(m.label.lower())}" for m in facts if m.label != "Duration")
    return sentence, f"{sub} · in {escape_text(by_key['Duration'].value)}."


def variant_sentence(scenario: Scenario, root_id: str) -> str:
    """B: the figures as one sentence; the settings folded into one line that names what differs from the defaults."""
    page = scenario.page
    sentence, sub = headline(scenario)
    title, table = table_parts(page)
    body = (
        context(scenario.recap)
        + all_banners(scenario.recap, page)
        + f'<p class="pb-headline" data-figs>{sentence}</p><p class="pb-sub">{sub}</p>'
        + folded_settings(scenario)
        + title
        + table
    )
    return wrap(root_id, "proto-b proto-fold", page, body)


def variant_strip_views(scenario: Scenario, root_id: str) -> str:
    """G: E, with the table in two views, "Selected datasets" and "Tags"; the tag counts move to the Tags view.

    Report Dataset Tags already has one row per tag: it keeps E.
    """
    if scenario.recap["macro"] != CLEAR.id:
        return variant_strip_folded(scenario, root_id)
    page = scenario.page
    body = (
        context(scenario.recap)
        + all_banners(scenario.recap, page)
        + strip(page)
        + folded_settings(scenario, root_id)
        + views(scenario, root_id)
    )
    return wrap_with_views(root_id, "proto-a proto-fold", scenario, body)


def tabs_and_facts(page: RecapPage) -> tuple[str, str]:
    """Return the figures as filter tabs, "All" first, and the facts as text for the context line."""
    filters = sorted((metric for metric in page.metrics if metric.status), key=lambda m: m.status != ALL_STATUSES)
    facts = [metric for metric in page.metrics if not metric.status]
    fact_text = " · ".join(
        f"in {escape_text(m.value)}"
        if m.label == "Duration"
        else f"{escape_text(m.value)} {escape_text(m.label.lower())}"
        for m in facts
    )
    tabs = "".join(
        figure(
            metric,
            page,
            f'{escape_text(metric.label)} <span class="pc-count">{number(metric, page)}</span>',
            "pc-all" if metric.status == ALL_STATUSES else "",
        )
        for metric in filters
    )
    return f'<div class="pc-tabs" data-figs>{tabs}</div>', fact_text


def variant_tabs_folded(scenario: Scenario, root_id: str) -> str:
    """F: C's filter tabs on the table, with B's settings folded into one line above the table."""
    page = scenario.page
    tabs, fact_text = tabs_and_facts(page)
    title, table = table_parts(page)
    body = (
        context(scenario.recap, fact_text)
        + all_banners(scenario.recap, page)
        + folded_settings(scenario)
        + title
        + tabs
        + table
    )
    return wrap(root_id, "proto-c proto-fold", page, body)


def variant_tabs(scenario: Scenario, root_id: str) -> str:
    """C: results first. The figures are filter tabs on the table, the facts join the context, the settings go last."""
    page = scenario.page
    tabs, fact_text = tabs_and_facts(page)
    title, table = table_parts(page)
    settings = (
        '<div class="pc-settings"><h3>Settings of this run</h3><div class="pc-cols">'
        f'<dl class="pc-kv">{tag_rows(scenario, "dt", "dd")}</dl>'
        f'<dl class="pc-kv">{option_rows(scenario, "dt", "dd")}</dl>'
        "</div></div>"
    )
    body = context(scenario.recap, fact_text) + all_banners(scenario.recap, page) + title + tabs + table + settings
    return wrap(root_id, "proto-c", page, body)


def capped_tag_rows(scenario: Scenario, root_id: str) -> str:
    """Return each tag section as a key and its chips, capped at 3 lines with a "Show all" link. No script needed."""
    rows = []
    for index, section in enumerate(other_sections(scenario.page)):
        match = f" <small>{escape_text(matching(section))}</small>" if section.note else ""
        values = f'<div class="pd-capped">{chips(section)}</div>'
        if len(section.chips) > 12:
            toggle_id = f"{root_id}-tags-{index}"
            values = (
                f'<input type="checkbox" class="pd-toggle" id="{toggle_id}">{values}'
                f'<label class="pd-show" for="{toggle_id}"><span class="pd-show-all">Show all {len(section.chips)}</span>'
                '<span class="pd-show-less">Show fewer</span></label>'
            )
        rows.append(f"<dt>{escape_text(section.title)}{match}</dt><dd>{values}</dd>")
    return "".join(rows)


def variant_card_capped(scenario: Scenario, root_id: str) -> str:
    """D2: D, with each tag list capped at 3 lines and a "Show all" link."""
    return variant_card(scenario, root_id, capped=True)


def variant_card_views(scenario: Scenario, root_id: str) -> str:
    """H: the card of D, with the table in two views; the card names the tags, the Tags view counts them.

    Report Dataset Tags already has one row per tag: it keeps D2.
    """
    if scenario.recap["macro"] != CLEAR.id:
        return variant_card(scenario, root_id, capped=True)
    return variant_card(scenario, root_id, with_views=True)


def variant_card(scenario: Scenario, root_id: str, capped: bool = False, with_views: bool = False) -> str:
    """D: one summary card. Figures as a compact list on the left, settings as a key-value list on the right."""
    page = scenario.page
    filters = [metric for metric in page.metrics if metric.status]
    facts = [metric for metric in page.metrics if not metric.status]

    def row(metric: Metric) -> str:
        tone = tone_of(metric, page)
        dot = "pd-ring" if metric.status == ALL_STATUSES else f"pd-dot proto-fill-{tone or 'muted'}"
        inner = (
            f'<span class="{dot}"></span><span class="pd-label">{escape_text(metric.label)}</span>'
            f'<span class="pd-value {"dtp-" + tone if tone else ""}">{escape_text(metric.value)}</span>'
        )
        return figure(metric, page, inner, "pd-row")

    fact_rows = "".join(
        f'<span class="pd-row pd-fact"><span class="pd-label">{escape_text(m.label)}</span>'
        f'<span class="pd-value">{escape_text(m.value)}</span></span>'
        for m in facts
    )
    card = (
        '<div class="pd-card">'
        f'<div class="pd-col"><h4>Figures</h4>{split_bar(page, "pd-bar")}<div data-figs data-figs-list>'
        f'{"".join(row(m) for m in filters)}</div><div class="pd-facts">{fact_rows}</div></div>'
        f'<div class="pd-col"><h4>Settings</h4><dl class="pd-kv">'
        f"{linked_tag_rows(scenario, root_id) if with_views else capped_tag_rows(scenario, root_id) if capped else tag_rows(scenario, 'dt', 'dd')}"
        f"{option_rows(scenario, 'dt', 'dd')}</dl></div>"
        "</div>"
    )
    if with_views:
        body = context(scenario.recap) + all_banners(scenario.recap, page) + card + views(scenario, root_id)
        return wrap_with_views(root_id, "proto-d", scenario, body)
    title, table = table_parts(page)
    body = context(scenario.recap) + all_banners(scenario.recap, page) + card + title + table
    return wrap(root_id, "proto-d", page, body)


VARIANTS = [
    ("0", "Current", variant_current, "As shipped: tiles, then the options, the tags and the table."),
    (
        "A",
        "One-line strip",
        variant_strip,
        "Same order, made compact: the figures become one segmented bar with a thin bar of the split; "
        "the options and the tags become labelled rows of small chips.",
    ),
    (
        "B",
        "Headline sentence",
        variant_sentence,
        "The figures read as one sentence, each number a filter. The settings fold into one line that names "
        "the tags and only the options changed from their defaults; click it for all of them.",
    ),
    (
        "C",
        "Results first",
        variant_tabs,
        "The figures become filter tabs on the table; scanned and duration join the context line; "
        "the settings move after the table, options changed from their defaults marked.",
    ),
    (
        "D",
        "Summary card",
        variant_card,
        "One bordered card: the figures as a compact list on the left, the settings as a key-value list "
        "on the right, options changed from their defaults marked. It stacks when narrow.",
    ),
    (
        "D2",
        "Summary card, tags capped",
        variant_card_capped,
        'D, with each tag list capped at 3 lines and a "Show all" link that opens it in place. The card keeps '
        "about the same height whatever the number of tags. No script: it works in a downloaded recap too.",
    ),
    (
        "E",
        "Strip + folded settings",
        variant_strip_folded,
        "Mix of A and B: A's one-line strip of figures, then the settings folded into one line that names "
        "the tags and only the options changed from their defaults; click it for all of them. Same order as today.",
    ),
    (
        "F",
        "Tabs + folded settings",
        variant_tabs_folded,
        "Mix of C and B: the figures are filter tabs on the table, scanned and duration join the context line, "
        "and the settings stay above the table, folded into one line; click it for all of them.",
    ),
    (
        "G",
        "Strip + Tags view",
        variant_strip_views,
        "E, with the table in two views: Selected datasets, and Tags (one row per tag of the form: its list, "
        "whether it is on a dataset, its datasets by status). The settings line names the tags without counts; "
        '"+N more" opens the Tags view.',
    ),
    (
        "H",
        "Card + Tags view",
        variant_card_views,
        "D's card, with the table in two views: Selected datasets, and Tags. The card names the tags without "
        'counts, 6 at most; "+N more" opens the Tags view, which counts them.',
    ),
]

GALLERY = {
    "key": "all",
    "name": "All layouts",
    "about": "Every layout, one under the other, on the same run and width.",
}

# ---------------------------------------------------------------------------------------------------------------
# The page: a mock of the DSS result dialog, the templates, and the switcher.
# ---------------------------------------------------------------------------------------------------------------

FONT = '"Source Sans 3", "Source Sans Pro", -apple-system, "Segoe UI", Roboto, Arial, sans-serif'

FRAME_CSS = """
/* Not on the recap: DSS draws it in content-box, as the README screenshot shows (a tile is 114 px wide). */
.dss-modal, .dss-head, .dss-body, .dss-foot, .proto-bar { box-sizing: border-box; }
body { background: #d5dade; color: #22282e; font-family: __FONT__; margin: 0; }
.proto-note { font-size: 13px; margin: 14px auto 10px; max-width: 1200px; padding: 0 16px; }
.proto-note b { background: #ffd84d; border-radius: 3px; padding: 0 5px; }
.proto-variant { color: #3d464f; font-size: 14px; margin: 0 auto 12px; max-width: 1200px; padding: 0 16px; }
.dss-modal { background: #fff; border-radius: 2px; box-shadow: 0 6px 30px rgba(0,0,0,.25); margin: 0 auto 110px; max-width: calc(100vw - 32px); }
.dss-head { align-items: center; border-bottom: 1px solid #dfe3e7; display: flex; font-size: 20px; gap: 12px; padding: 12px 16px; }
.dss-head svg { color: #5c6670; height: 18px; width: 18px; }
.dss-body { container-type: inline-size; padding: 14px 17px 20px; }
.dss-desc { color: #5c6670; font-size: 14px; margin: 0 0 18px; }
.dss-result { align-items: center; display: flex; justify-content: space-between; margin: 0 0 8px; }
.dss-result h2 { font-size: 28px; font-weight: 700; margin: 0; }
.dss-btn { background: #fff; border: 1px solid #c9ced3; font: 600 12px/1 __FONT__; letter-spacing: .03em; padding: 7px 10px; text-transform: uppercase; }
.dss-foot { border-top: 1px solid #dfe3e7; display: flex; font-weight: 600; gap: 28px; justify-content: flex-end; letter-spacing: .03em; padding: 14px 24px; text-transform: uppercase; }
/* What DSS gives the recap and a file opened alone does not: its font, and its form styles. */
.dtp-recap, .dtp-recap table { font-family: __FONT__ !important; }
.dtp-recap .dtp-grid { --ag-font-family: __FONT__ !important; }
.dtp-recap .dtp-toolbar input { border: 1px solid #c9ced3; font: inherit; padding: 4px 8px; }
.dtp-recap .btn { background: #fff; border: 1px solid #c9ced3; font: 600 12px __FONT__; padding: 4px 10px; text-transform: uppercase; }
/* The switcher: not part of any design. */
.proto-bar { align-items: center; background: #15191d; border-radius: 22px; bottom: 16px; box-shadow: 0 6px 24px rgba(0,0,0,.35);
  color: #fff; display: flex; flex-wrap: wrap; font: 13px/1.3 system-ui, sans-serif; gap: 8px; justify-content: center; left: 50%;
  max-width: calc(100vw - 24px); padding: 6px 10px; position: fixed; transform: translateX(-50%); z-index: 1000; }
.proto-bar button { background: #2c333a; border: 0; border-radius: 50%; color: #fff; cursor: pointer; font-size: 16px; height: 30px; width: 30px; }
.proto-bar button:hover { background: #46505a; }
.proto-bar select { background: #2c333a; border: 0; border-radius: 6px; color: #fff; font: inherit; padding: 5px 6px; }
.proto-bar .proto-label { font-weight: 600; min-width: 170px; text-align: center; }
.proto-bar .proto-stats { color: #b8c2cc; font-variant-numeric: tabular-nums; }
.proto-bar .proto-sep { background: #3a424a; height: 20px; width: 1px; }
/* The gallery: every layout one under the other. The dark heads are not part of any design. */
.proto-gallery-item { margin: 0 0 36px; }
.proto-gallery-head { align-items: baseline; background: #15191d; border-radius: 4px; color: #fff; display: flex; flex-wrap: wrap;
  font: 14px/1.3 system-ui, sans-serif; gap: 4px 12px; margin: 0 0 12px; padding: 6px 10px; }
.proto-gallery-stats { color: #b8c2cc; font-size: 12px; font-variant-numeric: tabular-nums; }
"""

VARIANT_CSS = """
/* Shared by the new variants. */
.dtp-recap .proto-fill-success { background: #1d7a46; color: #1d7a46; }
.dtp-recap .proto-fill-danger { background: #c0272d; color: #c0272d; }
.dtp-recap .proto-fill-pending { background: #2f6fd8; color: #2f6fd8; }
.dtp-recap .proto-fill-caution { background: #d99a00; color: #d99a00; }
.dtp-recap .proto-fill-muted { background: #9aa3ab; color: #9aa3ab; }
.dtp-recap .proto-more { color: #5c6670; font-size: 12px; white-space: nowrap; }
.dtp-recap .proto-changed { font-weight: 600; }
.dtp-recap .proto-changed::after { background: #e8f0fd; border-radius: 3px; color: #2f6fd8; content: "changed"; font-size: 11px;
  font-weight: 400; margin-left: 6px; padding: 0 4px; }
.dtp-recap .proto-changed-chip { background: #e8f0fd; }
.dtp-recap[class*="proto-"] .dtp-metric { border: 0; border-radius: 0; box-shadow: none; min-width: 0; padding: 0; }

/* A: one-line strip. */
.proto-a .pa-strip { align-items: center; display: flex; flex-wrap: wrap; gap: 6px 16px; justify-content: space-between; margin: 12px 0 6px; }
.proto-a .pa-segs { border: 1px solid #dfe3e7; border-radius: 4px; display: inline-flex; overflow: hidden; }
.proto-a .pa-segs .dtp-metric { border-right: 1px solid #dfe3e7; padding: 4px 10px; white-space: nowrap; }
.proto-a .pa-segs .dtp-metric:last-child { border-right: 0; }
.proto-a .pa-segs b { font-size: 15px; margin-right: 2px; }
.proto-a .pa-segs .dtp-metric-filter:hover { background: #f4f6f8; }
.proto-a .pa-segs .dtp-metric-on { background: #e8f0fd; box-shadow: inset 0 -2px 0 #2f6fd8; }
.proto-a .pa-facts { color: #5c6670; white-space: nowrap; }
.proto-a .pa-facts b { color: #22282e; font-weight: 600; }
.proto-a .pa-bar { background: #eef1f4; border-radius: 2px; display: flex; gap: 1px; height: 4px; margin: 0 0 12px; overflow: hidden; }
.proto-a .pa-settings { align-items: baseline; display: grid; gap: 2px 12px; grid-template-columns: max-content 1fr; margin: 0 0 16px; }
.proto-a .pa-key { color: #5c6670; font-weight: 600; white-space: nowrap; }
.proto-a .pa-key small { font-size: 12px; font-weight: 400; }
.proto-a .pa-settings .dtp-tag { font-size: 12px; margin: 0 3px 3px 0; padding: 0 5px; }

/* B: headline sentence. */
.proto-b .pb-headline { font-size: 16px; line-height: 1.5; margin: 12px 0 0; }
.proto-b .pb-headline b { font-weight: 600; }
.proto-b .pb-fig.dtp-metric-filter { border-bottom: 1px dotted #9aa3ab; cursor: pointer; }
.proto-b .pb-fig.dtp-metric-filter:hover { background: #f4f6f8; }
.proto-b .pb-fig.dtp-metric-on { background: #e8f0fd; border-bottom: 2px solid #2f6fd8; }
.proto-b .pb-sub { color: #5c6670; margin: 0 0 10px; }

/* The settings folded into one line: B, E and F. */
.proto-fold .pb-settings { border-bottom: 1px solid #eef1f4; border-top: 1px solid #eef1f4; margin: 0 0 16px; padding: 5px 0; }
.proto-fold .pb-settings summary { cursor: pointer; }
.proto-fold .pb-settings[open] summary { margin-bottom: 6px; }
.proto-fold .pb-summary .pb-item { margin-right: 14px; white-space: normal; }
.proto-fold .pb-summary .pb-item + .pb-item::before { color: #9aa3ab; content: "·"; margin-right: 14px; }
.proto-fold .pb-summary .dtp-tag { font-size: 12px; margin: 0 3px 0 0; padding: 0 5px; }
.proto-fold .pb-kv { display: grid; gap: 2px 14px; grid-template-columns: max-content 1fr; margin: 0 0 4px 16px; }
.proto-fold .pb-kv dt { color: #5c6670; }
.proto-fold .pb-kv dd { margin: 0; }
.proto-fold .pb-kv .dtp-tag { font-size: 12px; margin: 0 3px 3px 0; padding: 0 5px; }

/* C: results first, filter tabs. */
.proto-c .pc-tabs { border-bottom: 1px solid #dfe3e7; display: flex; flex-wrap: wrap; margin: 2px 0 8px; }
.proto-c .pc-tabs .dtp-metric { border-bottom: 2px solid transparent; color: #5c6670; margin-bottom: -1px; padding: 5px 12px; white-space: nowrap; }
.proto-c .pc-tabs .dtp-metric-filter:hover { background: #f4f6f8; }
.proto-c .pc-count b { background: #eef1f4; border-radius: 9px; font-size: 12px; margin-left: 3px; padding: 0 6px; }
.proto-c .pc-tabs .dtp-metric-on, .proto-c .pc-tabs:not(:has(.dtp-metric-on)) .pc-all { border-bottom-color: #2f6fd8; color: #22282e; font-weight: 600; }
.proto-c .pc-settings { border-top: 1px solid #dfe3e7; margin-top: 16px; padding-top: 10px; }
.proto-c .pc-cols { display: grid; gap: 6px 36px; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); }
.proto-c .pc-kv { align-content: start; display: grid; gap: 2px 12px; grid-template-columns: max-content 1fr; margin: 0; }
.proto-c .pc-kv dt { color: #5c6670; }
.proto-c .pc-kv dd { margin: 0; }
.proto-c .pc-kv .dtp-tag { font-size: 12px; margin: 0 3px 3px 0; padding: 0 5px; }

/* D: summary card. */
.proto-d .pd-card { border: 1px solid #dfe3e7; border-radius: 4px; display: grid; grid-template-columns: minmax(190px, 230px) 1fr; margin: 12px 0 16px; }
.proto-d .pd-col { min-width: 0; padding: 8px 12px 10px; }
.proto-d .pd-col + .pd-col { border-left: 1px solid #dfe3e7; }
.proto-d h4 { color: #5c6670; font-size: 11px; letter-spacing: .05em; margin: 0 0 6px; text-transform: uppercase; }
.proto-d .pd-bar { background: #eef1f4; border-radius: 2px; display: flex; gap: 1px; height: 4px; margin: 0 0 6px; overflow: hidden; }
.proto-d .pd-row { align-items: center; border-radius: 3px; display: flex; gap: 8px; margin: 0 -6px; padding: 1px 6px; }
.proto-d .dtp-metric.pd-row { padding: 1px 6px; }
.proto-d .pd-row.dtp-metric-filter:hover { background: #f4f6f8; }
.proto-d .pd-row.dtp-metric-on { background: #e8f0fd; }
.proto-d .pd-value { font-variant-numeric: tabular-nums; font-weight: 600; margin-left: auto; }
.proto-d .pd-dot { border-radius: 50%; flex: none; height: 8px; width: 8px; }
.proto-d .pd-ring { border: 1.5px solid #5c6670; border-radius: 50%; flex: none; height: 8px; width: 8px; }
.proto-d .pd-facts { border-top: 1px solid #eef1f4; color: #5c6670; margin-top: 4px; padding-top: 3px; }
.proto-d .pd-fact { padding-left: 22px; }
.proto-d .pd-kv { display: grid; gap: 2px 12px; grid-template-columns: max-content 1fr; margin: 0; }
.proto-d .pd-kv dt { color: #5c6670; }
.proto-d .pd-kv dt small { font-size: 12px; }
.proto-d .pd-kv dd { margin: 0; min-width: 0; }
.proto-d .pd-kv .dtp-tag { font-size: 12px; margin: 0 3px 3px 0; padding: 0 5px; }
/* G and H: the views of the table. Radio buttons switch them: no script needed. */
.proto-views .pt-radio { display: none; }
.proto-views .pt-switch { border-bottom: 1px solid #dfe3e7; display: flex; margin: 0 0 8px; }
.proto-views .pt-switch label { border-bottom: 2px solid transparent; color: #5c6670; cursor: pointer; font-size: 14px;
  font-weight: 600; margin: 0 16px -1px 0; padding: 2px 2px 6px; }
.proto-views .pt-switch label:hover { color: #22282e; }
.proto-views .pt-switch b { background: #eef1f4; border-radius: 9px; font-size: 12px; margin-left: 3px; padding: 0 6px; }
.proto-views .pt-r-datasets:checked ~ .pt-switch .pt-l-datasets,
.proto-views .pt-r-tags:checked ~ .pt-switch .pt-l-tags { border-bottom-color: #2f6fd8; color: #22282e; }
.proto-views .pt-r-tags:checked ~ .pt-view-datasets,
.proto-views .pt-r-datasets:checked ~ .pt-view-tags { height: 0; overflow: hidden; visibility: hidden; }
.proto-views .pt-more { color: #2f6fd8; cursor: pointer; font-size: 12px; margin-left: 2px; white-space: nowrap; }
.proto-views .pt-more:hover { text-decoration: underline; }
.proto-views .pt-note { color: #5c6670; font-size: 12px; margin: 0 0 6px; }

/* D2: each tag list capped at 3 lines. */
.proto-d .pd-capped { display: flex; flex-wrap: wrap; gap: 3px; }
.proto-d .pd-capped .dtp-tag { line-height: 18px; margin: 0; }
.proto-d .pd-toggle { display: none; }
.proto-d .pd-toggle + .pd-capped { max-height: 60px; overflow: hidden; }
.proto-d .pd-toggle:checked + .pd-capped { max-height: none; }
.proto-d .pd-show { color: #2f6fd8; cursor: pointer; display: inline-block; font-size: 12px; margin: 2px 0 4px; }
.proto-d .pd-show-less, .proto-d .pd-toggle:checked ~ .pd-show .pd-show-all { display: none; }
.proto-d .pd-toggle:checked ~ .pd-show .pd-show-less { display: inline; }
@container (max-width: 620px) {
  .proto-d .pd-card { grid-template-columns: 1fr; }
  .proto-d .pd-col + .pd-col { border-left: 0; border-top: 1px solid #dfe3e7; }
}
"""

SWITCHER_JS = """
(function () {
  var params = new URLSearchParams(location.search);
  var keyOf = function (list, value, fallback) {
    return list.some(function (item) { return String(item.key) === value; }) ? value : fallback;
  };
  var state = {
    variant: keyOf(VARIANTS, params.get("variant"), "0"),
    scenario: keyOf(SCENARIOS, params.get("scenario"), SCENARIOS[0].key),
    width: keyOf(WIDTHS, params.get("width"), "900")
  };
  var stage = document.getElementById("stage");
  var modal = document.getElementById("modal");
  var label = document.getElementById("proto-label");
  var stats = document.getElementById("proto-stats");
  var scenarioSelect = document.getElementById("proto-scenario");
  var widthSelect = document.getElementById("proto-width");
  SCENARIOS.forEach(function (s) { scenarioSelect.add(new Option(s.name, s.key)); });
  WIDTHS.forEach(function (w) { widthSelect.add(new Option(w.name, w.key)); });

  function find(list, key) { return list.filter(function (item) { return String(item.key) === key; })[0]; }

  function template(key) { return document.getElementById("t-" + key + "-" + state.scenario).innerHTML; }

  function render() {
    var variant = find(VARIANTS, state.variant);
    var scenario = find(SCENARIOS, state.scenario);
    if (state.variant === "all") {
      stage.innerHTML = VARIANTS.filter(function (v) { return v.key !== "all"; }).map(function (v) {
        return '<section class="proto-gallery-item"><div class="proto-gallery-head"><b>' + v.key + " · " + v.name +
          '</b><span class="proto-gallery-stats"></span></div>' + template(v.key) + "</section>";
      }).join("");
    } else {
      stage.innerHTML = template(state.variant);
    }
    Array.prototype.forEach.call(stage.querySelectorAll("script"), function (old) {
      if (old.type && old.type !== "text/javascript") { return; }
      var script = document.createElement("script");
      script.text = old.text;
      old.parentNode.replaceChild(script, old);
    });
    modal.style.width = state.width + "px";
    document.getElementById("dss-title").textContent = scenario.macro;
    document.getElementById("dss-desc").textContent = scenario.description;
    document.getElementById("proto-variant").innerHTML = "<b>" + variant.key + " · " + variant.name + ".</b> " + variant.about;
    label.textContent = variant.key + " · " + variant.name;
    scenarioSelect.value = state.scenario;
    widthSelect.value = state.width;
    history.replaceState(null, "", "?" + new URLSearchParams(state).toString());
    measure();
  }

  function lines(container) {
    if (!container) { return "?"; }
    if (container.hasAttribute("data-figs-list")) { return "a list"; }
    var tops = {};
    Array.prototype.forEach.call(container.querySelectorAll(".dtp-metric, .dtp-metric-value"), function (el) {
      if (el.classList.contains("dtp-metric-value")) { return; }
      tops[Math.round(el.getBoundingClientRect().top)] = true;
    });
    var count = Object.keys(tops).length;
    if (container.matches("[data-figs]") && container.classList.contains("pb-headline")) {
      count = Math.round(container.getBoundingClientRect().height / parseFloat(getComputedStyle(container).lineHeight));
    }
    return count + (count === 1 ? " line" : " lines");
  }

  function statsOf(root) {
    var anchor = root.querySelector(".dtp-toolbar") || root.querySelector(".dtp-static-table");
    var top = root.getBoundingClientRect().top;
    var above = anchor ? anchor.getBoundingClientRect().top - top : 0;
    var figures = root.querySelector(".dtp-metrics, [data-figs]");
    return "Above the table: " + Math.round(above) + " px · Figures: " + lines(figures) +
      " · Whole recap: " + Math.round(root.getBoundingClientRect().height) + " px";
  }

  function measure() {
    var items = stage.querySelectorAll(".proto-gallery-item");
    if (items.length) {
      Array.prototype.forEach.call(items, function (item) {
        var root = item.querySelector(".dtp-recap");
        item.querySelector(".proto-gallery-stats").textContent = root ? statsOf(root) : "";
      });
      stats.textContent = items.length + " layouts, one under the other";
      return;
    }
    var root = stage.querySelector(".dtp-recap");
    if (root) { stats.textContent = statsOf(root); }
  }

  function step(list, key, delta) {
    var index = list.map(function (item) { return String(item.key); }).indexOf(key);
    return String(list[(index + delta + list.length) % list.length].key);
  }

  document.getElementById("proto-prev").onclick = function () { state.variant = step(VARIANTS, state.variant, -1); render(); };
  document.getElementById("proto-next").onclick = function () { state.variant = step(VARIANTS, state.variant, 1); render(); };
  scenarioSelect.onchange = function () { state.scenario = scenarioSelect.value; render(); };
  widthSelect.onchange = function () { state.width = widthSelect.value; render(); };
  document.addEventListener("keydown", function (event) {
    var target = event.target;
    if (target.closest && target.closest("input, textarea, select, [contenteditable]")) { return; }
    if (event.key === "ArrowLeft") { state.variant = step(VARIANTS, state.variant, -1); render(); }
    if (event.key === "ArrowRight") { state.variant = step(VARIANTS, state.variant, 1); render(); }
  });
  new ResizeObserver(measure).observe(stage);
  render();
})();
"""

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PROTOTYPE · Recap layouts</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
__RECAP_STYLE__
<style>__FRAME_CSS__ __VARIANT_CSS__</style>
</head><body>
<p class="proto-note"><b>PROTOTYPE</b> Layouts of the recap, on real runs of the macros. Arrow keys or the bar at the bottom
switch the layout; the menus pick the run and the width of the DSS dialog. Click a figure to filter the table, as in DSS.</p>
<p class="proto-variant" id="proto-variant"></p>
<div class="dss-modal" id="modal">
  <div class="dss-head"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M2.5 4h11M6 4V2.5h4V4M4 4l.7 9.5h6.6L12 4M6.5 6.5v5M9.5 6.5v5"/></svg><span id="dss-title"></span></div>
  <div class="dss-body">
    <p class="dss-desc" id="dss-desc"></p>
    <div class="dss-result"><h2>Result</h2><span class="dss-btn">Download</span></div>
    <div id="stage"></div>
  </div>
  <div class="dss-foot"><span>Show logs</span><span>Close</span></div>
</div>
__TEMPLATES__
<div class="proto-bar">
  <button type="button" id="proto-prev" title="Previous layout (left arrow)">&#8249;</button>
  <span class="proto-label" id="proto-label"></span>
  <button type="button" id="proto-next" title="Next layout (right arrow)">&#8250;</button>
  <span class="proto-sep"></span>
  <select id="proto-scenario" title="Run"></select>
  <select id="proto-width" title="Width of the DSS dialog"></select>
  <span class="proto-sep"></span>
  <span class="proto-stats" id="proto-stats"></span>
</div>
<script>
var VARIANTS = __VARIANTS__;
var SCENARIOS = __SCENARIOS__;
var WIDTHS = [{"key": "760", "name": "760 px dialog"}, {"key": "900", "name": "900 px dialog (DSS)"}, {"key": "1200", "name": "1200 px dialog"}];
__SWITCHER_JS__
</script>
</body></html>
"""


def main() -> None:
    """Write the prototype page."""
    scenarios = build_scenarios()
    templates = []
    for key, _name, render, _about in VARIANTS:
        for scenario in scenarios:
            root_id = f"dtp-recap-{key}-{scenario.key}"
            templates.append(f'<template id="t-{key}-{scenario.key}">{render(scenario, root_id)}</template>')
    variants = [{"key": key, "name": name, "about": about} for key, name, _render, about in VARIANTS] + [GALLERY]
    scenario_list = [
        {"key": s.key, "name": s.name, "macro": s.recap["macro_label"], "description": s.description} for s in scenarios
    ]
    html = (
        PAGE.replace("__RECAP_STYLE__", STYLE)
        .replace("__FRAME_CSS__", FRAME_CSS.replace("__FONT__", FONT))
        .replace("__VARIANT_CSS__", VARIANT_CSS)
        .replace("__TEMPLATES__", "\n".join(templates))
        .replace("__VARIANTS__", json.dumps(variants))
        .replace("__SCENARIOS__", json.dumps(scenario_list))
        .replace("__SWITCHER_JS__", SWITCHER_JS)
    )
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(html, encoding="utf-8")
    print(f"Written {OUTPUT}")
    for scenario in scenarios:
        print(f"  {scenario.key}: {[f'{m.label} {m.value}' for m in scenario.page.metrics]}")


if __name__ == "__main__":
    main()
