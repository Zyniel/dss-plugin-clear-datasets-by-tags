# Clear Datasets by Tags: automation

How to run this macro from a scenario or a script, and read its results as data. **Clear Datasets by Tags (CSV)** works the same way: only its [macro id](#macro-id) and the [parameters](#parameters) of its tags differ.

## Check your parameters first

**A wrong value does not always raise an error.** If an option is not a real `true` or `false`, the macro uses its default without telling you. So `"purge_shared": "false"`, as text, **still clears the shared datasets**.

Two other mistakes raise no error either, and can clear the datasets that you wanted to keep:

- **A typo in the name of a parameter.** With `exclude_tags` in place of `excluded_tags`, the macro excludes nothing.
- **A text in place of a list of tags.** `"excluded_tags": "keep, final"` is one tag, `keep, final`, which no dataset has. Write `["keep", "final"]`.

So run your script with `"simulate": true` first. Then read `options`, `included_match` and `excluded_tags` in the [JSON recap](#the-json-recap): they hold the values that the macro really used.

The macro refuses a few other wrong values, and clears nothing: see [Wrong values](#wrong-values).

## Scenarios

In a scenario, choose an option that ends the run in error. Then the step turns red when something goes wrong.

**"If an error occurs"** is for a dataset that DSS cannot clear. Keep the default:

| Choice | Value | What the macro does | What DSS shows |
|---|---|---|---|
| Continue, run ends in error (default) | `FAIL` | Tries the other datasets. | An error: the step turns red. |
| Continue, run ends as success | `CONTINUE` | Tries the other datasets. | A success, with a red message at the top of the recap. |
| Raise exception | `STOP` | Stops. The next datasets are skipped, with the skip code `STOPPED`. | An error: the step turns red. |

**"If the summary is not written"** is for a summary dataset that the macro cannot write. The datasets are cleared anyway. If you keep a history in this dataset, choose "Fail the run". Otherwise a run can be missing from it, and the step stays green.

| Choice | Value | What DSS shows |
|---|---|---|
| Continue (default) | `CONTINUE` | A success, with a yellow message at the top of the recap. |
| Fail the run | `FAIL` | An error: the step turns red. |

**DSS cannot show a macro run as a warning.** So with "Continue, run ends as success" or "Continue", a green step can hide a problem. To find it, read the `Problem:` lines of the [run log](#the-run-log), or `outcome` in the [JSON recap](#the-json-recap): it is `"WARNING"`.

## If a run fails

**Read the message first.** When a run ends in error, DSS shows only its message, not its recap. For a scenario, the message is in "Last runs". In a script, `get_result` raises an error with this message.

**`Summary not written to dataset recap.`** A real run **did clear the datasets.** Only the summary dataset, here `recap`, was not written: the `RECAP_JSON` line of the run log has the whole recap.

**`2 of 14 datasets failed, 12 cleared. Details in the summary dataset recap.`** The summary dataset, here `recap`, has the error of each failed dataset, in `detail`. With no summary dataset, read the run log.

**`Nothing was cleared.`** The macro stopped, because it could not check which datasets are shared, or which ones have no recipe. The user guide says [what to do](user-guide.md#if-something-goes-wrong).

**The step failed, but the summary dataset has no row.** The run stopped before clearing anything: a parameter is wrong, or a check blocked it. The message in the scenario's "Last runs" says which. There is one exception, the first message above: with `Summary not written to dataset`, a real run did clear the datasets.

### After an update

After an update, a step or script that uses an old parameter is refused and clears nothing.

| You use | Do this |
|---|---|
| `included_category_tags` or `excluded_category_tags` | Move the tags to `included_tags` or `excluded_tags`. In a scenario, delete the step and add it again: saving it keeps the old value. |
| `included_tags_text` or `excluded_tags_text` with Clear Datasets by Tags | Change the macro id to the CSV one, and give all the tags as text. In a scenario, delete the step, and add one that runs Clear Datasets by Tags (CSV). |

## Run the macro from a script

**This example clears data,** because `simulate` is `False`. It clears the datasets with the tag `temporary` or `Department:Marketing`, but not those with the tag `keep`:

```python
import json
import re

import dataiku

project = dataiku.api_client().get_default_project()
macro = project.get_macro("pyrunnable_clear-datasets-by-tags_clear-datasets-by-tags")
run_id = macro.run(
    params={
        "included_tags": ["temporary", "Department:Marketing"],
        "excluded_tags": ["keep"],
        "simulate": False,
    }
)
html = macro.get_result(run_id, as_type="string")
if isinstance(html, bytes):  # The API client can return bytes.
    html = html.decode("utf-8")
block = re.search(r'<script type="application/json" id="dtp-recap-data">(.*?)</script>', html, re.DOTALL)
recap = json.loads(block.group(1))
print(recap["counts"])
```

The HTML recap holds the [JSON recap](#the-json-recap) in a hidden block: the last lines of the example read it.

**DSS gives the result only once.** After `get_result`, the run does not exist any more.

With Clear Datasets by Tags (CSV), give the tags as text:

```python
macro = project.get_macro("pyrunnable_clear-datasets-by-tags_clear-datasets-by-tags-csv")
run_id = macro.run(
    params={
        "included_tags_text": "temporary, Department:Marketing",
        "excluded_tags_text": "keep",
        "simulate": False,
    }
)
```

### Macro id

- Clear Datasets by Tags: `pyrunnable_clear-datasets-by-tags_clear-datasets-by-tags`
- Clear Datasets by Tags (CSV): `pyrunnable_clear-datasets-by-tags_clear-datasets-by-tags-csv`

### Parameters

| Parameter | In the form | Values | Default |
|---|---|---|---|
| `included_scope` | Include | `"TAGS"` (Datasets with the included tags) or `"ALL_DATASETS"` (All datasets) | `"TAGS"` |
| `included_tags` | Included Tags | Clear Datasets by Tags only. A list of texts, one per tag. | none |
| `included_tags_text` | Included Tags | Clear Datasets by Tags (CSV) only. One text, with commas or line breaks between the tags. | none |
| `included_match` | Included tags match | `"ANY"` or `"ALL"` | `"ANY"` |
| `excluded_tags` | Excluded Tags | Clear Datasets by Tags only. A list of texts, one per tag. | none |
| `excluded_tags_text` | Excluded Tags | Clear Datasets by Tags (CSV) only. One text, with commas or line breaks between the tags. | none |
| `excluded_match` | Excluded tags match | `"ANY"` or `"ALL"` | `"ANY"` |
| `simulate` | Simulate | `true` or `false` | `true` |
| `purge_partitioned` | Clear partitioned datasets | `true` or `false` | `false` |
| `purge_shared` | Clear shared datasets | `true` or `false` | `true` |
| `purge_without_recipe` | Clear datasets with no recipe | `true` or `false` | `false` |
| `on_error` | If an error occurs | `"CONTINUE"`, `"FAIL"` or `"STOP"` | `"FAIL"` |
| `recap_to_dataset` | Write to a dataset | `true` or `false`. With `false`, the macro ignores `recap_dataset`. | `true` if you give `recap_dataset` |
| `recap_dataset` | Summary dataset | The name of a dataset of this project, or `PROJECTKEY.name` | none |
| `recap_append` | Append mode | `true` or `false` | `true` |
| `on_recap_error` | If the summary is not written | `"CONTINUE"` or `"FAIL"` | `"CONTINUE"` |

A parameter that is missing or empty takes its default. The user guide says [how the macro chooses the datasets](user-guide.md#choose-the-datasets), and [what you can lose](user-guide.md#the-options) with each option.

**To clear every dataset except some,** set `included_scope` to `"ALL_DATASETS"`, and give the excluded tags. The macro then ignores the included tags. Excluded tags alone are refused.

**Write a category tag as DSS does:** `"Stage:Raw"`, with no space after the colon. See [Category tags](user-guide.md#category-tags).

**For Clear Datasets by Tags (CSV),** the text follows the rules of [Paste many tags at once](user-guide.md#paste-many-tags-at-once-csv). Put a tag that contains a comma between double quotes: in JSON, `"\"a,b\""`.

A tag that you give twice counts once.

### Wrong values

**The macro replaces these values by their default, without telling you:**

- in `simulate`, `purge_partitioned`, `purge_shared`, `purge_without_recipe` and `recap_append`, a value that is not a real `true` or `false`, such as `"false"`;
- in `on_error` and `on_recap_error`, a value that is not in the table above.

Only a real `false` in `recap_to_dataset` turns the summary dataset off: with `"false"`, as text, the macro still writes to `recap_dataset`.

**The macro refuses these values, even in a simulation.** The run ends in error, and clears nothing:

- in `included_scope`, `included_match` or `excluded_match`, a value that is not in the table above. `"any"`, in lower case, is refused too;
- no included tag, unless `included_scope` is `"ALL_DATASETS"`;
- in `included_tags_text` or `excluded_tags_text`, a value that is not a text, such as a list;
- in the same two parameters, a text with a mistake, such as a missing quote, even when `"ALL_DATASETS"` ignores its tags;
- a tag in an [old parameter](#after-an-update), or in a parameter of the other macro, such as `excluded_tags` for Clear Datasets by Tags (CSV). An empty one is accepted;
- `recap_to_dataset` set to `true` with no `recap_dataset`, or a `recap_dataset` of another project.

## Summary dataset

Check **Write to a dataset**, and pick a new, empty, managed dataset of your project in **Summary dataset**. The macro never writes into a dataset that has other columns. Give this dataset a tag that your runs exclude, so that no other run clears it.

**"Append mode" keeps the earlier runs.** It is checked by default: each run adds its rows, and never changes those of the runs before it. Two runs that write at the same time both keep their rows. A run that selects no dataset adds no row.

**If you uncheck "Append mode", each run deletes the rows of the runs before it.** Then a run that selects no dataset leaves the summary dataset empty.

Each run writes one row per dataset that "Include" takes, even the skipped and the excluded ones. All columns are text:

| Column | Content |
|---|---|
| `run_id` | Id of the run, the same for all its rows. |
| `run_started_at` | Start of the run in UTC, for example `2026-11-02T19:10:00Z`. |
| `macro` | Id of the macro: `clear-datasets-by-tags`, or `clear-datasets-by-tags-csv` for Clear Datasets by Tags (CSV). |
| `project_key` | The project where the macro ran. |
| `run_by` | The login of the user who ran it. |
| `simulate` | `true` or `false`. |
| `dataset`, `dataset_type` | The dataset and its type. |
| `status` | `CLEARED`, `WOULD_BE_CLEARED` (only in a simulation, shown as "Cleared (Simulate)"), `FAILED`, `SKIPPED` or `EXCLUDED`. |
| `skip_code` | For a skipped dataset: `EXTERNAL`, `SHARED`, `PARTITIONED`, `WITHOUT_RECIPE`, `RECAP_DATASET` (it is the summary dataset), or `STOPPED` (not tried: the run stopped at the first error). |
| `detail` | The reason, the message of DSS, or the error. |
| `warnings` | What can break, or what you can lose, when this dataset is cleared. Separated by ` \| `. |
| `included_tags`, `excluded_tags` | The tags of the dataset that are in your included tags, and in your excluded tags. Separated by `, `. |
| `is_shared` | `true`, `false`, or empty if the macro could not check it. |
| `shared_with` | The projects the dataset is shared with. |
| `built_by_recipe` | `true`, `false`, or empty if the macro could not check it. |
| `partition_dimensions` | The partition dimensions, separated by `, `. |
| `clear_duration_seconds` | Duration of the clear. Empty if the macro did not try to clear the dataset. |

## The run log

The main lines of the log, in this order:

1. a line that starts with `Summary options:`, with the options of the "Summary" section;
2. the tags that the macro read;
3. a line that starts with `Options:`, with the other options;
4. the decision for each dataset, with its reason;
5. a WARNING line for each thing to check, such as a tag that no dataset has, and for each reason why a real run stops;
6. the result of each clear;
7. the number of rows written to the summary dataset, if any;
8. the totals;
9. a `Problem:` line for each problem: a WARNING, or an ERROR when the problem ends the run in error;
10. `Outcome: SUCCESS`, `Outcome: WARNING` or `Outcome: FAILED`;
11. a line that starts with `RECAP_JSON`, with the whole [JSON recap](#the-json-recap).

## The JSON recap

The same JSON is in the hidden block of the HTML recap, and on the `RECAP_JSON` line of the log. A run that ends in error has it only in its log. A run that stopped before clearing anything does not have it at all.

Its fields, in their order:

| Field | Content |
|---|---|
| `run_id`, `macro`, `project_key`, `run_by`, `started_at`, `simulate` | The run. |
| `options` | The options that the macro used, with the same names as the parameters. |
| `included_scope` | `"TAGS"` or `"ALL_DATASETS"`. |
| `included_tags`, `included_match`, `excluded_tags`, `excluded_match` | The tags that the macro read, each one once, and `"ANY"` or `"ALL"`. With `"ALL_DATASETS"`, `included_tags` is empty. |
| `included_tag_counts`, `excluded_tag_counts` | The number of datasets that have each tag. With 0, check the tag for a typo. |
| `sharing_checked`, `recipes_checked` | If the macro could check which datasets are shared, and which ones have no recipe. |
| `notices` | What you must know. The run continued. |
| `blockers` | Why a real run would stop. Only a simulation can have some: a real run stops, and has no JSON recap. |
| `counts` | `scanned`, `selected`, `cleared`, `would_be_cleared`, `failed`, `skipped`, `excluded`. |
| `duration_seconds` | Total duration. |
| `recap_dataset` | `null`, or `{"name", "rows_written", "error"}`. |
| `datasets` | One object per dataset that "Include" takes: `name`, `type`, `connection`, `status`, `skip_code`, `detail`, `warnings`, `included_tags`, `excluded_tags`, `is_shared`, `shared_with`, `built_by_recipe`, `partition_dimensions`, `duration_seconds`. |
| `outcome` | `"SUCCESS"`, `"WARNING"` (something went wrong, and the run went on) or `"FAILED"`. |
| `problems` | What went wrong: how many datasets could not be cleared, then the summary dataset. |

`is_shared` and `built_by_recipe` are `null` when the macro could not check them.
