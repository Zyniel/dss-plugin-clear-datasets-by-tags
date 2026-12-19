# Architecture

How the plugin works: what happens during a run, how the code is split, and what each macro provides. To add a macro, follow [Add a macro](adding-a-macro.md): it links here when you need a detail.

## The steps of a run

A macro does only its own work. The rest is the same for every macro, and the **runner** does it: `core/runner.py`.

When someone runs a macro, DSS calls its `runnable.py`, which calls `run_macro()` of the runner:

1. **Get ready.** Read who runs the macro and the plugin settings, then get the project from DSS.
2. **Read the "Summary" section** of the form.
3. **Do the work.** The macro reads the rest of its form, decides what to do, then does it. It returns [the fields of the macro](#the-fields-of-the-macro), a dict.
4. **Write the summary dataset,** if the form asks for one.
5. **Work out [the outcome](#the-outcome)** from what failed, in the work or with the summary dataset. Then build [the run record](#the-run-record).
6. **Build the page.** The macro describes what its recap shows, and the runner adds what every recap shows.
7. **End the log:** the totals, the problems, the outcome, then the JSON recap on the `RECAP_JSON` line.
8. **End the run.** If the outcome is `FAILED`, raise an error. Otherwise, return the HTML recap.

**A form that is not valid, or a blocker in a real run, ends the run at step 2 or 3,** with [an error](#the-errors). Nothing has changed. The run writes no summary dataset and no `RECAP_JSON` line.

More about some steps:

- **Steps 2 to 6 are `run_to_end()`,** which the tests call. It returns the finished run, `FinishedRun`: the run record, the fields of the macro and the page. It makes no HTML, and does not raise `RunFailedError`.
- **Step 1 never stops the run for a login or a setting.** When DSS does not give the login, it stays empty. A plugin setting that is not valid is ignored, with a WARNING at the start of the log.
- **In step 2, the runner reads the "Summary" section for every macro.** So no macro can forget it, then fail after its work. When this section and the rest of the form are both not valid, the message is about this section.
- **In step 4, a failure does not stop the run,** because the work is already done. It becomes a problem of the run.
- **At the end of step 7, the runner waits half a second.** DSS stops reading the log as soon as the macro returns, and DSS 13.4.4 once lost the `RECAP_JSON` line.

### The outcome

| What failed | Its option says | Outcome | What DSS shows |
|---|---|---|---|
| Nothing | | `SUCCESS` | A success |
| Something | Go on | `WARNING` | A success, with a banner in the recap |
| Something | End in error | `FAILED` | An error, with no recap |

Two things can fail, and each one has its option in the form:

| What can fail | Its option | Go on | End in error |
|---|---|---|---|
| The work | "If an error occurs", only for a macro that changes data | "Continue, run ends as success" | "Continue, run ends in error", or "Raise exception", which also stops the work at the first error |
| The summary dataset | "If the summary is not written" | "Continue" | "Fail the run" |

When both fail, one option that says to end in error is enough: the outcome is `FAILED`.

`core/problems.py` turns each failure into a `Problem`: its message, its banner, and whether it ends the run in error. It also works out the outcome, and writes the log lines of the problems and the message of a failed run.

### The errors

A run raises three errors on purpose. DSS shows the message of the error in place of the recap.

| Error | When | What is done |
|---|---|---|
| `ValueError` | The form is not valid: its "Summary" section in step 2, the rest in step 3. | Nothing. |
| `RunBlockedError` | A blocker stops a real run, in step 3. | Nothing. |
| `RunFailedError` | The outcome is `FAILED`, in step 8. | Everything before: the work, the summary dataset and the log. |

The message of `RunFailedError` gives every problem, then where the details are: in the summary dataset if it was written, or in the run log.

## The map of the packages

All the code is in `python-lib`, in three packages: `core`, `recap` and `macros`.

```
python-lib/
  core/                  Shared by all macros
    runner.py              The steps of a run: run_macro() and run_to_end()
    macro.py               MaintenanceMacro: what each macro provides
    record.py              RunRecord: what every run has, whatever its macro
    problems.py            The problems of a run, and its outcome
    options.py             Reads the options of a form, with its "Run" and "Summary" sections
    tags.py                Reads the tag rules of a form, and selects the datasets
    project.py             Reads a project: its datasets, its sharing, its Flow
  recap/                 Shared by all macros
    page.py                RecapPage: the description of a recap
    html.py                Turns this description into HTML
    text.py                The texts of the messages: counts, durations, errors of DSS
    dataset.py             Writes the summary dataset
  macros/                One package per macro, with its variants
    clear_datasets_by_tags/
      __init__.py            Exposes MACRO, and CSV_MACRO for its variant
      macro.py               The classes of the macro and of its variant: they call the next two files
      clearing.py            The work: read the form, decide, clear
      recap.py               What the recap and the summary dataset hold: JSON recap, page, rows
    report_dataset_tags/   The same files, with report.py for the work: read and count the tags
```

**Only the files that DSS calls import `dataiku`:** `python-runnables/<macro id>/runnable.py`. So you can test all the rest on your computer, without DSS. Each `runnable.py` gives the runner its macro, the client of the DSS API, a function that opens a dataset, the values of the form and the plugin settings.

### The import rules

They keep the macros independent. `tests/plugin/test_import_rules.py` checks them:

- `core` and `recap` never import a macro.
- A macro package never imports another one.
- A `runnable.py` imports only the package of its macro and the shared code.
- Nothing in `python-lib` imports `dataiku`.
- Imports are absolute: `from core.tags import matches`, never `from .tags import matches`.

**Share code when a second macro needs it, not before.** When two macros of different packages need the same code, move it to `core` or `recap`, with its tests. For example, `clear_dataset()` stays in `clear_datasets_by_tags`, since no other package clears datasets.

### The variants

A variant does the same work as a macro, from another form. For example, the form of the Clear Datasets by Tags (CSV) macro takes tag texts. A variant is in the package of its macro, and has its own folder in `python-runnables`: see [ADR-0007](adr/0007-a-macro-package-holds-a-macro-and-its-variants.md).

## What a macro provides

A macro is a subclass of `MaintenanceMacro`, in `core/macro.py`, and one instance of it, `MACRO`. A variant is a subclass of the class of its macro, with its own instance, such as `CSV_MACRO`. The package exposes both.

| Item | What it is |
|---|---|
| `id` | The name of its folder in `python-runnables`, such as `clear-datasets-by-tags`. |
| `label` | Its name on the Macros page, the same as in its `runnable.json`. |
| `summary_columns` | Its own columns of the summary dataset. |
| `run()` | Does the work, and returns the fields of the macro. It gets the name of the summary dataset, which the work must leave alone. |
| `describe_counts()` | Gives the totals of the run, for the log. |
| `build_summary_rows()` | Gives the rows of the summary dataset, with the values of its own columns. |
| `describe_failures()` | Says what failed in the work, as a `WorkFailure`: a message with counts, such as "1 of 3 datasets failed, 2 cleared.", and a hint that only the banner shows. Gives `None` when nothing failed, and always for a macro that only reads. |
| `build_recap_page()` | Describes the recap, as a `RecapPage`, with the JSON recap in its `json_recap`. |

`build_recap_page()` gets the fields of the macro and the run record. The three methods before it get only the fields of the macro.

### The fields of the macro

`run()` returns a dict, and each macro chooses what it holds, such as `simulate` and `blockers` for the Clear Datasets by Tags macro. The runner adds nothing to it. It reads only two fields, which every macro has:

- **`options`:** the options of the form, without those of the "Summary" section. A macro that changes data puts `on_error` there, the value of "If an error occurs": the outcome depends on it.
- **`notices`:** what the reader must know while the run goes on, as a list of `Banner`.

### What the runner adds

| To | The macro gives | The runner adds |
|---|---|---|
| The summary dataset | Its own columns | Before them, the 5 common columns: `run_id`, `run_started_at`, `macro`, `project_key` and `run_by` |
| The JSON recap | Its own fields, and three of the run | First, `run_id`, `macro`, `project_key`, `run_by` and `started_at`. Last, `outcome` and `problems` |
| The page | Its banners, figures, settings and tables | The notices, a banner for each problem, and the "Duration" figure, last |

The three fields of the run are among those of the macro, in the order that the automation guide of the macro gives. So `build_recap_page()` puts them in the JSON recap, from the run record:

| Field | Its value |
|---|---|
| `options` | `record.all_options(fields["options"])`: the options of the macro, then those of the "Summary" section. |
| `duration_seconds` | `round_duration(record.duration)`, of `recap/text.py`. |
| `recap_dataset` | `record.summary_dataset`. |

## The run record

What every run has, whatever its macro: `RunRecord`, in `core/record.py`. The runner builds it in step 5, and nothing changes it after.

| Field | What it holds |
|---|---|
| `run_id` | The id of the run: 32 hexadecimal digits, new for each run. |
| `macro_id`, `macro_label` | The id of the macro, and its name on the Macros page. |
| `project_key` | The project. |
| `run_by` | The login of the user who ran it, or `""` when DSS does not give it. |
| `started_at` | When it started, in UTC, such as `2026-11-02T19:10:00Z`. |
| `duration` | How long steps 2 and 3 took, in seconds. |
| `summary_options` | The options of the "Summary" section: `SummaryOptions`, in `core/options.py`. |
| `summary_dataset` | How the summary dataset was written: its name, the number of rows and the error. `None` when the form asks for none. |
| `outcome` | `SUCCESS`, `WARNING` or `FAILED`: see [the outcome](#the-outcome). |
| `problems` | The problems of the run, the work first, then the summary dataset. |

## The HTML recap

[The design of a recap](recap-design.md) says what a recap shows, and how it looks. The code makes it in two parts:

1. **The macro describes it, and writes no HTML.** It fills a `RecapPage`, of `recap/page.py`, with its banners (`Banner`), its figures (`Metric`), its settings (`Section` and `Option`) and its tables (`Table`).
2. **`render_recap_html()`, of `recap/html.py`, turns it into HTML,** the same way for every macro. It takes the line at the top of the recap and the banner "Summary written." from the run record.

**The interactive table.** The HTML holds a simple table. In the browser, a script replaces it with a table of AG Grid, a JavaScript library. In DSS, AG Grid is already in the page. A downloaded recap loads it from the URL of the plugin settings. Without AG Grid, the simple table stays.

**A recap with two tables** has a script for each, and loads AG Grid once. Only the first script reads the figures, since a click on a figure filters the first table. The table that does not show has a height of 0, but keeps its width: AG Grid needs it to lay out the columns.

## Security

- **No extra rights.** The macros run with the rights of the user: `"impersonate": true` in each `runnable.json`.
- **The text of a project never becomes HTML.** The names of datasets, the tags and the messages of DSS go through `escape_text()` before they go into the HTML.
- **AngularJS runs nothing of a recap.** DSS does not filter the HTML of a macro, and passes it through AngularJS. So all the text of a project is inside an element with `ng-non-bindable`: a `{{...}}` in the name of a dataset stays text.
- **The JSON blocks never run.** The JSON recap and the rows of the tables are in `<script type="application/json">` blocks, which the browser does not run. `<`, `>` and `&` are escaped in them, so a name such as `</script>` cannot close the block.
- **The script of a table holds no data.** It reads the rows from the JSON block of its table, and shows each value as text.
- **A recap never loads AG Grid in DSS.** The script loads it only in a page with no AG Grid and no AngularJS. The browser then checks the file with the hash of the plugin settings, unless an administrator emptied it.
- **AG Grid Community only.** DSS also has the Enterprise modules, but they are under the license of Dataiku: never use them.

## The DSS API calls

| Call | Used to | Good to know |
|---|---|---|
| `dataiku.api_client()` | Call the API with the rights of the user who runs the macro. | Only in `runnable.py`. |
| `client.get_auth_info()["authIdentifier"]` | Know who runs the macro. | |
| `client.get_project(project_key)` | Get the project. | |
| `project.list_datasets()` | List the datasets, with `projectKey`, `name`, `type`, `managed`, `tags`, `params.connection` and `partitioning.dimensions`. | A dataset with another `projectKey` is a foreign dataset. One without `managed` counts as external. |
| `project.get_settings().get_raw()["exposedObjects"]` | Find the datasets shared with other projects. | Only for project administrators. |
| `project.get_flow().get_graph().get_source_computables()` | Find the datasets with no recipe. | |
| `project.get_dataset(name).clear()` | Clear a dataset, every partition included. | When DSS cannot clear the data, the call does not raise: its answer has `error` or `fatal`. |
| `project.get_tags()` | Read the project tag list. | It also holds the tags of other objects, such as recipes. |
| `project.client.get_general_settings().get_raw()["globalTagsCategories"]` | Read the tag categories of DSS, with their tags. | Only for DSS administrators. |
| `dataiku.Dataset(name, project_key=..., ignore_flow=True)` | Write the summary dataset. | A write replaces the data. With "Append mode", the code sets `spec_item["appendMode"]` before `get_writer()`, and DSS adds the rows. |
| `window.agGrid`, in the page of DSS | Build the interactive table. | Not a public API. DSS 13.4.4 has AG Grid 29.2. |
