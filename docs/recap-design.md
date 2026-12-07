# The design of a recap

The colours of the HTML recap of every macro: what each colour means, its shades, and the parts of a recap that take one. The layout of a recap, the order of its parts and what each part shows, is in "Read the recap" of the user guide of each macro. A Spec review checks a diff against both: see [AGENTS.md](../AGENTS.md).

## The colours

A recap has five colours. Each one means the same thing wherever it shows: in a banner, a status, a figure, the bar under the figures, or a tag. The code calls a colour a tone (`TONE_*` in `recap/page.py`).

| Colour | Means | Text and icons | Fills | Banner background |
|---|---|---|---|---|
| Green | What went as asked: a dataset cleared, a tag used. | `#1d7a46` (5.35:1) | `#1d7a46` | No green banner. |
| Red | What is wrong: data failed, a real run would stop, or a tag that DSS does not know. | `#c0272d` (5.88:1) | `#c0272d` | `#fdecec` |
| Blue | How to read the run: a simulation. Also what a click changes. | `#2f6fd8` (4.79:1) | `#2f6fd8` | `#e8f0fd` |
| Yellow | What to check. | `#9a5b00` (5.43:1) | `#d99a00` | `#fff6dd` |
| Grey | For information. | `#5c6670` (5.85:1) | `#9aa3ab` | `#eef1f4` |

Each colour of text and icons reaches 4.5:1 on white, the contrast that small text needs: the number after each shade is its contrast. A test checks it. A fill never holds text: the fill of yellow, `#d99a00`, is only 2.45:1. The text of the recap is near black, `#22282e`, and its labels are in the grey of text.

## The parts that take a colour

- **A banner:** its background, and a border on its left in its fill. The border of a grey banner is in the grey of text, `#5c6670`. The banners are sorted by colour: blue, red, yellow, grey.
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
