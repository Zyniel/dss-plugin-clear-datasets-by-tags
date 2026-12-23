# Dataiku Plugin - Clear Datasets by Tags

[![CI](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/actions/workflows/ci.yml/badge.svg)](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Zyniel/dss-plugin-clear-datasets-by-tags?include_prereleases&label=release)](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
![DSS 13+](https://img.shields.io/badge/DSS-13%2B-blue)

**Clear Datasets by Tags** is a plugin for Dataiku DSS. It clears the data of many datasets in one run: you choose them by their tags. It also shows how the datasets of a project use tags.

**You cannot undo a clear.** So the macros that clear data start with **Simulate** checked: they only show what they would do.

> Community plugin: not affiliated with, supported or endorsed by Dataiku. For questions and bugs, open an [issue](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/issues).

## The macros

They are in the **Project maintenance** section of the **Macros** page of a project.

### Clear Datasets by Tags

Choose one or more tags, and the macro clears the data of the datasets that have them. For example, tag your working datasets `temporary`, then clear them in one run. Datasets with a tag you exclude, such as `keep`, are left alone. Only the data goes: schemas and settings stay. While **Simulate** is checked, the macro only shows what it would do.

Learn more: [user guide](docs/macros/clear-datasets-by-tags/user-guide.md), [automation](docs/macros/clear-datasets-by-tags/automation.md).

![The recap of a simulation in DSS, under the top of the form of the macro: 4 datasets would be cleared, 3 are skipped and 1 is excluded](docs/images/clear-datasets-by-tags/recap.png)

The recap of a simulation. 4 datasets would be cleared, and 1 of them is shared with another project. 3 are skipped: one is external, one is partitioned, and one has no recipe. 1 is excluded.

<details>
<summary>The form</summary>

<img src="docs/images/clear-datasets-by-tags/form.png" width="600" alt="The form of the Clear Datasets by Tags macro: at the top, how to write the tags, then How the macro chooses, folded; included tag temporary, excluded tag keep, Simulate checked">

The included tag `temporary`, the excluded tag `keep`, and **Simulate** checked.

</details>

### Clear Datasets by Tags (CSV)

The same macro, for many tags at once: paste the tags as text, with a comma or a new line between them. For example, paste a column of a spreadsheet. The recap is the same.

Learn more: [how to paste tags](docs/macros/clear-datasets-by-tags/user-guide.md#paste-many-tags-at-once-csv), [automation](docs/macros/clear-datasets-by-tags/automation.md).

<details>
<summary>The form</summary>

<img src="docs/images/clear-datasets-by-tags-csv/form.png" width="600" alt="The form of the Clear Datasets by Tags (CSV) macro: at the top, how to write the tags, then How the macro chooses, folded; included tags temporary and Stage:Prepared on two lines, excluded tag keep, Simulate checked">

The included tags `temporary` and `Stage:Prepared`, on two lines, the excluded tag `keep`, and **Simulate** checked. It takes the same datasets as the form of Clear Datasets by Tags.

</details>

### Report Dataset Tags

See how the datasets of a project use tags. For example, find the datasets with no tag, and the tags that no dataset has. When a DSS administrator runs it, the macro also finds the typos in category tags, such as `Stage:Ouput` in place of `Stage:Output`. It changes nothing.

Learn more: [user guide](docs/macros/report-dataset-tags/user-guide.md), [automation](docs/macros/report-dataset-tags/automation.md).

![The recap of the Report Dataset Tags macro in DSS: 2 unknown tags, 1 untagged dataset and 1 unused tag](docs/images/report-dataset-tags/recap.png)

The recap. 2 tags are unknown: `Stage:Ouput`, a typo, and `Owner:Finance`, whose category does not exist. 1 dataset has no tag, and 1 tag of the project is on no dataset.

<details>
<summary>The form</summary>

<img src="docs/images/report-dataset-tags/form.png" width="600" alt="The form of the Report Dataset Tags macro, with its default values">

Its default values.

</details>

## Install

You need DSS 13 or later, and you must be a DSS administrator. The plugin needs no code environment and no extra package.

Follow [Install and update](docs/install.md), step by step: from the zip of the latest release, or from Git. DSS lists the plugin as **Clear Datasets by Tags**, with the id `clear-datasets-by-tags`.

Before you update, read the [CHANGELOG](CHANGELOG.md): **a scenario or a script can fail, or give another result**.

## Quick start

1. In a project, open **Macros**. Under **Project maintenance**, select **Clear Datasets by Tags**.
2. In "Included Tags", type a tag, such as `temporary`, and press Enter. Keep **Simulate** checked, and run the macro.
3. Read the recap: it shows what would be cleared, what is skipped, and why. To clear, uncheck **Simulate**, and run the macro again.

The [user guide](docs/macros/clear-datasets-by-tags/user-guide.md#your-first-run) says more about each step.

## Documentation

To use the macros:

- [Clear Datasets by Tags, and Clear Datasets by Tags (CSV)](docs/macros/clear-datasets-by-tags/user-guide.md)
- [Report Dataset Tags](docs/macros/report-dataset-tags/user-guide.md)

To run them from a scenario or a script:

- [Automate Clear Datasets by Tags, and Clear Datasets by Tags (CSV)](docs/macros/clear-datasets-by-tags/automation.md)
- [Automate Report Dataset Tags](docs/macros/report-dataset-tags/automation.md)

To administer the plugin in DSS:

- [Install and update](docs/install.md)
- [Admin guide](docs/admin-guide.md): risks, rights and settings
- [CHANGELOG](CHANGELOG.md): what each version changes

To work on the code, start with the [development page](docs/dev/development.md): it lists all the other pages.

## Contributing

Bug reports and pull requests are welcome: see [contributing](.github/CONTRIBUTING.md). Report a vulnerability privately, as the [security policy](.github/SECURITY.md) explains.

## License

[MIT](LICENSE)
