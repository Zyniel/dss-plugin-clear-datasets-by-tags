# Architecture

How the code is split, which rules keep it clean, and the steps of a run.

## The three parts of the code

All the code is in `python-lib`, in three packages: `core`, `recap` and `macros`. It does not depend on DSS: you can test it on your computer.

```
python-lib/
  core/                  Shared by all macros
    macro.py               MaintenanceMacro: what each macro must provide
    record.py              RunRecord: what every run has, whatever its macro, with its problems (Problem)
    runner.py              run_to_end() runs a macro to its end, and run_macro() also logs it and returns its HTML
    problems.py            The problems of a run and its outcome: their banners, log lines and failure message
    options.py             Reads the form: the "Summary" section of every form, the "Run" section of macros that change data
    project.py             Reads a project: datasets, sharing, Flow
    tags.py                Selects datasets: all of them or by included tags, then excluded tags
  recap/                 Shared by all macros
    page.py                RecapPage: the description of a recap (banners, figures, table...)
    html.py                Builds the HTML recap and its interactive table
    text.py                The text of the messages: counts, durations, errors of DSS
    dataset.py             Writes the summary dataset
  macros/                One folder per macro, with its variants
    clear_datasets_by_tags/
      __init__.py            Exposes MACRO, and CSV_MACRO for its variant, the Clear Datasets by Tags (CSV) macro
      macro.py               The classes of the macro and of its variant, which connect the two next files
      clearing.py            The work: read the form, decide, clear
      recap.py               The content of the recap: JSON, rows of the summary dataset, HTML page
    report_dataset_tags/   Same layout, with report.py for the work: read and count the tags
```

Only the files that DSS calls import `dataiku`:

| File | DSS calls it to |
|---|---|
| `python-runnables/<macro>/runnable.py` | Run the macro. It calls `run_macro()` with the macro, the API client and a function that opens a dataset. |

## The import rules

These rules keep the macros independent. `tests/plugin/test_import_rules.py` checks them.

- `core` and `recap` never import a macro.
- A macro package never imports another one. If two macros of different packages need the same code, it goes into `core` or `recap`.
- `runnable.py` imports only the package of its macro and the shared code.
- Nothing in `python-lib` imports `dataiku`.
- Imports are absolute: `from core.tags import matches`, never `from .tags import matches`.

**When to share code?** When a second macro needs it, not before. For example, `clear_dataset()` stays in `clear_datasets_by_tags` while no macro of another package clears datasets.

**A variant** does the same work as a macro, from another form, such as the Clear Datasets by Tags (CSV) macro, whose form takes the tags as tag texts. It is in the package of its macro, with its own folder in `python-runnables`, and its id is the id of its macro, a dash, then what differs: see [ADR-0007](adr/0007-a-macro-package-holds-a-macro-and-its-variants.md).

## What a macro provides

Each macro defines a subclass of `MaintenanceMacro` (in `core/macro.py`) and one instance of it, named `MACRO`. A variant defines a subclass of the class of its macro, and one instance of it, such as `CSV_MACRO`. The package exposes both.

| Item | Use |
|---|---|
| `id` | The name of its folder in `python-runnables`, for example `clear-datasets-by-tags`. |
| `label` | Its name on the Macros page, the same as in its `runnable.json`. |
| `summary_columns` | The columns of its summary dataset, after the 5 common columns that the runner writes for every macro. |
| `run()` | Does the work and returns the fields of the macro (a dict). It gets the name of the summary dataset, which the work leaves alone: the runner reads the "Summary" section of the form, and no macro does (step 2). Raises `ValueError` if the rest of the form is not valid, and `RunBlockedError` if a blocker stops a real run. Both happen before anything changes. |
| `describe_counts()` | The totals of the run, for the log, from the fields of the macro. |
| `build_recap_rows()` | The rows of the summary dataset, from the fields of the macro, with the values of its own columns only. |
| `build_recap_page()` | The description of the HTML recap (`RecapPage`), from the fields of the macro and the run record, with the JSON recap of the macro in its `summary`: for the API, the hidden block of the HTML and the `RECAP_JSON` log line. It holds only what the macro shows: the runner adds the rest (step 6). |
| `describe_failures()` | What failed in the work, from the fields of the macro, as a `WorkFailure`, or `None` when nothing failed. A `WorkFailure` has the message, as counts, such as "1 of 3 datasets failed, 2 cleared.", and a hint that only the banner shows, such as `Click "Failed" to list them.`. The runner asks it once, after the summary dataset: it shows it in a red banner, logs it, and fails the run with it when "If an error occurs" asks for it. A macro that only reads returns `None`. |

The fields of the macro, the dict that `run()` returns, have at least `options`, the options of its form without the "Summary" options, and `notices` (a list of `Banner`). A macro that changes data reads its "Run" section itself, so `on_error` is in its `options`: the runner reads it there to work out the outcome. The other fields are the macro's own, such as `simulate` and `blockers` of the Clear Datasets by Tags macro. The runner adds nothing to them.

The JSON recap keeps the order of the automation guide of each macro. The runner writes its first five fields, `run_id`, `macro`, `project_key`, `run_by` and `started_at`, and its last two, `outcome` and `problems`. In between, the macro lays out its fields, with the fields of the run record that sit among them: `options`, its own options then the "Summary" options, as `RunRecord.all_options()` gives them, `duration_seconds`, the duration of the run, rounded by `round_duration()` of `recap/text.py`, and `recap_dataset`, from the result of the summary dataset.

## The run record

The runner keeps what every run has, whatever its macro, in the run record (`RunRecord`, in `core/record.py`), apart from the fields of the macro:

| Field | Holds |
|---|---|
| `run_id` | The id of the run: 32 hexadecimal digits, new for each run. |
| `macro_id`, `macro_label` | The id of the macro, and its name on the Macros page. |
| `project_key` | The project. |
| `run_by` | The login of the user who ran it, or `""` when DSS does not give it. |
| `started_at` | When it started, in UTC, such as `2026-11-02T19:10:00Z`. |
| `duration` | How long the work of the macro took, in seconds. |
| `summary_options` | The options of the "Summary" section of the form (`SummaryOptions`, in `core/options.py`), which the runner reads before the work (step 2). |
| `summary_dataset` | How the run wrote its summary dataset (`SummaryDatasetResult`: its name, the rows written and the error), or `None` when the form asks for none. |
| `outcome` | `SUCCESS`, `WARNING` or `FAILED`: see step 5. |
| `problems` | The problems of the run (`Problem`), the work first, then the summary dataset. |

The runner builds it once, at the end of the run, after the outcome. It is a `NamedTuple`: once built, it does not change.

The finished run (`FinishedRun`) that `run_to_end()` returns holds the run record, the fields of the macro and the page.

The smallest possible macro is in `tests/support/sample_macro.py`. The tests of the shared code use it.

## The steps of a run

`core/runner.py` has two entries. `run_to_end()` runs a macro to its end, steps 2 to 6, and returns the finished run (`FinishedRun`): the run record, the fields of the macro and the page. It makes no HTML and does not raise `RunFailedError`: the tests of the runner and of the macros read the finished run. `run_macro()`, which `runnable.py` calls, is step 1, `run_to_end()`, then steps 7 and 8.

1. **Who runs the macro:** reads the login with `client.get_auth_info()`. If this fails, the login stays empty.
2. **The "Summary" section:** reads the options of the "Summary" section of the form with `read_summary_options()`, and logs them on a line of their own, before the work. A section that is not valid raises `ValueError`, and the work never runs. The runner reads this section for every macro, and no macro reads it: none can forget it and fail after its work. So when the "Summary" section of a form and the rest of it, such as the tag rules of the Clear Datasets by Tags macro, are both not valid, the form is refused for its "Summary" section.
3. **The work:** calls `macro.run()`, with the name of the summary dataset, which the work leaves alone, and measures how long it took. It returns the fields of the macro. The `Options:` line that a macro logs gives the options of its form only.
4. **The summary dataset:** if the form asks for it, writes it: the 5 common columns, `run_id`, `run_started_at`, `macro`, `project_key` and `run_by`, which the runner fills, then the columns of the macro. A failure goes into the result of the summary dataset and does not stop the run: the work is already done.
5. **The outcome:** worked out once, after the summary dataset. `core/problems.py` lists the problems, the work first (`macro.describe_failures()`, asked once), then the summary dataset, and gives the outcome. It gives each problem its banner, its log line and its part of the message of a failed run. Each problem fails the run only if its option asks for it: "Continue, run ends in error" or "Raise exception" in "If an error occurs", from the options of the macro, for the work, "Fail the run" in "If the summary is not written", from the "Summary" options, for the summary dataset. With "Raise exception", the macro itself stops its work at the first error. The outcome is:
   - `SUCCESS`: no problem;
   - `WARNING`: problems, and the run goes on. DSS shows the run as a success: it cannot show a macro run as a warning. So the recap shows each problem in a banner: red for the work, yellow for the summary dataset;
   - `FAILED`: a problem whose option asks to end the run in error.

   The runner then builds the run record.
6. **The page:** `macro.build_recap_page()`, from the fields of the macro and the run record. The runner adds to it what every recap shows: the notices of the run, the banner of each problem, and the "Duration" figure, last. It also writes the first five fields and the last two of the JSON recap. `run_to_end()` returns here.
7. **The end of the log:** writes the totals, one line per problem (WARNING, or ERROR when it fails the run), the outcome, then the `RECAP_JSON` line with the whole recap, then waits half a second. Without this wait, DSS 13.4.4 once lost this last line.
8. **The end:** if the outcome is `FAILED`, raises `RunFailedError`. Its message gives every problem, then where the details are: the summary dataset if it was written, else the run log. Otherwise, returns the HTML recap of the page.

| Error | Raised by | When |
|---|---|---|
| `ValueError` | `run_to_end()`, for the "Summary" section (step 2), or `macro.run()`, for the rest of the form | The form is not valid. Nothing changed. |
| `RunBlockedError` | `macro.run()` | A blocker stops a real run. Nothing changed. |
| `RunFailedError` | `run_macro()` | A problem whose option asks to end the run in error. The summary dataset and the log are written first. |

DSS shows the message of the error as the result of the run.

## The HTML recap

Each macro describes its recap with a `RecapPage` (`recap/page.py`). `recap/html.py` builds the page the same way for all macros:

1. the context: macro, project, who ran it, when;
2. the banners (`Banner`) of the macro, the notices of the run, the result of the summary dataset and the problems of the run, sorted by tone: in each tone, in this order. `render_recap_html()` takes the run record and the page: the run record gives the context and the result of the summary dataset, and the page the rest. A banner gives counts for what the summary dataset holds, and details only for what it cannot give, so that its length does not depend on the size of the project;
3. the figures (`Metric`), on one line. The figures with a status come first: a click on one filters the table. The figures with none, such as the duration, are on their right. When the figures of the statuses add up to the one of every row (`ALL_STATUSES`), a thin bar shows the share of each. A figure has no tone of its own: `render_metric()` gives it the tone of its status;
4. the settings, folded into one line: the sections (`Section`), such as the tags, with their first 6 chips, then the options (`Option`) that are not at their defaults, or "Options: all at their defaults". Opened, a list of every section and every option. `build_options()` marks an option changed by comparing it with the defaults its form is read with: each macro gives the labels and the `OPTION_DEFAULTS` of its checkboxes, and `build_common_options()` compares the options of every form with `RUN_OPTION_DEFAULTS` and `SUMMARY_OPTION_DEFAULTS`;
5. the table (`Table`), described by its columns (`Column`) and its statuses (`Status`). With a second table (`RecapPage.second_table`), such as the Tags table of the Clear Datasets by Tags macro, a switch above them shows one table at a time: two radio buttons and their labels, which CSS alone switches. The figures filter the first table, and a click on one shows it again. A section with `in_second_table` names its first chips only: "+N more" opens the second table.

Kinds of columns:

| Kind | Shows |
|---|---|
| `COLUMN_TEXT` | Text on one line. |
| `COLUMN_LONG_TEXT` | Text on several lines if needed. |
| `COLUMN_STATUS` | The icon and the label of the status. The table is sorted by status, failures first. |
| `COLUMN_TAGS` | A list, shown as chips. |
| `COLUMN_NUMBER` | A number, aligned on the right. `None` shows nothing. |

What each part of a recap shows, for each macro, the order of the banners, the tones, and the parts that take one are in [the design of a recap](recap-design.md).

The HTML contains a simple table. In DSS, a script replaces it with an AG Grid table: sort, filters, search, CSV export. Each table has its script, which reads the rows of its own element; only the script of the first table reads the figures. DSS 13 provides AG Grid in its pages (`window.agGrid`). A downloaded recap, opened alone, loads AG Grid Community once from the URL of the plugin settings, for every table. Without AG Grid, the simple table stays. A hidden view keeps its width (height 0), so that AG Grid lays out the columns of its table.

## Security

- **No extra rights.** The macros run with the rights of the user (`"impersonate": true`).
- **Escaped text.** Dataset names, tags and DSS messages are free text: they all go through `escape_text()` (`html.escape`).
- **No AngularJS.** DSS shows the HTML of a macro without filtering it, and passes it through AngularJS. The whole recap is inside an element with `ng-non-bindable`: a `{{...}}` in a dataset name is not evaluated.
- **Inactive JSON blocks.** The recap and the rows of the table are in `<script type="application/json">` blocks, which the browser does not run. `<`, `>` and `&` are escaped inside, so a name like `</script>` cannot close the block.
- **A script with no data.** The script of a table contains no data of the project: it reads the JSON block of its table and shows each value as text.
- **AG Grid Community only.** The Enterprise modules that DSS contains are under the license of Dataiku.
- **A CDN only outside DSS.** The script loads AG Grid only on a page without AG Grid and without AngularJS, so never in DSS. The browser checks the file with its hash.

## The DSS API calls

| Call | Used to | Note |
|---|---|---|
| `project.list_datasets()` | List the datasets with `projectKey`, `name`, `type`, `managed`, `tags`, `params.connection`, `partitioning.dimensions`. | Without `managed`, a dataset counts as external. |
| `project.get_settings().get_raw()["exposedObjects"]` | Find the datasets shared with other projects. | Only for project administrators. |
| `project.get_flow().get_graph().get_source_computables()` | Find the datasets that no recipe builds. | |
| `project.get_dataset(name).clear()` | Clear a dataset, all partitions included. | DSS reports a failure in the answer (`error`, `fatal`), and does not raise. |
| `project.get_tags()` | Read the project tag list. | It also holds the tags of other objects, such as recipes. |
| `project.client.get_general_settings().get_raw()["globalTagsCategories"]` | Read the tag categories of DSS, with their tags. | Only for DSS administrators. |
| `client.get_auth_info()["authIdentifier"]` | Know who runs the macro. | |
| `dataiku.Dataset(...)` | Write the summary dataset. | Outside a recipe, a write replaces the data. With "Append mode", the macro sets `spec_item["appendMode"]` before `get_writer()`: the write session of DSS then appends the rows. |
| `window.agGrid` in the DSS page | Build the interactive table. | Not a public API: DSS 13.4.4 provides AG Grid 29.2. |
