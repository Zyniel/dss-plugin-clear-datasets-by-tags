"""Build the HTML recap shown at the end of a macro run, from the RecapPage of the macro."""

import json
import logging
import re
from html import escape
from typing import Any, NamedTuple, Optional, TypedDict

from core.options import (
    RUN_ERROR_CHOICES,
    RUN_OPTION_DEFAULTS,
    RUN_OPTION_LABELS,
    SUMMARY_ERROR_CHOICES,
    SUMMARY_OPTION_DEFAULTS,
    SUMMARY_OPTION_LABELS,
)
from core.record import RunRecord
from recap.page import (
    ALL_STATUSES,
    COLUMN_LONG_TEXT,
    COLUMN_NUMBER,
    COLUMN_STATUS,
    COLUMN_TAGS,
    ICON_CHECK,
    ICON_CIRCLE,
    ICON_CLOCK,
    ICON_CROSS,
    ICON_MINUS,
    ICON_WARNING,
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
    Status,
    Table,
)
from recap.text import format_count, format_started_at, format_yes_no

logger = logging.getLogger(__name__)

# The AG Grid a recap opened outside DSS loads, unless the plugin settings give another. 29.2.0 is
# the version DSS 13.4.4 ships, so the grid behaves the same in and outside DSS.
AG_GRID_DEFAULT_URL = "https://cdn.jsdelivr.net/npm/ag-grid-community@29.2.0/dist/ag-grid-community.min.js"
AG_GRID_DEFAULT_INTEGRITY = "sha256-ytTx5Ih+kEK6CPSJN4iOP4d9cDw7IJ7HMtsvVwDh+aY="

# An integrity value, as the SRI standard writes it: one or more sha256, sha384 or sha512 hashes,
# separated by spaces, each with optional options after a "?".
INTEGRITY_HASH = r"sha(256|384|512)-[A-Za-z0-9+/]+={0,2}(\?[!-~]*)?"
INTEGRITY_PATTERN = rf"{INTEGRITY_HASH}(\s+{INTEGRITY_HASH})*"

FONT_FAMILY = (
    '"SourceSansPro", "Source Sans Pro", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, '
    '"Helvetica Neue", Arial, "Noto Sans", "Liberation Sans", sans-serif'
)

# Every rule starts with .dtp-recap so that it cannot change the rest of the DSS page.
# The font is the one of DSS in DSS, and the system font of each device in a downloaded recap.
# A downloaded recap has no doctype, so browsers render it in quirks mode, where tables do not
# inherit the font: the table sets it again.
STYLE = """
<style>
.dtp-recap { color: #22282e; font-size: 13px; line-height: 1.45; max-width: 1200px; }
.dtp-recap { box-sizing: border-box; padding-right: 16px; }
.dtp-recap, .dtp-recap table { font-family: __FONT_FAMILY__; }
.dtp-recap h3 { font-size: 14px; font-weight: 600; line-height: 1.3; margin: 0 0 6px; }
.dtp-recap .dtp-note { font-weight: 400; }
.dtp-recap .dtp-context { color: #5c6670; margin: 0 0 16px; }
.dtp-recap .dtp-banner { background: #fff6dd; border-left: 4px solid #d99a00; margin: 0 0 12px; padding: 8px 12px; }
.dtp-recap .dtp-banner-pending { background: #e8f0fd; border-left-color: #2f6fd8; }
.dtp-recap .dtp-banner-danger { background: #fdecec; border-left-color: #c0272d; }
.dtp-recap .dtp-banner-muted { background: #eef1f4; border-left-color: #5c6670; }
.dtp-recap .dtp-figures { align-items: center; display: flex; flex-wrap: wrap; gap: 6px 16px;
  justify-content: space-between; margin: 16px 0 12px; }
.dtp-recap .dtp-strip { border: 1px solid #dfe3e7; border-radius: 4px; display: inline-flex; flex-wrap: wrap; }
.dtp-recap .dtp-strip .dtp-metric { border-right: 1px solid #dfe3e7; padding: 4px 10px; white-space: nowrap; }
.dtp-recap .dtp-strip .dtp-metric:last-child { border-right: 0; }
.dtp-recap .dtp-metric-value { font-size: 15px; font-weight: 600; }
.dtp-recap .dtp-metric-label { color: #5c6670; }
.dtp-recap .dtp-facts { white-space: nowrap; }
.dtp-recap .dtp-facts .dtp-metric-value { font-size: inherit; }
.dtp-recap .dtp-facts .dtp-metric + .dtp-metric::before { color: #9aa3ab; content: "·"; margin: 0 8px; }
.dtp-recap .dtp-split { background: #eef1f4; border-radius: 2px; display: flex; gap: 1px; height: 4px;
  margin: -6px 0 12px; overflow: hidden; }
.dtp-recap .dtp-fill-success { background: #1d7a46; }
.dtp-recap .dtp-fill-danger { background: #c0272d; }
.dtp-recap .dtp-fill-pending { background: #2f6fd8; }
.dtp-recap .dtp-fill-caution { background: #d99a00; }
.dtp-recap .dtp-fill-muted { background: #9aa3ab; }
.dtp-recap .dtp-settings { border-bottom: 1px solid #eef1f4; border-top: 1px solid #eef1f4; margin: 0 0 16px;
  padding: 5px 0; }
.dtp-recap .dtp-settings summary { cursor: pointer; }
.dtp-recap .dtp-settings[open] summary { margin-bottom: 6px; }
.dtp-recap .dtp-setting { margin-right: 14px; }
.dtp-recap .dtp-setting + .dtp-setting::before { color: #9aa3ab; content: "·"; margin-right: 14px; }
.dtp-recap .dtp-settings .dtp-tag { font-size: 12px; margin: 0 3px 3px 0; padding: 0 5px; }
.dtp-recap .dtp-settings summary .dtp-tag { margin-bottom: 0; }
.dtp-recap .dtp-settings dl { display: grid; gap: 2px 14px; grid-template-columns: max-content 1fr;
  margin: 0 0 4px 16px; }
.dtp-recap .dtp-settings dt { color: #5c6670; font-weight: 400; }
.dtp-recap .dtp-settings dd { margin: 0; min-width: 0; }
.dtp-recap .dtp-tag-changed { background: #e8f0fd; }
.dtp-recap .dtp-changed { background: #e8f0fd; border-radius: 3px; color: #2f6fd8; font-size: 11px; padding: 0 4px; }
.dtp-recap .dtp-more { color: #5c6670; font-size: 12px; white-space: nowrap; }
.dtp-recap label.dtp-more { color: #2f6fd8; cursor: pointer; display: inline; font-weight: 400; margin: 0 0 0 2px; }
.dtp-recap label.dtp-more:hover { text-decoration: underline; }
.dtp-recap .dtp-views { position: relative; }
.dtp-recap .dtp-view-radio { height: 1px; margin: 0; opacity: 0; position: absolute; width: 1px; }
.dtp-recap .dtp-switch { border-bottom: 1px solid #dfe3e7; display: flex; margin: 0 0 8px; }
.dtp-recap .dtp-switch label { border-bottom: 2px solid transparent; color: #5c6670; cursor: pointer; display: block;
  font-size: 14px; font-weight: 600; line-height: 1.3; margin: 0 16px -1px 0; padding: 2px 2px 6px; }
.dtp-recap .dtp-switch label:hover { color: #22282e; }
.dtp-recap .dtp-count { background: #eef1f4; border-radius: 9px; font-size: 12px; margin-left: 6px; padding: 0 6px; }
.dtp-recap .dtp-view-radio-1:checked ~ .dtp-switch .dtp-view-tab-1,
.dtp-recap .dtp-view-radio-2:checked ~ .dtp-switch .dtp-view-tab-2 { border-bottom-color: #2f6fd8; color: #22282e; }
.dtp-recap .dtp-view-radio-1:focus-visible ~ .dtp-switch .dtp-view-tab-1,
.dtp-recap .dtp-view-radio-2:focus-visible ~ .dtp-switch .dtp-view-tab-2 { outline: 2px solid #2f6fd8; }
.dtp-recap .dtp-view-radio-1:checked ~ .dtp-view-2,
.dtp-recap .dtp-view-radio-2:checked ~ .dtp-view-1 { height: 0; overflow: hidden; visibility: hidden; }
.dtp-recap .dtp-table-note { color: #5c6670; font-size: 12px; margin: 0 0 6px; }
.dtp-recap .dtp-tag { background: #eef1f4; border-radius: 3px; display: inline-block; }
.dtp-recap .dtp-tag { margin: 0 4px 4px 0; padding: 1px 6px; }
.dtp-recap .dtp-tag-caution { background: #fff6dd; }
.dtp-recap table { border-collapse: collapse; font-size: inherit; width: 100%; }
.dtp-recap th { border-bottom: 2px solid #dfe3e7; padding: 6px 8px; text-align: left; white-space: nowrap; }
.dtp-recap td { border-bottom: 1px solid #eef1f4; padding: 6px 8px; vertical-align: top; }
.dtp-recap .dtp-wrap { min-width: 160px; overflow-wrap: anywhere; }
.dtp-recap .dtp-nowrap { white-space: nowrap; }
.dtp-recap .dtp-number { text-align: right; }
.dtp-recap .dtp-success { color: #1d7a46; }
.dtp-recap .dtp-danger { color: #c0272d; }
.dtp-recap .dtp-muted { color: #5c6670; }
.dtp-recap .dtp-pending { color: #2f6fd8; }
.dtp-recap .dtp-caution { color: #9a5b00; }
.dtp-recap .dtp-status { align-items: center; display: inline-flex; gap: 5px; white-space: nowrap; }
.dtp-recap .dtp-status svg { flex: none; height: 14px; width: 14px; }
.dtp-recap .dtp-toolbar { display: flex; gap: 8px; margin: 0 0 8px; }
.dtp-recap .dtp-toolbar input { flex: 1; margin: 0; }
.dtp-recap .dtp-grid { --ag-font-family: __FONT_FAMILY__; margin: 0 0 8px; width: 100%; }
.dtp-recap .dtp-grid .ag-cell { overflow: hidden; text-overflow: ellipsis; }
.dtp-recap .dtp-grid .dtp-wrap-cell { line-height: 1.4; padding-bottom: 5px; padding-top: 5px; white-space: normal; }
.dtp-recap .dtp-grid .dtp-wrap-cell { overflow-wrap: anywhere; word-break: normal; }
.dtp-recap .dtp-chips { display: flex; flex-wrap: wrap; gap: 3px; padding: 4px 0; }
.dtp-recap .dtp-chip {
  align-items: center; background: var(--ag-chip-background-color); border: 1px solid transparent;
  border-radius: calc(var(--ag-grid-size) * 4); display: inline-flex; height: calc(var(--ag-grid-size) * 4);
  line-height: 1; padding: 0 calc(var(--ag-grid-size) * 1.5); white-space: nowrap;
}
.dtp-recap .dtp-metric-filter { cursor: pointer; }
.dtp-recap .dtp-metric-filter:hover { background: #f4f6f8; }
.dtp-recap .dtp-metric-on, .dtp-recap .dtp-metric-on:hover { background: #e8f0fd; box-shadow: inset 0 -2px 0 #2f6fd8; }
</style>
""".replace("__FONT_FAMILY__", FONT_FAMILY)

# Turns the static table into an AG Grid table: sorting, filters, search, CSV export, and the
# figures as status filters. DSS 13 ships AG Grid as window.agGrid, and runs the scripts of a
# macro's HTML. A recap opened on its own, outside DSS, loads AG Grid Community from the URL of the
# plugin settings. Without AG Grid, the static table stays. The rows come from the hidden JSON block
# of the table and are shown as text. Only Community features are used: the Enterprise modules in
# DSS are under the license of Dataiku.
GRID_SCRIPT = """
(function () {
  var root = document.getElementById("__ROOT_ID__");
  var holder = document.getElementById("__HOLDER_ID__");
  var staticTable = root && holder && holder.querySelector(".dtp-static-table");
  var figures = __FIGURES__;
  var columns = __COLUMNS__;
  var statuses = __STATUSES__;
  var texts = __TEXTS__;
  var cdn = __GRID_CDN__;
  var usable = function (lib) { return Boolean(lib && (lib.createGrid || lib.Grid)); };
  // A status the table does not list shows its code, last, with no icon: the grid keeps working.
  var statusOf = function (code) {
    return statuses[code] || {label: code == null ? "" : String(code), order: 1000, icon: ""};
  };
  if (!staticTable) {
    return;
  }
  if (usable(window.agGrid)) {
    build(window.agGrid);
  } else if (!window.angular && cdn.url) {
    // A recap opened on its own: load AG Grid Community from the URL of the plugin settings, once for
    // every table of the recap. DSS pages always have AngularJS, so a second AG Grid never enters a DSS page.
    var script = document.querySelector("script[data-dtp-ag-grid]");
    if (!script) {
      script = document.createElement("script");
      script.setAttribute("data-dtp-ag-grid", "");
      script.src = cdn.url;
      if (cdn.integrity) {
        script.integrity = cdn.integrity;
        script.crossOrigin = "anonymous";
      }
      document.head.appendChild(script);
    }
    script.addEventListener("load", function () {
      if (usable(window.agGrid)) { build(window.agGrid); }
    });
  }

  function build(lib) {
    var toolbar = document.createElement("div");
    var container = document.createElement("div");
    try {
      var rows = JSON.parse(holder.querySelector("script.dtp-table-data").textContent);
      var statusField = null;
      var statusFilter = null;
      var text = function (tag, className, value) {
        var element = document.createElement(tag);
        element.className = className;
        element.textContent = value;
        return element;
      };
      var tagList = function (params) {
        var chips = text("span", "dtp-chips", "");
        (params.value || []).forEach(function (tag) { chips.appendChild(text("span", "dtp-chip", tag)); });
        return chips;
      };
      var joined = function (params) { return (params.value || []).join(" "); };
      var columnDefs = columns.map(function (column) {
        var field = column.field;
        var def = {field: field, headerName: column.header, filter: "agTextColumnFilter"};
        if (column.fill) {
          def.flex = 1;
          def.minWidth = column.width;
        } else {
          def.width = column.width;
        }
        if (column.pinned) {
          def.pinned = "left";
        }
        if (column.kind === "status") {
          statusField = field;
          def.sort = "asc";
          def.comparator = function (a, b) { return statusOf(a).order - statusOf(b).order; };
          def.filterValueGetter = function (params) { return statusOf(params.data[field]).label; };
          def.cellRenderer = function (params) {
            // The icon is only shown: the CSV export takes the label, from processCellCallback.
            var status = text("span", "dtp-status", "");
            status.innerHTML = statusOf(params.value).icon;
            status.appendChild(document.createTextNode(statusOf(params.value).label));
            return status;
          };
        } else if (column.kind === "long_text") {
          def.wrapText = true;
          def.autoHeight = true;
          def.cellClass = "dtp-wrap-cell";
          def.tooltipField = field;
        } else if (column.kind === "tags") {
          def.wrapText = true;
          def.autoHeight = true;
          def.filterValueGetter = function (params) { return (params.data[field] || []).join(" "); };
          def.cellRenderer = tagList;
          def.valueFormatter = joined;
        } else if (column.kind === "number") {
          // numericColumn right aligns the header and the values. DSS styles its Balham cells as flex
          // boxes, which ignore text-align: justifyContent keeps the values on the right there, and
          // does nothing outside DSS. Neither changes the CSV export.
          def.type = "numericColumn";
          def.cellStyle = {justifyContent: "flex-end"};
          def.filter = "agNumberColumnFilter";
        }
        return def;
      });
      var options = {
        columnDefs: columnDefs,
        defaultColDef: {sortable: true, resizable: true, menuTabs: ["filterMenuTab"]},
        rowData: rows,
        domLayout: rows.length > 50 ? "normal" : "autoHeight",
        enableCellTextSelection: true,
        ensureDomOrder: true,
        suppressContextMenu: true,
        tooltipShowDelay: 300,
        isExternalFilterPresent: function () { return statusFilter !== null; },
        doesExternalFilterPass: function (node) { return node.data[statusField] === statusFilter; }
      };

      toolbar.className = "dtp-toolbar";
      var search = document.createElement("input");
      search.type = "search";
      search.placeholder = texts.search;
      var csv = text("button", "btn btn--secondary", "Export CSV");
      csv.type = "button";
      toolbar.appendChild(search);
      toolbar.appendChild(csv);
      container.className = "ag-theme-balham dtp-grid";
      if (options.domLayout === "normal") {
        container.style.height = "520px";
      }
      staticTable.parentNode.insertBefore(toolbar, staticTable);
      staticTable.parentNode.insertBefore(container, staticTable);

      var api;
      if (lib.createGrid) {
        api = lib.createGrid(container, options);
      } else {
        new lib.Grid(container, options);
        api = options.api;
      }
      staticTable.style.display = "none";

      search.addEventListener("input", function () {
        if (api.setGridOption) {
          api.setGridOption("quickFilterText", search.value);
        } else {
          api.setQuickFilter(search.value);
        }
      });
      csv.addEventListener("click", function () {
        api.exportDataAsCsv({
          fileName: texts.csvFileName,
          processCellCallback: function (params) {
            var value = params.value;
            if (Array.isArray(value)) { return value.join(", "); }
            if (params.column.getColId() === statusField) { return statusOf(value).label; }
            return value == null ? "" : value;
          }
        });
      });
      // The figures filter the first table only. A click on one also shows that table, if hidden.
      var metrics = figures.filter_rows ? root.querySelectorAll(".dtp-metric[data-status]") : [];
      Array.prototype.forEach.call(metrics, function (metric) {
        metric.className += " dtp-metric-filter";
        metric.addEventListener("click", function () {
          var radio = figures.view_radio && document.getElementById(figures.view_radio);
          if (radio) { radio.checked = true; }
          var status = metric.getAttribute("data-status");
          statusFilter = status === "ALL" ? null : status;
          Array.prototype.forEach.call(metrics, function (other) {
            other.classList.toggle("dtp-metric-on", other === metric && statusFilter !== null);
          });
          api.onFilterChanged();
        });
      });
    } catch (error) {
      if (toolbar.parentNode) { toolbar.parentNode.removeChild(toolbar); }
      if (container.parentNode) { container.parentNode.removeChild(container); }
      staticTable.style.display = "";
      if (window.console) { window.console.warn("Recap: interactive table not available", error); }
    }
  }
})();
"""

# An icon before each status, in its colour: inline SVG, so it needs no font, in DSS or downloaded.
ICON_SHAPES = {
    ICON_CHECK: '<path d="M3 8.5l3 3 7-7"/>',
    ICON_CROSS: '<path d="M4 4l8 8M12 4l-8 8"/>',
    ICON_CLOCK: '<circle cx="8" cy="8" r="6"/><path d="M8 4.5V8l2.5 1.5"/>',
    ICON_WARNING: '<path d="M8 2l6.5 11.5h-13z"/><path d="M8 6.5v3M8 11.8v.2"/>',
    ICON_MINUS: '<circle cx="8" cy="8" r="6"/><path d="M5 8h6"/>',
    ICON_CIRCLE: '<circle cx="8" cy="8" r="6"/>',
}

# A recap shows its banners in this order: how to read the run, what went wrong, what to check, the rest.
BANNER_CLASSES = {
    TONE_PENDING: "dtp-banner dtp-banner-pending",
    TONE_DANGER: "dtp-banner dtp-banner-danger",
    TONE_CAUTION: "dtp-banner",
    TONE_MUTED: "dtp-banner dtp-banner-muted",
}
BANNER_ORDER = list(BANNER_CLASSES)

# The chips of a section that the folded settings show: the rest is "+N more".
FOLDED_CHIPS = 6


class GridCdn(TypedDict):
    """The AG Grid a recap opened outside DSS loads. The grid script reads it as JSON."""

    url: str  # Empty: the recap loads nothing.
    integrity: str  # The hashes the browser checks the file with. Empty: no check.


class GridFigures(TypedDict):
    """Whether the grid script of a table reads the figures of the recap. The grid script reads it as JSON."""

    filter_rows: bool  # Only for the first table: the figures filter its rows.
    view_radio: str  # The id of the radio button that shows the first table, checked by a click on a figure. Or "".


class OrderedStatus(NamedTuple):
    """A status of a table, and its place in the order the table sorts its rows by: 0 for the first."""

    order: int
    status: Status


def view_radio_id(root_id: str, number: int) -> str:
    """Return the id of the radio button that shows a table of the recap: 1 for its table, 2 for its second table."""
    return f"{root_id}-view-{number}"


def table_holder_id(root_id: str, number: int) -> str:
    """Return the id of the element that holds a table of the recap, for its grid script."""
    return f"{root_id}-table-{number}"


def escape_text(value: Any) -> str:
    """Return a value as text that cannot add markup: dataset names, tags and DSS messages are free text."""
    return escape(str(value), quote=False)


def to_html_script_json(data: Any) -> str:
    """Return data as JSON that can sit inside a <script> element.

    Escaping <, > and & keeps a dataset name such as "</script>" from closing the element. JSON
    readers turn them back into the same characters.
    """
    json_text = json.dumps(data, ensure_ascii=False)
    return json_text.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def build_options(options: dict[str, Any], checkbox_labels: dict[str, str], defaults: dict[str, Any]) -> list[Option]:
    """Return the options of a run for its recap: the checkboxes of the macro, then the options of every form.

    :param options: the options of the run: those of the macro, then the "Summary" options, as RunRecord.all_options()
        gives them
    :param checkbox_labels: the label of each checkbox the recap shows, in the order of the form
    :param defaults: the default value of each checkbox, as the macro reads the form with
    """
    checkboxes = [
        Option(label, format_yes_no(options[name]), options[name] != defaults[name])
        for name, label in checkbox_labels.items()
    ]
    return checkboxes + build_common_options(options)


def build_common_options(options: dict[str, Any]) -> list[Option]:
    """Return the options of the "Run" section, if the form has it, and of the "Summary" section, for a recap.

    The summary dataset is changed when the run writes one: by default, it writes none. Without it, what
    "If the summary is not written" says does not matter, and the recap does not show it.
    """
    shown = []
    if "on_error" in options:
        on_error = options["on_error"]
        changed = on_error != RUN_OPTION_DEFAULTS["on_error"]
        shown.append(Option(RUN_OPTION_LABELS["on_error"], RUN_ERROR_CHOICES[on_error], changed))
    summary_dataset = "none"
    if options["recap_dataset"]:
        kept_or_replaced = "earlier runs kept" if options["recap_append"] else "replaced by this run"
        summary_dataset = f"{options['recap_dataset']}, {kept_or_replaced}"
    shown.append(Option(SUMMARY_OPTION_LABELS["recap_dataset"], summary_dataset, bool(options["recap_dataset"])))
    if options["recap_dataset"]:
        on_recap_error = options["on_recap_error"]
        changed = on_recap_error != SUMMARY_OPTION_DEFAULTS["on_recap_error"]
        shown.append(Option(SUMMARY_OPTION_LABELS["on_recap_error"], SUMMARY_ERROR_CHOICES[on_recap_error], changed))
    return shown


def build_status_lookup(table: Table) -> dict[str, OrderedStatus]:
    """Return the statuses of a table by their code, each with its place in the order of the table."""
    return {status.code: OrderedStatus(order, status) for order, status in enumerate(table.statuses)}


def status_tone(statuses: dict[str, OrderedStatus], code: str) -> str:
    """Return the tone of a status from build_status_lookup(), or "" for a status the table does not list."""
    ordered = statuses.get(code)
    return ordered.status.tone if ordered else ""


def status_order(statuses: dict[str, OrderedStatus], code: str) -> int:
    """Return the order of a status from build_status_lookup(), or last for a status the table does not list."""
    ordered = statuses.get(code)
    return ordered.order if ordered else len(statuses)


def render_icon(status: Status) -> str:
    """Return the HTML of the icon of a status, in the colour of its tone."""
    return (
        f'<svg class="dtp-{status.tone}" viewBox="0 0 16 16" width="14" height="14" fill="none" '
        'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{ICON_SHAPES[status.icon]}</svg>'
    )


def render_banner(banner: Banner) -> str:
    """Return the HTML of a message the reader must see first."""
    words = [f"<strong>{escape_text(banner.title)}</strong>"]
    if banner.text:
        words.append(escape_text(banner.text))
    return f'<div class="{BANNER_CLASSES[banner.tone]}">{" ".join(words)}</div>'


def build_summary_dataset_banners(record: RunRecord) -> list[Banner]:
    """Return the banner of the summary dataset when the run wrote it, or none.

    A summary dataset not written is a problem of the run, whose banner the runner adds to the page: see
    core/problems.py.
    """
    written = record.written_summary_dataset
    if not written:
        return []
    rows = format_count(written["rows_written"], "row")
    return [Banner(TONE_MUTED, "Summary written.", f"{rows} in dataset {written['name']}.")]


def render_metric(metric: Metric, statuses: dict[str, OrderedStatus]) -> str:
    """Return the HTML of one headline figure. With a status, the interactive table can filter on it.

    Its number has the colour of its status, unless it is 0: a colour always means rows to look at. The figure of
    every row, a status the table does not have, and a figure without a status have none.

    :param statuses: the statuses of the table, from build_status_lookup()
    """
    status_attribute = f' data-status="{escape(metric.status)}"' if metric.status else ""
    tone = status_tone(statuses, metric.status) if metric.value != "0" else ""
    tone_class = f" dtp-{tone}" if tone else ""
    return (
        f'<span class="dtp-metric"{status_attribute}>'
        f'<span class="dtp-metric-value{tone_class}">{escape_text(metric.value)}</span> '
        f'<span class="dtp-metric-label">{escape_text(metric.label)}</span>'
        "</span>"
    )


def render_split(page: RecapPage) -> str:
    """Return a thin bar of the share of each status of the figures, or "".

    Only when the figures of the statuses add up to the figure that shows every row: otherwise the bar would not
    be a split of the rows. A share takes the tone of its status in the table, as its figure does: grey for a status
    the table does not have.
    """
    every_row = [metric for metric in page.metrics if metric.status == ALL_STATUSES]
    shares = [metric for metric in page.metrics if metric.status and metric.status != ALL_STATUSES]
    values = [metric.value for metric in every_row + shares]
    if len(every_row) != 1 or not all(value.isdigit() for value in values):
        return ""
    total = int(every_row[0].value)
    if not total or sum(int(metric.value) for metric in shares) != total:
        return ""
    statuses = build_status_lookup(page.table)
    fills = "".join(
        f'<span class="dtp-fill-{status_tone(statuses, metric.status) or TONE_MUTED}" '
        f'style="flex-grow: {int(metric.value)}" title="{escape_text(metric.label)}: {int(metric.value)}"></span>'
        for metric in shares
        if int(metric.value)
    )
    return f'<div class="dtp-split" aria-hidden="true">{fills}</div>'


def render_figures(page: RecapPage) -> str:
    """Return the figures as one strip, the ones with a status first, then the facts on its right, then the split.

    The figures with a status filter the table: they are the segments of the strip. The facts, with no status, are
    plain text.
    """
    statuses = build_status_lookup(page.table)
    filters = "".join(render_metric(metric, statuses) for metric in page.metrics if metric.status)
    facts = "".join(render_metric(metric, statuses) for metric in page.metrics if not metric.status)
    if not filters and not facts:
        return ""
    strip = f'<div class="dtp-strip">{filters}</div>' if filters else ""
    facts_html = f'<div class="dtp-facts">{facts}</div>' if facts else ""
    return f'<div class="dtp-figures">{strip}{facts_html}</div>{render_split(page)}'


def render_chip(chip: Chip) -> str:
    """Return the HTML of a short text in a grey box."""
    css_class = f"dtp-tag dtp-tag-{chip.tone}" if chip.tone else "dtp-tag"
    return f'<span class="{css_class}">{escape_text(chip.text)}</span>'


def render_section_title(section: Section) -> str:
    """Return the title of a section, with its note, not in bold, after it."""
    title = escape_text(section.title)
    if section.note:
        title += f' <span class="dtp-note">{escape_text(section.note)}</span>'
    return title


def render_section_values(section: Section, limit: int, second_view_id: str) -> str:
    """Return the chips of a section, the first ones only with a limit, then how many more; or its text.

    With the id of the radio button of the second table, the chips of a section in that table are always capped,
    and how many more is a link to it.

    :param limit: the number of chips to show, or 0 for all of them
    :param second_view_id: the id of the radio button that shows the second table, or "" without one
    """
    if not section.chips:
        return escape_text(section.text)
    linked = section.in_second_table and second_view_id
    if linked:
        limit = FOLDED_CHIPS
    shown = section.chips[:limit] if limit else section.chips
    html = "".join(render_chip(chip) for chip in shown)
    more = len(section.chips) - len(shown)
    if more and linked:
        html += f'<label class="dtp-more" for="{second_view_id}">+{more} more</label>'
    elif more:
        html += f'<span class="dtp-more">+{more} more</span>'
    return html


def render_settings(page: RecapPage, second_view_id: str) -> str:
    """Return the settings of the run, folded into one line, or "" if the page has none.

    The line names each section, with its first chips, then the options that are not at their defaults.
    Opened, it lists every section and every option. A section in the second table names only its first
    chips, open or not: the rest are a link to that table.

    :param second_view_id: the id of the radio button that shows the second table, or "" without one
    """
    if not page.sections and not page.options:
        return ""
    folded = [
        f'<span class="dtp-setting">{render_section_title(section)}: '
        f"{render_section_values(section, FOLDED_CHIPS, second_view_id)}</span>"
        for section in page.sections
    ]
    unfolded = [
        f"<dt>{render_section_title(section)}</dt><dd>{render_section_values(section, 0, second_view_id)}</dd>"
        for section in page.sections
    ]
    if page.options:
        changed_options = "".join(
            f'<span class="dtp-tag dtp-tag-changed">{escape_text(option.label)}: {escape_text(option.value)}</span>'
            for option in page.options
            if option.changed
        )
        if changed_options:
            folded.append(f'<span class="dtp-setting">Options changed: {changed_options}</span>')
        else:
            folded.append('<span class="dtp-setting">Options: all at their defaults</span>')
    for option in page.options:
        mark = ' <span class="dtp-changed">changed</span>' if option.changed else ""
        unfolded.append(f"<dt>{escape_text(option.label)}</dt><dd>{escape_text(option.value)}{mark}</dd>")
    return f'<details class="dtp-settings"><summary>{"".join(folded)}</summary><dl>{"".join(unfolded)}</dl></details>'


def render_cell(column: Column, value: Any, statuses: dict[str, OrderedStatus]) -> str:
    """Return the HTML of one cell of the static table. A status the table does not list shows its code, no icon.

    :param statuses: the statuses of the table, from build_status_lookup()
    """
    if column.kind == COLUMN_STATUS:
        ordered = statuses.get(value)
        if ordered is None:
            return f'<td><span class="dtp-status">{escape_text(value)}</span></td>'
        status = ordered.status
        return f'<td><span class="dtp-status">{render_icon(status)}{escape_text(status.label)}</span></td>'
    if column.kind == COLUMN_TAGS:
        return "<td>" + "".join(f'<span class="dtp-tag">{escape_text(tag)}</span>' for tag in value or []) + "</td>"
    shown = "" if value is None else escape_text(value)
    if column.kind == COLUMN_NUMBER:
        return f'<td class="dtp-nowrap dtp-number">{shown}</td>'
    if column.kind == COLUMN_LONG_TEXT or column.pinned:
        return f'<td class="dtp-wrap">{shown}</td>'
    return f"<td>{shown}</td>"


def render_table(table: Table) -> str:
    """Return the HTML of the static table, sorted by status, and the JSON block of its rows for the grid script."""
    if not table.rows:
        return f"<p>{escape_text(table.empty_message)}</p>"

    statuses = build_status_lookup(table)
    status_fields = [column.field for column in table.columns if column.kind == COLUMN_STATUS]
    rows = table.rows
    if status_fields:
        rows = sorted(rows, key=lambda row: status_order(statuses, row[status_fields[0]]))

    headers = "".join(
        f'<th class="dtp-number">{escape_text(column.header)}</th>'
        if column.kind == COLUMN_NUMBER
        else f"<th>{escape_text(column.header)}</th>"
        for column in table.columns
    )
    body = "".join(
        "<tr>" + "".join(render_cell(column, row.get(column.field), statuses) for column in table.columns) + "</tr>"
        for row in rows
    )
    note = f'<p class="dtp-table-note">{escape_text(table.note)}</p>' if table.note else ""
    return (
        f'{note}<div class="dtp-static-table"><table><thead><tr>{headers}</tr></thead>'
        f"<tbody>{body}</tbody></table></div>"
        f'<script type="application/json" class="dtp-table-data">{to_html_script_json(table.rows)}</script>'
    )


def render_tables(root_id: str, page: RecapPage) -> str:
    """Return the table under its title, or, with a second table, a switch that shows one table at a time.

    The switch is two radio buttons and their labels, which CSS alone switches: a downloaded recap switches
    too, and so does the static table. Each table is in an element of its own, for its grid script.
    """
    first = f'<div class="dtp-view" id="{table_holder_id(root_id, 1)}">{render_table(page.table)}</div>'
    if page.second_table is None:
        return f"<h3>{escape_text(page.table.title)}</h3>{first}"
    tables = [page.table, page.second_table]
    radios = "".join(
        f'<input type="radio" class="dtp-view-radio dtp-view-radio-{number}" name="{root_id}-view" '
        f'id="{view_radio_id(root_id, number)}"{" checked" if number == 1 else ""}>'
        for number in (1, 2)
    )
    tabs = "".join(
        f'<label class="dtp-view-tab dtp-view-tab-{number}" for="{view_radio_id(root_id, number)}">'
        f"{escape_text(table.title)}"
        f'<span class="dtp-count">{len(table.rows)}</span></label>'
        for number, table in enumerate(tables, start=1)
    )
    views = "".join(
        f'<div class="dtp-view dtp-view-{number}" id="{table_holder_id(root_id, number)}">{render_table(table)}</div>'
        for number, table in enumerate(tables, start=1)
    )
    return f'<div class="dtp-views">{radios}<div class="dtp-switch">{tabs}</div>{views}</div>'


def read_grid_cdn(plugin_config: Optional[dict[str, Any]]) -> GridCdn:
    """Return the AG Grid a recap opened outside DSS loads, from the plugin settings.

    A missing setting takes its default. An empty URL turns the loading off. So does a URL that is
    not http(s), since a downloaded recap is opened from a file, or an integrity that is not made of
    sha256, sha384 or sha512 hashes: a browser would load the file unchecked.
    """
    config = plugin_config or {}
    url = str(config.get("ag_grid_url", AG_GRID_DEFAULT_URL) or "").strip()
    integrity = str(config.get("ag_grid_integrity", AG_GRID_DEFAULT_INTEGRITY) or "").strip()
    off = GridCdn(url="", integrity="")
    if not url:
        return off
    if not re.match(r"https?://", url):
        logger.warning("AG Grid URL of the plugin settings ignored, it is not http(s): %s", url)
        return off
    if integrity and not re.fullmatch(INTEGRITY_PATTERN, integrity):
        logger.warning("AG Grid integrity of the plugin settings ignored, it is not a hash: %s", integrity)
        return off
    return GridCdn(url=url, integrity=integrity)


def render_grid_script(root_id: str, number: int, page: RecapPage, grid_cdn: GridCdn) -> str:
    """Return the script that turns a static table of the recap into an AG Grid table, or "" without rows.

    It holds no data: it reads the rows from the hidden JSON block of the table. Its settings go in as
    JSON that cannot close the script element. The script of the first table reads the figures.

    :param number: 1 for the table of the page, 2 for its second table
    """
    table = page.table if number == 1 else page.second_table
    if table is None or not table.rows:
        return ""
    first_view = view_radio_id(root_id, 1) if page.second_table is not None else ""
    figures = GridFigures(filter_rows=number == 1, view_radio=first_view if number == 1 else "")
    columns = [column._asdict() for column in table.columns]
    statuses = {
        code: {"label": ordered.status.label, "order": ordered.order, "icon": render_icon(ordered.status)}
        for code, ordered in build_status_lookup(table).items()
    }
    texts = {"search": table.search_placeholder, "csvFileName": table.csv_file_name}
    script = (
        GRID_SCRIPT.replace("__ROOT_ID__", root_id)
        .replace("__HOLDER_ID__", table_holder_id(root_id, number))
        .replace("__FIGURES__", to_html_script_json(figures))
        .replace("__COLUMNS__", to_html_script_json(columns))
        .replace("__STATUSES__", to_html_script_json(statuses))
        .replace("__TEXTS__", to_html_script_json(texts))
        .replace("__GRID_CDN__", to_html_script_json(grid_cdn))
    )
    return f"<script>{script}</script>"


def render_recap_html(record: RunRecord, page: RecapPage, grid_cdn: Optional[GridCdn] = None) -> str:
    """Return the HTML of the full recap.

    It has no title of its own: DSS shows "Result" above the HTML of a macro, and the plugin cannot
    change it (resultLabel only names the links and files a macro returns).

    Free text always goes through escape_text(). ng-non-bindable is also required: DSS runs a macro's
    HTML through AngularJS, which would execute a tag such as {{...}} in the reader's browser. So every
    value from the project sits inside that element, and the grid script after it holds none.

    The hidden JSON block holds the JSON recap of the page, for the code that runs the macro through
    the API. For a run, the runner has added to it what every recap has, such as the outcome and the
    problems. A browser never runs nor displays a script of type application/json.

    The meta tag keeps accents readable in the recap downloaded from DSS.

    :param record: the run record, for the context line and the summary dataset
    :param page: what the macro shows, with what the runner adds to it, such as the notices and the problems
    :param grid_cdn: the AG Grid to load outside DSS, from read_grid_cdn(); the default one if None
    """
    root_id = f"dtp-recap-{record.run_id}"
    cdn = read_grid_cdn(None) if grid_cdn is None else grid_cdn
    started_at = escape_text(format_started_at(record.started_at))
    context = (
        f"{escape_text(record.macro_label)} · Project {escape_text(record.project_key)} · "
        f"Run by {escape_text(record.run_by or 'unknown user')} · Started {started_at}"
    )
    # Sorted by colour. In each colour: the banners of the macro, the notices, the banners of the summary dataset,
    # then the problems.
    banners = sorted(
        [*page.banners, *page.notices, *build_summary_dataset_banners(record), *page.problem_banners],
        key=lambda banner: BANNER_ORDER.index(banner.tone),
    )
    json_recap = to_html_script_json(page.json_recap)
    return (
        '<meta charset="utf-8">'
        f"{STYLE}"
        f'<div class="dtp-recap" id="{root_id}" ng-non-bindable>'
        f'<p class="dtp-context">{context}</p>'
        f"{''.join(render_banner(banner) for banner in banners)}"
        f"{render_figures(page)}"
        f"{render_settings(page, view_radio_id(root_id, 2) if page.second_table is not None else '')}"
        f"{render_tables(root_id, page)}"
        f'<script type="application/json" id="dtp-recap-data">{json_recap}</script>'
        "</div>"
        f"{''.join(render_grid_script(root_id, number, page, cdn) for number in (1, 2))}"
    )
