# Architecture

How the plugin works: what happens during a run, how the code is split, and what each macro provides. To add a macro, follow [Add a macro](adding-a-macro.md): it links here when you need a detail.

## The steps of a run

A macro does only its own work. The rest is the same for every macro, and the runner does it: `core/runner.py`.

When someone runs a macro, DSS calls its `runnable.py`, which calls `run_macro()` of the runner:

1. Get ready. Read who runs the macro and the plugin settings, then get the project from DSS.
2. Read the "Summary" section of the form.
3. Do the work. The macro reads the rest of its form, decides what to do, then does it. It returns [the fields of the macro](#the-fields-of-the-macro), a dict.
4. Write the summary dataset, if the form asks for one.
5. Work out [the outcome](#the-outcome) from what failed, in the work or with the summary dataset. Then build [the run record](#the-run-record).
6. Build the page. The macro describes what its recap shows, and the runner adds what every recap shows.
7. End the log: the totals, the problems, the outcome, then the JSON recap on the `RECAP_JSON` line.
8. End the run. If the outcome is `FAILED`, raise an error. Otherwise, return the HTML recap.

A form that is not valid, or a blocker in a real run, ends the run at step 2 or 3, with [an error](#the-errors). Nothing has changed. The run writes no summary dataset and no `RECAP_JSON` line.

The order matters in three places:

- The runner reads the "Summary" section itself, before the work. So no macro can forget it, then fail after its work. When this section and the rest of the form are both not valid, the message is about this section.
- The work is already done when the summary dataset is written. So a failure there does not stop the run: it becomes a problem of the run.
- The runner waits half a second after the last line of the log: DSS stops reading the log as soon as the macro returns.

Steps 2 to 6 are `run_to_end()`, which the tests call. It makes no HTML, and does not raise `RunFailedError`.

### The outcome

Two things can fail: the work, and the summary dataset. Each one has its option in the form, "If an error occurs", only in a macro that changes data, and "If the summary is not written". The option says whether its failure ends the run in error. One such failure is enough: the outcome is `FAILED`, and DSS shows an error, with no recap. With other failures only, the outcome is `WARNING`: DSS shows a success, and the recap has a banner for each. With no failure, it is `SUCCESS`. `core/problems.py` works it out.

### The errors

DSS shows the message of an error in place of the recap. A run raises three on purpose: `ValueError` for a form that is not valid and `RunBlockedError` for a blocker, both before anything changes, then `RunFailedError` in step 8, when the work, the summary dataset and the log are done.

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

Only the files that DSS calls import `dataiku`: `python-runnables/<macro id>/runnable.py`. So you can test all the rest on your computer, without DSS. Each `runnable.py` gives the runner its macro, the client of the DSS API, a function that opens a dataset, the values of the form and the plugin settings.

### The import rules

They keep the macros independent, and the code testable without DSS. `tests/plugin/test_import_rules.py` lists them and checks them.

Share code when a second macro needs it, not before. When two macros of different packages need the same code, move it to `core` or `recap`, with its tests. For example, `clear_dataset()` stays in `clear_datasets_by_tags`, since no other package clears datasets.

### The variants

A variant does the same work as a macro, from another form. For example, the form of the Clear Datasets by Tags (CSV) macro takes tag texts. A variant is in the package of its macro, and has its own folder in `python-runnables`: see [ADR-0007](../adr/0007-a-macro-package-holds-a-macro-and-its-variants.md).

## What a macro provides

A macro is a subclass of `MaintenanceMacro`, in `core/macro.py`, and one instance of it, `MACRO`. A variant is a subclass of the class of its macro, with its own instance, such as `CSV_MACRO`. The package exposes both.

The docstrings of `MaintenanceMacro` say what each attribute and each method gives. In short, `run()` does the work, and returns the fields of the macro. The other methods describe these fields, for the log, the summary dataset, the problems of the run and the recap.

### The fields of the macro

`run()` returns a dict, and each macro chooses what it holds. The runner adds nothing to it, and reads only two fields, which every macro has:

- `options`: the options of the form, without those of the "Summary" section. A macro that changes data puts `on_error` there, the value of "If an error occurs": the outcome depends on it.
- `notices`: what the reader must know while the run goes on, as a list of `Banner`.

### What the runner adds

- To the summary dataset: the common columns, `COMMON_SUMMARY_COLUMNS`, before those of the macro.
- To the JSON recap: the first fields, which say who ran what and when, and the last ones, `outcome` and `problems`.
- To the page: the notices, a banner for each problem, and the "Duration" figure, last.

Three fields of the run sit among those of the macro in the JSON recap, in the order that its automation guide gives. So `build_recap_page()` puts them there, from the run record:

| Field | Its value |
|---|---|
| `options` | `record.all_options(fields["options"])` |
| `duration_seconds` | `round_duration(record.duration)`, of `recap/text.py` |
| `recap_dataset` | `record.summary_dataset` |

## The run record

What every run has, whatever its macro: `RunRecord`, in `core/record.py`, which says what each field holds. The runner builds it in step 5, once the outcome is known, and nothing changes it after.

## The HTML recap

[The design of a recap](recap-design.md) says what a recap shows, and how it looks. The code makes it in two parts:

1. The macro describes it, and writes no HTML. It fills a `RecapPage`, of `recap/page.py`, with its banners (`Banner`), its figures (`Metric`), its settings (`Section` and `Option`) and its tables (`Table`).
2. `render_recap_html()`, of `recap/html.py`, turns it into HTML, the same way for every macro. It takes the line at the top of the recap and the banner "Summary written." from the run record.

The HTML holds a simple table. In the browser, a script replaces it with an interactive table of AG Grid, a JavaScript library: the one of DSS, or, in a downloaded recap, the one at the URL of the plugin settings. Without AG Grid, the simple table stays.

A recap with two tables has a script for each. The table that does not show has a height of 0, but keeps its width: AG Grid needs it to lay out the columns.

## Security

- The macros run with the rights of the user: `"impersonate": true` in each `runnable.json`.
- DSS does not filter the HTML of a macro, and passes it through AngularJS. So the text of a project, such as the name of a dataset, a tag or a message of DSS, goes through `escape_text()`, and sits in an element with `ng-non-bindable`: a `{{...}}` stays text.
- The rows and the JSON recap are in JSON blocks, which the browser does not run and which a name such as `</script>` cannot close. The script of a table holds no data: it reads its block, and shows each value as text.
- A recap never loads AG Grid in DSS. Outside DSS, the browser checks the file with the hash of the plugin settings, unless an administrator emptied it.
- Use only AG Grid Community. DSS also has the Enterprise modules, but they are under the license of Dataiku.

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
| `window.agGrid`, in the page of DSS | Build the interactive table. | Not a public API. |
