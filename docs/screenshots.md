# Screenshots

The README shows five images of DSS: the form of each macro, and the recap of two. A refresh takes all five again on the test DSS, with the plugin of your folder. Most pull requests need none: see [When to refresh](#when-to-refresh).

## What you need

- **The test DSS and the config file of the [integration tests](integration-tests.md),** with the API key of a DSS administrator and `"install_plugin": true`.
- **The UI login in the config file:** `ui_login` and `ui_password`, the login and the password of `project_owner`. Use `admin`: the recaps show who ran them.
- **The tag category `Stage` on the DSS,** with the tags `Raw`, `Prepared` and `Output`, and no tag category `Owner`. A DSS administrator sets them in **Administration > Settings > Global tag categories**, for the whole DSS.
- **No project `SALES` or `FINANCE` of your own on the DSS.** A refresh creates its own.
- **The Chromium of Playwright.** Download it once:

  ```bash
  uv run --group screenshots playwright install chromium
  ```

  It prints nothing when you already have it.

## Run a refresh

1. In bash:

   ```bash
   DSS_INTEGRATION_CONFIG=~/dss-integration.json uv run --group integration --group screenshots pytest tests/screenshots --screenshots
   ```

   In PowerShell:

   ```powershell
   $env:DSS_INTEGRATION_CONFIG = "$HOME\dss-integration.json"; uv run --group integration --group screenshots pytest tests/screenshots --screenshots
   ```

   It worked when the last line says that the tests passed, with none skipped, such as `4 passed`.

2. Look at each new image in `docs/images`.
3. Commit only the images that show a real change. The start time and the duration change in both recaps at each refresh: they are not a reason to commit.
4. Check that the captions and the alt texts of the README still say what the images show.

**Two debugging tools can show the API keys and the password of the config file:** the option `--pdb`, and `DEBUG=pw:api`, the log of Playwright. Never copy what they print.

If your config file is not in your home folder, or to unset its path in PowerShell, see [integration tests](integration-tests.md#run-them).

## When a refresh stops

Its message says what to fix. Fix it, then run the refresh again. The images of the README change only once all five are taken and checked: until then, you still have the old ones. These cases need more:

| What you see | What to do |
|---|---|
| Tests are skipped | Add `-rs` to the command: pytest says why. |
| "The recaps differ from what the README states" | If you changed these results on purpose, [change the expected results](#change-the-expected-results). Otherwise, your change broke something: fix the code. |
| "Executable doesn't exist" | Run the command that downloads Chromium, in [What you need](#what-you-need). |
| "Timeout 30000ms exceeded", for a field or a button of DSS | The DSS UI has probably changed since DSS 13.4.4, for example with an upgrade. Fix `tests/screenshots/dss_ui.py`, which holds all that the refresh knows of this UI. |

## When to refresh

Only in a pull request whose code can change what the DSS UI shows in these images: the form or the recap of a macro of the README. Look at what the images show, not at which file changes:

| The pull request changes | Refresh? |
|---|---|
| **A form:** its fields, their labels or descriptions, or the text at its top | Yes |
| **A recap:** a text, a figure, a column, a status, a colour or the layout that the images show, wherever the code writes it | Yes |
| **The results the README states:** which datasets a macro selects, clears or skips, or how it reports a tag | Yes |
| **How the images are taken:** the demo projects, the forms of their runs, the frame or the width | Yes |
| **Names or structure only:** a rename or a refactoring, in the plugin or in the code of the refresh, after which the forms and the recaps show the same | No |
| **Anything else:** what the images do not show, such as the settings of a run once unfolded, the Tags view or the log, the other tests, the docs, `release.py` | No |

After a refactoring of `recap/html.py`, [`--recap-same-as`](development.md#check-that-a-recap-looks-the-same) helps to check that the recaps show the same.

Run the refresh after the last change that can change the images, fixes of a review included: they must show the code that is merged. A release does not refresh them.

## What a refresh does on the DSS

- It installs the plugin of your folder first, for every user, when `install_plugin` is `true`.
- It creates the demo projects `SALES` and `FINANCE`, and deletes them at the end, also when it fails. If it crashes before, the next refresh deletes them. **It never touches a project that it did not make:** it marks its own with the project variable `readme_demo_project`.
- It runs the macros on `SALES`, through the API, then in the UI. The macros that change data only simulate.
- It creates and deletes a few empty projects, `DSSPM_IT_<random>`, to check that it deletes only its own projects.
- It changes no tag category and no other setting of the DSS, and creates no user and no API key.

## The demo projects

`tests/screenshots/demo_projects.py` describes them. `FINANCE` builds a dataset from `country_lookup`, which `SALES` shares. These are the datasets of `SALES`:

| Dataset of `SALES` | Tags | What it shows |
|---|---|---|
| `country_lookup` | `temporary`, `Owner:Finance` | A dataset to clear, shared with `FINANCE`: a risk. An unknown tag: DSS has no tag category `Owner`. |
| `orders_prepared`, `raw_customers`, `raw_orders` | `temporary`, and `Stage:Prepared` or `Stage:Raw` | Datasets to clear. |
| `crm_extract` | `temporary`, `Stage:Raw` | A skipped dataset: external, an uploaded dataset. |
| `manual_targets` | `temporary` | A skipped dataset: with no recipe. |
| `web_logs` | `temporary` | A skipped dataset: partitioned by day and country. |
| `orders_by_month` | `temporary`, `keep`, `Stage:Ouput` | An excluded dataset. An unknown tag: a typo of `Output`. |
| `sales_report` | `Stage:Output` | Not selected. Its recipe has the tag `archive`, which is on no dataset: the unused tag. |
| `orders_upload` | `Stage:Raw` | Not selected. |
| `customers_upload` | none | The untagged dataset. |

### Change the expected results

The same file holds the results that the README states, in `EXPECTED_CLEAR` and `EXPECTED_REPORT`. When a change of the plugin changes them on purpose:

1. Run a refresh: it stops, and lists each result that differs, expected and actual.
2. Change `EXPECTED_CLEAR` or `EXPECTED_REPORT`, and the captions and alt texts of the README that state these results.
3. Run a refresh again. Commit the images that show these results together with the two other changes.

To show a new case, add a dataset to `SALES_DATASETS` and a row to the table above, then follow these steps. A shared dataset, or a tag on a recipe, needs more: see `SHARED_DATASET` and `UNUSED_TAG` in the same file. To add a macro, see [adding a macro](adding-a-macro.md).

## The images

- **Which ones:** the form and the recap of each macro. A variant shows only its form, unless its recap gains or loses a part of the recap of its macro: a banner, a figure, a setting of the run, a view, a column or a status. The name of the macro and what its form gives do not count.
- **What each one shows:** the whole dialog, and only the dialog, 900 pixels wide, as DSS shows it. A wider table is cut on the right, as on the screen: this is not a fault.
- **Their format:** English, light theme, scale 2, with a thin grey frame. A palette of 256 colours keeps the files small in the history of Git.
