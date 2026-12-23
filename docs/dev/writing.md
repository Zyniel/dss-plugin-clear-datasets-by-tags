# Writing the docs

How to write a page that is short and easy to read, for whoever writes or reviews one: the voice, the steps, the reader of each page, and what to leave out. The ADRs, the glossary, the notes of the released versions and the pages for agents keep their own style, but for the version of DSS, which every page names as [the voice](#the-voice) says. The notes of the next release follow [While you develop](releasing.md#while-you-develop).

## The voice

The reader knows DSS: datasets, tags, recipes, scenarios. They have never seen this plugin, and English may not be their first language. Explain the plugin, not DSS.

- Say "you".
- Start with what to do. Keep the reason short, and put it after.
- Put a danger first, before the details around it.
- Use bold text only for a danger, and for the names of the screens, the buttons and the options that the reader uses. Do not open a paragraph or an item of a list with any other bold text: when everything is bold, nobody sees the danger.
- Open a paragraph with a statement, not a question: "If a dataset is missing, see...", not "A dataset is missing? See...". A heading can be a question that the reader has, such as "Why was a dataset skipped?".
- Write short sentences, with common words.
- Write "DSS 13 or later", never an exact version, such as 13.x.y, in the comments of the code and the notes too. For what DSS does, write "DSS".

## The steps

In the README, the guides, and [Install and update](../install.md), write steps as the [Dataiku docs](https://doc.dataiku.com/dss/latest/plugins/installing.html) do. The reader has DSS open, and does one line, then the next.

- One step is one action on the screen: open a page, select an item, fill in a field, or click a button. Two actions stay together only when they are one gesture, such as "type a tag, and press Enter".
- Name each screen and each button as DSS does.
- Give every action, the small ones too, such as closing the recap to see the form again.
- Put a warning in a note of its own, before the step where the danger is.

> Before: To clear, uncheck **Simulate**, and run the macro again.

> After:
>
> 1. In the recap, make sure that you can lose the data of each dataset.
>
>    > **You cannot undo a clear.**
>
> 2. Click **Close**.
> 3. Select the Clear Datasets by Tags macro again.
> 4. Uncheck **Simulate**.
> 5. Click **Run macro**.

## The reader of each page

A page is for one reader, and says first what this reader must do.

| Page | Its reader | Its words |
|---|---|---|
| The README | Someone who wants to know if the plugin is for them, then tries it | Those that DSS shows, and everyday ones |
| A user guide | Someone who has the form of the macro open | The same |
| An automation guide | Someone who writes a scenario step or a script | The same, and the names of the parameters |
| The admin guide | A DSS administrator, who decides whether to install the plugin | The same |
| Install and update | A DSS administrator, who has DSS open and does one step after the other | The same |
| The other pages | Whoever works on the code | Those of the [glossary](../../GLOSSARY.md) |

In the first five pages of the table, write "the tags you entered", not "the form tags". `tests/plugin/test_docs.py` fails when a page of its list `PAGES_FOR_USERS` uses one of five internal words, such as "form tag". The list has all these pages: when you write a new one, add it.

The README speaks of this plugin alone: what it does, its limits, who made it and where to get support. It does not compare the plugin with DSS or with another plugin.

## What to leave out

A fact has one home, and the other pages link to it. For example, the steps to install the plugin are only in [Install and update](../install.md). Before you write a fact, search the docs for it.

A page for developers does not repeat what the code, a comment or the message of a test already says. Write what they cannot say: how the parts work together, the order of the steps, and why.

### The exceptions to keep

An exception stays only if missing it could make the reader lose data, get stuck, or get a wrong result. Drop what the screen or an error message already says.

Some details have another place:

- How a recap looks: [the design of a recap](recap-design.md).
- What changed since an old version: "Update from version 1" in [Install and update](../install.md#update-from-version-1), one table in the automation guide, and one entry in "If something goes wrong" of the user guide.
- Why a rule exists: its [ADR](../adr/), behind a link.

If you review a page, do not ask for a detail that these rules leave out. To ask for an exception, say what its reader would lose without it: their data, their way, or a right result.

## Before and after

Use the words of the reader and say what to do, not what the screen already shows:

> Before: one row per form tag: the included tags, unless "Include" is "All datasets", and the excluded tags, the tags on no dataset first. It gives the list of the tag, "On no dataset" or "On datasets", the datasets of the project with the tag, then the selected datasets with the tag in each status of the figures. A dataset can carry several tags, so these counts do not add up to the figures.

> After: one row per tag you entered, with how many datasets have it and what happened to them. Tags that no dataset has come first: check them for typos. A dataset with two of your tags is counted in both rows.

The way out, not the history of the versions:

> Before: After a plugin update, click **Reset to default** to see the new defaults. A run refused because `included_category_tags` or `excluded_category_tags` is gone, though the form has no "Cat. Tags" list, comes from a run of 1.0.3.

> After: If the macro refuses to run and names a field you cannot see, the form still holds a value from an older version. Click **Reset to default**, then enter your tags again.

The danger first, with an example:

> Before: Only a real `true` or `false` counts, and only the values above for `on_error` and `on_recap_error`. Any other value takes the default.

> After: **A wrong value does not always raise an error.** If an option is not a real `true` or `false`, the macro uses its default without telling you. So `"purge_shared": "false"`, as text, **still clears the shared datasets**.
