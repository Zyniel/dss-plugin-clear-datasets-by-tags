# Dataiku Plugin - Clear Datasets by Tags

[![CI](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/actions/workflows/ci.yml/badge.svg)](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Zyniel/dss-plugin-clear-datasets-by-tags?include_prereleases&label=release)](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
![DSS 13+](https://img.shields.io/badge/DSS-13%2B-blue)

**Clear Datasets by Tags** is a plugin for Dataiku DSS. It clears the data of many datasets in one run: you choose them by their tags. It also shows how the datasets of a project use tags.

**You cannot undo a clear.** So the macros that clear data start with **Simulate** checked: they only show what they would do.

> This is a community plugin, not a Dataiku product: Dataiku does not make, support or endorse it. See [Support](#support).

## When to use it

DSS already has a macro that finds datasets by tag, and deletes them. This plugin clears their data, and keeps the datasets, with their schemas and their settings. Use it to:

- empty your working datasets all at once, by hand or each night from a scenario, then build them again from the Flow;
- see how a project uses its tags, and correct them.

To delete the datasets themselves, use [the macro of DSS](https://doc.dataiku.com/dss/latest/operations/macros.html).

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

A DSS administrator installs the plugin, on DSS 13 or later, from the zip of a release or from Git: follow [Install and update](docs/install.md), step by step. The plugin is not in the store of DSS.

DSS lists the plugin as **Clear Datasets by Tags**, with the id `clear-datasets-by-tags`.

## Quick start

1. In a project, open **Macros**. Under **Project maintenance**, select **Clear Datasets by Tags**.
2. In "Included Tags", type a tag, such as `temporary`, and press Enter. Keep **Simulate** checked, and run the macro.
3. Read the recap: it shows what would be cleared, what is skipped, and why. To clear, uncheck **Simulate**, and run the macro again.

The [user guide](docs/macros/clear-datasets-by-tags/user-guide.md#your-first-run) says more about each step.

## Limits

- A macro works on one project: the one where you run it.
- The macros that clear data never clear an external dataset, such as a SQL table created outside DSS.
- They skip a partitioned dataset and a dataset with no recipe, unless you check the option that clears them. They clear a partitioned dataset whole, not some of its partitions.
- **They clear the datasets shared with other projects,** unless you uncheck the option.

The user guide says [why a dataset was skipped](docs/macros/clear-datasets-by-tags/user-guide.md#why-was-a-dataset-skipped) and [what you can lose with each option](docs/macros/clear-datasets-by-tags/user-guide.md#the-options).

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
- [CHANGELOG](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/main/CHANGELOG.md): what each version changes

To work on the code, start with the [development page](docs/dev/development.md): it lists all the other pages.

## Support

The support of Dataiku cannot help with this plugin. For a question, a bug or an idea, open an [issue](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/issues) here. **Issues are public:** remove the names and the data you do not want to share. Only the latest release gets fixes.

Report a vulnerability privately, as the [security policy](.github/SECURITY.md) explains.

## Contributing

Pull requests are welcome: see [contributing](.github/CONTRIBUTING.md).

## License

[MIT](LICENSE). The plugin comes with no warranty.

The interactive tables use AG Grid Community, which has its own MIT license. The plugin does not contain it: DSS has it, and a recap that you download loads it from the internet, unless an administrator [changes this](docs/admin-guide.md#plugin-settings).

Dataiku and DSS are names of Dataiku, used here only to say what the plugin works with.
