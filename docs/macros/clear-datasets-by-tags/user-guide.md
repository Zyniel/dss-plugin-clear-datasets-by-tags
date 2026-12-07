# Clear Datasets by Tags: user guide

The macro clears the data of the datasets of a project that match its tag rules: the datasets with the included tags, or all of them, minus the ones with the excluded tags. The definitions, schemas and settings of the datasets stay: only the data is cleared.

Its variant, **Clear Datasets by Tags (CSV)**, does the same work, with the same form and the same recap, but you paste or type its tags as text: see [Tag text](#tag-text).

You cannot undo a clear, and anything that uses a cleared dataset can break until it is rebuilt. The macro only simulates while "Simulate" is checked.

In DSS, the top of the form sums up how to write the tags and, folded under "How the macro chooses", how the macro chooses the datasets, with a link to this guide.

## Who can run it

The macro and its variant are in **Macros > Project maintenance** of each project, for users who can write in the project ("Write project content"). It acts with the rights of the user: it never clears a dataset that the user could not clear by hand.

Only project administrators can read which datasets are shared with other projects. See [Checks before clearing](#checks-before-clearing).

## Select the datasets

The tag rules of the form say which datasets the macro takes, and which it leaves:

1. **Include:** "Datasets with the included tags" (default) selects the datasets with the included tags. "All datasets" selects every dataset of the project.
2. **Excluded tags:** among the selected datasets, the ones with these tags are excluded, and never cleared.

| Include | Included tags | Excluded tags | Result |
|---|---|---|---|
| Datasets with the included tags | None | Any | Refused: `Give at least one included tag, or choose "All datasets" in "Include".` |
| Datasets with the included tags | One or more | None | Clears the datasets with the included tags. |
| Datasets with the included tags | One or more | One or more | Clears the datasets with the included tags, except the excluded ones. |
| All datasets | Ignored | None | Clears every dataset of the project. |
| All datasets | Ignored | One or more | Clears every dataset of the project, except the excluded ones. |

In every case, the [options](#the-options) and the [datasets that are never cleared](#datasets-that-are-never-cleared) still apply, and "Simulate" only shows what would be cleared.

With "All datasets", the form hides the included tags but keeps their values: the run ignores them, and a grey notice names them. A broken included tag text is still refused. To remove the notice, choose "Datasets with the included tags", empty "Included Tags", then choose "All datasets" again.

Each list of tags has two fields:

| Field | Content |
|---|---|
| Included Tags / Excluded Tags | The tags. In Clear Datasets by Tags, typed one by one, for example `temporary`: press Enter after each one. In Clear Datasets by Tags (CSV), pasted or typed at once, separated by commas or line breaks, for example `temporary, Stage:Raw`: see [Tag text](#tag-text). A tag given twice counts once. A category tag is written `<category>:<value>`, for example `Stage:Raw`: see [Category tags](#category-tags). |
| Included tags match / Excluded tags match | "Any": a dataset matches if it has at least one tag of the list. "All": only if it has every tag of the list. |

Rules:

- **Exact match**, upper and lower case included: `Temporary` does not match `temporary`.
- **A tag in both lists** is excluded, and a notice names it. Check the two lists.
- **A tag on no dataset** selects nothing, or excludes nothing. It does not stop the run, and a notice names it: with a typo in an excluded tag, the datasets it should protect are cleared.

## Tag text

In Clear Datasets by Tags (CSV), "Included Tags" and "Excluded Tags" are tag texts: text fields that take many tags at once, such as a column pasted from a spreadsheet. The Tags view of the recap lists each of their tags with how many datasets have it, as it lists the tags typed one by one. Their rules follow CSV:

- Commas separate the tags, and so do line breaks: a pasted column gives one tag per line.
- A tag that holds a comma goes between double quotes, such as `"a,b"`. Inside quotes, `""` is one quote.
- Outside quotes, the spaces around a tag are trimmed, as for a tag typed one by one. Inside quotes, nothing is trimmed.
- Semicolons do not separate: `a;b` is one tag. Nor do tabs: a tab is refused, see below.
- A category tag is written `<category>:<value>`, as when typed one by one: see [Category tags](#category-tags).

| Tag text | Tags read |
|---|---|
| `a, b ,c` | `a`, `b`, `c` |
| `a` and `b` on two lines | `a`, `b` |
| `a,,b,` | `a`, `b`: empty tags are dropped |
| `a, "b,c", d` | `a`, `b,c`, `d` |
| `"say ""hi"""` | `say "hi"` |
| `" padded "` | `padded`, with a space before and after it |
| `ab"c` | `ab"c`: a quote inside a tag is text |
| `a;b` | `a;b` |
| `“a,b”` | `“a`, `b”`: curly quotes are not quotes |

A tag text is refused, like a form that is not valid, and nothing changes, in a simulation and in a real run:

| Refused when | Example | Message |
|---|---|---|
| A quote is not closed. | `a, "keep, temp` | `"Excluded Tags": the quote of tag 2 is not closed.` |
| Text follows a closing quote. | `"a"b` | `"Excluded Tags": tag 1 has text after its closing quote.` |
| A tag holds an invisible character, even at its end or after its closing quote: a tab, a line break inside quotes, or another one, such as a zero-width space. | `keep` and `temp` separated by a tab, as in a pasted spreadsheet row | `"Excluded Tags": tag 1 holds a tab (U+0009).` |

The message names the field, and the tag by its place, counted from 1 without the empty ones. A broken quote or a pasted row would give one form tag on no dataset, so the excluded tags would protect nothing, and the notice would name a tag that looks right. With "All datasets", a broken "Included Tags" is refused too, though the form hides it.

A scenario or an API call can send tags to the fields of the other macro. Each macro refuses them, and nothing changes: ignoring them would clear the datasets that their excluded tags protect. The message names the macro that reads the field, such as `excluded_tags_text is a field of "Clear Datasets by Tags (CSV)". Run that macro, or move its tags into "Excluded Tags".` An empty value passes.

## Category tags

A DSS administrator can define tag categories, such as `Stage` with the values `Raw` and `Output`, in **Administration > Settings > Global tag categories**: see [the Dataiku docs on tags](https://doc.dataiku.com/dss/13/collaboration/tags.html). DSS shows a tag of a category with the category first, then its value. It stores it as one text, `<category>:<value>`, such as `Stage:Raw`: type it this way in "Included Tags" or "Excluded Tags", in both macros.

DSS stores any text as a tag, exactly as it is given, and the macro compares the tags exactly. So these are other tags than `Stage:Raw`, which a dataset with `Stage:Raw` does not have:

- `Stage: Raw`, with a space after the colon;
- `stage:Raw` or `Stage:raw`: upper and lower case count;
- `Stage` or `Raw` alone.

A typo in a form tag shows in a simulation: a yellow notice names each form tag on no dataset. Simulate before a real run, mainly to check the excluded tags, since a typo in one protects nothing. To find the category tags on the datasets of a project whose category or value DSS does not know, such as `Stage:Ouput`, run the [Report Dataset Tags](../report-dataset-tags/user-guide.md) macro as a DSS administrator: it shows them as unknown tags.

## The options

| Option | Default | Effect |
|---|---|---|
| Simulate | Checked | Only shows what would be cleared. Nothing is cleared. |
| Clear shared datasets | Checked | Checked: the projects that use them can break. Unchecked: they are skipped, which needs project admin rights. |
| Clear partitioned datasets | Unchecked | Checked: all their partitions are cleared. Unchecked: they are skipped. |
| Clear datasets with no recipe | Unchecked | Checked: no recipe can rebuild their data, so it is lost. Unchecked: they are skipped. |
| If an error occurs | Continue, run ends in error | When a dataset cannot be cleared. Every dataset is tried, then the run ends in error, and DSS shows only its message. "Continue, run ends as success" shows the recap: see [automation](automation.md#scenarios). |
| Write to a dataset | Unchecked | Keeps the recap in a dataset: see [automation](automation.md#summary-dataset). |
| Summary dataset | None | Visible when the option above is checked. |
| Append mode | Checked | Visible when "Write to a dataset" is checked. Unchecked: each run replaces the content of the dataset. |
| If the summary is not written | Continue | Visible when "Write to a dataset" is checked. "Fail the run" is for scenarios. |

A dataset loaded by hand, by code or by the API, like an input dataset, often has no recipe: check "Clear datasets with no recipe" to clear it.

DSS remembers the values of your last run of the macro in this project, in this browser, even those of a field that the form no longer has. After a plugin update, click **Reset to default** to see the new defaults. A run refused because `included_category_tags` or `excluded_category_tags` is gone, though the form has no "Cat. Tags" list, comes from a run of 1.0.3. A run of Clear Datasets by Tags refused because `included_tags_text` or `excluded_tags_text` is a field of "Clear Datasets by Tags (CSV)", though the form has no tag text, comes from a run of 2.0.0-beta. In both cases, "Reset to default" drops these values.

## Datasets that are never cleared

- **Foreign datasets**, shared by other projects into this one: they are never selected, and not shown.
- **External datasets:** DSS does not manage their data, for example a SQL table created outside DSS. They are skipped, with the reason in the recap.
- **The summary dataset** of the run.

## How the macro decides

For each selected dataset, the first protection that applies wins:

1. it has the excluded tags: **Excluded**;
2. it is the summary dataset: **Skipped**;
3. DSS does not manage it (external): **Skipped**;
4. it is shared and "Clear shared datasets" is unchecked: **Skipped**;
5. it is partitioned and "Clear partitioned datasets" is unchecked: **Skipped**;
6. no recipe builds it and "Clear datasets with no recipe" is unchecked: **Skipped**;
7. otherwise, the dataset is to clear. A simulation marks it **Cleared (Simulate)**. A real run marks it **Cleared** or **Failed**, or **Skipped** if the run stopped before it ("If an error occurs" is "Raise exception").

## Checks before clearing

The macro first decides for each dataset, and only then clears. It finds every reason to stop a real run before it clears anything. A simulation shows these reasons in red banners, and does not stop.

| Check | When it works | When it fails |
|---|---|---|
| Datasets shared with other projects | The recap names the projects of each shared dataset. | DSS gives this list only to project administrators. With "Clear shared datasets" checked (the default), the run continues with a notice. Unchecked, a real run stops: it cannot skip what it cannot find. |
| Datasets with no recipe | The recap shows them. | Reading the Flow failed. Option unchecked: a real run stops. Checked: the run continues with a notice. |

So, with "Clear shared datasets" unchecked, a real run by an editor who is not a project administrator stops. Ask a project administrator to run it, or check "Clear shared datasets".

## Read the recap

At the top: the macro, the project, who ran it and when (UTC). Then the banners, always in this order:

- **Blue:** how to read the run: a simulation cleared nothing.
- **Red:** data failed, or a real run would stop. Click "Failed" to list the datasets that failed. This banner shows only when an option says to continue: otherwise the run ends in error, and DSS shows only its message.
- **Yellow:** what to check: the datasets to clear that carry a risk (shared, partitioned, with no recipe), a check that was not possible, tags on no dataset or in both lists, no dataset selected, a summary dataset that was not written.
- **Grey:** for information: included tags ignored, the summary dataset written.

Banners give counts for what the table and the summary dataset hold. They give details only for what these cannot show, such as a tag of the form or an error of DSS. The log has the whole error.

Then:

- **The figures**, on one line: "Cleared" and "Failed" (or "Cleared (Simulate)" in a simulation), "Skipped", "Excluded" if there are excluded tags, and "Selected". Click a figure to show only these datasets in the table. "Selected" shows them all again. On their right: "Scanned" and "Duration". A thin bar under them shows the share of each status. The figure of a status, such as "Skipped", is in the colour of that status, as in the bar and in the table, and black at 0. "Selected" is black.
- **The settings**, on one line: the included and excluded tags, with "Any" or "All", the first 6 of each list, then "+N more". An included tag on no dataset is yellow: maybe it has a typo. With "All datasets", "Include: All datasets of the project" replaces the included tags. Then the options you changed from their defaults, or "Options: all at their defaults". Click the line to see every option with its value, and "changed" after the ones not at their defaults.
- **The table**, in two views when the run has form tags: included tags, unless "Include" is "All datasets", or excluded tags. Click a view above the table to show it. Each view gives its number of rows:
  - **Selected datasets:** one row per selected dataset, failures first.
  - **Tags:** one row per form tag: the included tags, unless "Include" is "All datasets", and the excluded tags, the tags on no dataset first. It gives the list of the tag, "On no dataset" or "On datasets", the datasets of the project with the tag, then the selected datasets with the tag in each status of the figures. A dataset can carry several tags, so these counts do not add up to the figures. "+N more" in the settings opens this view. A click on a figure shows the selected datasets again.

  In DSS, each table is interactive: sort with the header of a column, filter with its menu, search all columns with the box above, and save the rows with "Export CSV". The CSV contains the status as text, without the icon.

"Download" saves the recap as an HTML file. Opened alone, it loads AG Grid from the internet to show the same interactive tables. Offline, or if an administrator turned it off, it shows simple tables. The views and the settings open the same way.

| Status | Meaning |
|---|---|
| Cleared | The data was cleared. The messages of DSS are in the Detail column. |
| Cleared (Simulate) | Simulation: nothing was cleared, a real run would clear it. |
| Failed | DSS could not clear it. The error is in the Detail column. The run continued with the next datasets, unless "If an error occurs" is "Raise exception". |
| Skipped | A protection kept it, or the run stopped before it ("Not tried: the run stopped"). The reason is in the Detail column. |
| Excluded | It has the excluded tags. |

The Detail column says why: "Has included tags", "Has excluded tags", or "Has all included tags" and "Has all excluded tags" with "All". With "All datasets", a dataset to clear has no reason to show. A skipped dataset says why, for example `Is external` or `Has no recipe; "Clear datasets with no recipe" is unchecked`. It also gives the risks of cleared datasets: shared, partitioned, or with no recipe. When the user cannot read the sharing, a banner says it once: the summary dataset and the JSON recap have "Sharing not checked" on each dataset to clear. A skipped or excluded dataset is not cleared, so its sharing does not matter.

## Good practice

- **Simulate first.** Read the recap, mainly the warnings and the skipped datasets, before you uncheck "Simulate".
- **With "All datasets",** give an excluded tag to each dataset to keep, and check its row is "Excluded" in the simulation.
- **Protect the summary dataset.** Give it an excluded tag, so that runs with other tags leave it alone.
- **Check the advanced options with care.** Each one lets the macro clear data that is harder to get back. "Clear shared datasets" is checked by default: uncheck it when other projects must keep their data.
- **In a scenario,** keep "Continue, run ends in error" (the default) or choose "Raise exception" in "If an error occurs", and choose "Fail the run" in "If the summary is not written" if you keep a history, so that the step turns red when something fails.
