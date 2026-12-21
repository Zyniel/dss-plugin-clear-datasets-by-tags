# Dataiku Plugin - Clear Datasets by Tags

[![CI](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/actions/workflows/ci.yml/badge.svg)](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Zyniel/dss-plugin-clear-datasets-by-tags?include_prereleases&label=release)](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/LICENSE)
![DSS 13+](https://img.shields.io/badge/DSS-13%2B-blue)

**Clear Datasets by Tags** is a plugin for Dataiku DSS. It clears the data of many datasets in one run: you choose them by their tags. It also shows how the datasets of a project use tags.

**You cannot undo a clear.** So the macros that clear data start with **Simulate** checked: they only show what they would do.

> Community plugin: not affiliated with, supported or endorsed by Dataiku. For questions and bugs, open an [issue](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/issues).

## The macros

They are in the **Project maintenance** section of the **Macros** page of a project.

### Clear Datasets by Tags

Choose one or more tags, and the macro clears the data of the datasets that have them. For example, tag your working datasets `temporary`, then clear them in one run. Datasets with a tag you exclude, such as `keep`, are left alone. Only the data goes: schemas and settings stay. While **Simulate** is checked, the macro only shows what it would do.

Learn more: [user guide](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/clear-datasets-by-tags/user-guide.md), [automation](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/clear-datasets-by-tags/automation.md).

![The recap of a simulation in DSS, under the top of the form of the macro: 4 datasets would be cleared, 3 are skipped and 1 is excluded](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/raw/2.1.5/docs/images/clear-datasets-by-tags/recap.png)

The recap of a simulation. 4 datasets would be cleared, and 1 of them is shared with another project. 3 are skipped: one is external, one is partitioned, and one has no recipe. 1 is excluded.

<details>
<summary>The form</summary>

<img src="https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/raw/2.1.5/docs/images/clear-datasets-by-tags/form.png" width="600" alt="The form of the Clear Datasets by Tags macro: at the top, how to write the tags, then How the macro chooses, folded; included tag temporary, excluded tag keep, Simulate checked">

The included tag `temporary`, the excluded tag `keep`, and **Simulate** checked.

</details>

### Clear Datasets by Tags (CSV)

The same macro, for many tags at once: paste the tags as text, with a comma or a new line between them. For example, paste a column of a spreadsheet. The recap is the same.

Learn more: [how to paste tags](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/clear-datasets-by-tags/user-guide.md#paste-many-tags-at-once-csv), [automation](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/clear-datasets-by-tags/automation.md).

<details>
<summary>The form</summary>

<img src="https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/raw/2.1.5/docs/images/clear-datasets-by-tags-csv/form.png" width="600" alt="The form of the Clear Datasets by Tags (CSV) macro: at the top, how to write the tags, then How the macro chooses, folded; included tags temporary and Stage:Prepared on two lines, excluded tag keep, Simulate checked">

The included tags `temporary` and `Stage:Prepared`, on two lines, the excluded tag `keep`, and **Simulate** checked. It takes the same datasets as the form of Clear Datasets by Tags.

</details>

### Report Dataset Tags

See how the datasets of a project use tags. For example, find the datasets with no tag, and the tags that no dataset has. When a DSS administrator runs it, the macro also finds the typos in category tags, such as `Stage:Ouput` in place of `Stage:Output`. It changes nothing.

Learn more: [user guide](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/report-dataset-tags/user-guide.md), [automation](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/report-dataset-tags/automation.md).

![The recap of the Report Dataset Tags macro in DSS: 2 unknown tags, 1 untagged dataset and 1 unused tag](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/raw/2.1.5/docs/images/report-dataset-tags/recap.png)

The recap. 2 tags are unknown: `Stage:Ouput`, a typo, and `Owner:Finance`, whose category does not exist. 1 dataset has no tag, and 1 tag of the project is on no dataset.

<details>
<summary>The form</summary>

<img src="https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/raw/2.1.5/docs/images/report-dataset-tags/form.png" width="600" alt="The form of the Report Dataset Tags macro, with its default values">

Its default values.

</details>

## Install

DSS 13 or later. The plugin needs nothing else: no code environment, no extra package.

You must be a DSS administrator.

1. Download `dss-plugin-clear-datasets-by-tags-<version>.zip` from the [latest release](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/releases/latest).
2. In DSS, open **Plugins > Add plugin > Upload**, and select the zip. DSS lists the plugin as **Clear Datasets by Tags**, with the id `clear-datasets-by-tags`.
3. Keep the default settings, unless your network blocks the internet or you want to use your own copy of AG Grid, the library that draws the interactive table: see [plugin settings](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/admin-guide.md#plugin-settings).

**Install the zip of a release.** The `main` branch can contain changes that are not released yet.

### Install from Git

If your DSS can reach GitHub, you can also install the plugin from Git. Later, you update it without downloading a zip. If the plugin is already in your DSS, see [Update from Git](#update-from-git) instead.

1. In DSS, open **Plugins > Add plugin > Fetch from Git repository**.
2. In **Repository URL**, enter `https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags.git`. Leave **Development mode** unchecked.
3. In **Checkout**, type `stable`. **Never leave it empty:** DSS would install `main`, which can contain changes that are not released yet.
4. Leave **Path in repository** empty, and click **Clone**.

The [`stable`](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/tree/stable) branch holds the files of the zip of the latest release, and never a pre-release.

## Quick start

1. In a project, open **Macros**. Under **Project maintenance**, select **Clear Datasets by Tags**.
2. In "Included Tags", type a tag, such as `temporary`, and press Enter. Keep **Simulate** checked, and run the macro.
3. Read the recap: it shows what would be cleared, what is skipped, and why. To clear, uncheck **Simulate**, and run the macro again.

The [user guide](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/clear-datasets-by-tags/user-guide.md#your-first-run) says more about each step.

## Update

You must be a DSS administrator.

1. Read the [CHANGELOG](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/CHANGELOG.md): after an update, a scenario or a script can fail, or give another result. From version 1, read [Update from version 1](#update-from-version-1) first.
2. Download `dss-plugin-clear-datasets-by-tags-<version>.zip` from the [latest release](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/releases/latest).
3. In DSS, open **Plugins > Installed > Clear Datasets by Tags**, and upload the zip.

### Update from Git

1. Read the [CHANGELOG](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/CHANGELOG.md) first, as for an update with the zip: a scenario or a script can fail, or give another result.
2. In DSS, open **Plugins > Installed**, and click **Update from repository** next to the plugin.
3. Check that **Checkout** says `stable`, and click **Confirm Update**.

**If you installed the plugin from the zip,** DSS does not show **Update from repository**, and refuses to install from Git a plugin that is already there. To change to Git and keep the plugin settings, run this once in a Python notebook of DSS, as a DSS administrator:

```python
import dataiku

plugin = dataiku.api_client().get_plugin("clear-datasets-by-tags")
plugin.update_from_git(
    "https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags.git", checkout="stable"
).wait_for_result()
```

**If you upload a zip after an install from Git,** DSS still shows **Update from repository**, with the last **Checkout** you used. Do not click it, unless you want to go back to Git.

### Go back to an older version

Upload the zip of that version: each [release](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/releases) has its own.

From Git, open the [commits of `stable`](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/commits/stable), each named after its version, and copy the hash of the one you want. Then update from Git, with this hash in **Checkout**. DSS stays on this version until you type `stable` again.

## Update from version 1

**A scenario step or a script that worked with version 1 can fail after the update.** The "Included Cat. Tags" and "Excluded Cat. Tags" lists are gone. You now type a category tag in "Included Tags" or "Excluded Tags", such as `Stage:Raw`: see [category tags](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/clear-datasets-by-tags/user-guide.md#category-tags).

Before you update, in each scenario step and each script that runs Clear Datasets by Tags:

1. Move the tags of "Included Cat. Tags" to "Included Tags", and those of "Excluded Cat. Tags" to "Excluded Tags". In a script, move them from `included_category_tags` to `included_tags`, and from `excluded_category_tags` to `excluded_tags`.
2. Make sure that the two "Cat. Tags" lists are empty.
3. Read "Before you update" in the [CHANGELOG](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/CHANGELOG.md), in each version after yours.

If you miss one, the step or the script fails after the update, and clears nothing. In a scenario, delete the step and add it again: saving it keeps the old value.

## Documentation

| Page | What you find in it |
|---|---|
| [User guide: Clear Datasets by Tags, and Clear Datasets by Tags (CSV)](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/clear-datasets-by-tags/user-guide.md) | A first run, how to choose the datasets, the options, why a dataset was skipped, and what to do when something goes wrong. |
| [User guide: Report Dataset Tags](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/report-dataset-tags/user-guide.md) | A first run, the options, and which tags to correct. |
| [Automation: Clear Datasets by Tags, and Clear Datasets by Tags (CSV)](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/clear-datasets-by-tags/automation.md) | How to run these macros from a scenario or a script, and read their results as data. |
| [Automation: Report Dataset Tags](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/macros/report-dataset-tags/automation.md) | The same, for this macro. |
| [Admin guide](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/admin-guide.md) | For DSS administrators: the main risk, who can run each macro, how to install and update the plugin, and its settings. |
| [CHANGELOG](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/CHANGELOG.md) | What changes in each version, and what to do before you update. |

To work on the code, start with the [development page](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/docs/development.md): it lists all the other pages.

## Contributing

Bug reports and pull requests are welcome: see [contributing](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/.github/CONTRIBUTING.md). Report a vulnerability privately, as the [security policy](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/.github/SECURITY.md) explains.

## License

[MIT](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.5/LICENSE)
