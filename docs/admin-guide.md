# Admin guide

What you need to decide whether to install the plugin, then to install it, update it and set it up.

## Before you install

**The main risk is lost data.** Anyone who can write in a project can clear its datasets with this plugin, and nothing can undo it. By default this includes datasets shared with other projects, which can break them. Two things limit the risk: the macro only simulates until someone unchecks "Simulate", and nobody can clear a dataset they could not clear by hand.

The two macros that clear data, Clear Datasets by Tags and Clear Datasets by Tags (CSV):

- **never delete a dataset:** only its data goes, and its schema and settings stay;
- **never clear an external dataset,** whose data DSS does not manage, or the dataset that the run writes its recap to;
- **skip partitioned datasets and datasets with no recipe,** unless someone checks the option that clears them.

## Rights

The macros run with the rights of the user who runs them. They give no extra rights.

| Macro | Who can run it | What it changes |
|---|---|---|
| Clear Datasets by Tags, and Clear Datasets by Tags (CSV) | Users with the permission "Write project content" | The data of the datasets to clear, which can be all the datasets of the project. |
| Report Dataset Tags | Users with the permission "Read project content" | Nothing. |

A user who can write in the project can also make each macro write its recap to a dataset.

Two checks need more rights. Without them, the recap says what was not checked:

- **Which datasets are shared:** only a project administrator can see it. For other users, the macro clears the shared datasets without naming them. If they uncheck "Clear shared datasets", the macro clears nothing at all.
- **The typos in category tags,** which Report Dataset Tags finds: only a DSS administrator can read the tag categories.

These rights were tested on DSS 13.4.4, with a DSS administrator, an editor and a reader: see [verification](verification.md#check-on-dss-13). The calls that the macros make to DSS are in [architecture](architecture.md#the-dss-api-calls).

## Install

DSS 13, tested on 13.4.4. Newer versions are not tested. The plugin needs nothing else: no code environment, no extra package.

You must be a DSS administrator.

1. Download `dss-plugin-clear-datasets-by-tags-<version>.zip` from the [latest release](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/releases/latest).
2. In DSS, open **Plugins > Add plugin > Upload**, and select the zip. DSS lists the plugin as **Clear Datasets by Tags**, with the id `clear-datasets-by-tags`.
3. Keep the default settings, unless your network blocks the internet or you want to use your own copy of AG Grid, the library that draws the interactive table: see [plugin settings](#plugin-settings).

**Install the zip of a release.** The `main` branch can contain changes that are not released yet.

### Install from Git

If your DSS can reach GitHub, you can also install the plugin from Git. Later, you update it without downloading a zip. If the plugin is already in your DSS, see [Update from Git](#update-from-git) instead.

1. In DSS, open **Plugins > Add plugin > Fetch from Git repository**.
2. In **Repository URL**, enter `https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags.git`. Leave **Development mode** unchecked.
3. In **Checkout**, type `stable`. **Never leave it empty:** DSS would install `main`, which can contain changes that are not released yet.
4. Leave **Path in repository** empty, and click **Clone**.

The [`stable`](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/tree/stable) branch holds the files of the zip of the latest release, and never a pre-release.

## Update

You must be a DSS administrator.

1. Read the [CHANGELOG](../CHANGELOG.md): after an update, a scenario or a script can fail, or give another result. From version 1, read [Update from version 1](../README.md#update-from-version-1) first.
2. Download `dss-plugin-clear-datasets-by-tags-<version>.zip` from the [latest release](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/releases/latest).
3. In DSS, open **Plugins > Installed > Clear Datasets by Tags**, and upload the zip.

**After an update, the form still shows each user the values of their last run.** To get the new defaults, they click **Reset to default**, then enter their tags again.

### Update from Git

1. Read the [CHANGELOG](../CHANGELOG.md) first, as for an update with the zip: a scenario or a script can fail, or give another result.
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

## Plugin settings

The settings are in **Plugins > Installed > Clear Datasets by Tags > Settings**. They apply to all the macros.

AG Grid is the library that draws the interactive table. To use your own copy, change the URL and the hash together. To block internet access, empty the URL: downloaded recaps then show a simple table. If a value is not valid, you get the simple table too, and a WARNING in the run log.

**In DSS, a recap loads nothing from the internet:** it uses the AG Grid of DSS. Only a recap that someone downloads, then opens outside DSS, loads AG Grid from the URL. It sends no project data.

| Setting | Default | What to enter |
|---|---|---|
| AG Grid URL | AG Grid Community 29.2.0 on cdn.jsdelivr.net | The URL of the file, which starts with `http://` or `https://`. Empty: nothing is loaded. |
| AG Grid integrity hash | The hash of that file | The hash of the file, which starts with `sha256-`, `sha384-` or `sha512-`. The browser loads the file only if it has this hash. Empty: the browser does not check the file. |

To use your own copy:

1. Download the file of the default URL, and put it on a web server that your users can reach.
2. Make this server send the header `Access-Control-Allow-Origin: *` with the file. Without it, the browser refuses the file when there is a hash.
3. Enter the URL and the hash of your copy. For the file of step 1, the hash is the default one: leave it as it is.
4. Run a macro, download its recap, and open it. If the table has no search box, the browser did not load your copy.

## Find out who cleared what

Each run writes its whole recap in its log, on the line that starts with `RECAP_JSON`: who ran it, when, and what happened to each dataset. A run that is refused has no such line, and clears nothing. Only its message says why.

To keep a history, users can check "Write to a dataset" and keep "Append mode" checked: each run then adds its rows to a dataset of the project. See [automation](macros/clear-datasets-by-tags/automation.md#summary-dataset).
