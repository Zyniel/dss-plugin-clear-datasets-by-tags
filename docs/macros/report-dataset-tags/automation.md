# Report Dataset Tags: automation

How to run this macro from a scenario or a script, and read its results as data.

**It changes nothing in your project.** So you can run it often, for example each week, to follow how your datasets use tags. It writes only its recap, and only if you check "Write to a dataset".

## Check your parameters first

**A wrong value does not always raise an error.** If an option is not a real `true` or `false`, the macro uses its default without telling you. So with `"recap_to_dataset": "false"`, as text, the macro **still writes to the summary dataset**. It also ignores a parameter with a typo in its name.

To check your parameters, read `options` in the [JSON recap](#the-json-recap): it holds the values that the macro really used. The macro refuses a few other wrong values: see [Wrong values](#wrong-values).

## Scenarios

The macro has one option for errors, **"If the summary is not written"**. It is for a summary dataset that the macro cannot write:

| Choice | Value | What DSS shows |
|---|---|---|
| Continue (default) | `CONTINUE` | A success, with a yellow message at the top of the recap. |
| Fail the run | `FAIL` | An error: the step turns red. |

If you keep a history in the summary dataset, choose "Fail the run". Otherwise a run can be missing from it, and the step stays green.

**DSS cannot show a macro run as a warning.** So with "Continue", a green step can hide a problem. To find it, read the `Problem:` line of the [run log](#the-run-log), or `outcome` in the [JSON recap](#the-json-recap): it is `"WARNING"`.

## If a run fails

**Read the message first.** When a run ends in error, DSS shows only its message, not its recap. For a scenario, the message is in "Last runs". In a script, `get_result` raises an error with this message.

**The step failed, and the summary dataset has no row.** The message says why:

- **`Summary not written to dataset recap.`** The macro could not write to the summary dataset, here `recap`. The `RECAP_JSON` line of the run log has the whole recap.
- **Another message:** a parameter is wrong, and the macro did nothing. The log has no `RECAP_JSON` line.

## Run the macro from a script

```python
import json
import re

import dataiku

project = dataiku.api_client().get_default_project()
macro = project.get_macro("pyrunnable_clear-datasets-by-tags_report-dataset-tags")
run_id = macro.run(params={"show_unused_tags": True})
html = macro.get_result(run_id, as_type="string")
if isinstance(html, bytes):  # The API client can return bytes.
    html = html.decode("utf-8")
block = re.search(r'<script type="application/json" id="dtp-recap-data">(.*?)</script>', html, re.DOTALL)
recap = json.loads(block.group(1))
print(recap["counts"])
```

The HTML recap holds the [JSON recap](#the-json-recap) in a hidden block: the last lines of the example read it.

**DSS gives the result only once.** After `get_result`, the run does not exist any more.

### Macro id

`pyrunnable_clear-datasets-by-tags_report-dataset-tags`

### Parameters

| Parameter | In the form | Values | Default |
|---|---|---|---|
| `show_unused_tags` | Show unused tags | `true` or `false` | `true` |
| `aggregate_by_tag` | Aggregate by tag | `true` or `false`. With `false`, the table of the HTML recap has one row per tag and dataset. | `true` |
| `recap_to_dataset` | Write to a dataset | `true` or `false`. With `false`, the macro ignores `recap_dataset`. | `true` if you give `recap_dataset` |
| `recap_dataset` | Summary dataset | The name of a dataset of this project, or `PROJECTKEY.name` | none |
| `recap_append` | Append mode | `true` or `false` | `true` |
| `on_recap_error` | If the summary is not written | `"CONTINUE"` or `"FAIL"` | `"CONTINUE"` |

A parameter that is missing or empty takes its default.

### Wrong values

**The macro replaces these values by their default, without telling you:**

- in `show_unused_tags`, `aggregate_by_tag` and `recap_append`, a value that is not a real `true` or `false`, such as `"false"`;
- in `on_recap_error`, a value that is not in the table above.

Only a real `false` in `recap_to_dataset` turns the summary dataset off: with `"false"`, as text, the macro still writes to `recap_dataset`.

**The macro refuses these values.** The run ends in error, and does nothing: `recap_to_dataset` set to `true` with no `recap_dataset`, or a `recap_dataset` of another project.

## Summary dataset

Check **Write to a dataset**, and pick a new, empty, managed dataset of your project in **Summary dataset**. The macro never writes into a dataset that has other columns.

**"Append mode" keeps the earlier runs.** It is checked by default: each run adds its rows, so you get a history of your tags. To see how a tag is used over time, group the rows by `run_started_at` and `tag`.

**If you uncheck "Append mode", each run deletes the rows of the runs before it.**

Each run writes one row per tag and dataset:

- a tag on 3 datasets gives 3 rows;
- an unused tag gives 1 row, with an empty `dataset`;
- a dataset with no tag gives 1 row, with an empty `tag` and the status `UNTAGGED`.

All columns are text:

| Column | Content |
|---|---|
| `run_id` | Id of the run, the same for all its rows. |
| `run_started_at` | Start of the run in UTC, for example `2026-11-02T19:10:00Z`. |
| `macro` | Id of the macro: `report-dataset-tags`. |
| `project_key` | The project where the macro ran. |
| `run_by` | The login of the user who ran it. |
| `tag` | The tag, or empty for a dataset with no tag. |
| `tag_category` | The category of the tag (`Stage` for `Stage:Raw`), or empty. |
| `tag_status` | `USED`, `UNKNOWN`, `UNUSED` or `UNTAGGED`. The user guide says [what each one means](user-guide.md#read-the-recap). |
| `dataset` | The dataset, or empty for an unused tag. |
| `dataset_type` | The type of the dataset, or empty. |

## The run log

The main lines of the log, in this order:

1. a line that starts with `Summary options:`, with the options of the "Summary" section;
2. a line that starts with `Options:`, with the other options;
3. a line per tag, with its status and its number of datasets;
4. the datasets with no tag;
5. a WARNING line for each thing that the macro could not check;
6. the number of rows written to the summary dataset, if any;
7. the totals;
8. a `Problem:` line if the summary dataset was not written: a WARNING, or an ERROR when it ends the run in error;
9. `Outcome: SUCCESS`, `Outcome: WARNING` or `Outcome: FAILED`;
10. a line that starts with `RECAP_JSON`, with the whole [JSON recap](#the-json-recap).

## The JSON recap

The same JSON is in the hidden block of the HTML recap, and on the `RECAP_JSON` line of the log. A run that ends in error has it only in its log. A run that stopped because a parameter is wrong does not have it at all.

Its fields, in their order:

| Field | Content |
|---|---|
| `run_id`, `macro`, `project_key`, `run_by`, `started_at` | The run. |
| `options` | The options that the macro used, with the same names as the parameters. |
| `categories_checked` | If the macro could read the tag categories of DSS. |
| `notices` | What you must know. |
| `counts` | `datasets`, `tagged`, `untagged`, `tags`, `used`, `unknown`, `unused`. |
| `duration_seconds` | Total duration. |
| `recap_dataset` | `null`, or `{"name", "rows_written", "error"}`. |
| `tags` | One object per tag: `tag`, `category`, `status`, `detail`, `dataset_count`, `datasets`. |
| `untagged_datasets` | The names of the datasets with no tag. |
| `outcome` | `"SUCCESS"`, `"WARNING"` (the summary dataset was not written, and the run went on) or `"FAILED"`. |
| `problems` | What went wrong: here, only the summary dataset. |
