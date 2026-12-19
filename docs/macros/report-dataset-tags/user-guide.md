# Report Dataset Tags: user guide

This macro shows how the datasets of your project use tags. For example, it finds the datasets with no tag, and a dataset tagged `Stage:Ouput` in place of `Stage:Output`.

**It changes nothing in your project.** So it has no "Simulate" option, and you can run it at any time. It writes only its recap, and only if you check "Write to a dataset".

## Your first run

You need the permission "Read project content".

1. **Open the macro.** In your project, open **Macros**. Under **Project maintenance**, select **Report Dataset Tags**.
2. **Run it.** Keep the options as they are, and run the macro.
3. **Read the recap.** The tags to check come first: see [Read the recap](#read-the-recap).
4. **Correct the tags** on your datasets, and run the macro again.

**Only a DSS administrator can find the typos in category tags,** such as `Stage:Ouput`, because only they can read the tag categories of DSS. If you are not one, ask one to run the macro. How to write a category tag is in [Category tags](../clear-datasets-by-tags/user-guide.md#category-tags).

## The options

| Option | Default | What it does |
|---|---|---|
| Show unused tags | Checked | Also lists the tags of your project that no dataset has. |
| Aggregate by tag | Checked | Gives one row per tag, with the names of its datasets. Unchecked, it gives one row per tag and dataset, with the type of the dataset. |

**"Write to a dataset"** keeps the recap in a dataset of your project. You need the permission "Write project content". Pick a new, empty dataset. If you uncheck "Append mode", each run deletes the rows of the runs before it. See [automation](automation.md#summary-dataset).

To follow your tags over time, keep "Append mode" checked, and run the macro from a [scenario](automation.md#scenarios), for example each week.

## Read the recap

1. **Read the messages at the top.** Yellow: something that the macro could not do, such as check the category tags. Grey: for information.
2. **Click a number,** such as "Unknown", to see only these rows. Click "Tags" to see them all again.
3. **Read the table.** The "Status" column says what to do:

| Status | What it means | What to do |
|---|---|---|
| Unknown | A dataset has this tag, written like a category tag, but DSS does not have its category or its value. "Detail" says which one. | If it is a typo, correct the tag on the datasets. If the tag is right, ask a DSS administrator to add it, in **Administration > Settings > Global tag categories**. If it is not a category tag, such as `ticket:12`, leave it. |
| Untagged | These datasets have no tag. | Give them a tag, if you choose datasets by their tags. |
| Unused | No dataset has this tag. Another object of your project can have it, such as a recipe or a notebook. | Check these objects before you delete the tag. |
| Used | At least one dataset has this tag. | Nothing, unless its name has a typo: see below. |

**A typo in a tag with no category is marked "Used".** The macro cannot know that `temporry` should be `temporary`. Look for two names that are almost the same.

The recap has all the datasets of your project, and only them. A dataset that another project shares with yours is not in it.

"Download" keeps a copy of the recap, and "Export CSV" a copy of the table.

## If something goes wrong

**`Category tags not checked.`** You are not a DSS administrator, so the macro could not read the tag categories. Every tag on a dataset is marked "Used", even a category tag with a typo. Ask a DSS administrator to run the macro.

**`Unused tags not listed.`** DSS did not give the list of the tags of your project. The message gives the error of DSS. Run the macro again. The other rows are right.
