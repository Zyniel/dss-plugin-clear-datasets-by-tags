# Add a macro

Follow these steps in order. The example is a macro `drop-old-partitions`, "Drop Old Partitions". If your macro does the same work as another one, from another form, follow [Add a variant](#add-a-variant).

Before you start, read:

- **Two sections of the architecture:** [the steps of a run](architecture.md#the-steps-of-a-run), and [what a macro provides](architecture.md#what-a-macro-provides).
- **The smallest possible macro:** `tests/support/sample_macro.py`.
- **The macro closest to yours:** `python-lib/macros/clear_datasets_by_tags` changes data, and `python-lib/macros/report_dataset_tags` only reads.

## 1. Choose the id

- **The id of the macro:** lowercase letters and dashes, such as `drop-old-partitions`. You cannot change it later: scenarios and API calls use it.
- **The name of its package:** the id with underscores, `drop_old_partitions`.

## 2. The code of the macro

Create the package `python-lib/macros/drop_old_partitions/`:

| File | What it holds |
|---|---|
| `__init__.py` | A docstring that presents the macro, `from macros.drop_old_partitions.macro import MACRO`, and `__all__ = ["MACRO"]`. |
| `macro.py` | The subclass of `MaintenanceMacro`, and its instance `MACRO`. Each method calls a function of the next two files. |
| `partitions.py`, or another name that says the work | The work, for `run()`. |
| `recap.py` | What the recap and the summary dataset hold, for the other methods. |

Follow the [coding standards](../CODING_STANDARDS.md) and [the import rules](architecture.md#the-import-rules), which also say where to put code that two macros need. Use the code that all macros share, in `core` and `recap`: [the map of the packages](architecture.md#the-map-of-the-packages) says what each file does.

### The work

**Never change the summary dataset of the run:** it can hold the rows of earlier runs. `run()` gets its name.

`run()` does this, in order:

1. **Read the form,** with the functions of `core/options.py`: `read_checkbox()` and `read_choice()` for your options, and `read_run_options()` for the "Run" section of a macro that changes data. With them, a wrong value takes the default, with no error. When the macro cannot run with what the form gives, such as no included tag, raise `ValueError`. Leave the "Summary" section to the runner.
2. **Decide before you act.** Find every blocker before you change anything. In a real run, if there is one, raise `RunBlockedError`. A simulation shows it in its recap, and goes on.
3. **Act on one item after the other.** When one fails, keep its error for the recap, and go on with the next one. If `on_error` is `ON_ERROR_STOP`, stop at the first failure, and mark the items that you did not try.
4. **Return [the fields of the macro](architecture.md#the-fields-of-the-macro),** with at least `options` and `notices`.

**A macro that changes data simulates by default:** it has the parameter `simulate`, checked. Choose the default of each other option with care too: an API call that does not give the option gets it.

### The recap

- **Give only what belongs to your macro.** The runner adds the rest, such as the common columns, the notices and the "Duration" figure: see [what the runner adds](architecture.md#what-the-runner-adds). That section also gives the three fields of the run that you put in the JSON recap.
- **Say what failed in `describe_failures()`,** with counts. Do not add a banner for it: the runner does.
- **Count, do not list.** A message must not grow with the project: see [the banners](recap-design.md#the-banners).
- **Show the options with `build_options()`,** of `recap/html.py`. It compares them with their defaults, and marks those that changed.

## 3. The form

1. Create the folder `python-runnables/drop-old-partitions/`, named after the id.
2. Copy into it the `runnable.json` of `clear-datasets-by-tags` if your macro changes data, or of `report-dataset-tags` if it only reads.
3. Change only:
   - `meta.label`: the same as `label` in `macro.py`;
   - `meta.description`: the tile text, 130 characters at most. DSS shows 3 lines of it, and cuts the rest;
   - `meta.icon`: `icon-trash` for a macro that clears or deletes, as the macros of DSS do. For another macro, choose one of the [FontAwesome 3.2.1 icons](https://fontawesome.com/v3.2.1/icons/), never a name in `dku-icon-...`: DSS 13 shows nothing for it on the page of the plugin. See row 54 of [verification](verification.md#the-plugin);
   - `resultLabel`: the name of the macro in it;
   - `meta.displayOrderRank`: the place of the macro on the page of the plugin in DSS. The macros count from 1, in the alphabetical order of their labels, as their tiles. Add 1 to the rank of each macro that comes after yours;
   - the parameters of the macro, before the "Run" section, or before the "Summary" section in a macro that only reads;
   - two descriptions: which errors your macro can have, in `on_error`, and what a row of the summary dataset is, in `recap_to_dataset`.

The copy has the right `permissions`: `WRITE_CONF` for users who can write in the project, `READ_CONF` for those who can read it.

The tests check the rest. For your own parameters, know these rules:

- A field of type `STRINGS` has `"defaultValue": []`.
- A `visibilityCondition` is `model.<checkbox>`, or `model.<select list> != '<one of its values>'`.
- No `paramsPythonSetup`: see [ADR-0005](adr/0005-category-tags-are-typed-not-picked-from-a-list.md).

### The form intro

The form intro is the text above the fields. It is optional: without one, DSS shows the tile text there. To write one, copy the `long-description.md` of `clear-datasets-by-tags` next to your `runnable.json`, then change it:

- **Say each rule of the form once,** such as how to write a tag. Then the descriptions of the fields can stay short: DSS shows them in a narrow column.
- **Put the longer rules in a fold,** closed when the form opens. Write it all in HTML, since DSS reads no Markdown inside it.
- **Keep the guide link on a line of its own,** as below, with the version of `plugin.json`. Prepare release writes the version of each release there, and refuses a form intro with no guide link, or with several. Add no other link.

```html
<p><a href="https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/<version>/docs/macros/drop-old-partitions/user-guide.md">Read the user guide</a></p>
```

The tests check these rules:

- It starts with the first sentence of the tile text.
- A fold starts with `<details><summary>`, its title and `</summary>`, on one line.
- Its HTML tags are only `details`, `summary`, `ul`, `li`, `p`, `b`, `strong`, `code`, `a` and `br`, which DSS keeps.
- A text such as `<category>` is between backticks: otherwise DSS removes it, as a tag.
- It is never in `runnable.json`, under the key `longDescription`.

## 4. The entry point

Copy `python-runnables/clear-datasets-by-tags/runnable.py` into `python-runnables/drop-old-partitions/`. Change only:

- the docstring at the top, which names the macro;
- the import: `from macros.drop_old_partitions import MACRO`;
- the name of the class, such as `DropOldPartitions`.

## 5. The tests

1. Run `uv run pytest tests/plugin`. These tests check the files of every macro, so yours too. Those that ask for a name in a doc, or for a guide, pass after step 6.
2. Create `tests/macros/drop_old_partitions/`, and test:
   - **the work, the options and the recap,** with the fake objects of `tests/support/fakes.py`. `run()`, of `tests/support/runs.py`, runs the macro to its end and returns the finished run. To build a page from fields made by hand, `make_run_record()`, next to it, gives the run record;
   - **the form:** the order of its parameters, and its defaults and labels, the same as in the code;
   - **`runnable.py`,** with `tests/support/dataiku_stub.py`.
3. If you need a DSS object that has no fake yet, add it to `tests/support/fakes.py`.

## 6. The documentation

1. **The guides:** write `docs/macros/drop-old-partitions/user-guide.md` and, if the macro runs in scenarios, `automation.md`, as [Writing the docs](writing.md) says. Add their paths to `PAGES_FOR_USERS` in `tests/plugin/test_docs.py`, and a row for each to the "Documentation" table of the [README](../README.md#documentation).
2. **The README:** add a section `### Drop Old Partitions` to "The macros", with the image of its recap, then the image of its form in a folded block, "The form". The [refresh of the screenshots](screenshots.md) takes both on a test DSS: `recap.png` and `form.png`, in `docs/images/drop-old-partitions/`. Before you run it, change `tests/screenshots/demo_projects.py`:
   - add to `SALES_DATASETS` the datasets that the recap must show, and a row for each to the table of the screenshots page;
   - write the form of the run, and the results that the README states: a `NamedTuple`, added to `Results`, and the function that reads them from the JSON recap. The refresh fills only the types of fields that `fill_form()`, in `tests/screenshots/dss_ui.py`, lists: for another type, extend it;
   - add the macro to `list_readme_macros()`.

   After the refresh, write the captions and the alt texts from these results.
3. **The bug report form:** add the name of the macro to the "Macro" list of `.github/ISSUE_TEMPLATE/bug_report.yml`.
4. **The admin guide:** add the macro to its [rights table](admin-guide.md#rights). If it changes data, also say in [Before you install](admin-guide.md#before-you-install) what it can lose, and what it never touches.
5. **[The design of a recap](recap-design.md):** add a section for the recap of the macro, with its banners, figures, settings and table. Then add its [statuses](recap-design.md#the-statuses), each with its colour and its icon.
6. **The [CHANGELOG](../CHANGELOG.md):** describe the macro in the notes of the next release.

## 7. The check on DSS

1. Build the zip, and install it on a test DSS.
2. Check that the macro is in the **Project maintenance** section of the **Macros** page.
3. Run it on a test project. If it changes data, run a simulation, then a real run.
4. Write the results in [verification](verification.md).

## Add a variant

Follow these steps for a macro that does the same work as another one, from another form: see [the variants](architecture.md#the-variants).

1. **The id:** the id of its macro, a dash, then what differs, such as `clear-datasets-by-tags-csv`.
2. **The code:** in `macro.py`, write a subclass of the class of the macro, with its own `id` and `label`. Put what differs in a class attribute, such as `tag_form`. Create its instance, such as `CSV_MACRO`, and expose it in `__init__.py`, next to `MACRO`.
3. **The form and the entry point:** follow steps 3 and 4, in `python-runnables/<id of the variant>/`. Start from the files of its macro, and give the variant its own `meta.displayOrderRank`. In `runnable.py`, use the instance of the variant in place of `MACRO`.
4. **The tests and the check on DSS:** follow steps 5 and 7, with the tests in the folder of its macro.
5. **The documentation:**
   - **The guides of its macro** describe the variant too, and so do their rows in the "Documentation" table of the [README](../README.md#documentation).
   - **The README** has a section for the variant, with the image of its form, which the refresh of step 6 takes. It shows its recap only when this recap gains or loses a part, compared with the recap of its macro: see [screenshots](screenshots.md).
   - **The [rights table](admin-guide.md#rights) of the admin guide** names it next to its macro. For a macro that changes data, [Before you install](admin-guide.md#before-you-install) names it too.
   - **The "Macro" list of the bug report form** has its name, after the name of its macro.
   - **The [CHANGELOG](../CHANGELOG.md)** describes it in the notes of the next release.
