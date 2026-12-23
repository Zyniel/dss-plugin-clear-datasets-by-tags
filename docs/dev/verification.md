# Verification

What the tests prove, and what to check on a real DSS.

## What is proven

| What | How |
|---|---|
| The shared code and each macro | Tests with fake DSS objects, on Python 3.9 and 3.13. |
| The forms match the code, `runnable.py` loads, the import rules are respected | Tests of `tests/plugin`, for each macro. |
| The DSS API calls exist, with the expected shape | Read in the code of the public API client, `dataiku-api-client`. |
| The plugin works on a real DSS | Run on a test DSS: see the checks below. Some checks are also [integration tests](integration-tests.md), which a test DSS can run again. |

The fake objects copy what the code expects from DSS. Only a real DSS shows if it really answers that way.

## What the Dataiku docs say

What the plugin relies on, as the Dataiku docs say it. Most links lead to the "latest" pages. On these points, the [DSS 13 macro page](https://doc.dataiku.com/dss/13/plugins/reference/macros.html) says the same. Read this before searching the docs, and add what you look up, with its link.

| Fact | Source |
|---|---|
| A macro gives an HTML, URL or RESULT_TABLE result. An HTML result shows inline in DSS, and its CSS must be scoped. | [Result of a macro](https://doc.dataiku.com/dss/latest/plugins/reference/macros.html#result-of-a-macro) |
| `run()` "can return a string or raise an exception". Nothing else is documented: no warning, no partial success, no outcome for a macro run. The WARNING outcome of the plugin and its banners are the plugin's own. | [Macro execution](https://developer.dataiku.com/latest/tutorials/plugins/macros/generality/index.html#macro-execution) |
| `get_progress_target()` returns `(target, unit)`, with the unit `NONE` for a percentage, then `run()` calls `progress_callback(current)`. `"impersonate": true` is recommended. | [Progress reporting](https://doc.dataiku.com/dss/latest/plugins/reference/macros.html#progress-reporting) |
| The steps of a scenario run in order, "until one fails". Some steps can treat errors as warnings: the page does not say whether the "Run a macro" step is one of them. A step ends in SUCCESS, WARNING, FAILED or ABORTED. | [Step flow control](https://doc.dataiku.com/dss/latest/scenarios/step_flow_control.html) |
| `DSSMacro.run()` returns a run id. `get_result()` raises while the macro runs, and the run "ceases to exist" after it. The docs say `as_type="string"` returns a `str`: it returns bytes (row 17). | [DSSMacro](https://developer.dataiku.com/latest/api-reference/python/macros.html) |
| `run_and_wait()` raises when a scenario run does not end in SUCCESS: a WARNING run raises too. | [DSSStepRunDetails](https://developer.dataiku.com/latest/api-reference/python/scenarios.html#dataikuapi.dss.scenario.DSSStepRunDetails) |
| A plugin validates its parameters, and keeps its logic in its libraries, without importing `dataiku`. | [Best practices](https://developer.dataiku.com/latest/tutorials/plugins/setup-a-dev-env/index.html#best-practices) |
| The version of a plugin, in its `plugin.json`: semantic versioning is "highly recommended", in a comment of the example `plugin.json`. Nothing else is said of its form. The release process accepts semantic versions with one pre-release form: `X.Y.Z` or `X.Y.Z-beta`. The DSS 13 page says the same. | [Structure of a plugin](https://doc.dataiku.com/dss/latest/plugins/reference/plugins-components.html#structure-of-a-plugin) |
| The documentation link of a plugin, `meta.url` in its `plugin.json`: the "URL where the user can learn more about the plugin", in a comment of the example `plugin.json`. Where DSS shows it: not on the page. The DSS 13 page says the same. | [Structure of a plugin](https://doc.dataiku.com/dss/latest/plugins/reference/plugins-components.html#structure-of-a-plugin) |
| An administrator installs a plugin from the store, from its zip (**Add plugin > Upload**), or from a Git repository (**Add plugin > Fetch from Git repository**). For an update, the page uploads the new zip in the same place, with an option that says that it is an update of a plugin you already have. The page speaks only of a branch for Git, but the form of DSS says "Branch, tag or hash" under **Checkout**, and also takes a path in the repository. The API checks out a branch, a tag or a commit: its `checkout` is a "branch/tag/SHA1", in the API reference and in the code of `dataiku-api-client`. The DSS 13 page says the same. | [Installing plugins](https://doc.dataiku.com/dss/latest/plugins/installing.html#installing-plugins), [`install_plugin_from_git()`](https://developer.dataiku.com/latest/api-reference/python/client.html#dataikuapi.DSSClient.install_plugin_from_git) |
| An installed plugin: its **Summary** tab shows the information of its `plugin.json`, and its **Usages** tab the projects that use it. DSS cannot uninstall it: an administrator deletes its folder in the data directory. Whether **Usages** finds the scenario steps that run a macro: not on the page. The DSS 13 page says the same. | [Managing installed plugins](https://doc.dataiku.com/dss/latest/plugins/installed.html) |
| The permission "View components in creation lists" of a plugin hides its macros from users, on the pages of DSS and in the scenario steps. It is only a setting of the UI: the API still runs them. The page gives it from DSS 13.4.3. | [Permissions](https://doc.dataiku.com/dss/latest/plugins/permissions.html) |
| DSS has its own macros, such as one to "list and mass-delete datasets by tag filters". It deletes the datasets, and this plugin only clears their data. | [Macros](https://doc.dataiku.com/dss/latest/operations/macros.html) |
| Tag categories: DSS administrators create them, in **Administration > Settings > Global tag categories**, for the types of objects they choose. DSS shows a tag of a category with its category first, then its value. The page writes such a tag only for a project imported where its categories do not exist: its tags become classic tags of the project, such as `department:marketing`. Upper and lower case and spaces in tags: not on the page. | [Tags](https://doc.dataiku.com/dss/13/collaboration/tags.html) |
| `python-lib` is "a good place to put functions that will be reused throughout the plugin". Which components import it, and how to split it into packages: not on the page. The DSS 13 page says the same. | [Structure of a plugin](https://doc.dataiku.com/dss/latest/plugins/reference/plugins-components.html#structure-of-a-plugin) |
| A `TEXTAREA` parameter has no option for its height or its number of rows: the page gives it only the options of every parameter. A fully custom form, with `paramsTemplate` and `paramsModule`, is documented for custom recipes and datasets, not for macros. The DSS 13 parameters page says the same. | [String parameters](https://doc.dataiku.com/dss/latest/plugins/reference/params.html#string-parameters), [Fully custom forms](https://doc.dataiku.com/dss/latest/plugins/reference/other.html#fully-custom-forms) |
| The form intro of a macro, the text above its fields: the macros page says nothing of `long-description.md` or `longDescription`, and gives only `meta.description`, the tile text. A Dataiker recommends a file `long-description.md` in the plugin, in an answer of March 2023 on the Dataiku community. DSS's own macros use `long-description.md`, and so does the Dataiku plugin dss-plugin-connections-audit, while dss-plugin-eks-clusters uses `longDescription`. The DSS 13 macros page says the same. | [Macros](https://doc.dataiku.com/dss/latest/plugins/reference/macros.html), [community answer](https://community.dataiku.com/discussion/32888/long-customized-description-in-macro) |
| The icon of a plugin, `meta.icon` in its `plugin.json`, and of a macro, `meta.icon` in its `runnable.json`: "must be one of the FontAwesome 3.2.1 icons", in a comment of the example `plugin.json`, and again in the example of the `meta` of a component. The example `runnable.json` of the macros page has `icon-trash`. An image, a colour, or which screen shows which icon: not on these pages. The DSS 13 page of the components says the same. | [Plugin components](https://doc.dataiku.com/dss/latest/plugins/reference/plugins-components.html), [Macros](https://doc.dataiku.com/dss/latest/plugins/reference/macros.html) |

Not documented, so only the checks below show it: how DSS stores a tag, upper and lower case and spaces included (row 31); what a scenario step sends for a parameter that a plugin update removed (rows 32 and 40); whose rights the script of a `paramsPythonSetup` runs with (row 19); what DSS shows when `run()` raises, and how it turns a "Run a macro" step red (rows 18 and 25); whether the scripts of an HTML result run, and whether DSS filters it (rows 4 and 6); the log of a macro, and when DSS stops reading it (row 7); the height of a `TEXTAREA` field (row 37); how DSS picks and renders the form intro of a macro, and how it lays out the tile of a macro (rows 42 to 45); the field `meta.displayOrderRank` of a `runnable.json`, and the order in which DSS lists the macros of a plugin (row 53); which screens show the icons of a plugin and of its macros (row 54). The [logging page](https://doc.dataiku.com/dss/latest/operations/logging.html) lists no macro log.

## Check on a test DSS

Use an instance with a license, and follow these rules:

- Create test projects, and never touch existing projects.
- Prefer existing users: a test user can take a license seat.
- At the end, delete the test projects, the test users and the API keys.

Without a license, DSS runs the macros from the API with the key of an administrator, but its UI, the users who are not administrators and the scenario steps that run a macro do not work.

Write the result of each check in a few short sentences: what DSS does, and what you did not try. Leave out how you tried it, such as the project, the branch or the numbers of the run.

Other pages and tests name a row by its number, so never change a number or use one again: a new row takes the next one, whatever its table. If DSS answers in another way, fix the code and the fake objects of `tests/support/fakes.py` together.

### The plugin

| # | Check | What the code expects | Result |
|---|---|---|---|
| 1 | Python version of the built-in environment | 3.9 | OK. |
| 2 | Install the zip of `uv run python build_plugin_zip.py` | The plugin installs with its default settings. | OK. |
| 3 | The Macros page of a project | The macros are in the "Project maintenance" section (`meta.category`). | OK. Without `meta.category`, DSS uses the plugin id as the section name. |
| 4 | The interactive table of the recap in DSS | `window.agGrid` exists in the page, and the scripts of the HTML of a macro run. | OK: the grid replaces the simple table, with no message in the console. |
| 5 | A recap opened alone, outside DSS | It loads AG Grid Community 29.2.0 from the URL of the settings, with the hash, and never inside DSS. | OK, from jsDelivr with its hash. |
| 6 | The HTML of the recap in DSS | DSS shows the HTML without filtering it: a `{{...}}` or `<b>` in a tag must stay text. | OK: the tag `<b>bold</b>{{7*7}}` shows as text. |
| 7 | The `RECAP_JSON` line of the log, for a run from the UI | It is the last line of the macro. | Lost once: DSS stops reading the log as soon as the macro returns. OK since the macro waits half a second. |
| 8 | `"permissions": ["WRITE_CONF"]` | Users who can write in the project see the macro. Other users do not. | OK, integration tests: an editor sees the three macros. A reader sees only the Report Dataset Tags macro, and cannot clear data. |
| 41 | The parts of a recap that a click changes, in the Result dialog of DSS, then in a downloaded recap | The folded settings open and close. The switch shows one table at a time, and the styles of DSS for a `label` do not break it. "+N more" opens the Tags view. A click on a figure from the Tags view shows the selected datasets, filtered. | OK in both, with the figures on one line in the dialog, 900 px wide. In a downloaded recap, AG Grid Community warns once in the console that `menuTabs` needs AG Grid Enterprise. |
| 42 | What DSS shows at the top of the form of a macro, its form intro | The `long-description.md` next to its `runnable.json`, as Markdown. Without the file, the tile text. | OK for `long-description.md`: DSS shows it above the fields, and above "Result" once the macro ran. Not tried: DSS should take the key `longDescription` of `runnable.json` first, then this file, then `meta.description`. |
| 43 | The Markdown of a form intro | Code shows as code. A fold written in HTML, `details` and `summary`, shows closed, with its list and its link. A text such as `<category>` between backticks stays text. | OK. Not tried: DSS should also read tables, and a single line break should not break the line. It should read no Markdown inside an HTML block, such as `details` up to its closing tag. It should keep `details`, `summary`, `p`, `ul`, `li`, `b`, `strong`, `code`, `a` and `br`, among other tags, and `href` with a safe URL. It should remove any other tag and keep its text: a removed `details` would show its text unfolded, and `<category>` outside backticks would vanish. |
| 44 | The tile of a macro on the Macros page | Its text shows whole in 3 lines: 130 characters at most. | OK. The text, `meta.description`, is plain text, in a box 78 px high with lines of 20 px: a fade cuts a 4th line. The label is on one line, cut with an ellipsis. |
| 45 | The tiles and the form intros of the macros | No tile cuts its text. Each form intro shows its fold closed, its code as code, and its guide link at the version of `plugin.json`. | OK: each [refresh of the screenshots](screenshots.md) checks it. |
| 46 | An update from Git, over an install from the zip | It replaces the plugin and keeps its settings. | OK, from the API (`update_from_git()`). DSS saves the repository, the path and the checkout in the `state.json` of the plugin, and adds a `.git` folder. Not tried: the form of DSS, the same call in a notebook of DSS, and a run of a macro after such an install. |
| 47 | An update from Git, once the branch has a new commit | DSS takes the last commit of the branch. | OK, from the API. The files that the branch does not have are gone. |
| 48 | A commit hash or a tag as the checkout | DSS installs it, and saves it as the checkout: an update then stays on it. | OK, from the API. The tag of a version gives all the files of the repository, not only those of the plugin. |
| 49 | An empty checkout | DSS takes the default branch. | OK, from the API: `main`, with all the files of the repository. |
| 50 | An upload of the zip after an install from Git | The files of the zip. | From the API: the files of the zip, and no `.git` folder. But `state.json` keeps the Git link, so DSS still offers **Update from repository**, with the last checkout. |
| 51 | A new install from Git, when the plugin is already there | DSS refuses it, and changes nothing. | OK, from the API (`install_plugin_from_git()`): "Target ... already exists, you should update it". Not tried in the form of DSS: **Fetch from Git repository** should ask for a new install too, and the list of the plugins should show **Update from repository** only for a plugin that has a Git link. So only the API should change a zip install to Git. |
| 52 | **Plugin documentation**, on the page of the plugin, in **Plugins > Installed** | It opens `meta.url` of `plugin.json`: the README on GitHub, at the version that is installed. | Not tried: DSS should open this address. Without `meta.url`, it shows the link with an empty address. |
| 53 | The order of the macros on the page of the plugin | The order of `meta.displayOrderRank` in each `runnable.json`, which is the order of the tiles. | Not tried: DSS should sort the components of a plugin by this field. The Macros page of a project should not use it, and should sort the tiles by label. |
| 54 | The icons of the plugin and of its macros | Each screen shows the `meta.icon` of the `plugin.json` or of the `runnable.json`: the wrench, the bin, the tags. | OK in the list of the plugins, on the Macros page and in the title of the dialog of a macro. On the page of the plugin, the wrench and the tags show, but the bin does not: the list of components shows the generic icon of DSS for macros, a scroll. The code of DSS puts the class `icon-macro` next to the icon of the macro, and the last rule of its CSS wins: it is after `icon-trash`, and before `icon-tags`. Not tried in DSS: the bins of FontAwesome 5 should lose too, and a name `dku-icon-...` should show nothing in that list. Not tried either, from the code of DSS 15: it should show the bin in that list, and draw the bin and the tags in outline. |

### Clear Datasets by Tags

| # | Check | What the code expects | Result |
|---|---|---|---|
| 9 | A simulation, then a real run, from the API | The figures, the JSON block and the summary dataset are correct. | OK, also an integration test. |
| 10 | The fields of `list_datasets()` for a managed, editable, uploaded, external and partitioned dataset | `managed`, `partitioning.dimensions`, `tags` and `params.connection` are present. | Managed dataset built by a recipe: OK. Uploaded dataset: `managed` is false, so the macro skips it as external and never clears it (OK, integration test). Editable, external and partitioned: to do. |
| 11 | The answer of `clear()` after a success, then after a failure | A failure sets `error` or `fatal`. `success` can be false after a success. | Success: OK, also an integration test: after a clear, the dataset has no data. Failure: to do. |
| 12 | `get_flow().get_graph().get_source_computables()` | Datasets with no recipe are `COMPUTABLE_DATASET` nodes, with their name in `ref`. | OK. |
| 13 | Who can read `get_settings()`, which contains the sharing | Project admin and instance admin: yes. Simple editor: no. | Instance admin: OK. Simple editor: OK, integration tests: the run clears with "Sharing not checked", and a run that skips shared datasets is refused. |
| 14 | The value of a `DATASET` parameter | The dataset name, or `PROJECTKEY.name`. | OK. |
| 15 | Write the summary dataset from a macro | `dataiku.Dataset(name, project_key=..., ignore_flow=True)` supports `read_schema`, `write_schema` and `get_writer`, and `spec_item["appendMode"] = True` makes the writer append. | OK, from the API and the UI, also an integration test: with "Append mode", the rows add up. Without it, a run replaces them. Two runs at the same time: not checked. |
| 16 | "Write to a dataset" checked, a dataset picked, then unchecked | "Summary dataset" and "Append mode" are hidden, and nothing is written. | OK. |
| 17 | `macro.get_result(run_id, as_type="string")` | It can return bytes. The JSON of `<script id="dtp-recap-data">` can be read. | OK: bytes, and the JSON can be read. |
| 18 | "If an error occurs" set to "Continue, run ends in error" or "Raise exception", in a scenario | DSS shows the error message, and the scenario step turns red. "Raise exception" stops at the first dataset that cannot be cleared. | To do. |
| 19 | The "Cat. Tags" lists, filled by a script (`paramsPythonSetup`) | Gone in 2.0.0-beta: see [ADR-0005](../adr/0005-category-tags-are-typed-not-picked-from-a-list.md). | Gone. Until 1.0.3: OK as instance admin. A simple editor was never checked, so whose rights the script runs with is not known. |
| 20 | A category tag picked only in "Included Cat. Tags" | Gone in 2.0.0-beta, with the lists of row 19. | Gone. |
| 28 | "Include" set to "All datasets" | The included fields are hidden, and their values are still sent. A remembered form with no value for "Include" gets "Datasets with the included tags". A run clears every managed dataset except the excluded ones. Excluded tags alone are refused. | Run from the API: OK, integration tests. Form: `visibilityCondition` only hides a field, whatever its type, so its value is still sent. A parameter missing from the remembered values gets its `defaultValue`. Seen in the UI: to do, on a DSS with a license. |
| 29 | A run with no selected dataset, "Append mode" unchecked | The writer is opened and closed with no row: DSS replaces the data with nothing, and the summary dataset is empty. The Dataiku docs say a write without `appendMode` empties the dataset and fills it again, not what a write with no row does. | To do. |
| 30 | A real run that a check blocks, in a scenario | The step turns red with the message of the run, and the "Last runs" of the scenario keep it. No row is written, and the log has no `RECAP_JSON` line. | To do: needs a DSS with a license, and a user who is not a project administrator. |
| 31 | The tags that DSS stores on a dataset | Any text, exactly as given: a form tag matches only the same text. | OK, through the API: commas, quotes, semicolons, tabs, line breaks, spaces at its ends, non-breaking and zero-width spaces, an empty tag, and `Keep` and `keep` side by side. A value of a tag category can hold a colon. `project.get_tags()` gives the names of the tags only, never their categories. The UI was not checked. |
| 32 | A scenario step saved with a value for a parameter that a plugin update removed, such as "Excluded Cat. Tags" of 1.0.3 | DSS still sends the saved value, and the run is refused with the message that says where to move its tags. | OK, for a step saved through the API: the step fails with this message, and clears nothing. |
| 33 | A form description with `<category>:<value>` | DSS shows it as text. | OK. The form intro writes it, as code: see row 43. |
| 34 | A tag text, a `TEXTAREA` field, in the UI | A line break typed in it reaches the macro, and separates the tags. Left empty, it passes. | OK. What DSS sends for an empty tag text, nothing or an empty text, was not read: the macro takes both as no tag. |
| 35 | The form of the Macros page, with a kept value for a parameter that a plugin update removed, such as "Excluded Cat. Tags" of 1.0.3 | The run is refused with the message of the refusal, and "Reset to default" drops the value. | OK: the browser keeps the value (row 26) and the form sends it, even after the refused run. "Reset to default" drops it, and sets the other fields back to the defaults of `runnable.json`: no tag, and "Simulate" checked. |
| 36 | The scenario step of row 32, changed and saved again in the UI | Whether the UI drops the parameter. | It does not: the step still holds the value, and its run is refused. A step added again in the UI holds only the parameters of the form. |
| 37 | The height of a tag text, a `TEXTAREA` field | DSS sets it: `runnable.json` cannot make it start at 2 rows. | Not tried: DSS should use only the name of the parameter, whether it is mandatory, and `codeMirrorDialect`. It should set no number of rows, and give the field a height of 100 px at least. |
| 38 | The Macros page of a project, with the variant, the Clear Datasets by Tags (CSV) macro | The variant is in the "Project maintenance" section, as the macros of row 3. | OK. |
| 39 | A tag text of the Clear Datasets by Tags (CSV) macro, in the UI | As row 34: a line break in it reaches the macro, and separates the tags. | OK. |
| 40 | A scenario step of the Clear Datasets by Tags macro saved by 2.0.0-beta with a tag text, run after an update to 2.1.0 | DSS still sends the saved value, and the run is refused with the message that names the variant, before anything changes. | OK, for a step saved through the API. Saved again in the UI: not checked for a tag text, but see row 36. |

### Report Dataset Tags

| # | Check | What the code expects | Result |
|---|---|---|---|
| 21 | `project.get_tags()` | `{"tags": {<tag>: {...}}}`. DSS adds a tag to the list when an object gets it, and keeps it after. | OK. |
| 22 | The global tag categories | In the general settings, `globalTagsCategories`: a list of `{"name", "globalTags": [{"name", "color"}], "appliesTo"}`. Only DSS administrators can read them. | Shape OK. A user who is not a DSS administrator: OK, integration test: a reader runs the Report Dataset Tags macro without them. |
| 23 | A run from the API and from the UI | The figures, the table (problems first), the figure filters and the summary dataset are correct, with "Aggregate by tag" checked and unchecked. | OK, with no message in the console. |
| 24 | `"permissions": ["READ_CONF"]` | A user who can only read the project sees and runs the macro. | OK, integration tests. |
| 25 | "If the summary is not written" with a summary dataset that cannot be written | "Continue": the run succeeds, with the outcome WARNING and a yellow banner. "Fail the run": the run fails with the message. "If an error occurs" does not cover it. | OK, from the API. In a scenario, OK (integration test): "Fail the run" fails the step, "Continue" does not. |
| 26 | The form after a plugin update | It shows the defaults of `runnable.json`. | It does not: DSS keeps the values of the last run in the local storage of the browser, under the key `<project key>.<macro id>`, one entry per project and per browser. "Reset to default" shows the new defaults. |
| 27 | The plugin setting "Tag categories" | Gone in 2.0.0-beta, with the lists of row 19. | Gone. |

## Not covered yet

These datasets are cleared like the others. They could get their own option, once checked on a real DSS:

- Write-protected datasets: the rebuild behavior of a dataset can be "write-protected".
- Append outputs: outputs of recipes that append instead of overwrite. Clearing them loses their history, even if a recipe builds them.
