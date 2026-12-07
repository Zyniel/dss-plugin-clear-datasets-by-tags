"""Tests of the HTML recap, with a page made by hand: layout, escaping, the hidden JSON and the grid script."""

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from recap import page
from recap.html import (
    AG_GRID_DEFAULT_INTEGRITY,
    AG_GRID_DEFAULT_URL,
    ICON_SHAPES,
    STYLE,
    build_common_options,
    read_grid_cdn,
    render_recap_html,
    to_html_script_json,
)
from recap.page import (
    ALL_STATUSES,
    COLUMN_LONG_TEXT,
    COLUMN_NUMBER,
    COLUMN_STATUS,
    COLUMN_TAGS,
    TONE_CAUTION,
    TONE_DANGER,
    TONE_MUTED,
    TONE_PENDING,
    Banner,
    Chip,
    Column,
    Metric,
    Option,
    RecapPage,
    Section,
    Table,
)
from support.pages import read_summary, read_table_rows
from support.sample_macro import STATUS_DONE, STATUS_FAILED, STATUSES

COLUMNS = [
    Column("name", "Dataset", pinned=True),
    Column("status", "Status", COLUMN_STATUS),
    Column("detail", "Detail", COLUMN_LONG_TEXT, fill=True),
    Column("tags", "Tags", COLUMN_TAGS),
    Column("type", "Type"),
    Column("seconds", "Duration (s)", COLUMN_NUMBER),
]


def make_row(name: str, status: str = STATUS_DONE, **values: Any) -> dict[str, Any]:
    """Return a row of the table of the sample page, with a value for each column."""
    row: dict[str, Any] = {
        "name": name,
        "status": status,
        "detail": "",
        "tags": [],
        "type": "PostgreSQL",
        "seconds": None,
    }
    row.update(values)
    return row


def make_recap(**values: Any) -> dict[str, Any]:
    """Return the fields every recap has, as the runner adds them, for the page of a run."""
    recap: dict[str, Any] = {
        "run_id": "r1",
        "macro_label": "Sample Macro",
        "project_key": "TEST",
        "run_by": "jdoe",
        "started_at": "2026-11-02T19:10:00Z",
        "notices": [],
        "recap_dataset_result": None,
    }
    recap.update(values)
    return recap


def make_page(rows: Any = None, **values: Any) -> RecapPage:
    """Return a page with a figure and a table of two rows, one done and one failed, unless rows are given."""
    rows = [make_row("a_ok", seconds=0.123), make_row("z_ko", STATUS_FAILED)] if rows is None else rows
    table = Table("Datasets", COLUMNS, STATUSES, rows, "Nothing to show.", "Search datasets", "sample.csv")
    page = RecapPage([], [Metric("Selected", str(len(rows)), status=ALL_STATUSES)], [], table, {"datasets": rows})
    return page._replace(**values)


def html_of(page: RecapPage, **recap_values: Any) -> str:
    """Return the HTML recap of a page, for a run with these recap values."""
    return render_recap_html(make_recap(**recap_values), page)


def grid_script_of(html: str) -> str:
    """Return the code of the grid script, the last script of the recap."""
    return html[html.rindex("<script>") + len("<script>") : html.rindex("</script>")]


def test_a_banner_as_text_is_its_whole_message() -> None:
    assert str(Banner(TONE_MUTED, "Title.", "Text.")) == "Title. Text."
    assert str(Banner(TONE_MUTED, "Title.")) == "Title."


# Layout


def test_the_context_says_which_macro_ran_who_ran_it_and_when() -> None:
    html = html_of(make_page())

    # No title of its own: DSS already shows "Result" above it.
    assert "<h2>" not in html
    assert 'ng-non-bindable><p class="dtp-context">' in html
    assert "Sample Macro · Project TEST · Run by jdoe · Started 2026-11-02 19:10:00 UTC" in html
    assert "Run by unknown user" in html_of(make_page(), run_by="")


def test_banners_are_sorted_by_tone_whoever_adds_them() -> None:
    banners = [
        Banner(TONE_CAUTION, "Check this.", "Twice."),
        Banner(TONE_DANGER, "It failed."),
        Banner(TONE_PENDING, "Simulation.", 'Uncheck "Simulate".'),
    ]
    notices = [Banner(TONE_MUTED, "For information."), Banner(TONE_CAUTION, "Check that.")]
    written = {"name": "recap", "rows_written": 1, "error": ""}

    html = html_of(make_page(banners=banners), notices=notices, recap_dataset_result=written)

    assert '<div class="dtp-banner dtp-banner-pending"><strong>Simulation.</strong> Uncheck "Simulate".</div>' in html
    assert '<div class="dtp-banner dtp-banner-danger"><strong>It failed.</strong></div>' in html
    assert '<div class="dtp-banner"><strong>Check this.</strong> Twice.</div>' in html
    assert '<div class="dtp-banner dtp-banner-muted"><strong>For information.</strong></div>' in html
    titles = ["Simulation.", "It failed.", "Check this.", "Check that.", "For information.", "Summary written."]
    positions = [html.index(title) for title in titles]
    assert positions == sorted(positions)


def test_the_summary_dataset_result_is_shown() -> None:
    written = {"name": "recap", "rows_written": 1, "error": ""}
    assert (
        '<div class="dtp-banner dtp-banner-muted"><strong>Summary written.</strong> 1 row in dataset recap.</div>'
    ) in html_of(make_page(), recap_dataset_result=written)

    # Not written, it is a problem of the run: the runner adds its banner to the page.
    failed = {"name": "recap", "rows_written": 0, "error": "ValueError: <bad>."}
    assert "Summary written." not in html_of(make_page(), recap_dataset_result=failed)


def test_no_banner_when_there_is_nothing_to_say() -> None:
    html = html_of(make_page())

    assert "dtp-banner" not in html.split("</style>")[1]


def test_the_figures_are_one_strip_with_the_facts_on_its_right() -> None:
    metrics = [
        Metric("Done", "2", status=STATUS_DONE),
        Metric("Selected", "2", status=ALL_STATUSES),
        Metric("Scanned", "5"),
        Metric("Duration", "0.42 s"),
    ]

    html = html_of(make_page(metrics=metrics))

    # The figures with a status filter the table; the facts, with none, do not.
    assert (
        '<div class="dtp-figures"><div class="dtp-strip">'
        '<span class="dtp-metric" data-status="DONE"><span class="dtp-metric-value dtp-success">2</span> '
        '<span class="dtp-metric-label">Done</span></span>'
        '<span class="dtp-metric" data-status="ALL"><span class="dtp-metric-value">2</span> '
        '<span class="dtp-metric-label">Selected</span></span></div>'
        '<div class="dtp-facts">'
        '<span class="dtp-metric"><span class="dtp-metric-value">5</span> '
        '<span class="dtp-metric-label">Scanned</span></span>'
        '<span class="dtp-metric"><span class="dtp-metric-value">0.42 s</span> '
        '<span class="dtp-metric-label">Duration</span></span></div></div>'
    ) in html


def test_a_bar_shows_the_share_of_each_status_when_they_add_up_to_every_row() -> None:
    metrics = [
        Metric("Failed", "1", status=STATUS_FAILED),
        Metric("Done", "3", status=STATUS_DONE),
        Metric("Other", "0", status="OTHER"),  # Not shown: no share.
        Metric("Selected", "4", status=ALL_STATUSES),
    ]

    html = html_of(make_page(metrics=metrics))

    assert (
        '<div class="dtp-split" aria-hidden="true">'
        '<span class="dtp-fill-danger" style="flex-grow: 1" title="Failed: 1"></span>'
        '<span class="dtp-fill-success" style="flex-grow: 3" title="Done: 3"></span></div>'
    ) in html
    # A figure for every row that the statuses do not add up to, or no such figure: no bar.
    more_rows = [*metrics[:3], Metric("Selected", "5", status=ALL_STATUSES)]
    assert '<div class="dtp-split"' not in html_of(make_page(metrics=more_rows))
    assert '<div class="dtp-split"' not in html_of(make_page(metrics=metrics[:3]))


def test_a_figure_with_a_status_is_in_the_colour_of_its_status() -> None:
    metrics = [Metric("Failed", "1", status=STATUS_FAILED), Metric("Done", "3", status=STATUS_DONE)]

    html = html_of(make_page(metrics=metrics))

    assert '<span class="dtp-metric-value dtp-danger">1</span> <span class="dtp-metric-label">Failed</span>' in html
    assert '<span class="dtp-metric-value dtp-success">3</span> <span class="dtp-metric-label">Done</span>' in html


def test_a_figure_of_0_is_black_whatever_its_status() -> None:
    metrics = [Metric("Failed", "0", status=STATUS_FAILED), Metric("Done", "3", status=STATUS_DONE)]

    html = html_of(make_page(metrics=metrics))

    assert '<span class="dtp-metric-value">0</span> <span class="dtp-metric-label">Failed</span>' in html


def test_the_figure_of_every_row_and_a_status_the_table_does_not_have_are_black() -> None:
    metrics = [Metric("Other", "2", status="OTHER"), Metric("Selected", "2", status=ALL_STATUSES)]

    html = html_of(make_page(metrics=metrics))

    assert '<span class="dtp-metric-value">2</span> <span class="dtp-metric-label">Other</span>' in html
    assert '<span class="dtp-metric-value">2</span> <span class="dtp-metric-label">Selected</span>' in html


def test_the_numbers_of_a_table_are_black() -> None:
    table = make_second_table([{"tag": "a", "status": STATUS_FAILED, "failed": 2}])
    table = table._replace(columns=[*table.columns, Column("failed", "Failed", COLUMN_NUMBER)])

    html = html_of(make_page(second_table=table))

    assert '<td class="dtp-nowrap dtp-number">2</td>' in html


def test_the_settings_fold_into_one_line_with_the_tags_and_the_changed_options() -> None:
    tags = (Chip("typo", TONE_CAUTION), *(Chip(f"tag{index}") for index in range(1, 8)))
    sections = [
        Section("Included tags", "(Matching Any)", tags),
        Section("Excluded tags", "(Matching All)", (Chip("keep"),)),
    ]
    options = [Option("Clear shared datasets", "yes"), Option("Clear partitioned datasets", "yes", changed=True)]

    html = html_of(make_page(sections=sections, options=options))

    # Closed, it names the first 6 tags of each list, and only the options that are not at their defaults.
    assert '<details class="dtp-settings"><summary>' in html
    folded = html[html.index("<summary>") : html.index("</summary>")]
    first_six = '<span class="dtp-tag dtp-tag-caution">typo</span>' + "".join(
        f'<span class="dtp-tag">tag{index}</span>' for index in range(1, 6)
    )
    assert (
        f'<span class="dtp-setting">Included tags <span class="dtp-note">(Matching Any)</span>: {first_six}'
        '<span class="dtp-more">+2 more</span></span>'
    ) in folded
    assert '<span class="dtp-setting">Excluded tags <span class="dtp-note">(Matching All)</span>: ' in folded
    assert (
        '<span class="dtp-setting">Options changed: '
        '<span class="dtp-tag dtp-tag-changed">Clear partitioned datasets: yes</span></span>'
    ) in folded
    assert "Clear shared datasets" not in folded
    # Open, it lists every setting, and marks the options that are not at their defaults.
    listed = html[html.index("</summary>") : html.index("</details>")]
    assert '<dt>Included tags <span class="dtp-note">(Matching Any)</span></dt><dd>' in listed
    assert '<span class="dtp-tag">tag7</span></dd>' in listed
    assert "<dt>Clear shared datasets</dt><dd>yes</dd>" in listed
    assert '<dt>Clear partitioned datasets</dt><dd>yes <span class="dtp-changed">changed</span></dd>' in listed


def test_the_settings_say_when_every_option_is_at_its_default() -> None:
    sections = [Section("Include", text="All datasets of the project.")]

    html = html_of(make_page(sections=sections, options=[Option("Clear shared datasets", "yes")]))

    assert '<span class="dtp-setting">Include: All datasets of the project.</span>' in html
    assert '<span class="dtp-setting">Options: all at their defaults</span>' in html
    assert "<dt>Include</dt><dd>All datasets of the project.</dd>" in html


def test_no_settings_without_options_or_sections() -> None:
    assert "dtp-settings" not in html_of(make_page()).split("</style>")[1]


def test_the_common_options_of_every_form_say_which_are_not_at_their_defaults() -> None:
    options = {"on_error": "FAIL", "recap_dataset": "recap", "recap_append": False, "on_recap_error": "FAIL"}
    assert build_common_options(options) == [
        Option("If an error occurs", "Continue, run ends in error"),
        Option("Summary dataset", "recap, replaced by this run", changed=True),
        Option("If the summary is not written", "Fail the run", changed=True),
    ]

    # No summary dataset: what to do if it is not written does not matter.
    options = {"on_error": "CONTINUE", "recap_dataset": None, "recap_append": False, "on_recap_error": "FAIL"}
    assert build_common_options(options) == [
        Option("If an error occurs", "Continue, run ends as success", changed=True),
        Option("Summary dataset", "none"),
    ]

    # A form without the "Run" section, such as the one of a macro that only reads.
    options = {"recap_dataset": "recap", "recap_append": True, "on_recap_error": "CONTINUE"}
    assert build_common_options(options) == [
        Option("Summary dataset", "recap, earlier runs kept", changed=True),
        Option("If the summary is not written", "Continue"),
    ]


def test_the_font_is_set_for_a_downloaded_recap_too() -> None:
    html = html_of(make_page())

    assert ".dtp-recap, .dtp-recap table {" in html
    assert '"Segoe UI", Roboto' in html
    assert "sans-serif;" in html


# The static table


def test_the_static_table_shows_each_kind_of_column() -> None:
    rows = [make_row("ds", detail="All partitions are cleared", tags=["a", "b"], seconds=1.5)]

    html = html_of(make_page(rows))

    assert '<th class="dtp-number">Duration (s)</th>' in html
    assert '<td class="dtp-wrap">ds</td>' in html  # Pinned: may wrap.
    assert '<span class="dtp-status"><svg class="dtp-success"' in html
    assert "</svg>Done</span></td>" in html
    assert '<td class="dtp-wrap">All partitions are cleared</td>' in html
    assert '<td><span class="dtp-tag">a</span><span class="dtp-tag">b</span></td>' in html
    assert "<td>PostgreSQL</td>" in html
    assert '<td class="dtp-nowrap dtp-number">1.5</td>' in html


def test_the_static_table_sorts_by_status_failures_first() -> None:
    html = html_of(make_page())

    table = html[html.index("<table>") :]
    assert table.index("z_ko") < table.index("a_ok")
    assert '<td class="dtp-nowrap dtp-number"></td>' in table  # No duration.


def test_a_status_the_table_does_not_list_shows_its_code_last() -> None:
    rows = [make_row("odd", "STRANGE"), make_row("ok"), make_row("ko", STATUS_FAILED)]

    html = html_of(make_page(rows))

    table = html[html.index("<table>") :]
    assert '<td><span class="dtp-status">STRANGE</span></td>' in table
    assert table.index("ko") < table.index("ok") < table.index("odd")


def test_the_grid_reads_every_status_through_a_fallback() -> None:
    script = grid_script_of(html_of(make_page()))

    # Only statusOf() reads the statuses: an unknown code never breaks the sort, the filter or the cells.
    assert script.count("statuses[") == 1
    assert 'return statuses[code] || {label: code == null ? "" : String(code), order: 1000, icon: ""};' in script


def test_without_rows_the_empty_message_replaces_the_table_and_the_grid() -> None:
    html = html_of(make_page([]))

    assert "<p>Nothing to show.</p>" in html
    assert "<table>" not in html
    assert "<script>" not in html


# Two tables


def make_second_table(rows: Any = None) -> Table:
    """Return a second table of two rows, one per tag, with a note."""
    rows = [{"tag": "a", "status": STATUS_DONE}, {"tag": "b", "status": STATUS_FAILED}] if rows is None else rows
    columns = [Column("tag", "Tag", pinned=True), Column("status", "Status", COLUMN_STATUS)]
    return Table("Tags", columns, STATUSES, rows, "No tag.", "Search tags", "tags.csv", note="Counts overlap.")


def test_a_single_table_keeps_its_title() -> None:
    html = html_of(make_page())

    assert '<h3>Datasets</h3><div class="dtp-view" id="dtp-recap-r1-table-1"><div class="dtp-static-table">' in html
    assert 'class="dtp-switch"' not in html


def test_a_second_table_makes_a_switch_that_shows_one_table_at_a_time() -> None:
    html = html_of(make_page(second_table=make_second_table()))

    # Radio buttons and their labels: CSS alone switches the views, also in a downloaded recap.
    assert (
        '<div class="dtp-views">'
        '<input type="radio" class="dtp-view-radio dtp-view-radio-1" name="dtp-recap-r1-view" id="dtp-recap-r1-view-1" '
        'checked><input type="radio" class="dtp-view-radio dtp-view-radio-2" name="dtp-recap-r1-view" '
        'id="dtp-recap-r1-view-2"><div class="dtp-switch">'
        '<label class="dtp-view-tab dtp-view-tab-1" for="dtp-recap-r1-view-1">Datasets<span class="dtp-count">2</span>'
        '</label><label class="dtp-view-tab dtp-view-tab-2" for="dtp-recap-r1-view-2">Tags<span class="dtp-count">2'
        "</span></label></div>"
        '<div class="dtp-view dtp-view-1" id="dtp-recap-r1-table-1"><div class="dtp-static-table">'
    ) in html
    assert (
        '<div class="dtp-view dtp-view-2" id="dtp-recap-r1-table-2"><p class="dtp-table-note">Counts overlap.</p>'
        '<div class="dtp-static-table">'
    ) in html
    assert "<h3>" not in html
    # A hidden view keeps its width, so that AG Grid lays out its columns.
    assert ".dtp-view-radio-1:checked ~ .dtp-view-2" in STYLE
    assert "height: 0; overflow: hidden; visibility: hidden;" in STYLE


def test_each_table_has_its_grid_script_and_only_the_first_reads_the_figures() -> None:
    html = html_of(make_page(second_table=make_second_table()))

    first, second = html.split("<script>")[1:]
    assert 'var holder = document.getElementById("dtp-recap-r1-table-1");' in first
    assert 'var figures = {"filter_rows": true, "view_radio": "dtp-recap-r1-view-1"};' in first
    assert 'var holder = document.getElementById("dtp-recap-r1-table-2");' in second
    assert 'var figures = {"filter_rows": false, "view_radio": ""};' in second
    assert '"csvFileName": "tags.csv"' in second
    # A click on a figure shows the first view again, since the figures filter its rows.
    assert "if (radio) { radio.checked = true; }" in first
    # One AG Grid for both tables outside DSS.
    assert "script[data-dtp-ag-grid]" in first


def test_more_tags_than_the_line_names_open_the_second_table() -> None:
    tags = tuple(Chip(f"tag{index}") for index in range(1, 9))
    sections = [Section("Included tags", "(Matching Any)", tags, in_second_table=True)]

    html = html_of(make_page(sections=sections, second_table=make_second_table()))

    more = '<label class="dtp-more" for="dtp-recap-r1-view-2">+2 more</label>'
    folded = html[html.index("<summary>") : html.index("</summary>")]
    assert more in folded
    # Opened, the list names the same tags: the second table has them all.
    listed = html[html.index("<dl>") : html.index("</dl>")]
    assert more in listed
    assert "tag7" not in listed


# Escaping


def test_free_text_is_escaped_and_angularjs_is_kept_out() -> None:
    attack = "<script>alert(1)</script>{{constructor}}"
    page = make_page(
        [make_row(attack, detail=attack, tags=[attack], type=attack)],
        banners=[Banner(TONE_MUTED, attack, attack)],
        metrics=[Metric(attack, attack)],
        sections=[Section(attack, attack, (Chip(attack),), attack), Section(attack, chips=(Chip(attack),) * 8)],
        summary={"name": attack},
        options=[Option(attack, attack, changed=True)],
        second_table=make_second_table([{"tag": attack, "status": attack}])._replace(title=attack, note=attack),
    )

    html = html_of(page, project_key=attack, run_by=attack, notices=[Banner(TONE_CAUTION, attack, attack)])

    assert "<script>alert(1)" not in html
    assert "&lt;script&gt;" in html
    root = '<div class="dtp-recap" id="dtp-recap-r1" ng-non-bindable>'
    assert root in html
    # Everything that could hold {{...}} is inside the element AngularJS leaves alone.
    assert html.index(root) < html.index("{{")
    assert html.rindex("{{") < html.index("</div><script>")
    # The grid scripts after it hold no data: each reads the escaped JSON block of its table.
    for grid_script in html[html.index("</div><script>") :].split("<script>")[1:]:
        assert "alert" not in grid_script
        assert "constructor" not in grid_script


def test_json_for_a_script_element_cannot_close_it_and_reads_back_the_same() -> None:
    data = {"name": "</script><script>alert(1)</script> & {{x}}"}

    json_text = to_html_script_json(data)

    assert "</script>" not in json_text
    assert "<" not in json_text
    assert ">" not in json_text
    assert json.loads(json_text) == data


def test_the_hidden_json_blocks_hold_the_summary_and_the_rows() -> None:
    page = make_page()

    html = html_of(page)

    assert read_summary(html) == page.summary
    assert read_table_rows(html) == page.table.rows


# The interactive table


def test_the_grid_script_enhances_the_static_table_of_this_run() -> None:
    html = html_of(make_page())
    script = grid_script_of(html)

    assert 'document.getElementById("dtp-recap-r1")' in script
    assert '<div class="dtp-static-table"><table>' in html
    assert '<span class="dtp-metric" data-status="ALL">' in html
    assert '"FAILED": {"label": "Failed", "order": 0, "icon": "\\u003csvg class=\\"dtp-danger\\"' in script
    assert '{"field": "seconds", "header": "Duration (s)", "kind": "number", "width": 150' in script
    assert 'var texts = {"search": "Search datasets", "csvFileName": "sample.csv"};' in script
    # In DSS, its own AG Grid. Outside DSS, which always has AngularJS, the one of the settings.
    assert "if (usable(window.agGrid)) {" in script
    assert "} else if (!window.angular && cdn.url) {" in script
    # Without AG Grid, or if building the grid fails, the script leaves the static table.
    assert 'staticTable.style.display = ""' in script


def test_the_grid_uses_community_features_only() -> None:
    script = grid_script_of(html_of(make_page()))

    for enterprise_only in ["agSetColumnFilter", "filter: true", "exportDataAsExcel", "rowGroup"]:
        assert enterprise_only not in script
    assert "suppressContextMenu: true" in script


def test_the_grid_shows_icons_and_chips_but_exports_plain_values() -> None:
    script = grid_script_of(html_of(make_page()))

    assert "status.innerHTML = statusOf(params.value).icon" in script
    # The CSV export takes the label of the status and the tags as text, never the icons.
    assert "if (params.column.getColId() === statusField) { return statusOf(value).label; }" in script
    assert 'if (Array.isArray(value)) { return value.join(", "); }' in script
    assert 'text("span", "dtp-chip", tag)' in script
    # Numbers are right aligned with column settings of AG Grid, also in the flex cells of DSS: no grid CSS.
    assert 'def.type = "numericColumn";' in script
    assert 'def.cellStyle = {justifyContent: "flex-end"};' in script
    assert "ag-right-aligned" not in STYLE
    assert "toFixed" not in script


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js checks the syntax of the grid script")
def test_the_grid_script_is_valid_javascript(tmp_path: Path) -> None:
    script = tmp_path / "grid.js"
    script.write_text(grid_script_of(html_of(make_page())), encoding="utf-8")

    subprocess.run(["node", "--check", str(script)], check=True, capture_output=True)


TONES = {value for name, value in vars(page).items() if name.startswith("TONE_")}


def text_rule_of(tone: str) -> str:
    """Return the rule of the style that gives the colour of text of a tone, without its braces."""
    return STYLE[STYLE.index(f".dtp-recap .dtp-{tone} {{") :].split("{")[1].split("}")[0]


def contrast_on_white(colour: str) -> float:
    """Return the contrast of a colour such as #1d7a46 on white, by the formula of WCAG 2."""
    channels = [int(colour[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    red, green, blue = [
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4 for channel in channels
    ]
    luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    return 1.05 / (luminance + 0.05)


def test_each_icon_has_a_shape_and_no_tone_is_bold() -> None:
    icons = {value for name, value in vars(page).items() if name.startswith("ICON_")}
    assert icons == set(ICON_SHAPES)
    for tone in TONES:
        assert "font-weight" not in text_rule_of(tone)


def test_the_contrast_on_white_of_the_lightest_grey_of_wcag_is_4_54_to_1() -> None:
    # The grey #767676 is the lightest that the WCAG examples give for small text.
    assert round(contrast_on_white("#767676"), 2) == 4.54


def test_each_colour_of_text_reaches_4_5_to_1_on_white() -> None:
    # The figures and the icons of the statuses are in these colours: small text needs 4.5:1.
    for tone in TONES:
        colour = text_rule_of(tone).split("color: ")[1].split(";")[0]
        assert contrast_on_white(colour) >= 4.5, f"{tone}: {colour}"


# The AG Grid a recap opened outside DSS loads


def test_the_default_grid_cdn_is_the_ag_grid_dss_ships_with_its_hash() -> None:
    default = {"url": AG_GRID_DEFAULT_URL, "integrity": AG_GRID_DEFAULT_INTEGRITY}
    assert read_grid_cdn(None) == read_grid_cdn({}) == default
    assert "ag-grid-community@29.2.0" in AG_GRID_DEFAULT_URL


@pytest.mark.parametrize(
    ("settings", "expected"),
    [
        (
            {"ag_grid_url": "https://repo.example.com/ag-grid.js", "ag_grid_integrity": ""},
            {"url": "https://repo.example.com/ag-grid.js", "integrity": ""},
        ),
        (
            {"ag_grid_url": " https://repo.example.com/ag-grid.js ", "ag_grid_integrity": "sha384-abc+/="},
            {"url": "https://repo.example.com/ag-grid.js", "integrity": "sha384-abc+/="},
        ),
        ({"ag_grid_url": ""}, {"url": "", "integrity": ""}),
        ({"ag_grid_url": None}, {"url": "", "integrity": ""}),
        ({"ag_grid_url": "javascript:alert(1)"}, {"url": "", "integrity": ""}),
        ({"ag_grid_url": "/plugins/ag-grid.js"}, {"url": "", "integrity": ""}),
        ({"ag_grid_integrity": "md5-abc"}, {"url": "", "integrity": ""}),
        ({"ag_grid_integrity": "sha256-abc sha1-def"}, {"url": "", "integrity": ""}),
        # Several hashes, and options after "?", as the SRI standard allows.
        (
            {"ag_grid_url": "https://repo.example.com/ag.js", "ag_grid_integrity": "sha384-AAA sha512-BBB=="},
            {"url": "https://repo.example.com/ag.js", "integrity": "sha384-AAA sha512-BBB=="},
        ),
        (
            {"ag_grid_url": "https://repo.example.com/ag.js", "ag_grid_integrity": "sha256-abc?x"},
            {"url": "https://repo.example.com/ag.js", "integrity": "sha256-abc?x"},
        ),
    ],
)
def test_the_grid_cdn_of_the_plugin_settings(settings: dict[str, Any], expected: dict[str, str]) -> None:
    assert read_grid_cdn(settings) == expected


def test_the_grid_cdn_goes_into_the_script_without_closing_it() -> None:
    cdn = read_grid_cdn({"ag_grid_url": "https://repo.example.com/ag.js</script><script>alert(1)//"})

    html = render_recap_html(make_recap(), make_page(), cdn)

    assert html.count("</script>") == 3  # The two JSON blocks and the grid script.
    assert "https://repo.example.com/ag.js\\u003c/script\\u003e" in grid_script_of(html)


def test_no_grid_cdn_when_turned_off() -> None:
    script = grid_script_of(render_recap_html(make_recap(), make_page(), read_grid_cdn({"ag_grid_url": ""})))

    assert 'var cdn = {"url": "", "integrity": ""};' in script
    assert "cdn.jsdelivr.net" not in script
