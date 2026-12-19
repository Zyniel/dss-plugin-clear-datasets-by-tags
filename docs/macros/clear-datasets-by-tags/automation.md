# Clear Datasets by Tags: automation

Run the macro from a scenario or from the API, and read its results as data. Its variant, Clear Datasets by Tags (CSV), works the same way: only its macro id and the parameters of its tags differ.

## Scenarios

Two options say what to do when something goes wrong.

**If an error occurs**, in the "Run" section, covers a dataset that could not be cleared:

| Choice | Value | What happens |
|---|---|---|
| Continue, run ends as success | `CONTINUE` | Every dataset is tried. The run is a success. |
| Continue, run ends in error | `FAIL` | Every dataset is tried. Then the run ends in error. This is the default. |
| Raise exception | `STOP` | The clearing stops at the first dataset that cannot be cleared. The datasets after it are skipped, with the skip code `STOPPED`. Then the run ends in error. |

**If the summary is not written**, in the "Summary" section, covers the summary dataset that could not be written. The datasets are cleared anyway. Its choices are "Continue" (the default) and "Fail the run".

In a scenario, keep a choice that ends the run in error: then the scenario step that runs the macro turns red. The message counts the problems and says where the details are, for example: "2 of 14 datasets failed, 12 cleared. Details in the summary dataset recap." With no summary dataset, the details are in the run log. With "Raise exception", it also says how many datasets were not tried. In every case, the summary dataset is written and the log has the `RECAP_JSON` line before the run ends.

A run that ends in error shows only its message, not the recap. By hand, choose "Continue, run ends as success" to see the recap even when a dataset cannot be cleared.

With "Continue", DSS shows the run as a success, even when something went wrong. DSS cannot show a macro run as a warning. So the recap shows a banner at the top: red when datasets failed, yellow when the summary dataset was not written. The log has a WARNING line for each problem, and the JSON recap has `"outcome": "WARNING"`.

A run also ends in error, before it clears anything, when the form is not valid or when a [check](user-guide.md#if-something-goes-wrong) blocks it. This does not depend on these options. Such a run writes nothing: no row in the summary dataset, and no `RECAP_JSON` line in the log. Only its message says why, in the scenario step or in `get_result`. So a summary dataset that keeps a history has no row for this run: DSS keeps the runs of a scenario with their logs, and the failed step is in the "Last runs" of the scenario.

## Summary dataset

Check **Write to a dataset** and pick a dataset of the project in **Summary dataset**: it gets one row per selected dataset and per run. Use a new, empty, managed dataset. The macro never writes into a dataset that has other columns.

The dataset picker of DSS has no empty entry: uncheck **Write to a dataset** to stop using a dataset picked before. Checked with no dataset picked, the run stops before it clears anything.

All columns are text:

| Column | Content |
|---|---|
| `run_id` | Id of the run, the same for all its rows. |
| `run_started_at` | Start of the run in UTC, for example `2026-11-02T19:10:00Z`. |
| `macro` | Id of the macro: `clear-datasets-by-tags`, or `clear-datasets-by-tags-csv` for Clear Datasets by Tags (CSV). |
| `project_key` | The project where the macro ran. |
| `run_by` | The login of the user who ran it. |
| `simulate` | `true` or `false`. |
| `dataset`, `dataset_type` | The selected dataset and its type. |
| `status` | `CLEARED`, `WOULD_BE_CLEARED` (only in a simulation, shown as "Cleared (Simulate)"), `FAILED`, `SKIPPED` or `EXCLUDED`. |
| `skip_code` | For a skipped dataset: `EXTERNAL`, `SHARED`, `PARTITIONED`, `WITHOUT_RECIPE`, `RECAP_DATASET`, or `STOPPED` (not tried: the run stopped at the first error). |
| `detail` | The reason, the message of DSS, or the error. |
| `warnings` | The warnings, separated by ` \| `. |
| `included_tags`, `excluded_tags` | The included and excluded tags of the dataset, separated by `, `. |
| `is_shared` | `true`, `false`, or empty if the sharing could not be read. |
| `shared_with` | The projects the dataset is shared with. |
| `built_by_recipe` | `true`, `false`, or empty if the Flow could not be read. |
| `partition_dimensions` | The partition dimensions, separated by `, `. |
| `clear_duration_seconds` | Duration of the clear, empty if nothing was cleared. |

**Append mode** is checked by default: earlier runs are kept. The macro writes with the append mode of DSS: each run adds its rows, and never reads nor writes the earlier ones again. Two runs that write at the same time both keep their rows. In Append mode, a run with no selected dataset adds no row, and does not touch the summary dataset.

**Each run replaces the content** when "Append mode" is unchecked: the summary dataset holds the last run only. So a run with no selected dataset empties it, and its recap says "Summary written. 0 rows in dataset recap."

## The run log

The log gives the options of the "Summary" section, on a line that starts with `Summary options:`, then the tags read, the other options of the form, on a line that starts with `Options:`, the decision for each dataset with its reason, the result of each clear, and the rows written to the summary dataset, if any. Then its last lines are, in this order:

- the totals;
- a `Problem:` line for each problem: a WARNING, or an ERROR when the problem ends the run in error;
- the outcome: `Outcome: SUCCESS`, `Outcome: WARNING` or `Outcome: FAILED`;
- a line that starts with `RECAP_JSON`, with the whole recap as JSON (see [The JSON recap](#the-json-recap)).

## The API

DSS gives the result of a macro only once: after `get_result`, the run does not exist any more.

The HTML recap contains the whole recap as JSON (see [The JSON recap](#the-json-recap)) in a hidden block:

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

With Clear Datasets by Tags (CSV), give the tags as tag texts:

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

A failed run, for example with a form that is not valid, raises an error in `get_result`, with its message.

### Macro id

- Clear Datasets by Tags: `pyrunnable_clear-datasets-by-tags_clear-datasets-by-tags`
- Clear Datasets by Tags (CSV): `pyrunnable_clear-datasets-by-tags_clear-datasets-by-tags-csv`

### Parameters

| Parameter | Type | Default |
|---|---|---|
| `included_scope` | `"TAGS"` (Datasets with the included tags) or `"ALL_DATASETS"` (All datasets) | `"TAGS"` |
| `included_tags` | Clear Datasets by Tags only. List of texts. A category tag is `"<category>:<value>"`. | none |
| `included_tags_text` | Clear Datasets by Tags (CSV) only. Text: tags separated by commas or line breaks, as in [Paste many tags at once (CSV)](user-guide.md#paste-many-tags-at-once-csv) | none |
| `included_match` | `"ANY"` or `"ALL"` | `"ANY"` |
| `excluded_tags` | Clear Datasets by Tags only. List of texts. A category tag is `"<category>:<value>"`. | none |
| `excluded_tags_text` | Clear Datasets by Tags (CSV) only. Text: tags separated by commas or line breaks, as in [Paste many tags at once (CSV)](user-guide.md#paste-many-tags-at-once-csv) | none |
| `excluded_match` | `"ANY"` or `"ALL"` | `"ANY"` |
| `simulate` | boolean | `true` |
| `purge_partitioned` | boolean | `false` |
| `purge_shared` | boolean | `true` |
| `purge_without_recipe` | boolean | `false` |
| `on_error` | `"CONTINUE"`, `"FAIL"` or `"STOP"` | `"FAIL"` |
| `recap_to_dataset` | boolean: `false` ignores `recap_dataset` | `true` if `recap_dataset` is given |
| `recap_dataset` | dataset name, or `PROJECTKEY.name` of this project | none |
| `recap_append` | boolean | `true` |
| `on_recap_error` | `"CONTINUE"` or `"FAIL"` | `"CONTINUE"` |

A missing parameter takes its default value. A category tag is written as DSS stores it, such as `"Stage:Raw"`: see [Category tags](user-guide.md#category-tags).

**`included_category_tags` and `excluded_category_tags` are gone**, with the "Cat. Tags" lists of the form. A call that still gives a tag in one is refused, in a simulation and in a real run, and clears nothing. Its message names the parameter, and the list that takes its tags: move them into `included_tags` or `excluded_tags`. An empty list, which the forms saved in scenarios, is accepted. A scenario step keeps the value when it is saved again in the UI: delete the step and add it again.

**The tag texts** of Clear Datasets by Tags (CSV), `included_tags_text` and `excluded_tags_text`, follow the rules of [Paste many tags at once (CSV)](user-guide.md#paste-many-tags-at-once-csv): commas and line breaks separate the tags, and a tag that holds a comma goes between double quotes, such as `"\"a,b\""` in JSON. A tag given twice counts once. A broken tag text, or a value that is not a text, such as a list, is refused, in a simulation and in a real run, and clears nothing. With `"ALL_DATASETS"`, `included_tags_text` is ignored, but a broken one is refused too.

**Each macro refuses the tag parameters of the other one.** A call to Clear Datasets by Tags with a value in `included_tags_text` or `excluded_tags_text`, or a call to Clear Datasets by Tags (CSV) with a tag in `included_tags` or `excluded_tags`, is refused, in a simulation and in a real run, and clears nothing. Its message names the parameter and the macro that reads it. An empty value passes, such as the empty tag text that the form of 2.0.0-beta saved in scenarios. A call of 2.0.0-beta that gives a tag text to Clear Datasets by Tags moves to Clear Datasets by Tags (CSV): change its macro id, and give all its tags in the tag texts.

With `included_scope` `"TAGS"`, at least one included tag is needed, in `included_tags`, or in `included_tags_text` for Clear Datasets by Tags (CSV). With `"ALL_DATASETS"`, the included tags are ignored. See [Choose the datasets](user-guide.md#choose-the-datasets).

**Excluded tags only:** a call with excluded tags only is refused, and clears nothing. To clear every dataset except the excluded ones, add `"included_scope": "ALL_DATASETS"`.

A value of `included_scope`, `included_match` or `excluded_match` not listed above is refused.

Only a real `true` or `false` counts, and only the values above for `on_error` and `on_recap_error`. Any other value takes the default:

- a simulation;
- shared datasets cleared, partitioned and recipe-less datasets skipped;
- a run that ends in error when a dataset cannot be cleared;
- earlier runs kept in the summary dataset.

## The JSON recap

The same JSON is in the hidden block of the HTML and on the `RECAP_JSON` line of the log. Its fields, in their order:

| Field | Content |
|---|---|
| `run_id`, `macro`, `project_key`, `run_by`, `started_at`, `simulate` | The run. |
| `options` | The options used, with the same names as the parameters. |
| `included_scope` | `"TAGS"` or `"ALL_DATASETS"`. |
| `included_tags`, `included_match`, `excluded_tags`, `excluded_match` | The tags read in the form, duplicates dropped, and "Any" or "All". For Clear Datasets by Tags (CSV), the tags of its tag texts. With `"ALL_DATASETS"`, `included_tags` is empty. |
| `included_tag_counts`, `excluded_tag_counts` | The number of datasets that have each tag. |
| `sharing_checked`, `recipes_checked` | If each check was possible. |
| `notices` | What the reader must know. The run continued. |
| `blockers` | Why a real run would stop. Only a simulation gets to the end with blockers. |
| `counts` | `scanned`, `selected`, `cleared`, `would_be_cleared`, `failed`, `skipped`, `excluded`. |
| `duration_seconds` | Total duration. |
| `recap_dataset` | `null`, or `{"name", "rows_written", "error"}`. |
| `datasets` | One object per selected dataset: `name`, `type`, `connection`, `status`, `skip_code`, `detail`, `warnings`, `included_tags`, `excluded_tags`, `is_shared`, `shared_with`, `built_by_recipe`, `partition_dimensions`, `duration_seconds`. |
| `outcome` | `"SUCCESS"`, `"WARNING"` (something went wrong, and the run went on) or `"FAILED"`. |
| `problems` | What went wrong: how many datasets could not be cleared, then the summary dataset. |

`is_shared` and `built_by_recipe` are `null` when the check was not possible.
