# Install and update

How to install the plugin on DSS, update it, go back to an older version, or uninstall it.

- [Before you start](#before-you-start)
- [Install](#install): [from the zip](#install-from-the-zip) or [from Git](#install-from-git)
- [Update](#update): [with the zip](#update-with-the-zip) or [from Git](#update-from-git)
- [Go back to an older version](#go-back-to-an-older-version)
- [Change from the zip to Git](#change-from-the-zip-to-git)
- [Update from version 1](#update-from-version-1)
- [Uninstall](#uninstall)

## Before you start

You need:

- DSS 13 or later.
- An account of DSS administrator.

The plugin needs no code environment and no extra package. The [admin guide](admin-guide.md) gives its risks and the rights that its macros need.

## Install

There are two ways:

| Way | Choose it if | To update later |
|---|---|---|
| [From the zip](#install-from-the-zip) | DSS cannot reach GitHub, or you are not sure | Download the new zip, and upload it. |
| [From Git](#install-from-git) | DSS can reach GitHub | Click a button in DSS. |

### Install from the zip

1. Open the [latest release](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/releases/latest) on GitHub.
2. Under **Assets**, download `dss-plugin-clear-datasets-by-tags-<version>.zip`. Do not take **Source code (zip)**, or a zip of the `main` branch: they are not the plugin zip, and `main` can contain changes that are not released yet.
3. In DSS, open the applications menu, and choose **Plugins**.
4. Select **Add plugin > Upload**.
5. Click **Choose file**, and select the zip.
6. Click **Upload**.
7. If DSS asks for a restart, follow its instructions.

Then [check the plugin](#check-the-plugin).

### Install from Git

If the plugin is already in your DSS, see [Update from Git](#update-from-git) instead, or [Change from the zip to Git](#change-from-the-zip-to-git) if you installed the zip.

1. In DSS, open the applications menu, and choose **Plugins**.
2. Select **Add plugin > Fetch from Git repository**.
3. In **Repository URL**, enter `https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags.git`.
4. Leave **Development mode** unchecked.
5. In **Checkout**, type `stable`. **Never leave it empty:** DSS would install `main`, which can contain changes that are not released yet.
6. Leave **Path in repository** empty.
7. Click **Clone**.

Then [check the plugin](#check-the-plugin).

The [`stable`](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/tree/stable) branch holds the files of the zip of the latest release, and never a pre-release.

### Check the plugin

1. In **Plugins > Installed**, click **Clear Datasets by Tags**.
2. In the **Summary** tab, check the version.
3. In a project, open **Macros**. The section **Project maintenance** has the macros of the plugin.

Keep the default settings, unless your network blocks the internet or you want to use your own copy of the library that draws the tables: see [plugin settings](admin-guide.md#plugin-settings).

## Update

**After an update, a scenario or a script can fail, or give another result.** So before each update:

1. In **Plugins > Installed > Clear Datasets by Tags**, open the **Usages** tab: it lists the projects that use the plugin. It may not show the scenarios that run a macro.
2. Note the scenarios and the scripts that run a macro. **Turn off the triggers of those that clear data,** so that none runs before you check it.
3. Read the [CHANGELOG](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/main/CHANGELOG.md), in each version after yours.
4. If you have version 1, follow [Update from version 1](#update-from-version-1).

### Update with the zip

1. Open the [latest release](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/releases/latest) on GitHub.
2. Under **Assets**, download `dss-plugin-clear-datasets-by-tags-<version>.zip`.
3. In DSS, open the applications menu, and choose **Plugins**.
4. Select **Add plugin > Upload**.
5. Click **Choose file**, and select the zip.
6. Check the option that says that this is an update of a plugin you already have.
7. Click **Upload**.
8. If DSS asks for a restart, follow its instructions.

Then [finish the update](#finish-the-update).

### Update from Git

Only for a plugin that you installed from Git. Otherwise, see [Change from the zip to Git](#change-from-the-zip-to-git).

1. In DSS, open **Plugins > Installed**.
2. Next to **Clear Datasets by Tags**, click **Update from repository**.
3. Make sure that **Checkout** says `stable`.
4. Click **Confirm Update**.

Then [finish the update](#finish-the-update).

### Finish the update

1. [Check the plugin](#check-the-plugin): it has the new version.
2. In each scenario step and each script that clears data, check **Simulate**: in a script, set `simulate` to `True`.
3. Run it, and read the recap: it shows what a real run would clear.
4. If the recap is right, uncheck **Simulate**, or set `simulate` back to `False`, and turn the triggers on again.
5. Tell the users of the macros to click **Reset to default** in the form, then to enter their tags again. Until then, the form shows the values of their last run, not the new defaults.

## Go back to an older version

First, do the steps to follow before each [update](#update): an older version can also make a scenario or a script fail, or give another result.

If you use the zip:

1. Open the [releases](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/releases) on GitHub, and find the version you want.
2. Follow [Update with the zip](#update-with-the-zip) from step 2, with the zip of this version.

If you installed the plugin from Git:

1. Open the [commits of `stable`](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/commits/stable). Each one has the name of a version.
2. Copy the hash of the version you want.
3. Follow [Update from Git](#update-from-git), but enter this hash in **Checkout**.

DSS then stays on this version. To get the updates again, update from Git with `stable` in **Checkout**.

## Change from the zip to Git

For a plugin installed from the zip, DSS does not show **Update from repository**, and refuses to install the plugin again from Git. A script makes the change, and keeps the plugin settings:

1. Do the steps to follow before each [update](#update): the script installs the latest release.
2. As a DSS administrator, create a Python notebook in any project.
3. Paste this code, and run it once:

   ```python
   import dataiku

   plugin = dataiku.api_client().get_plugin("clear-datasets-by-tags")
   plugin.update_from_git(
       "https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags.git", checkout="stable"
   ).wait_for_result()
   ```

4. [Finish the update](#finish-the-update).

To change from Git to the zip, follow [Update with the zip](#update-with-the-zip). DSS still shows **Update from repository** after it: do not click it, unless you want to go back to Git.

## Update from version 1

**A scenario step or a script that worked with version 1 can fail after the update.** The "Included Cat. Tags" and "Excluded Cat. Tags" lists are gone: you now type a category tag, such as `Stage:Raw`, in "Included Tags" or "Excluded Tags". See [category tags](macros/clear-datasets-by-tags/user-guide.md#category-tags).

Do this before the update. If you miss a scenario step or a script, it fails after the update, and clears nothing.

In each scenario step that runs Clear Datasets by Tags:

1. Move the tags of "Included Cat. Tags" to "Included Tags".
2. Move the tags of "Excluded Cat. Tags" to "Excluded Tags".
3. Make sure that the two "Cat. Tags" lists are empty, and save the scenario.

In each script that runs it:

1. Move the tags of `included_category_tags` to `included_tags`.
2. Move the tags of `excluded_category_tags` to `excluded_tags`.
3. Remove the two old parameters.

Then go on with the [update](#update).

If a scenario step fails after the update because you missed it, delete the step and add it again: saving it keeps the old value.

## Uninstall

DSS has no button to uninstall a plugin: someone with access to the server of DSS deletes its folder.

1. In **Plugins > Installed > Clear Datasets by Tags**, open the **Usages** tab, and make sure that no project uses the plugin any more.
2. Look in your scenarios and your scripts too: the tab may not show them.
3. Follow [the steps of Dataiku](https://doc.dataiku.com/dss/latest/plugins/installed.html). The folder of this plugin has the name of its id, `clear-datasets-by-tags`.
