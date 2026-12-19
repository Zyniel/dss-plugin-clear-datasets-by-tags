# Add a macro

The steps, in order. The example adds a macro `drop-old-partitions` ("Drop Old Partitions").

Before you start, read the [architecture](architecture.md). To see what a macro must provide at the minimum, read `tests/support/sample_macro.py`. For complete examples, read `python-lib/macros/clear_datasets_by_tags` (a macro that changes data) and `python-lib/macros/report_dataset_tags` (a macro that only reads).

## 1. Choose the id

- **Id of the macro:** lowercase letters and dashes, for example `drop-old-partitions`. It is the name of its folder in `python-runnables`. Do not change it later: scenarios and the API use it.
- **Name of the Python package:** the same with underscores: `drop_old_partitions`.

## 2. The code of the macro

Create `python-lib/macros/drop_old_partitions/` with:

| File | Content |
|---|---|
| `__init__.py` | A docstring that presents the macro, then `from macros.drop_old_partitions.macro import MACRO`. |
| `macro.py` | The subclass of `MaintenanceMacro`, with `id`, `label`, `summary_columns` (the columns of the macro only: see the rules), and an instance `MACRO`. Each method calls a function of the two next files. |
| A file for the work, for example `partitions.py` | Read the form, decide, then act. |
| `recap.py` | The JSON of the recap, the rows of the summary dataset, the `RecapPage`, and `describe_failures()`: what failed in the work, as a `WorkFailure` with the counts and a hint for the banner, or `None`. Each of them gets the fields of the macro: see the rules. |

Rules:

- **Use the shared code:** `core/options.py` to read the options of the form, `core/project.py` to read the project, `core/tags.py` to select datasets by tags, `recap/page.py` to describe the recap, `recap/text.py` for the text of the messages.
- **Never import another macro package.** If code of another package is useful, move it to `core` or `recap`, with its tests. A variant of the macro, which does the same work from another form, goes in the same package: see [Add a variant](#add-a-variant).
- **Leave the "Summary" section to the runner.** The runner reads it for every macro, before the work: do not read it in `run()`, nor add its options to yours. `run()` gets the name of the summary dataset of the run, or `None`: the work must leave that dataset alone, as the Clear Datasets by Tags macro never clears it. A macro that changes data reads its "Run" section itself, with `read_run_options()`.
- **Simulate by default.** A macro that changes data simulates by default ("Simulate" checked). Choose the default of each other option with care: an API call that sends no value gets it. A macro that only reads has no "Simulate" option.
- **Stop at the first error when asked.** When `options["on_error"]` is `ON_ERROR_STOP` ("Raise exception"), stop the work at the first failure, and mark the items not tried. The runner then ends the run in error.
- **Decide before you act.** Find all the blockers before you change anything, then raise `RunBlockedError` if there is one.
- **Report, do not crash.** A failure on one item goes into the recap, and the run continues with the next items. Then `describe_failures()` says what failed: the runner shows it in a red banner, because DSS shows a run that goes on as a success. Do not draw that banner in `build_recap_page()`.
- **Lay out only your own fields.** `run()` returns the fields of the macro, a dict, and the runner adds nothing to it. They hold at least `options`, the options of its form, and `notices`, a list of `Banner`: the rest is yours. `describe_counts()`, `build_recap_rows()` and `describe_failures()` receive only these fields. `build_recap_page()` also receives the run record (`RunRecord`, in `core/record.py`), for the fields of the JSON recap that sit among those of the macro, in the order of its automation guide: `options`, with `RunRecord.all_options()`, which gives the options of the macro then the "Summary" options, as the settings of the recap do too, `duration_seconds`, with `round_duration()` of `recap/text.py`, and `recap_dataset`. The runner adds to the page what every recap shows: the first five fields and the last two of the JSON recap, the notices, the banner of each problem, and the "Duration" figure, last. Do not add them in `build_recap_page()`.
- **List and fill only your own columns.** The runner writes the 5 common columns of the summary dataset, `run_id`, `run_started_at`, `macro`, `project_key` and `run_by`, then the columns of the macro: `summary_columns` lists only the columns of the macro, and `build_recap_rows()` fills only them.
- **Count, do not list.** A banner gives counts for what the summary dataset holds, and details only for what it cannot give, such as an error of DSS (use `describe_dss_error()`) or a tag of the form. A message must not grow with the project.
- **Absolute imports:** `from core.tags import matches`.
- **Follow the [coding standards](../CODING_STANDARDS.md):** names, records, messages, docstrings and tests.

## 3. The form

Create `python-runnables/drop-old-partitions/runnable.json`. The easiest way: copy the one of `clear-datasets-by-tags`, then change it.

- `meta.label`: the same as `label` in `macro.py`.
- `meta.description`: the tile text, 130 characters at most. The tile of the macro on the Macros page shows 3 lines of it, as plain text, and DSS cuts a 4th line under a fade.
- `meta.category`: `"Project maintenance"`, to be in the same section as the other macros.
- `impersonate`: `true`. `resultType`: `"HTML"`. `macroRoles`: `[{"type": "PROJECT_MACROS"}]`.
- `permissions`: `["WRITE_CONF"]` for a macro that changes data, `["READ_CONF"]` for a macro that only reads.
- The parameters of the macro first.
- Then, at the end, the sections below, **copied with no change**:
  - for a macro that changes data only: the "Run" section, with `on_error`. Change only the descriptions of the section and of `on_error`, to say which errors your macro can have;
  - for every macro: the "Summary" section, with `recap_to_dataset`, `recap_dataset`, `recap_append`, `on_recap_error`. The runner reads it: the code of the macro does not.
- A macro that only reads, like the Report Dataset Tags macro, has no "Run" section. Only its summary dataset can fail the run, with `on_recap_error`.
- Each field of type `STRINGS` has its own `"defaultValue": []`.
- No `paramsPythonSetup`: the plugin zip holds no `resource/`. A category tag is typed in a list of tags, as DSS writes it: see [ADR-0005](adr/0005-category-tags-are-typed-not-picked-from-a-list.md).

A form intro is optional: `python-runnables/drop-old-partitions/long-description.md`, next to `runnable.json`. DSS renders it as Markdown at the top of the form, above the fields, and keeps it above the recap of a run. Without one, DSS shows the tile text there, as for the Report Dataset Tags macro. The easiest way: copy the one of `clear-datasets-by-tags`, then change it.

- **What it says:** it starts with the first sentence of the tile text, so that the form names the macro of the tile. Then it says each rule of the form once, such as how to write the tags, so that the descriptions of the fields stay short: DSS shows them as plain text, in a narrow column beside the fields. A fold, closed when the form opens, can hold the longer rules, with the guide link.
- **Its HTML:** DSS reads no Markdown inside HTML, so a fold and its list are written in HTML. A fold starts with `<details><summary>`, its title and `</summary>` on one line: the refresh finds it so, and a test of the plugin files checks it. Use only the tags that DSS keeps: `details`, `summary`, `ul`, `li`, `p`, `b`, `strong`, `code`, `a`, `br`. DSS removes the others and keeps their text, so that a fold would show unfolded: see [verification](verification.md), row 43. Put a text such as `<category>` between backticks, or DSS removes it as a tag.
- **Its guide link:** each form intro has one, on a line of its own, `<p><a href="https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/<version>/docs/macros/drop-old-partitions/user-guide.md">Read the user guide</a></p>`, with the version of `plugin.json`. `release.py prepare` writes the version of each release there, so that an installed version links the guide of that version, and refuses a form intro with no guide link, or with several.
- **Never in `runnable.json`:** DSS reads its key `longDescription` before `long-description.md`. A test fails when a form has it, so that the form intro lives in one place.

## 4. The entry point

Copy `python-runnables/clear-datasets-by-tags/runnable.py` into `python-runnables/drop-old-partitions/`. Change only:

- the docstring;
- the import: `from macros.drop_old_partitions import MACRO`;
- the name of the class, for example `DropOldPartitions`.

## 5. The tests

1. Run `uv run pytest tests/plugin`. These tests already check the form, its tile text and its form intro, `runnable.py`, the import rules and the zip of the new macro. Those that check its name in the bug report form, the README and the admin guide pass once step 6 adds it there.
2. Create `tests/macros/drop_old_partitions/` and test:
   - the work of the macro, with the fake objects of `tests/support/fakes.py`, through `run()` of `tests/support/runs.py`: it runs the macro to its end with the runner, and returns the finished run, its run record, its fields and its page, with its outcome and its problems;
   - its options and their default values;
   - its recap, through `run()` too. To build the page from fields made by hand, give `build_recap_page()` the run record of `make_run_record()`, in `tests/support/runs.py`;
   - its form (order of the parameters, default values and labels equal to the code);
   - its `runnable.py`, with `tests/support/dataiku_stub.py`.
3. If the macro needs a fake DSS object that does not exist yet, add it to `tests/support/fakes.py`.

## 6. The documentation

1. Create `docs/macros/drop-old-partitions/user-guide.md` (for users) and, if the macro runs in scenarios, `automation.md`, as [writing the docs](writing.md) says. Add their paths to `PAGES_FOR_USERS` in `tests/plugin/test_docs.py`, and a row for each to the "Documentation" table of the [README](../README.md#documentation).
2. Add a section for the macro to "The macros" of the [README](../README.md), with the image of its recap, then of its form in a folded "The form" block: `docs/images/drop-old-partitions/recap.png` and `form.png`. The refresh of the [screenshots](screenshots.md) takes them on a test DSS. In `tests/screenshots/demo_projects.py`:
   - add to `SALES_DATASETS` the datasets the recap of the macro must show, and a row for each to the table of the screenshots page;
   - write the form of its run, as the README describes it, and the results the README states: a `NamedTuple` of the results, added to `Results`, and the function that reads them from the JSON recap. The refresh fills only the field types that the docstring of `fill_form()`, in `tests/screenshots/dss_ui.py`, lists: for another type, extend it;
   - add the macro to `list_readme_macros()`.

   Then run the refresh, and write the captions and the alt texts of the README from the expected results.
3. Add its name to the "Macro" list of the bug report form, `.github/ISSUE_TEMPLATE/bug_report.yml`.
4. Add it to the [rights table](admin-guide.md#rights) of the admin guide: who can run it, and what it changes. For a macro that changes data, also say in [Before you install](admin-guide.md#before-you-install) what it can lose, and what it never touches.
5. Describe its recap in [the design of a recap](recap-design.md): a section for its banners, its figures, its settings and its table, then its [statuses](recap-design.md#the-statuses), each with its colour and its icon. A status takes the colour of what it means.
6. Describe the new macro in the [CHANGELOG](../CHANGELOG.md).

## 7. The check on DSS

1. Build the zip and install it on a test DSS.
2. Check that the macro is in the **Project maintenance** section.
3. Run it as a simulation, then for real, on a test project.
4. Write the results in [verification](verification.md).

## Add a variant

A variant does the same work as a macro, from another form, such as the Clear Datasets by Tags (CSV) macro, whose form takes the tags as tag texts: see [ADR-0007](adr/0007-a-macro-package-holds-a-macro-and-its-variants.md). It goes in the package of its macro.

1. **The id:** the id of its macro, a dash, then what differs, such as `clear-datasets-by-tags-csv`.
2. **The code:** in `macro.py`, a subclass of the class of the macro, with its own `id` and `label`, and what differs in a class attribute, such as `tag_form`. Then an instance of it, such as `CSV_MACRO`, that `__init__.py` exposes next to `MACRO`.
3. **The form and the entry point:** steps 3 and 4, in `python-runnables/<id of the variant>/`. Its `runnable.py` imports the instance of the variant from the package of its macro.
4. **The tests:** steps 5 and 7, in the tests of its macro. `tests/plugin` already checks its form, its `runnable.py`, the import rules, and its name in the bug report form, the README and the admin guide.
5. **The documentation:** the user guide and the automation guide of its macro describe it, and their rows in the "Documentation" table of the [README](../README.md#documentation) name it. The README gives it a section with the screenshot of its form. The README shows the recap of the variant only when its recap gains or loses a part of the recap of its macro: see [screenshots](screenshots.md). The rights table of the [admin guide](admin-guide.md#rights) names it next to its macro, and so does [Before you install](admin-guide.md#before-you-install) for a macro that changes data. Add its name to the "Macro" list of the bug report form, after the name of its macro.
