# Development

For whoever works on the code: set up the project, run its checks, and build the plugin zip. Then, what to know when you change the code: [all the pages about it](#the-pages), the layout of the repository, the tests and the CI.

Run the commands of this page at the root of the repository. They are the same in bash and in PowerShell.

## Set up

1. Install Git and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv installs the rest, Python 3.9 included.
2. Clone the repository. If you cannot push to it, fork it on GitHub first, and clone your fork.

   ```bash
   git clone https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags.git
   cd dss-plugin-clear-datasets-by-tags
   ```

3. Install the tools:

   ```bash
   uv sync
   ```

   It worked when the list of what it installed has `mypy`, `pytest` and `ruff`. Everyone gets the same versions, and so does the CI: they are in `.python-version` and `uv.lock`.

4. **The repository is public: never commit with a personal or company address.** Commit with your GitHub noreply address, which is on GitHub, in **Settings > Emails**:

   ```bash
   git config user.email "<id>+<login>@users.noreply.github.com"
   ```

   On the same page of GitHub, check "Keep my email addresses private" and "Block command line pushes that expose my email".

## Run the checks

```bash
uv run python check.py
```

It takes about a minute. It worked when each line starts with `ok`. A check that fails shows `FAIL`, then what is wrong.

The tests it skips need a real DSS. One more needs [Node.js](https://nodejs.org/), which the CI has. Without it, an error in the script of the interactive table shows only on the CI.

To fix a check that fails, or to run less:

| To | Run |
|---|---|
| Fix the format of the code | `uv run ruff format .` |
| Fix what ruff can fix | `uv run ruff check --fix .` |
| Run one folder of tests | `uv run pytest tests/macros/clear_datasets_by_tags` |
| Run the tests on one version of Python | `uv run python check.py --tests-on 3.13` |
| Run everything but the tests | `uv run python check.py --no-tests` |

Add a new check to `check.py` only. The CI, Prepare release and Release run this script too.

## Build the zip

```bash
uv run python build_plugin_zip.py
```

It prints the path of the zip, `dist/dss-plugin-clear-datasets-by-tags-<version>.zip`. The zip holds only what DSS needs: `plugin.json`, `README.md`, `LICENSE`, `python-lib/` and `python-runnables/`. The links of its `README.md` lead to the files of the version on GitHub, since the zip has no docs.

To try the zip, [install it](../install.md#install-from-the-zip) on a test DSS, or [update](../install.md#update-with-the-zip) the plugin that is there. It replaces the plugin for every user of that DSS.

## The pages

| Page | What it is for |
|---|---|
| [Architecture](architecture.md) | Know how the code is split, the import rules and the steps of a run. Read it before the code. |
| [Coding standards](../../CODING_STANDARDS.md) | Follow the Python conventions that ruff cannot check. |
| [Glossary](../../GLOSSARY.md) | Use the same words in the code and in these pages. |
| [Decisions](../adr/) | Know why a choice that is hard to reverse was made: one ADR for each. |
| [Add a macro](adding-a-macro.md) | Add a macro or a variant, step by step. |
| [The design of a recap](recap-design.md) | Know how a recap looks: its parts, in order, what each one shows, and its colours. |
| [Writing the docs](writing.md) | Write or review a page: the voice, the steps, the reader of each page, and what to leave out. |
| [Integration tests](integration-tests.md) | Run the macros on a real DSS, as an administrator, an editor and a reader. |
| [Verification](verification.md) | Know what the tests prove, what the Dataiku docs say, and what was checked on a real DSS. |
| [Screenshots](screenshots.md) | Take the screenshots of the README again, on a test DSS. |
| [Releasing](releasing.md) | Release a version. |
| [GitHub settings](github-settings.md) | Check the settings of the repository on GitHub, or apply them again. |
| [Contributing](../../.github/CONTRIBUTING.md) | Report a bug, or open a pull request. |
| [Security policy](../../.github/SECURITY.md) | Report a vulnerability. |
| [AGENTS.md](../../AGENTS.md) and [`docs/agents/`](../agents/) | Tell a coding agent what to read, what to run, and what it must not do. |

## Repository layout

- `python-lib/`: all the code, which you can test without DSS. The [architecture](architecture.md#the-map-of-the-packages) says what each file does.
- `python-runnables/`: the macros as DSS sees them, one folder per macro or variant. `runnable.json` is its form, `long-description.md` the text at the top of this form, if any, and `runnable.py` its entry point.
- `tests/`: see [the tests](#the-tests).
- `docs/`: the pages, with the guides of each macro in `macros/`, the pages for developers in `dev/`, the decisions in `adr/`, the pages for agents in `agents/` and the images of the README in `images/`.
- `.github/`: the workflows, the rulesets, and the forms of an issue and of a pull request.
- `.claude/`: the settings of Claude Code, for everyone who uses it. They make uv copy its files, which avoids a warning about hardlinks.

At the root, `check.py`, `build_plugin_zip.py` and `release.py` say at their top what they do.

## The tests

A new test goes in the folder of what it tests:

- `tests/core/`, `tests/recap/` and `tests/macros/` mirror `python-lib/`.
- `tests/plugin/` tests the plugin files of every macro, the docs and the scripts. A new macro gets these tests with nothing to write.
- `tests/integration/` runs the macros on a real DSS: see [integration tests](integration-tests.md).
- `tests/screenshots/` takes the images of the README: see [screenshots](screenshots.md).

`tests/support/` holds the fake DSS objects, in `fakes.py`, and the helpers that several test files use.

The fake objects copy the answers of DSS. If a real DSS answers in another way, fix the fake object and the code together.

### Check that a recap looks the same

After a refactoring of `recap/html.py`, compare the recaps with those of `main`:

```bash
uv run pytest tests/recap tests/macros tests/core --recap-same-as=origin/main
```

It worked when the tests pass, and the line above their count says `0 different`.

It checks how a recap is drawn, not what the macro puts in it. To compare with a version, give its tag, such as `--recap-same-as=2.1.3`. The limits are at the top of `tests/support/recap_same_as.py`.

## The CI

The CI runs `check.py` on each pull request, and on `main` after each merge. To run it on a branch that has no pull request, open a draft pull request.

- The job "Lint, types and plugin zip" keeps the zip of the branch: download `plugin-zip` from the **Summary** page of the run, which also shows the notes of the next release. It also checks these notes: see [releasing](releasing.md#while-you-develop).
- The jobs "Tests on Python `<version>`" run the tests, one job for each version.

To test on a newer Python than 3.13, change `NEWER_PYTHON` in `check.py`, the matrix of `.github/workflows/ci.yml`, and the required checks of `main` in `.github/rulesets/protect-main.json`. Then apply this ruleset on GitHub, as [GitHub settings](github-settings.md#the-ruleset-protect-main) says. A required check that has no job any more blocks every merge.

Two more workflows release a version: [`prepare-release.yml`](../../.github/workflows/prepare-release.yml) and [`release.yml`](../../.github/workflows/release.yml). To use them, follow [releasing](releasing.md).

## After a merge

GitHub deletes the branch of a merged pull request. Your local branch stays, and so can the worktree that Claude Code made for it. To remove them, at the root of the repository:

1. Update `main` first, so that Git knows what is merged:

   ```bash
   git switch main
   git pull --ff-only --prune
   ```

2. List the worktrees, then remove the one of the branch, once its Claude Code session is archived. **This also deletes the files that git ignores,** such as a copy of `dss-integration.json`:

   ```bash
   git worktree list
   git worktree remove "<path>"
   ```

3. List the branches that are merged, then delete yours. **Delete only a branch of this list:** `git branch -d` can also delete a branch that is pushed but not merged.

   ```bash
   git branch --merged main
   git branch -d "<branch>"
   ```

## Change an option

For example, to add an option to the Clear Datasets by Tags macro:

1. The code: in `python-lib/macros/clear_datasets_by_tags/clearing.py`, add it to `OPTION_DEFAULTS` and `OPTION_LABELS`. Choose a safe default: a run that gives no value, or a wrong one, takes it without an error.
2. The forms: add it at the same place in the `runnable.json` of the macro and of its variant, in `python-runnables/clear-datasets-by-tags/` and `python-runnables/clear-datasets-by-tags-csv/`. The default and the label are the same as in the code.
3. The tests: add it to `OPTION_PARAMS` in `tests/macros/clear_datasets_by_tags/test_form.py`, and test what it does.
4. The docs: add it to the user guide and the automation guide of the macro, to the settings in [the design of a recap](recap-design.md), and to the [CHANGELOG](../../CHANGELOG.md).

The options of the "Run" and "Summary" sections are in `core/options.py`: every macro that has the section shares them.

## Do not rename

Scenarios and API calls use these names, and break when they change:

- The id of the plugin: `clear-datasets-by-tags`, in `plugin.json`. With another id, DSS also sees another plugin.
- The id of a macro: the name of its folder in `python-runnables`.
