# Clear Datasets by Tags: user guide

This macro clears the data of datasets with the tags you choose, or of all datasets except those you protect. For example, tag your working datasets `temporary`, then clear them all in one run. Only the data goes: the datasets stay, with their schemas and settings.

**You cannot undo a clear.** Whatever uses a cleared dataset can break until you build the dataset again. So the macro starts with **Simulate** checked: it only shows what it would do.

**Clear Datasets by Tags (CSV)** is the same macro for many tags at once: you [paste them as text](#paste-many-tags-at-once-csv). Everything else works the same way.

## Your first run

You need the permission "Write project content". The macro never clears a dataset that you could not clear by hand.

1. **Open the macro.** In your project, open **Macros**. Under **Project maintenance**, select **Clear Datasets by Tags**.
2. **Choose the tags.** In "Included Tags", type the tag of the datasets to clear, such as `temporary`, and press Enter. In "Excluded Tags", type the tag of the datasets to keep, such as `keep`, and press Enter.
3. **Simulate.** Keep **Simulate** checked, and run the macro. Nothing is cleared.
4. **Read the recap.** A real run would clear the datasets marked "Cleared (Simulate)". Make sure that you can lose the data of each one, and read the yellow messages. If a dataset is missing, see [Why was a dataset skipped?](#why-was-a-dataset-skipped)
5. **Clear.** Uncheck **Simulate**, and run the macro again.

The form opens with the values of your last run in this project. **After a clear, "Simulate" is still unchecked:** check it again before you change anything else.

<a id="select-the-datasets"></a>

## Choose the datasets

Start with "Include":

- **"Datasets with the included tags"** (default) clears the datasets with the tags in "Included Tags". Enter at least one tag.
- **"All datasets"** clears every dataset of the project, and ignores "Included Tags".

In both cases, the macro never clears a dataset with the tags in "Excluded Tags", even if it has an included tag too. It also skips some datasets, such as those with no recipe: see [Why was a dataset skipped?](#why-was-a-dataset-skipped)

"Any" and "All" say if a dataset needs one of your tags, or all of them:

| You enter | With "Any" (default) | With "All" |
|---|---|---|
| Included Tags: `temporary`, `test` | Clears the datasets with at least one of the two. | Clears only the datasets with both. |
| Excluded Tags: `keep`, `final` | Keeps the datasets with at least one of the two. | Keeps only the datasets with both. **A dataset with `keep` alone can be cleared.** |

**Write each tag exactly as it is on the datasets.** `Temporary` and `temporary` are two different tags.

**A typo in an excluded tag protects nothing.** The macro does not stop, and clears the datasets you wanted to keep. So simulate first: a yellow message names each tag that no dataset has. With "All datasets", also check that each dataset to keep is marked "Excluded".

### Category tags

A DSS administrator can create [tag categories](https://doc.dataiku.com/dss/13/collaboration/tags.html), such as `Stage` with the values `Raw` and `Output`. Write these tags as `<category>:<value>`, for example `Stage:Raw`. With a space after the colon (`Stage: Raw`), in lower case (`stage:raw`) or without the category (`Raw`), it is another tag.

To find typos in the category tags of your datasets, ask a DSS administrator to run the [Report Dataset Tags](../report-dataset-tags/user-guide.md) macro.

<a id="tag-text"></a>

## Paste many tags at once (CSV)

In **Clear Datasets by Tags (CSV)**, "Included Tags" and "Excluded Tags" are text fields. Paste a column of a spreadsheet, or type your tags with commas between them.

- **A comma or a new line separates two tags.** A semicolon does not.
- **If a tag contains a comma,** put the tag between double quotes. Inside them, write a double quote twice.
- **Spaces around a tag and empty lines do not count.** Inside double quotes, spaces count.

| You enter | The macro reads |
|---|---|
| `a, b ,c` | Three tags: `a`, `b` and `c` |
| `a, "b,c"` | Two tags: `a` and `b,c` |
| `"say ""hi"""` | One tag: `say "hi"` |
| `a;b` | One tag: `a;b` |
| `“a,b”` | Two tags: `“a` and `b”`. Curly quotes are not double quotes. |

## The options

Three options let the macro clear data that is harder to get back. Unchecked, the macro skips these datasets. **"Clear shared datasets" is checked by default.**

| Option | Default | What you can lose when it is checked |
|---|---|---|
| Clear shared datasets | Checked | The other projects that use these datasets can break. |
| Clear partitioned datasets | Unchecked | The data of every partition, not only one. |
| Clear datasets with no recipe | Unchecked | The data, for good: no recipe can build it again. It is often data loaded by hand, by code or by the API. |

**Only a project administrator can see which datasets are shared.** For other users, the macro clears them without naming them. If the option is unchecked, it clears nothing at all.

**"If an error occurs"** is for a dataset that DSS cannot clear:

- **"Continue, run ends in error"** (default) tries the other datasets. Then DSS shows an error, with no recap. Keep it in a scenario, so that the step turns red: see [automation](automation.md#scenarios).
- **"Continue, run ends as success"** tries the other datasets too. Then DSS shows the recap.
- **"Raise exception"** stops at the first error, and leaves the next datasets as they are. DSS shows an error, with no recap.

**"Write to a dataset"** keeps the recap in a dataset of your project. Pick a new, empty one, and give it an excluded tag, so that your other runs do not clear it. If you uncheck "Append mode", each run deletes the rows of the runs before it. See [automation](automation.md#summary-dataset).

## Why was a dataset skipped?

In the recap, click **Skipped**, then read the "Detail" column. The macro checks these reasons in this order, and gives the first one that applies:

| Detail | Why | To clear the dataset |
|---|---|---|
| Is the summary dataset | This run writes its recap to it. | Pick another summary dataset. |
| Is external | DSS does not manage its data. For example, it is a SQL table created outside DSS. | You can't with this macro. |
| Is shared with another project | Clearing it can break that project. | Check "Clear shared datasets". |
| Is partitioned | All its partitions would be cleared. | Check "Clear partitioned datasets". |
| Has no recipe | No recipe can build its data again. | Check "Clear datasets with no recipe". |

Before you check an option, read [what you can lose](#the-options). Then simulate again: the dataset can now be skipped for the next reason.

**A dataset marked "Excluded"** has the tags in "Excluded Tags". The macro checks them before all the reasons above.

**A dataset that is not in the recap** does not have the tags in "Included Tags", written exactly the same. Or it belongs to another project, which shares it with yours: the macro only clears the datasets of your project.

## Read the recap

1. **Read the messages at the top.** Blue: it was a simulation, and nothing was cleared. Red: a dataset could not be cleared, or a real run would stop. Yellow: something to check before you clear, such as a tag that no dataset has. Grey: for information.
2. **Click a number,** such as "Skipped" or "Failed", to see only these datasets. Click "Selected" to see them all again.
3. **Read the table.** It has two views:
   - **Selected datasets:** one row per dataset that "Include" takes, even the skipped and the excluded ones. "Detail" says why, and what can break.
   - **Tags:** one row per tag you entered, with how many datasets have it and what happened to them. Tags that no dataset has come first: check them for typos. A dataset with two of your tags is counted in both rows.

"Download" keeps a copy of the recap, and "Export CSV" a copy of the table.

## If something goes wrong

**The message gives the number of a tag,** such as `"Excluded Tags": the quote of tag 2 is not closed.`

The message tells you which tag to fix: "tag 2" is the second tag in the field. The macro does not guess, because a missing quote can turn two excluded tags into one that no dataset has. Nothing would be protected.

- **The tag "holds a tab":** you pasted a row of a spreadsheet. Paste a column, or put commas between the tags.
- **The tag "holds a line break":** it starts with a double quote, and its line has no closing one. If the closing quote is missing, add it. If the tag goes on to the next line, put it on one line.
- **The tag "holds an invisible character":** delete it, and type it by hand.

**`Nothing was cleared. Sharing not checked.`** "Clear shared datasets" is unchecked, and you are not a project administrator. Ask one to run the macro. Or check the option, if the other projects can lose this data.

**`Nothing was cleared. Recipes not checked.`** DSS could not say which datasets have no recipe. Run the macro again. Do not check "Clear datasets with no recipe" only to go on: you would lose the data that no recipe can build again.

**`2 of 14 datasets failed, 12 cleared.`** DSS could not clear 2 datasets. The other 12 are cleared. The message says where to find the reason: in the summary dataset, or in the log of the run.

**The macro refuses to run and names a field you cannot see.** The form still holds a value from an older version. Click **Reset to default**, then enter your tags again. If the field is "Included Tags", "All datasets" hides it: choose "Datasets with the included tags" to see it and correct it.

**If you cleared the wrong dataset,** build it again with its recipe. If it has no recipe, load its data again.
