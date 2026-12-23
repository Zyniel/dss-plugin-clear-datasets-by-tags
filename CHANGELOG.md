# Changelog

The changes of each version of the plugin, the most recent first. The changes not released yet are under **Unreleased**.

## Unreleased

### Plugin

- The steps to install the plugin, update it or go back to an older version are now on a page of their own, [Install and update](docs/install.md), one action per step, with how to uninstall it. The README and the [admin guide](docs/admin-guide.md) link to it.
- The README says when to use the plugin, what the macros cannot do, and where to get support.

### For developers

- The pages for developers are now in `docs/dev/`. The docs and these notes have rules on what to leave out: see [writing the docs](docs/dev/writing.md#what-to-leave-out) and [releasing](docs/dev/releasing.md#while-you-develop).
- The tickets of any spec now meet on one branch, a spec that reshapes the README or a guide starts with a sample of the page, and [writing the docs](docs/dev/writing.md#the-steps) says how to write steps.

## 2.1.6 - 2026-12-23

### Plugin

- **Plugin documentation**, on the page of the plugin in DSS (**Plugins > Installed**), now opens the README on GitHub, at the version you installed. Before, the link was empty.
- The same page now lists the macros in the order of their tiles on the Macros page: the Clear Datasets by Tags macro, the Clear Datasets by Tags (CSV) macro, then the Report Dataset Tags macro.

### For developers

- `release.py prepare` also writes the version in the documentation link, `meta.url` of `plugin.json`, and refuses a `plugin.json` where this link is missing, repeated or written otherwise. `VERSION_PATTERNS` now gives a list of patterns for each file, which `replace_versions()`, in place of `replace_version()`, applies. `FILE_URL_PREFIX` replaces `GUIDE_URL_PREFIX`.
- Each `runnable.json` has a new field, `meta.displayOrderRank`: the place of the macro on the page of the plugin. A test checks that the ranks count from 1, in the alphabetical order of the labels. [Add a macro](docs/dev/adding-a-macro.md#3-the-form) says how to set it, and [verification](docs/dev/verification.md) says what the Dataiku docs give for the link, that they do not describe the rank, and that neither was tried on a DSS.
- [Add a macro](docs/dev/adding-a-macro.md#3-the-form) says which icon to choose for a macro. [Verification](docs/dev/verification.md) says which screens of DSS show the icons, and why the page of the plugin can show another icon for the clearing macros.

## 2.1.5 - 2026-12-21

### Plugin

- You can install and update the plugin from Git, with only the files of the plugin, and no unreleased change. In DSS, choose **Plugins > Add plugin > Fetch from Git repository**, and type `stable` in **Checkout**. If you leave it empty, DSS installs `main`, which can hold changes that are not released yet. The zip of the release stays the recommended way. See [Install from Git](docs/install.md#install-from-git). If you installed the zip, DSS needs a few lines of Python to change to Git: see [Update from Git](docs/install.md#change-from-the-zip-to-git).
- The README and the admin guide say how to go back to an older version.
- The README and the admin guide say that the plugin is for DSS 13 or later.
- The links and the images of the README inside the plugin zip now work: they lead to the pages of its version on GitHub.

### For developers

- The style guide says how to name the version of DSS, in [the voice](docs/dev/writing.md#the-voice): "DSS 13 or later". [Verification](docs/dev/verification.md#check-on-a-test-dss) follows it, and says which results were not tried.
- The Release workflow ends with a new step: it puts the files of the plugin zip on the branch `stable`, one commit per version, except for a pre-release. It runs the new command `release.py update-stable`. Nobody pushes to this branch by hand, and a new ruleset, "Protect stable", keeps it from being deleted or forced. See [releasing](docs/dev/releasing.md#update-stable-yourself) and [ADR-0010](docs/adr/0010-a-branch-that-each-release-updates-serves-the-installs-from-git.md).
- `LinkTarget` and `with_absolute_links()` moved from `release.py` to `build_plugin_zip.py`, which uses them for the README of the zip. They now also turn relative images, in Markdown or HTML, into the URL of the image itself: in the notes of a release too.

## 2.1.4 - 2026-12-19

### Clear Datasets by Tags

- The Clear Datasets by Tags macro and the Clear Datasets by Tags (CSV) macro say more simply what they do, on the Macros page and at the top of their form: "Clears the data of datasets with the tags you choose, or of all datasets except those you protect." On the Macros page, the Clear Datasets by Tags (CSV) macro then says "Paste the tags as text." The macros work as before.

### Every macro

- The guides are rewritten: in everyday words, with what to do first. The user guides are also shorter.
  - The [user guide](docs/macros/clear-datasets-by-tags/user-guide.md) of the Clear Datasets by Tags macro, which also covers the Clear Datasets by Tags (CSV) macro, starts with a first run in a few steps. One section says why a dataset was skipped, and one what to do with an error message.
  - The [user guide](docs/macros/report-dataset-tags/user-guide.md) of the Report Dataset Tags macro has the same order. It says what to do for each status of a tag, such as "Unknown".
  - The [automation guide](docs/macros/clear-datasets-by-tags/automation.md) of the Clear Datasets by Tags macro starts with the mistakes that raise no error, such as `"purge_shared": "false"`, as text, which still clears the shared datasets. It says what DSS shows for each choice in a scenario, and what to do when a run fails. Its table of the parameters also gives the name of each one in the form. The [automation guide](docs/macros/report-dataset-tags/automation.md) of the Report Dataset Tags macro has the same order.
  - The [admin guide](docs/admin-guide.md) starts with the main risk, lost data, and what limits it. It says how to use your own copy of AG Grid, the library that draws the interactive table.
  - The [README](README.md) says what each macro does, with an example. It gives the same steps as the admin guide to install and to update the plugin, with the zip of the latest release that is not a pre-release.
  - The README and the admin guide say which version of DSS the plugin is for.

### For developers

- [Writing the docs](docs/dev/writing.md) is the style guide of the docs: the voice, the reader of each page, and the rule that says which exceptions a page keeps. The coding standards link to it, and the glossary says which pages use its words.
- [The design of a recap](docs/dev/recap-design.md) also gives the layout of the recap of each macro, which only the user guides gave: the order of the parts, their positions, and what each one shows. `AGENTS.md` says which page is the spec of what.
- The [development page](docs/dev/development.md#the-pages) lists all the pages for whoever works on the code, each with what it is for. The table "Documentation" of the README lists only the guides for users, for automation and for administrators, and the CHANGELOG.
- The pages on [development](docs/dev/development.md), [integration tests](docs/dev/integration-tests.md) and [screenshots](docs/dev/screenshots.md) are rewritten: what you need, the commands, and what they show when they worked come first. The development page goes from a clone to the plugin zip. The page on integration tests says that PowerShell keeps the path of the config file, so that `uv run pytest` runs these tests on the DSS too, and how to unset it. The page on screenshots says what to do when a refresh stops. The exact limits of `--recap-same-as` are only at the top of `tests/support/recap_same_as.py`.
- [The architecture](docs/dev/architecture.md) starts with the steps of a run, then gives the map of the packages and what a macro provides. Tables give the outcome of a run, and what the runner adds to what a macro gives. How a recap looks is only in the design of a recap.
- [Add a macro](docs/dev/adding-a-macro.md) gives shorter steps, and links to the architecture for the details. It is shorter on the rules that a test checks. It also gives what it left out before, such as the `__all__` of a macro package, and the texts of the form to change in a copy of `runnable.json`.
- [Verification](docs/dev/verification.md#what-is-proven) no longer gives the number of tests, which was out of date.
- `tests/plugin/test_docs.py` fails when a link between the Markdown files of the repository leads to a missing file, heading or anchor, and when a page for users or administrators uses an internal word, such as "form tag". This second test covers the pages of its list, `PAGES_FOR_USERS`.
- The code no longer mixes "recap" and "summary". A recap is what a run gives: the HTML recap and the JSON recap. "Summary" is only the summary dataset that it is saved in. The glossary and the coding standards say it, and `tests/plugin/test_recap_names.py` fails on a name that breaks this rule, and on a comment that says "summary" alone. What users see does not change, nor do the API names, such as the parameter `recap_dataset`. The names that change:
  - the rows of the summary dataset: `build_summary_rows()`, which each macro provides, was `build_recap_rows()`, `save_to_summary_dataset()` was `save_recap()`, and `write_summary_dataset()` was `write_recap_dataset()`;
  - the JSON recap: `RecapPage.json_recap` was `RecapPage.summary`, and `build_json_recap()` was `build_summary()`;
  - the "Summary" section, in `core/options.py`: `read_summary_options()`, `read_summary_dataset_name()`, `SUMMARY_OPTION_DEFAULTS`, `SUMMARY_OPTION_LABELS` and `SUMMARY_ERROR_CHOICES` said "recap".
- `--recap-same-as` still works with 2.1.1 and later: it gives the code of a ref up to 2.1.3 the old names that this code uses. It never worked with an older version, and [development](docs/dev/development.md#check-that-a-recap-looks-the-same) now says so.
- `save_to_summary_dataset()` of `core/runner.py` takes the "Summary" options, and returns `None` when the form asks for no summary dataset. `round_duration()`, in `recap/text.py`, rounds each duration of the JSON recap of both macros: that of the run, and that of each clear. A run shows the same as before.
- `check.py` runs the tests on both versions of Python at the same time as the other checks: it takes about half the time. It never runs the integration tests, even when `DSS_INTEGRATION_CONFIG` is set.
- The tests no longer build the plugin zip in `dist/`, so they can run at the same time as the integration tests. `build_plugin_zip()` takes the folder of the zip.
- `release.py` calls what finds the version in a file a pattern, not a line, since the one of the guide link matches a part of its line: `VersionPattern`, `VERSION_PATTERNS`, `GUIDE_LINK_START`, `find_version_patterns()` and `replace_match()`. Its error for a file with no match, or several, says "expected one match of".
- In the tests, `make_run_record()` reads its "Summary" options from a form left at its defaults, with no copy of them. The coding standards say that the rule of the `render_*` functions, which live in `recap/html.py`, is about `python-lib`: a helper of the tests can return HTML.
- The README screenshots are refreshed only when the code can change what the DSS UI shows, a form or a recap: [screenshots](docs/dev/screenshots.md#when-to-refresh) lists the cases, and the pull request template asks for it. A change of the code of the refresh after which the images show the same no longer needs a refresh.
- A failed integration or screenshot test no longer shows the API keys or the password of its config file: with a config file, pytest gives its short traceback, with no argument of a function. See [integration tests](docs/dev/integration-tests.md#run-them).
- [Releasing](docs/dev/releasing.md#release-a-version) gives the steps of a release: what to do, what you see when it worked, and what to do when it failed. "If something fails" starts from what you see. The settings of the repository on GitHub have a page of their own, [GitHub settings](docs/dev/github-settings.md).
- A release has no issue any more: its release pull request, with its checklist, tracks it, and the form **Release** of an issue is gone. The release review runs only when the release contains several pull requests that change the plugin: `plugin.json`, `python-lib/` or `python-runnables/` (ADR-0009). [Releasing](docs/dev/releasing.md#release-a-version) also says when a release is due: once `main` holds a change that users can notice in DSS. The points of the release review that change nothing for users can wait until after the release, in an issue.
- `AGENTS.md` gives the rules of a branch: a piece of work is one branch and one pull request, the tickets of a code spec reach `main` together, and the branch is named after what it holds, `claude/<issue>-<short-name>`. It also asks an agent to tell the maintainer when a release is due, and counts `/implement-spec` among the skills that only the maintainer starts, even in a session that an agent starts. `docs/agents/issue-tracker.md` says that work closes through pull requests, so `/implement-spec` opens a draft pull request.

## 2.1.3 - 2026-12-13

### Clear Datasets by Tags

- A form of the Clear Datasets by Tags macro, or of the Clear Datasets by Tags (CSV) macro, whose "Summary" section is not valid is refused for that section, with its message, even when its tag rules are not valid either, or when a tag field of the other macro holds a value: 2.1.2 refused such a form for its tag rules, or for that field. As before, the run clears nothing.

### Every macro

- The log gives the "Summary" options of a run on a line of their own, `Summary options:`, before the work, and the `Options:` line of each macro gives the options of its form without its "Summary" options. The JSON recap, its `options` included, the HTML recap and the summary dataset do not change.

### For developers

- `release.py` and the tests read the guide link of a form intro with one pattern, `GUIDE_LINK_LINE` of `release.py`, which the tests extend to the end of the URL. `release.py` also names the file of a form intro, `FORM_INTRO_FILE`, for the tests. A guide link with no version, which `release.py prepare` rewrites, is now read by the tests too: the test of the plugin files that compares its version with `plugin.json` fails on its version, no longer on a missing link.
- `tests/support/forms.py` gives the parts of a form intro that the screenshot refresh checks on DSS, `find_form_intro_parts()`: the title of each fold, the code spans and the guide links. `tests/screenshots/dss_ui.py` only drives the UI, and checks each fold of a form intro, not only the first. `read_label()` gives the label of a macro, as `read_tile_text()` gives its tile text.
- In `recap/html.py`, a status with its place in the order of its table is named `ordered`, and the lines of the settings of a run once unfolded `unfolded`, next to `folded`, the line they fold into: each name says what it holds. A recap shows the same as before.
- In the tests, the fake of a summary dataset is named `FakeSummaryDataset`, the word of the glossary, where it was `FakeRecapDataset`.
- With `.gitattributes`, git writes each file it checks out with the line endings it stores, LF, on Windows too, as in the CI. Git no longer warns that it will replace the LF of a file written by a tool with CRLF. A checkout made before keeps CRLF in each file that git has not written since: with nothing to commit, `git rm -r --cached -q .` then `git reset --hard`, at the root of the repository, write them all again, and keep the untracked files.
- The runner keeps what every run has, whatever its macro, in a run record (`RunRecord`, in `core/record.py`): the run id, the macro, the project, who ran it, when, how long, the "Summary" options (`SummaryOptions`, in `core/options.py`), the result of the summary dataset, the outcome and the problems. `Problem` moves there too, from `core/problems.py`, which builds the problems. It works out the outcome of a run once, after the summary dataset, from what failed in the work, which it asks the macro once, and from the result of the summary dataset: no function of `core/problems.py` has to be called in a given order. A new entry of the runner, `run_to_end()`, runs the work, writes the summary dataset when the form asks for it, works out the outcome, builds the page, and returns the finished run (`FinishedRun`): the run record, the fields of the macro and the page, with no HTML and without raising `RunFailedError`. `run_macro()` is `run_to_end()`, then the end of the log, then `RunFailedError` or the HTML. The runner reads the "Summary" section of every form, before the work, and logs its options on a line of their own: no macro reads it, so none can forget it and fail after its work. `run()` of a macro gets the name of the summary dataset, `summary_dataset_name`, which its work leaves alone, and `read_options()` of each macro no longer reads the "Summary" section, nor takes the project key. A macro lays out only its own fields: the dict that its `run()` returns holds only them, and the runner adds nothing to it. Its `options` hold only the options of its form, and `RunRecord.all_options()` gives them then the "Summary" options, for the JSON recap and the settings of the recap. Every macro returns `options` and `notices`, and no longer `blockers` or `simulate`: they are fields of the Clear Datasets by Tags macro, and the Report Dataset Tags macro no longer returns an empty `blockers`. `describe_counts()`, `describe_failures()` and `build_recap_rows()` receive only these fields, and `build_recap_page()` the run record too. The runner writes the 5 common columns of the summary dataset, `run_id`, `run_started_at`, `macro`, `project_key` and `run_by`: the `summary_columns` of a macro, and its rows, hold only its own columns. It adds to the page what every recap shows: the notices, the banners of the problems and the "Duration" figure, last, with the first five fields and the last two of the JSON recap. `render_recap_html()` takes the run record and the page. `run()` of `tests/support/runs.py` runs a macro to its end through `run_to_end()`, so the recap tests of each macro check the outcome and the problem banners, and no test counts calls. `make_run_record()`, next to it, makes a run record: no test builds the fields of every run by hand. `--recap-same-as` gives `render_recap_html()` of a ref from before the run record, such as 2.1.2, the recap that it takes. [The architecture](docs/dev/architecture.md#the-run-record) gives the run record, the steps of a run and what a macro provides as they are now, and [adding a macro](docs/dev/adding-a-macro.md) says what each method of a macro receives, that the runner reads the "Summary" section, that it writes the common columns, and that it adds the notices, the banners of the problems and the "Duration" figure. The glossary gains "Run record". A run shows the same recap, JSON recap, summary dataset, log and errors as before, but for the detail of a form that is not valid that "Clear Datasets by Tags" gives, and the detail of the log that "Every macro" gives.
- For Claude Code, `.claude/settings.json` sets `UV_LINK_MODE=copy`: uv copies the files of its cache into an environment, and no longer warns that it failed to hardlink them when the cache is on another drive than the repository. On the same drive, uv hardlinked them before, or cloned them on macOS: there, an install now takes a little longer and more disk.
- `ruff format` writes LF line endings, the ones git stores, with `line-ending = "lf"` in `pyproject.toml`, where it kept the line endings of each file. `check.py` and the ruff hook of Claude Code now fail on a Python file with CRLF, such as one that `Path.write_text` writes on Windows, or one of a checkout made before `.gitattributes` that git has not written since, and `uv run ruff format .` fixes it. `check.py` also fails on a Markdown file with CRLF and a Python code block, where `ruff format` writes LF in the block alone: write the whole file again with LF.
- `check.py` gives the counts of the tests next to the `ok` of a run of pytest, such as `ok   pytest on Python 3.13: 725 passed, 24 skipped`: no need to run pytest again for them. The output of a check that fails is the same as before.
- `tests/plugin/test_macro_names.py` also checks the comments and docstrings of `tests/`, and the ids of its test cases: the `id` of a `pytest.param` and the `ids` of a `pytest.mark.parametrize`, written as strings.
- `AGENTS.md` points to [the architecture](docs/dev/architecture.md), to read before the code of a change to the runner or a macro, and its pointer to `docs/agents/issue-tracker.md` starts with what to do there: read, list or create an issue. That doc says to read an issue with `--json`: piped, `gh issue view <number> --comments` prints only the comments, and nothing for an issue with none.

## 2.1.2 - 2026-12-08

### Clear Datasets by Tags

- The forms of the Clear Datasets by Tags macro and of the Clear Datasets by Tags (CSV) macro start with a short text: what the macro does and "**Simulate first.**", how to write the tags, said once, then a folded "How the macro chooses", with a link to the [user guide](docs/macros/clear-datasets-by-tags/user-guide.md) of the version installed. DSS also shows this text above the recap of a run, where it showed the tile text before. The descriptions of "Include", "Included Tags", "Excluded Tags" and "If an error occurs" are shorter, one sentence each, so that, in the form of the Clear Datasets by Tags (CSV) macro, "Excluded Tags" and "Simulate" are closer to the top. On the Macros page, the tile of the Clear Datasets by Tags (CSV) macro is no longer cut: its text is shorter, and ends with "The tags are pasted as text." The fields do not change: their names, types and defaults stay, and scenarios and API calls work as before.

### Every macro

- In the forms, "Raise exception" and "Fail the run" are between double quotes in the descriptions of the fields, as in the messages of a run.
- The table "Documentation" of the README lists the user guide and the automation guide of each macro: those of the Clear Datasets by Tags macro also describe its variant, the Clear Datasets by Tags (CSV) macro, as their rows say.

### For developers

- The form intro of a macro, the text at the top of its form, is in `long-description.md`, next to its `runnable.json`, never in its key `longDescription`, which DSS reads first. The two clearing macros have one, and the Report Dataset Tags macro none, so DSS shows its tile text there. `release.py prepare` writes the version in the guide link of each form intro, found by its file name. The tests cap a tile text at 130 characters, and check that a form intro starts with the first sentence of its tile text, uses only the HTML tags that DSS keeps, starts each fold with its title on one line, as the refresh finds it, links a guide of the repository at the version of `plugin.json`, and is in the plugin zip. The screenshot refresh fails when a tile cuts its text, or when DSS does not show a form intro as written: its fold closed, its code as code, its guide link. [Adding a macro](docs/dev/adding-a-macro.md) says what a form intro holds, and why a tile text is short. `GLOSSARY.md` gives the words tile and form intro, and [verification](docs/dev/verification.md) how DSS picks and renders a form intro and lays out a tile (rows 42 to 45).
- [Screenshots](docs/dev/screenshots.md) and [adding a macro](docs/dev/adding-a-macro.md) say when the README shows the recap of a variant: when its recap gains or loses a part of the recap of its macro, such as a banner, a figure, the settings of the run, a view, a column or a status, and not when only the name of the macro and what its form gives differ, as for the Clear Datasets by Tags (CSV) macro. [Adding a macro](docs/dev/adding-a-macro.md) also says to add the rows of the guides of a new macro to the table "Documentation" of the README.
- `recap/html.py` looks up the statuses of a table, by their code, in one place, `build_status_lookup()`: the figures, the bar under them, the static table and the grid script read it, and `render_split()` takes only the page. A recap shows the same as before. The plugin tests take the folders of the macros from `MACRO_FOLDERS`, in `tests/support/forms.py`, and the tests that check that the bug report form, the README and the admin guide name each macro share their steps, with the same messages.
- [Releasing](docs/dev/releasing.md#while-you-develop) says where a change goes in the notes of the next release: a change that users can notice in a section for users, and a change they cannot notice, such as a refactoring, under "For developers". The label `no-changelog` is for a change that adds nothing to these notes, such as a fix of a change of the next release, as the message of the check of a pull request now says.
- With `--recap-same-as=<ref>`, pytest renders each recap of the tests again with `recap/html.py` of a git ref, and fails a test whose recap differs: see [development](docs/dev/development.md#the-tests).
- The pull request template has a line for the result of the review and one for the integration tests.
- The ruff hook of Claude Code leaves an unused or redefined import to `check.py`.
- The [integration tests](docs/dev/integration-tests.md) say which config file a worktree uses.
- `check.py` runs the checks with Python writing its `__pycache__` folders, as on the CI, even in the shell of a coding agent, which sets `PYTHONDONTWRITEBYTECODE`. Without them, a test could pass with `check.py` and fail on the CI.
- A test of the plugin files checks that the texts of the forms and of the plugin settings write a label or a choice between double quotes, as `CODING_STANDARDS.md` asks. `tests/plugin/test_macro_names.py` also checks the alt texts of the README.
- The refresh of the [screenshots](docs/dev/screenshots.md) runs again after a change of its code, as [screenshots](docs/dev/screenshots.md#when-to-refresh) lists, and the pull request template asks for it.
- [Verification](docs/dev/verification.md) says more of what the Dataiku docs leave out.

## 2.1.1 - 2026-12-07

### Every macro

- The figure of each status is in the colour of that status, as in the bar under the figures and in the table: in the recap of the Clear Datasets by Tags macro, "Cleared (Simulate)" is blue and "Skipped" yellow. A figure of 0 is black, and so is the figure that shows every row again: "Selected" in the Clear Datasets by Tags macro, "Tags" in the Report Dataset Tags macro. In 2.1.0, only some figures had a colour, and "0 Failed" was red.
- Yellow text and icons are darker, so that they are easier to read, such as "Skipped" and "Untagged".

### For developers

- [The design of a recap](docs/dev/recap-design.md) gives the colours of a recap: what each one means, its shades, and the parts that take one. A Spec review checks a diff against it, as it does against the user guides. A figure (`Metric`) no longer has a tone: the recap colours it with the tone of its status. `GLOSSARY.md` gives the word figure, and `CODING_STANDARDS.md` says which names the code keeps for the words of the recap: `Metric` for a figure, `tone` for a colour, `second_table` for the second view. `tests/recap/test_html.py` checks the colours of the figures, and that each colour of text reaches 4.5:1 on white.
- `tests/plugin/test_macro_names.py` checks that the docs for developers, the notes of the next release, and the comments and docstrings of the code say "the <name> macro" and "the Clear Datasets by Tags plugin", never a name alone, as the glossary says.
- A reviewer reviews the commits that fix its findings as a new diff, on its whole axis, until it has nothing open. The pull request template asks for the two-axis review of each pull request, whose spec `AGENTS.md` gives. A release has its issue, from the template **Release**, and a version chosen in place of the one planned has its ADR, as ADR-0008 records for 2.1.0, which follows 2.0.0-beta: see [releasing](docs/dev/releasing.md).
- `AGENTS.md` says that an agent asks the maintainer to start a phase skill of `mattpocock-skills`, such as `/to-spec` or `/implement`, and merges a pull request only when the maintainer asks, once its CI passes and its reviewers have nothing open, never a release pull request.
- The bug report form lists the Clear Datasets by Tags (CSV) macro. `tests/plugin/test_plugin_files.py` checks that the bug report form, the README and the rights table of the admin guide name each macro.
- [Development](docs/dev/development.md#after-a-merge) says how to remove the local branches and the worktrees of merged pull requests.

## 2.1.0 - 2026-12-06

### Before you update

- From version 1, follow [Update from version 1](docs/install.md#update-from-version-1) first: this version is the first version 2 that is not a pre-release, and it follows 2.0.0-beta. 2.0.0 is never released.
- In each scenario step and each API call that gives a tag text to the Clear Datasets by Tags macro, "Included Tags (text)" or "Excluded Tags (text)" (`included_tags_text`, `excluded_tags_text`), move it to the new Clear Datasets by Tags (CSV) macro, which takes these tag texts: see below. An API call changes its macro id to `pyrunnable_clear-datasets-by-tags_clear-datasets-by-tags-csv`, and gives all its tags in the tag texts. A scenario step is replaced by a new step that runs the Clear Datasets by Tags (CSV) macro, with all its tags in its tag texts. Or, before the update, move the tags of the tag text into "Included Tags" or "Excluded Tags", and empty the tag text. After the update, the Clear Datasets by Tags macro has no tag text, and a step or a call that still gives a tag text a value fails, with a message that names the macro that reads it, and clears nothing. A step saved again in the UI after the update can keep the value, as a step of 1.0.3 kept its "Cat. Tags" lists after the update to 2.0.0-beta: delete the step and add it again.
- On the Macros page of a project, DSS remembers the values of your last run of the Clear Datasets by Tags macro, in your browser, those of the tag texts included. If that run had a tag text, a run after the update is refused, with the same message, though the form no longer shows it. Click **Reset to default** in the form: it drops these values, and sets the other fields back to their defaults, so fill in your tags again.

### Clear Datasets by Tags

- The tag texts move to a variant of the macro, **Clear Datasets by Tags (CSV)**, in the "Project maintenance" section of the Macros page. Its form is the form of the Clear Datasets by Tags macro, but its "Included Tags" and "Excluded Tags" are tag texts: paste or type many tags at once, separated by commas or line breaks, with the rules of [Tag text](docs/macros/clear-datasets-by-tags/user-guide.md#tag-text). It does the same work, with the same recap, JSON recap and summary dataset, where `macro` gives its id, `clear-datasets-by-tags-csv`. Its parameters keep the names of the tag texts, `included_tags_text` and `excluded_tags_text`. The user guide and the automation guide of the Clear Datasets by Tags macro describe it, with its macro id for the API, and the README shows its form.
- The form of the Clear Datasets by Tags macro no longer has the tag texts: DSS draws a text field at least 100 px high, about five rows, and a plugin cannot change its height.
- Each macro refuses the tags of the other one, in a simulation and in a real run, and clears nothing: the Clear Datasets by Tags macro a value in `included_tags_text` or `excluded_tags_text`, and the Clear Datasets by Tags (CSV) macro a tag in `included_tags` or `excluded_tags`. The message names the parameter and the macro that reads it, such as `excluded_tags_text is a field of "Clear Datasets by Tags (CSV)". Run that macro, or move its tags into "Excluded Tags".` An empty value passes, such as the empty tag text that the form of 2.0.0-beta saved in scenario steps. In 2.0.0-beta, the Clear Datasets by Tags macro merged the tags of a list and of its tag text.
- The message of a broken tag text names the field by its label in the Clear Datasets by Tags (CSV) macro, such as `"Excluded Tags": the quote of tag 2 is not closed.`, no longer `"Excluded Tags (text)"`.
- The README says what version 2 changes for a user of version 1, in a section of its own, [Update from version 1](docs/install.md#update-from-version-1): the "Cat. Tags" lists are gone, and their tags move into "Included Tags" or "Excluded Tags" before the update.
- The recap of the Clear Datasets by Tags macro, and of its CSV variant, has a view of the table for the tags, **Tags**: one row per form tag: the included tags, unless "Include" is "All datasets", and the excluded tags, the tags on no dataset first. Each row gives its list, whether it is on a dataset, the datasets of the project with the tag, and the selected datasets with the tag in each status of the figures. A switch above the table, "Selected datasets" and "Tags", each with its number of rows, shows one view at a time, and a click on a figure shows the selected datasets again. The settings name the tags without their counts, which the Tags view gives, and "+N more" in the settings opens it: in 2.0.0-beta, each tag of the recap had its count. With "All datasets" and no excluded tag, the recap has one table, as in 2.0.0-beta.

### Report Dataset Tags

- The figures start with the tags: "Tags", "Used", "Unknown", "Unused" and "Untagged", then "Datasets", "Tagged" and "Duration" on their right. In 2.0.0-beta, "Datasets", "Tagged" and "Untagged" came first.

### Every macro

- The figures of a recap are on one line: the figures that filter the table, then, on their right, the others, such as "Scanned" and "Duration". A thin bar under them shows the share of each status, when the statuses add up to the figure of every row. In 2.0.0-beta, the figures were tiles, on 2 lines in a narrow dialog.
- The settings of a run fold into one line: the tags, or the tag categories, the first 6 of each list then "+N more", and only the options changed from their defaults, or "Options: all at their defaults". A click on the line lists every option with its value, and "changed" after the ones not at their defaults. In 2.0.0-beta, every option and every tag was a chip above the table.
- The JSON recap, the `RECAP_JSON` line of the log and the summary dataset do not change.

### For developers

- A macro package holds a macro and its variants: ADR-0007 records it. `MACRO` and `CSV_MACRO` are in `macros/clear_datasets_by_tags`, and each `runnable.py` imports its own. The id of a variant is the id of its macro, a dash, then what differs. The plugin tests check each folder of `python-runnables` against the macro of the same id, found by `tests/support/packages.py`, and that a `runnable.py` imports only the package of its macro, and runs that macro. `docs/dev/architecture.md` gives the new import rule, `docs/dev/adding-a-macro.md` the steps to add a variant, and `GLOSSARY.md` the word variant. ADR-0006 says where the tag texts are.
- `core/tags.py` reads the form tags from the fields of the form, `TAGS_ONE_BY_ONE` or `TAG_TEXTS`, and `refuse_tag_fields_of_another_form()` refuses a value in the other ones. The two macros differ by their `tag_form`, a `TagForm` of `core/tags.py`: their own fields, those of the other macro, and its name.
- The README screenshot refresh fills a field of type `TEXTAREA`, and takes the form of the Clear Datasets by Tags (CSV) macro, with no recap image: five images. The integration tests run the tag texts on the Clear Datasets by Tags (CSV) macro, refuse the tags of the other macro on each one, and check that an editor sees the three macros and a reader none of the two that clear data.
- `RecapPage` has `options`, a list of `Option` that says which are `changed`, and `second_table`, an optional `Table`. `Table` has `note`, and `Section` has `in_second_table`. `build_common_options()` replaces `build_common_option_chips()`, and `build_options()` gives the options of a macro, its checkboxes then the common ones. Each table of a recap has its grid script, with the element that holds it: only the script of the first table reads the figures, and outside DSS, the tables load AG Grid once. `docs/dev/architecture.md` describes the layout, and row 41 of `docs/dev/verification.md` its check in the DSS dialog and in a downloaded recap. The README screenshots of both recaps show the new layout.
- `docs/dev/verification.md` gives what the Dataiku docs say of `python-lib` and of the height of a `TEXTAREA` field, and what DSS draws (row 37). DSS shows the Clear Datasets by Tags (CSV) macro in "Project maintenance", passes a line break of its tag text to the macro, and still sends the tag text of a step saved by 2.0.0-beta, which the Clear Datasets by Tags macro refuses (rows 38 to 40).

## 2.0.0-beta - 2026-12-05

### Before you update

- In each scenario step and each API call that runs the Clear Datasets by Tags macro, move the tags of "Included Cat. Tags" and "Excluded Cat. Tags" (`included_category_tags`, `excluded_category_tags`) into "Included Tags" and "Excluded Tags" (`included_tags`, `excluded_tags`), as they are, such as `Stage:Raw`. Then empty the two "Cat. Tags" lists. With "Include" set to "All datasets", the form hides "Included Cat. Tags": choose "Datasets with the included tags" to see it, then choose "All datasets" again. These lists are gone in this version: see below. A step that still has a tag in one fails after the update, with a message that names the list and its tags, and clears nothing: DSS still sends the value that a step saved for a field that the form no longer has, and keeps it when the step is saved again in the UI: after the update, the step must be deleted and added again. Move the tags before you update.
- On the Macros page of a project, DSS remembers the values of your last run of the macro, in your browser, those of the "Cat. Tags" lists included. If that run had a tag in one, a run after the update is refused, with the same message, though the form no longer shows the list. Click **Reset to default** in the form: it drops these values, and sets the other fields back to their defaults, so fill in your tags again.

### Plugin

- The plugin setting "Tag categories", in the section "Tag lists" of the plugin settings, is gone with the "Cat. Tags" lists: a DSS administrator has nothing to set for the tags of the forms.

### Clear Datasets by Tags

- A category tag is typed in "Included Tags" or "Excluded Tags", as DSS writes it: `<category>:<value>`, such as `Stage:Raw`. The descriptions of these fields say so, and the user guide explains category tags in a section of its own, [Category tags](docs/macros/clear-datasets-by-tags/user-guide.md#category-tags), with a link to the Dataiku docs. A typo, such as `Stage: Raw` or `stage:Raw`, is a form tag on no dataset: a simulation names it in a notice.
- The "Included Cat. Tags" and "Excluded Cat. Tags" lists are gone, with the script that filled them. A scenario or an API call that still gives a tag in `included_category_tags` or `excluded_category_tags` is refused, in a simulation and in a real run, and clears nothing. Its message names the parameter, the list that takes its tags, and the tags, such as `excluded_category_tags ("Excluded Cat. Tags") is gone. Move its tags into "Excluded Tags": Stage:Gold.` An empty list, which the forms saved, is accepted.
- Each list of tags has a tag text, right after "Included Tags" or "Excluded Tags", to paste many tags at once, such as a column of a spreadsheet: "Included Tags (text)" and "Excluded Tags (text)" (`included_tags_text`, `excluded_tags_text`). Commas and line breaks separate the tags. A tag that holds a comma goes between double quotes, such as `"a,b"`. The user guide gives the rules, in [Tag text](docs/macros/clear-datasets-by-tags/user-guide.md#tag-text).
- In each list of tags, the tags typed one by one and the tags of the tag text are merged, duplicates dropped. The recap lists each of them with how many datasets have it. The JSON recap and the summary dataset have no new field.
- A broken tag text is refused before anything changes, in a simulation and in a real run: an unclosed quote, text after a closing quote, or an invisible character in a tag, such as a tab. The message names the field and the place of the tag, such as `"Excluded Tags (text)": the quote of tag 2 is not closed.` A value that is not a text, such as a list sent by an API call, is refused too.
- With "All datasets", the included tag text is ignored, as the included tags are, and the notice names its tags. A broken one is still refused.

### For developers

- The plugin zip no longer holds `resource/`. `PLUGIN_FOLDERS`, the folders of the zip that the check of a pull request shares, are `python-lib` and `python-runnables`: a pull request that changes `plugin.json`, `python-lib/` or `python-runnables/` adds to the notes of the next release. The pull request template and the development doc no longer name `resource/`, and the guide to adding a macro says that a form has no `paramsPythonSetup`: a test checks it for every form. `CODING_STANDARDS.md` says when a parameter of a form can go: in a major version, with an ADR, and a call that still gives it a value is refused.
- Two ADRs record the decisions of this version: category tags are typed, not picked from a list (ADR-0005), and a tag text follows CSV and refuses what a recap cannot show (ADR-0006). `GLOSSARY.md` gives the words list of tags, form tag and tag text. `docs/dev/verification.md` gives what DSS showed: the tags it stores on a dataset (row 31), the value of a "Cat. Tags" list that a scenario step saved by 1.0.3 still sends after the update (row 32), a form description with `<category>:<value>` (row 33), a tag text in the UI (row 34), and what the form of the Macros page and a scenario step saved again in the UI do with a "Cat. Tags" value after the update (rows 35 and 36). Rows 19, 20 and 27 say that the "Cat. Tags" lists and their setting are gone. The integration tests run a category tag typed in the form tags, the refusal of a tag in a "Cat. Tags" parameter, tag texts that select and exclude, and the refusal of a broken tag text.

## 1.0.3 - 2026-11-24

### For developers

- The runbook and the release pull request say where to approve the CI of the release pull request, in its merge box, and how to check that the run started. The runbook and `AGENTS.md` name the skill that runs the release review, `mattpocock-skills:code-review`.
- Each entry of the notes of the next release says what the next release changes compared with the last release, and a change that makes an earlier entry false rewrites it, as [releasing](docs/dev/releasing.md#while-you-develop) says. The Spec review of each pull request checks it. The commits that fix review findings go back to the reviewer that found them, which reviews only those commits.

## 1.0.3-beta - 2026-11-22

### Plugin

- The install steps of the README link to the releases of the repository, where the latest release is at the top, pre-releases included. They linked to the latest release of GitHub, which excludes pre-releases, and every release so far is a pre-release. The README has one release badge, which includes pre-releases, instead of "Latest release" and "Pre-release", and it links to the releases too: "Latest release" showed nothing, for the same reason.

### For developers

- The workflows set themselves up with one shared step, the composite action `.github/actions/setup`: it checks out the commit of the run, or the ref it is given, with the history it is given, installs uv, and syncs the locked environment on the Python of `.python-version`. They call it with `uses: $/.github/actions/setup`, which GitHub takes from the commit of the run, before any checkout. Their GitHub Actions run on Node.js 24, so GitHub no longer warns that Node.js 20 is deprecated: `actions/checkout@v7`, `actions/upload-artifact@v7` and `astral-sh/setup-uv@v7`. Dependabot keeps them current, those of the setup step included: one pull request a month, with every update. See `.github/dependabot.yml`.
- `GLOSSARY.md` gives the words of releases, such as pre-release, notes of the next release, release pull request, release review and abandoned version. Two ADRs record the decisions of the release process: a release is published when its release pull request is merged (ADR-0003), and a released version never changes, since nobody moves or deletes its tag (ADR-0004).
- `docs/agents/` keeps only what the agent skills read in this repository. `issue-tracker.md` gives the `gh` commands to read and list issues, to add a sub-issue, and to mark an issue as blocked by another, with the `--blocked-by` flags of `gh` instead of its API. It says how `/wayfinder` finds and claims its next ticket, with `--json subIssues` and `--json blockedBy`. It no longer gives the commands every agent knows, such as creating, commenting on or closing an issue, the API calls for an older `gh`, or the triage of pull requests, which this repository turns off. `domain.md` says to read `GLOSSARY.md` and the ADRs of `docs/adr/`, to use the words of the glossary and to flag a conflict with an ADR, without the layouts of the docs, which `AGENTS.md` gives for this repository. `triage-labels.md` is gone, since `AGENTS.md` names the labels.
- The release code follows `CODING_STANDARDS.md`. In `release.py`, the line that holds the version in each file is a `VersionLine`, the repository and the ref that make the links of the notes absolute are one `LinkTarget`, the order of versions is a `VersionOrder`, each parameter is documented, and one table gives what each command runs. The release tests run `release.py` at its command line, most of them on a copy of its files in a git repository with a remote `origin`, and import it with its types: pytest and ruff see the scripts at the root of the repository. `read_json()` is in `tests/support/files.py`. mypy checks the Claude Code hook, and the repository layout of the development doc lists `AGENTS.md`, `.claude/` and `docs/agents/`.
- The tests jobs of the CI run their tests through `check.py`, as you do on your machine: `check.py --tests-on 3.13` runs only the tests, on Python 3.13. `check.py` gives the checks and the Python versions of the tests, and `--help` lists the versions. The matrix of the CI repeats them, one required check each: given a version it does not test, `check.py` fails, and lists the versions it tests. The full run names each test check after its Python, such as "pytest on Python 3.9". The development doc and the releasing doc point to `check.py` instead of listing its checks, and the contributing guide gives its command. The required checks keep their names.
- Prepare release refuses a version it cannot prepare, at its step "Set the version and date the CHANGELOG", with a message that says what to do: a version that is not `X.Y.Z` or `X.Y.Z-beta`, such as `v1.1.0`, `1.1.0beta` or `1.1.0-rc.1`; a version that does not come after the version of `plugin.json`, the same version included, as `-beta` comes before the same version without it; a version whose tag exists, released or abandoned; a version whose release branch exists; a version that has a section in the CHANGELOG already; and empty notes of the next release. A refusal changes no file and pushes nothing. These rules are in `release.py prepare`, which reads the tags and branches of the remote `origin`, and its tests run it on a git repository with a remote. The workflow has no bash check of its own any more. `docs/dev/verification.md` gives what the Dataiku docs say of the version of a plugin, and of installing a plugin from a zip or from Git.
- Every CI run writes the notes of the next release on its summary page, with links to the files of its commit, or says that they are empty. On a release branch of this repository, the required check "Lint, types and plugin zip" fails when the notes of the next release are not empty: changes that reached the branch after Prepare release would ship untested, and missing from the notes of the version. Its message says to close the release pull request, delete its branch, and prepare the version again. A `release/` branch of a fork is not a release branch. `release.py next-release-notes` prints the notes of the next release, and `release.py check-branch` checks a branch, both tested at the command line of `release.py`. The Release workflow has no dry run any more, and `release.py notes` no `--unreleased-first`: read the notes of the next release in the CI, as [releasing](docs/dev/releasing.md) says. The required checks keep their names.
- A pull request that changes the plugin adds to the notes of the next release. When it changes `plugin.json`, `python-lib/`, `python-runnables/` or `resource/`, and not `## Unreleased`, the required check "Lint, types and plugin zip" fails, names the files, and says to add the notes, or the label `no-changelog` for a change that users cannot notice. The label skips the check, and adding or removing it runs the CI again. `release.py check-pull-request` checks the changes of a pull request, tested at its command line on a temporary git repository. The CI runs it on each pull request but a release pull request, and not on a push. The zip builder and the check share the list of the folders of the plugin zip, `PLUGIN_FOLDERS`, and a test checks it against the zip. A pull request template gives the checklist of each pull request: the notes of the next release, the screenshots when the recap or a form changes, the integration tests when the code DSS runs changes, and the checks. The screenshots are refreshed in the pull request that changes what they show, no longer at release time. The contributing guide points to the template. The required checks keep their names.
- A release is published when its release pull request is merged: the Release workflow runs on that merge, reads the version of the plugin with `release.py version` and checks that the branch is named after it, runs the checks, tags the merge commit, and publishes the release with the plugin zip and the notes, as a pre-release when `release.py is-pre-release` says so. Both commands are tested at the command line of `release.py`. A re-run goes on past a tag on the merge commit and a published release, and fails on a tag of the version on another commit: "Re-run failed jobs" finishes a run of Release that failed for a cause outside the repository. Release only needs to write the contents of the repository, and has no manual start and no trigger on tags. The Tag release workflow is gone, and no workflow starts another: Prepare release no longer starts the CI, which loses its manual start. GitHub holds the CI run of the release pull request until the maintainer approves it, and the pull request lists the checklist of a release and shows its notes. Prepare release only writes the contents and the pull requests. [Releasing](docs/dev/releasing.md) is a runbook: release a version, the three cases of a failure, and the settings of GitHub with the commands that apply and check them, whose rulesets are in `.github/rulesets/`. "Without the workflows" is gone. `AGENTS.md` says what an agent may do in a release.
- The settings of GitHub that the runbook lists are applied. `main` accepts only merge commits, and a branch must be up to date with `main` to be merged: **Update branch** on the pull request, which runs its CI again. Nobody deletes or moves a tag, the administrator included. Creating a tag stays open: GitHub refuses GitHub Actions as a bypass actor of a ruleset, so a rule that only lets Release create tags is not possible. The runbook says what was tried, and never to push a tag.

## 1.0.2-beta - 2026-11-21

### Plugin

- The notes of 1.0.0-beta below are corrected, where they said more than the plugin does. No banner shows the outcome of a run itself: the banners show its problems. Only Clear Datasets by Tags has `blockers` in its JSON recap. "Sharing not checked" is on each dataset to clear, not on every dataset. The GitHub release of 1.0.0-beta keeps its first notes.

### Clear Datasets by Tags

- When datasets fail and the run goes on, the red banner gives all the counts in bold, then how to list the failed datasets: **2 of 4 datasets failed, 2 cleared.** Click "Failed" to list them. The log, the JSON recap and the message of a failed run do not change.
- The messages put the labels of the form between double quotes, as the banners do. The detail of a skipped dataset reads `Has no recipe; "Clear datasets with no recipe" is unchecked`, in the recap, the JSON recap and the summary dataset. The error of a form with no included tag reads `Give at least one included tag, or choose "All datasets" in "Include".`
- In the log, the decision for a dataset to clear gives each of its risks after "risk:", no longer after "warning:".
- The form says "clear", not "purge": the included tags are "Tags of the datasets to clear.", and the excluded tags "Datasets with these tags are never cleared." "Included tags match" and "Excluded tags match" offer "Any" and "All", as the user guide and the recap say. The parameters and their values do not change.
- The docs say what the macro does in three more cases. With "Append mode" unchecked, the summary dataset holds the last run only, so a run with no selected dataset empties it. A real run that a check blocks writes no row to the summary dataset and no `RECAP_JSON` line: its message is in the "Last runs" of the scenario. "Sharing not checked" is on each dataset to clear: a skipped or excluded dataset is not cleared.

### Report Dataset Tags

- The user guide lists the yellow banners in the order the recap shows them: the notices, then a summary dataset that was not written.

### Every macro

- The error of a "Summary" section with no dataset picked puts the label between double quotes: `Pick a summary dataset, or uncheck "Write to a dataset".`
- An "AG Grid URL" or an "AG Grid integrity hash" that the macros ignore gets its WARNING line at the start of the log, no longer after the `RECAP_JSON` line, where DSS could miss it. The admin guide says which values the macros accept: with any other, downloaded recaps show the simple table.
- The automation guides list the `Problem:` and `Outcome:` lines of the log, and the fields of the JSON recap in their order: `outcome` and `problems` come last. They also say that a run whose form is not valid writes no recap.

### For developers

- `GLOSSARY.md` gives the words of the plugin, such as tag rules, protection, foreign dataset and blocked run. `docs/adr/` records the decisions that are hard to reverse, such as why "Clear shared datasets" is checked by default, and why an excluded tag on no dataset is only a notice. The docs and the code use these words: `RunStopped` is now `RunBlockedError`, `TagSelection` is `TagRules`, `recap_columns` is `summary_columns`, and `cleanup.py` is `clearing.py`. The parameters of the forms, the JSON recap and the summary dataset do not change.
- The problems of a run are handled in one module, `core/problems.py`. It gives each problem its banner, its log line and its part of the message of a failed run, and it sets the outcome. A macro only says what failed in its work, once: `describe_failures()` returns a `WorkFailure`, with the message and a hint for the banner, or `None`. A macro no longer draws the banner of its failures: the runner always does.
- `CODING_STANDARDS.md` gives the Python conventions that ruff cannot check, and ruff checks more: docstrings (`D`), names (`N`), and the rules `C4`, `PERF`, `PIE`, `PT`, `RET`, `RUF` and `SIM`. The code follows them. The functions that return HTML are `render_*`, the ones that return data `build_*`. The text helpers are `format_*` or `describe_*`, in the new `recap/text.py`: `count_of()` is now `format_count()`, `dss_said()` is `describe_dss_error()`, and `text()` is `escape_text()`. `RunFailed` is now `RunFailedError`. The dataset row, the tag row, the summary dataset result and the AG Grid of the plugin settings are `TypedDict`s. The words of the glossary replace scope (`INCLUDE_*`, `read_include()`) and warning (`RISK_SHARING_NOT_CHECKED`). The test helpers that two files need are in `tests/support`. The parameters of the forms, the fields of the JSON recap and the columns of the summary dataset do not change.
- The fixtures of the integration tests are in `tests/integration/fixtures.py`, and `tests/conftest.py` shares them with every test folder. The new `tests/screenshots` folder, for the screenshot tests of the README, can use them. Its tests run only when pytest gets `--screenshots`, even when `DSS_INTEGRATION_CONFIG` is set: running the tests never rewrites the README images. The integration tests do not change.
- The screenshot tests drive the DSS UI in Chromium. They need the new `screenshots` dependency group (Playwright and Pillow) and a UI login in the config file of the integration tests: see `docs/dev/screenshots.md`.
- The screenshot tests create the demo projects of the README, `SALES` and `FINANCE`, from code, run both macros on `SALES` through the API, and check the results the README states. They all stop before any change when the tag categories of DSS do not give the recap of the README, or when a project `SALES` or `FINANCE` exists that they did not make. They mark the projects they make, delete only those, and delete them at the end, also when a step fails. The integration tests gain helpers for them: a dataset built from a dataset you give, a partitioned dataset, the tags of a recipe, and sharing a dataset.
- One refresh takes the four README screenshots again on the demo projects: for each macro, it fills the form as the README describes it, takes a screenshot of the form, runs the macro in the UI as the UI login of the config file, and takes a screenshot of its recap. Its browser steps start only once the API runs give the results the README states, and it writes the four images only once all four are taken and checked. The README images are taken again. The guide to adding a macro and the release guide say when to run it: see `docs/dev/screenshots.md`.
- `check.py` runs the checks of the CI, one after the other, and prints the output of those that fail: `uv run python check.py`. The CI, Prepare release and Release call it, so the checks are the same everywhere. Prepare release and Release now also run the tests on Python 3.13, and Prepare release builds the zip, as the CI does.
- A test checks the order of the banners that the user guide gives, through the runner: by colour, then in each colour the banners of the macro, the notices, then the problems.
- `docs/dev/verification.md` says what the Dataiku docs say about macros, scenarios and the API, with links, and what they leave out.
- For Claude Code, a hook of `.claude/settings.json` runs ruff on each Python file Claude edits, and `AGENTS.md` points to `check.py`, to the Dataiku docs of `docs/dev/verification.md`, and to the user guides as part of the spec of a review.
- The guide to the integration tests says when to run them: before a pull request that changes the code DSS runs. Coding agents run them too, on the test DSS of the config file. Run with an editor and a reader, they confirm rows 8, 13, 22 and 24 of the verification: an editor who is not a project administrator cannot read the sharing, as ADR-0001 assumes.
- A dry run of the Release workflow on `main` writes the notes of the next release, from `## Unreleased`, as the release guide says. It wrote those of the last version released, which `plugin.json` still gives until the version is prepared.

## 1.0.1-beta - 2026-11-18

### Plugin

- The README shows each macro with a screenshot of its recap, taken in DSS, and of its form, in a folded block.

## 1.0.0-beta - 2026-11-18

First version of the Dataiku plugin **Clear Datasets by Tags**.

### Plugin

- Id `clear-datasets-by-tags`, name "Clear Datasets by Tags". Works with DSS 13 or later, in the built-in Python 3.9 environment.
- Released under the [MIT License](LICENSE). The zip contains the `LICENSE` file.
- The macros are in the **Project maintenance** section of the Macros page of a project.
- Plugin settings:
  - **AG Grid URL** and **AG Grid integrity hash**: the AG Grid that downloaded recaps load. Several hashes, separated by spaces, are accepted.
  - **Tag categories**: the "Cat. Tags" lists of the forms offer only the tags of these categories. An entry such as `Stage:` or `Stage:Raw` means `Stage`. Empty: all categories.
- A guide for DSS administrators: [admin guide](docs/admin-guide.md).

### Clear Datasets by Tags

- **Include**: "Datasets with the included tags" (default) or "All datasets". "All datasets" selects every dataset of the project, except the excluded ones: the form hides the included tags, and a notice names any value they still have. See the table of the [user guide](docs/macros/clear-datasets-by-tags/user-guide.md#select-the-datasets).
- Included tags and excluded tags: each list takes tags typed by hand and category tags picked from a list, and matches "Any" (at least one tag) or "All" (every tag). A run with excluded tags only is refused, and clears nothing.
- "Simulate" is checked by default: nothing is cleared until it is unchecked. A simulation marks a dataset to clear "Cleared (Simulate)", with the code `WOULD_BE_CLEARED` in the JSON recap and the summary dataset.
- Advanced options: "Clear shared datasets" (checked), "Clear partitioned datasets" and "Clear datasets with no recipe" (unchecked).
- External datasets and the summary dataset are never cleared.
- "If an error occurs", in the "Run" section: "Continue, run ends in error" (default), "Continue, run ends as success", or "Raise exception", which stops at the first dataset that cannot be cleared. A run that ends in error turns a scenario step red. The count of a stopped run gives the datasets not tried: "1 of 250 datasets failed, 249 not tried".
- Banners: how many datasets to clear carry a risk (shared, partitioned, with no recipe), no dataset selected, tags on no dataset, and sharing not checked when the user cannot read it. The summary dataset and the JSON recap give "Sharing not checked" for each dataset to clear.
- The log gives the tags read, the options, the decision for each dataset with its reason, the result of each clear, then the totals.
- Project editors can run it (`WRITE_CONF`).

### Report Dataset Tags

- Reports how the datasets of a project use tags, and changes nothing: each tag with its category and its datasets, the datasets with no tag, unused tags of the project tag list, and unknown category tags (only checked for DSS administrators).
- "Show unused tags" and "Aggregate by tag" (one row per tag, or one row per tag and dataset) are checked by default.
- Project readers can run it (`READ_CONF`).

### Every macro

- An HTML recap: banners, figures, options, and an interactive table in DSS (sort, filters, search, CSV export, status icons). Downloaded and opened alone, it loads AG Grid Community to show the same table.
- Each run has an outcome, `SUCCESS`, `WARNING` or `FAILED`, in the log and the JSON recap. DSS cannot show a macro run as a warning: when a run goes on after a problem, a banner of the recap shows the problem.
- Every banner has the same format: a short title in bold, then what it means and what to do. A banner gives counts for what the summary dataset holds, and details only for what it cannot give, such as an error of DSS or a tag of the form. An error of DSS is cut after 200 characters; the log has the whole error.
- Banners are in the same order, by colour: blue (a simulation), red (data failed, or a real run would stop), yellow (what to check), grey (for information).
- The message of a failed run says where the details are: the summary dataset if it was written, else the run log.
- The recap as JSON, in a hidden block of the HTML and on the `RECAP_JSON` line of the log, with the fields `notices` and `problems`, and `blockers` for Clear Datasets by Tags.
- The "Summary" section: "Write to a dataset", "Summary dataset", "Append mode" (with the append mode of DSS), and "If the summary is not written": "Continue" or "Fail the run".

### For developers

- The code is in `python-lib`. The shared code (`core`, `recap`) is separate from the code of each macro (`macros/<macro>`). A test checks the import rules.
- Each macro describes its recap (`RecapPage`), and shows its own failures in a banner (`Banner`): the shared code lays it out. See [adding a macro](docs/dev/adding-a-macro.md).
- A visibility condition of a form is `model.<checkbox>` or `model.<select list> != '<choice>'`. A test checks that the parameter and the choice exist.
- The tests are in folders: `tests/core`, `tests/recap`, `tests/macros/<macro>`, `tests/plugin`. The tests of `tests/plugin` run on each macro.
- Integration tests run the macros on a real DSS, in `tests/integration`. They are skipped without a config file: see [integration tests](docs/dev/integration-tests.md).
- `uv build` stops with a message that gives the command that builds the plugin zip, instead of making a Python wheel that DSS cannot install.
- Checked on a real DSS: see [verification](docs/dev/verification.md).
- Releases: the Prepare release workflow opens the pull request of a version. Merging it tags the version and publishes its GitHub release, with the plugin zip and the notes of this CHANGELOG. A dry run builds them without publishing. See [releasing](docs/dev/releasing.md).
- A contributing guide, a security policy and a bug report form, in `.github/`.
- Commits use the GitHub noreply address of each developer: see [development](docs/dev/development.md). `.claude/settings.json` stops Claude Code from adding attribution lines to commits and pull requests.
