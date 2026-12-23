# Clear Datasets by Tags

A plugin for Dataiku (DSS) with macros to maintain a project: one clears the data of the datasets that match tag rules, with a variant that takes the tags as text, and one reports how the datasets use tags.

These words are for the code and for the pages of whoever works on it. The README, the user guides, the automation guides, the admin guide and the page Install and update use the words that DSS shows, and everyday ones: "the tags you entered", not "the form tags".

## Plugin and macros

**Plugin**:
The DSS plugin that holds the macros: the Clear Datasets by Tags plugin. Say "the plugin", or "the Clear Datasets by Tags plugin", never its name alone.
_Avoid_: DSS Project Maintenance

**Macro**:
One of the project maintenance macros of the plugin: the Clear Datasets by Tags macro, its variant the Clear Datasets by Tags (CSV) macro, or the Report Dataset Tags macro. Say "the <name> macro", never its name alone.

**Variant**:
A macro that does the same work as another macro, from another form, in the same macro package: the Clear Datasets by Tags (CSV) macro is the variant of the Clear Datasets by Tags macro whose form takes tag texts. Its id is the id of its macro, a dash, then what differs.
_Avoid_: mode, version, flavor

**Macro that changes data**:
A macro that can change the data of the project, such as the Clear Datasets by Tags macro. It has "Simulate", checked by default.
_Avoid_: destructive macro, write macro

**Macro that only reads**:
A macro that changes nothing in the project but its summary dataset, such as the Report Dataset Tags macro. It has no "Simulate".
_Avoid_: read-only macro

**Tile**:
The box of a macro on the Macros page of a project: its name, and a text of three lines at most.
_Avoid_: card

**Form intro**:
The text at the top of the form of a macro, above its fields: what the macro does, how to write its tags, and how the macro chooses, folded. A macro may have none.
_Avoid_: long description, dialog description, form description (each field has a description), guide (a guide is a user guide or an automation guide)

## Runs

**Simulation**:
A run of a macro that changes data, with "Simulate" checked. It changes nothing, and shows what a real run would do.
_Avoid_: dry run, test run

**Real run**:
A run of a macro that changes data, with "Simulate" unchecked.
_Avoid_: live run, actual run

**Blocked run**:
A real run that a blocker stops before anything changes.
_Avoid_: stopped run, aborted run

**Stopped run**:
A real run that stops at its first failed clear, because "If an error occurs" is "Raise exception". The datasets after it are not tried.
_Avoid_: blocked run, aborted run

**Outcome**:
How a run ends: SUCCESS, WARNING (problems, and the run goes on, so DSS shows a success) or FAILED (the run ends in error).
_Avoid_: result, status

**Notice**:
Something the reader of a recap must know, while the run goes on.
_Avoid_: warning, info

**Blocker**:
A reason a real run must stop, found before anything changes. A simulation shows it, and goes on.
_Avoid_: error, failed check

**Problem**:
A failure of the work, or of the summary dataset. The problems of a run set its outcome.
_Avoid_: warning, error

**Run record**:
What every run has, whatever its macro: its id, the macro, the project, who ran it, when, how long, its "Summary" options, whether its summary dataset was written, its outcome and its problems.
_Avoid_: recap (what a run gives), run metadata, run context

## Datasets

**Dataset of the project**:
A dataset that the project owns. A run scans all of them, and only them.
_Avoid_: local dataset

**Foreign dataset**:
A dataset of another project, shared into this one. No macro handles it.
_Avoid_: shared dataset, imported dataset

**Shared dataset**:
A dataset of the project that it shares with other projects. Clearing it can break them.
_Avoid_: exposed dataset

**External dataset**:
A dataset whose data DSS does not manage, such as a SQL table created outside DSS. It is never cleared.
_Avoid_: unmanaged dataset

**Partitioned dataset**:
A dataset whose data is split into partitions. Clearing it clears every partition.

**Dataset with no recipe**:
A dataset that no recipe of the Flow builds: once cleared, nothing can rebuild its data.
_Avoid_: source dataset, input dataset

**Untagged dataset**:
A dataset with no tag.

**Summary dataset**:
The dataset of the project that a run saves the rows of its recap in, when its form asks for it. The "Summary" section of the form holds its options. It is never cleared.
_Avoid_: summary alone, recap dataset, report dataset

## Clearing

**Clear**:
Delete the data of a dataset, every partition included, and keep its definition, schema and settings.
_Avoid_: purge, clean up, empty, truncate, drop, delete

**Tag rules**:
The part of a form that says which datasets a macro takes and which it leaves: "Include", the included tags and the excluded tags, each list with its match.
_Avoid_: tag selection, filter, criteria

**Include**:
The choice of the tag rules that says which datasets are selected: the datasets with the included tags, or all datasets.
_Avoid_: scope

**Selected dataset**:
A dataset that "Include" takes: a dataset with the included tags, or every dataset with "All datasets". An excluded dataset is selected too.
_Avoid_: matched dataset, target

**Protection**:
A reason that keeps a selected dataset from being cleared. The protections apply in a fixed order, and the first one wins: the excluded tags (the dataset is excluded), then the summary dataset, an external dataset, or an option (the dataset is skipped).
_Avoid_: rule

**Excluded dataset**:
A selected dataset that matches the excluded tags. It is never cleared.

**Dataset to clear**:
A selected dataset that no protection keeps. A simulation marks it "Cleared (Simulate)". A real run clears it, fails to, or stops before it.
_Avoid_: candidate, target

**Skipped dataset**:
A selected dataset, not excluded, that the run did not try to clear. Either a protection kept it (it is the summary dataset, it is external, or an option keeps it), or it is not tried. Its reason says which.
_Avoid_: ignored dataset

**Not tried**:
The reason of a skipped dataset that a stopped run never reached. Without the stop, it would have been cleared.
_Avoid_: pending, protected

**Risk**:
What can break when a dataset to clear is cleared: it is shared, partitioned, or has no recipe.
_Avoid_: warning

**Status**:
What a recap says about one of its rows, such as Cleared, Failed, Skipped or Excluded for a dataset, or Used and Unknown for a tag.
_Avoid_: outcome, state

## Tags

**List of tags**:
The included tags or the excluded tags of a form, in two fields: "Included Tags" or "Excluded Tags", and its match. In the Clear Datasets by Tags macro, the tags are typed one by one. In its variant, the Clear Datasets by Tags (CSV) macro, they are given as a tag text. A tag given twice counts once.
_Avoid_: list, for one of its fields

**Form tag**:
A tag typed in a list of tags of a form, one by one or in a tag text.
_Avoid_: filter, selector

**Tag text**:
The text field of a list of tags in the Clear Datasets by Tags (CSV) macro, where tags are separated by commas or line breaks, to paste many at once.
_Avoid_: CSV field, pasted tags

**Match**:
How a list of tags matches a dataset: "Any" (the dataset has at least one of them) or "All" (it has every one).

**Tag category**:
A category of tags, with its values, that a DSS administrator defines, such as `Stage` with `Raw` and `Output`.
_Avoid_: category tag

**Category tag**:
A tag written `<category>:<value>`, such as `Stage:Raw`.
_Avoid_: tag category

**Unknown tag**:
A category tag whose category or value is not in the tag categories of DSS. Often a typo.
_Avoid_: invalid tag

**Project tag list**:
The tags of a project, on any of its objects: datasets, but also recipes or notebooks.

**Unused tag**:
A tag of the project tag list that no dataset has. It can still be on a recipe.
_Avoid_: tag on no dataset

**Form tag on no dataset**:
A form tag that no dataset of the project has. It selects nothing, or excludes nothing.
_Avoid_: unused tag

## Recap

**Recap**:
What a run gives: an HTML page, the HTML recap, with the same content as data, the JSON recap.
_Avoid_: report, summary, result

**Banner**:
A coloured block of a recap that shows a notice, a blocker or a problem. The banners of its problems are how a recap shows a WARNING outcome: no banner shows the outcome itself. It is only how the recap shows them, not a concept of its own.
_Avoid_: alert, message

**Figure**:
A number at the top of a recap, such as Cleared, Skipped or Duration. A click on a figure with a status shows only the rows of that status. The code calls it a metric.
_Avoid_: metric, tile, status button

**Settings of a run**:
The tags, the tag categories and the options of the form of a run, as its recap shows them: folded into one line that names only the options changed from their defaults. Not the plugin settings, which a DSS administrator sets.
_Avoid_: configuration

**View**:
One of the two tables of a recap that has two, such as "Selected datasets" and "Tags" in the recap of the Clear Datasets by Tags macro. A switch above them shows one at a time. The code calls the second one the second table.

## Releases

**Version**:
The number of a release of the plugin: `X.Y.Z`, or `X.Y.Z-beta` for a pre-release.
_Avoid_: release number, build number

**Pre-release**:
A version with `-beta`. It comes before the same version without it: `1.0.2-beta`, then `1.0.2`. A pre-release is a release too.
_Avoid_: beta release, preview, release candidate

**Release**:
A version published on GitHub: its tag, its plugin zip and its notes.
_Avoid_: deployment, publication

**Plugin zip**:
The zip of the plugin that DSS installs, named after its version.
_Avoid_: package, build, artifact

**Stable branch**:
The branch `stable`: the files of the plugin zip of the last release that is not a pre-release, one commit per version. DSS installs the plugin from it, from Git.
_Avoid_: release branch (the branch of a release pull request), distribution branch

**Notes**:
What changed in a version: its section of the CHANGELOG, which its release shows. Its sections for users come first, and `For developers`, the changes that users cannot notice, last.
_Avoid_: changelog (the whole file), release description

**Notes of the next release**:
The `## Unreleased` section of the CHANGELOG: the notes that the next version will publish.
_Avoid_: unreleased notes, draft notes

**Release pull request**:
The pull request of the branch `release/<version>`, which sets the version and dates its notes. Merging it publishes the release.
_Avoid_: version bump

**Release review**:
The review of everything the next release will ship since the tag of the last release, with the notes of the next release as its spec. It runs only when the release contains several pull requests that change the plugin.
_Avoid_: pre-release review (a pre-release is a version)

**Abandoned version**:
A version whose tag exists but whose release was never published. The next version takes its changes.
_Avoid_: skipped version (a skipped dataset is another thing), failed release, broken version

**Test DSS**:
A DSS 13 that only tests the plugin, never a production DSS. The integration tests and the refresh of the screenshots run on it.
_Avoid_: dev DSS, sandbox
