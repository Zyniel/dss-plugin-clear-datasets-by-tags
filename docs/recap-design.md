# The design of a recap

How the HTML recap of every macro looks: the order of its parts, where each one is, what it shows, and its colours. It is the spec of a recap: a Spec review checks a diff against it, as [AGENTS.md](../AGENTS.md) says. A user guide says what to do with a recap.

## The parts, in order

From top to bottom, the same for every macro:

1. **The context,** one grey line: the macro, the project, who ran it, and when it started (UTC).
2. **The banners:** what to know before the rest.
3. **The figures,** on one line, with a thin bar under them.
4. **The settings of the run,** folded into one line.
5. **The table.** With a second table, a switch above them shows one view at a time.

A recap has no title of its own: DSS writes "Result" above it. A run that ends in error has no recap: DSS shows only its message.

### The banners

A banner is a title in bold, then a text. The banners are sorted by colour: blue, red, yellow, grey. In each colour, the order is: the banners of the macro, the notices of the run, the summary dataset written, then the problems of the run.

A banner gives counts for what the table and the summary dataset hold. It gives details only for what these cannot show, such as a tag of the form or an error of DSS, which it cuts after 200 characters. The log has the whole error.

Every macro has these two:

| Colour | Banner | Shows when |
|---|---|---|
| Yellow | "Summary not written.", with the dataset and the error | The summary dataset could not be written, and "If the summary is not written" is "Continue". |
| Grey | "Summary written.", with the number of rows and the dataset | The summary dataset was written. |

### The figures

- **On the left,** in one frame, the figures of the rows of the table: one per status, and the figure of every row, such as "Selected". In DSS, and wherever the table is interactive, a click on one shows only the rows with its status. The figure of every row shows them all again. With two views, a click on a figure also shows the first one.
- **On the right,** the figures with no status, such as "Scanned". They do nothing on a click. "Duration" is always the last one.
- **The thin bar** under them shows the share of each status, in the order of the figures. It shows only when the figures of the statuses add up to the figure of every row.

### The settings of the run

One line, between two thin rules: the tags, or the tag categories, then the options.

- **The tags or the tag categories:** the first 6 of each list, then "+N more". When the tags have a view of their own, "+N more" opens it.
- **The options:** "Options changed:", then each option not at its default, with its value. Or "Options: all at their defaults".

A click on the line unfolds it: every tag category, and every option with its value, with "changed" after the ones not at their defaults. A list of tags with a view of its own stays at 6: its view has them all. "Simulate" is not in the options: its banner says it.

The options of every macro come last, after its own:

- **"If an error occurs",** for a macro that changes data.
- **"Summary dataset":** "none", or its name, then "earlier runs kept" ("Append mode" checked) or "replaced by this run" (unchecked). It counts as changed when the run writes one.
- **"If the summary is not written",** only with a summary dataset.

### The table

- **The order of the rows:** by status, the ones to look at first, in the order of [the statuses](#the-statuses).
- **In DSS, the table is interactive:** a click on the header of a column sorts it, the menu of the header filters it, the box above searches every column, and "Export CSV" saves the rows. The CSV has the label of the status, without its icon. A table of more than 50 rows scrolls.
- **In a cell,** tags show as chips, and numbers are on the right. A detail, or a list of dataset names, takes several lines when needed.
- **With two tables,** a switch above them gives the name of each view and its number of rows. The first view shows at first.
- **A table with no row** is replaced by a sentence that says why.

"Download", a button of DSS, saves the recap as an HTML file. Opened alone, the file loads AG Grid from the URL of the plugin settings, and shows the same interactive table. Offline, or with no URL, it shows a simple table, where a click on a figure does nothing. The switch of the views and the settings open the same way.

## The recap of the Clear Datasets by Tags macro

The Clear Datasets by Tags (CSV) macro has the same one: only the name of the macro differs.

**The banners,** in this order:

| Colour | Banner | Shows when |
|---|---|---|
| Blue | "Simulation, nothing was cleared." | "Simulate" is checked. |
| Red | "A real run would stop:", with what was not checked, sharing or recipes, and what to do | In a simulation, for each blocker. |
| Red | "2 of 14 datasets failed, 12 cleared.", with the figure to click | A dataset could not be cleared, and "If an error occurs" is "Continue, run ends as success". |
| Yellow | How many datasets to clear, or cleared, carry a risk, with the number shared, partitioned and with no recipe | At least one carries a risk. |
| Yellow | "Sharing not checked." or "Recipes not checked." | DSS did not give the sharing, or the Flow, and the option clears these datasets anyway. |
| Yellow | Tags both included and excluded, with their names | A tag is in both lists. |
| Yellow | "No dataset selected.", with why: the included tags on no dataset, if any | The run selects no dataset. |
| Yellow | Tags on no dataset, with their names, the included ones then the excluded ones | Such a tag exists, and the run selects a dataset. |
| Grey | Included tags ignored, with their names | "Include" is "All datasets", and "Included Tags", which the form then hides, still has tags. |

**The figures:** "Cleared" and "Failed", or "Cleared (Simulate)" alone in a simulation; "Skipped"; "Excluded", if there are excluded tags; "Selected", the figure of every row. On the right: "Scanned", the datasets of the project, and "Duration".

**The settings:** "Included tags", with "(Matching Any)" or "(Matching All)", then "Excluded tags", if any, in the same way. An included tag on no dataset stands out: it may be a typo. With "All datasets", "Include: All datasets of the project." replaces the included tags. Then its options: "Clear shared datasets", "Clear partitioned datasets" and "Clear datasets with no recipe".

**The table** has two views when the form has tags: included tags, unless "Include" is "All datasets", or excluded tags. With none, it has the first one alone.

- **Selected datasets:** one row per selected dataset, by name in each status. Its columns: the dataset, its status, the detail, its included tags and its excluded tags, among those of the form, its type, and the duration of its clear.
- **Tags:** one row per form tag, the tags on no dataset first, and the included ones before the excluded ones. Its columns: the tag, its list, "On no dataset" or "On datasets", the number of datasets of the project with the tag, then, for each status of the figures, the number of selected datasets with the tag, empty when it is 0. A line above the table says that these counts do not add up to the figures, since a dataset can carry several tags.

**The "Detail" column** says why a dataset has its status, then its risks:

| Status | Detail |
|---|---|
| Cleared (Simulate) | "Has included tags", or "Has all included tags" with "All". With "All datasets", nothing. Then its risks. |
| Cleared | The messages of DSS, if any. Else the same as in a simulation. Then its risks. |
| Failed | The error. Then its risks. |
| Skipped | The protection that kept it, with the option to check if there is one, such as `Has no recipe; "Clear datasets with no recipe" is unchecked`. |
| Excluded | "Has excluded tags", or "Has all excluded tags" with "All". |

The risks are: shared, with the projects; partitioned, with the partition dimensions; and with no recipe. When DSS did not give the sharing, a banner says it once, and the column does not repeat it. The summary dataset, the JSON recap and the log have "Sharing not checked" on each dataset to clear. An excluded dataset, or one that a protection keeps, has no risk, since it is not cleared.

The recap never shows "Not tried: the run stopped": a stopped run ends in error, so it has no recap. The summary dataset and the log have it.

## The recap of the Report Dataset Tags macro

**The banners:** no blue one and no red one. The others, in this order:

| Colour | Banner | Shows when |
|---|---|---|
| Yellow | "Category tags not checked." | DSS did not give the tag categories: only DSS administrators can read them. |
| Yellow | "Unused tags not listed." | "Show unused tags" is checked, and DSS did not give the project tag list. |

**The figures:** "Tags", the figure of every row; "Used"; "Unknown", only when DSS gave the tag categories; "Unused", only when "Show unused tags" is checked; "Untagged", the datasets with no tag. On the right: "Datasets", "Tagged", the datasets with a tag, and "Duration". The bar shows the tags by status, so only when no dataset is untagged.

**The settings:** "Tag categories", the categories of the tags on the datasets, by name, each with its number of tags and of datasets. A category that DSS does not know stands out. "+N more" opens nothing: unfolded, the settings list them all. With none, "No category tag on the datasets." Then its options: "Show unused tags" and "Aggregate by tag".

**The table** has one view, under its title, with the tags by name in each status:

- **"Tags",** with "Aggregate by tag" checked: one row per tag. Its columns: the tag, its status, the detail, its number of datasets, their names, and its category. One row with an empty tag gives the datasets with no tag.
- **"Tags and datasets",** with it unchecked: one row per tag and dataset. Its columns: the tag, its status, the dataset, its type, the category of the tag, and the detail. An unused tag has a row with no dataset. Each dataset with no tag has a row with an empty tag.

The tag of an untagged row is empty, so that no real tag can be taken for it. The "Detail" column says why a tag is unknown, its category or its value, or that an unused tag is in the project tag list but on no dataset. On the rows of the datasets with no tag, it says so. It is empty for a used tag.

## The colours

A recap has five colours. Each one means the same thing wherever it shows: in a banner, a status, a figure, the bar under the figures, or a tag. The code calls a colour a tone (`TONE_*` in `recap/page.py`).

| Colour | Means | Text and icons | Fills | Banner background |
|---|---|---|---|---|
| Green | What went as asked: a dataset cleared, a tag used. | `#1d7a46` (5.35:1) | `#1d7a46` | No green banner. |
| Red | What is wrong: data failed, a real run would stop, or an unknown tag. | `#c0272d` (5.88:1) | `#c0272d` | `#fdecec` |
| Blue | How to read the run: a simulation. Also what a click changes. | `#2f6fd8` (4.79:1) | `#2f6fd8` | `#e8f0fd` |
| Yellow | What to check. | `#9a5b00` (5.43:1) | `#d99a00` | `#fff6dd` |
| Grey | For information. | `#5c6670` (5.85:1) | `#9aa3ab` | `#eef1f4` |

Each colour of text and icons reaches 4.5:1 on white, the contrast that small text needs: the number after each shade is its contrast. A test checks it. A fill never holds text: the fill of yellow, `#d99a00`, is only 2.45:1. The text of the recap is near black, `#22282e`, and its labels are in the grey of text.

## The parts that take a colour

- **A banner:** its background, and a border on its left in its fill. The border of a grey banner is in the grey of text, `#5c6670`.
- **A status:** its icon, in the colour of text of the status, before its label. The label stays black.
- **A figure:** its number, in the colour of text of its status. Its label stays grey. A figure of 0 is black, so that a colour always means rows to look at. The figure of every row, such as "Selected" or "Tags", and the figures without a status, such as "Scanned" or "Duration", are black. A macro gives a figure its status, never a colour.
- **The bar under the figures:** one share per status that is not 0, in the fill of its status.
- **A chip of the settings:** a tag or a tag category, in grey. A yellow chip is one to check: an included tag on no dataset, or a tag category that DSS does not know. In the folded line, an option changed from its default is a light blue chip.
- **What a click changes, in blue:** a clicked figure, on a light blue background with a blue line under it; the line under the view of the table that shows; "+N more" when it opens the Tags view; and "changed" after an option not at its default. On the light blue background, the blue of text is 4.2:1. A "+N more" that opens nothing, such as after the tag categories of the Report Dataset Tags macro, is in the grey of text.
- **The numbers of a table**, such as the counts of the Tags view, stay black: the header of their column names their status.

## The statuses

Each status has a colour and an icon. In a table, each status has its own icon, so that a status reads without its colour.

A new status takes one of the five colours, for what it means, and one of the icons of `recap/page.py`.

### Clear Datasets by Tags

The recap of the Clear Datasets by Tags macro, which the Clear Datasets by Tags (CSV) macro shares.

| View | Status | Colour | Icon |
|---|---|---|---|
| Selected datasets | Failed | Red | Cross |
| | Cleared | Green | Check |
| | Cleared (Simulate) | Blue | Clock |
| | Skipped | Yellow | Warning |
| | Excluded | Grey | Minus |
| Tags | On no dataset | Yellow | Warning |
| | On datasets | Green | Check |

### Report Dataset Tags

| Status | Colour | Icon |
|---|---|---|
| Unknown | Red | Cross |
| Untagged | Yellow | Warning |
| Unused | Grey | Circle |
| Used | Green | Check |
