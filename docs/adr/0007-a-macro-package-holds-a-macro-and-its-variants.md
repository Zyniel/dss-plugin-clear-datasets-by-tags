# A macro package holds a macro and its variants

The tag texts of the Clear Datasets by Tags macro move to a variant of it, "Clear Datasets by Tags (CSV)" (`clear-datasets-by-tags-csv`). A variant is a macro that does the same work as another macro, from another form. DSS draws a `TEXTAREA` field at least 100 px high, about five rows, and a plugin cannot change its height ([verification](../dev/verification.md), row 37): the form showed two of them, one under each list of tags. A user types tags one by one, or pastes them: each way gets its own form.

Both macros are in the package `macros/clear_datasets_by_tags`, as instances `MACRO` and `CSV_MACRO`, and each `runnable.py` imports its own. DSS lets every component of a plugin import `python-lib` ([verification](../dev/verification.md)), and Dataiku's own plugins do the same: `dss-plugin-onnx-exporter` has two "Download as ONNX" macros, from a saved model and from a file, over one library, and `dss-plugin-xgboost-version-bump` four upgrade macros over `python-lib/xgboost_upgrade.py`.

The rule of the [architecture](../dev/architecture.md) changes: a macro package never imports another one, and it holds one macro and its variants. The id of a variant is the id of its macro, a dash, then what differs. `tests/plugin` checks it.

Each form refuses a value in the tag fields of the other one, like a form that is not valid, and nothing changes. Its message names the parameter, and the macro that reads it. The parameters keep their names, `included_tags_text` and `excluded_tags_text`: a scenario step or an API call of 2.0.0-beta that uses a tag text changes its macro id, and gives all its tags in the tag texts: 2.0.0-beta merged a tag text with the tags typed one by one, which the variant refuses.

## Considered options

- **A checkbox that shows the tag texts:** one parameter, and no new macro. Rejected: DSS still sends the values of the fields it hides ([verification](../dev/verification.md), row 28), so a tag text hidden by the checkbox would need a rule of its own, and one form would keep two ways to give the same tags.
- **A package of its own for the variant**, with the shared code moved into `core`: about 800 lines of code and 1,300 lines of tests moved for one macro that does the same work. Rejected: `core` is for the code that macros which do different work share.
- **Keep the tag texts, and shrink them:** not possible, as above.

## Consequences

- The work, the recap, the JSON recap and the summary dataset are the same for both macros. The JSON recap and the summary dataset give the macro id in `macro`.
- Calls that worked with 2.0.0-beta are refused: a tag text given to the Clear Datasets by Tags macro. 2.0.0-beta is a pre-release, and 2.1.0 is the first version 2 without -beta, so it can refuse them: see `CODING_STANDARDS.md`. 2.0.0 is never released: see ADR-0008. The notes of 2.1.0 say what to do before the update.
- DSS remembers the values of the last run of a form in the browser, those of the fields it no longer shows included ([verification](../dev/verification.md), rows 26 and 35). A run of the Clear Datasets by Tags macro with a tag text, before the update, makes the next run refused: **Reset to default** drops the value.
- An empty value passes, such as the empty tag text that a form of 2.0.0-beta saved in a scenario step.
- A variant has its own folder in `python-runnables`, its own form, and its own section in the README, but no package and no guide of its own: the guides of its macro describe it.
