# Development

For whoever works on the code: all the pages about it, then how to set up the project, run its checks and build the plugin zip.

## The pages

| Page | What it is for |
|---|---|
| [Architecture](architecture.md) | Know how the code is split, the import rules and the steps of a run. Read it before the code. |
| [Coding standards](../CODING_STANDARDS.md) | Follow the Python conventions that ruff cannot check. |
| [Glossary](../GLOSSARY.md) | Use the same words in the code and in these pages. |
| [Decisions](adr/) | Know why a choice that is hard to reverse was made: one ADR for each. |
| [Add a macro](adding-a-macro.md) | Add a macro or a variant, step by step. |
| [The design of a recap](recap-design.md) | Know how a recap looks: its parts, in order, what each one shows, and its colours. |
| [Writing the docs](writing.md) | Write or review a page: the voice, the reader of each page, and the exceptions to keep. |
| [Integration tests](integration-tests.md) | Run the macros on a real DSS, as an administrator, an editor and a reader. |
| [Verification](verification.md) | Know what the tests prove, what the Dataiku docs say, and what was checked on a real DSS. |
| [Screenshots](screenshots.md) | Take the screenshots of the README again, on a test DSS. |
| [Releasing](releasing.md) | Release a version. |
| [GitHub settings](github-settings.md) | Check the settings of the repository on GitHub, or apply them again. |
| [Contributing](../.github/CONTRIBUTING.md) | Report a bug, or open a pull request. |
| [Security policy](../.github/SECURITY.md) | Report a vulnerability. |
| [AGENTS.md](../AGENTS.md) and [`docs/agents/`](agents/) | Tell a coding agent what to read, what to run, and what it must not do. |

## Set up

1. Install [uv](https://docs.astral.sh/uv/).
2. At the root of the repository, run:

```bash
uv sync
```

uv reads two files:

- `.python-version`: Python 3.9, the version of DSS 13. uv downloads it if needed.
- `uv.lock`: the exact versions of the tools, the same for everyone and for the CI.

3. Commit with your GitHub noreply address, never a personal or company address: the repository is public. Your address is on GitHub, in **Settings > Emails**. Run this once, at the root of the repository:

```bash
git config user.email "<id>+<login>@users.noreply.github.com"
```

Git uses it for your commits in this repository, and for the commits Claude Code makes for you. In **Settings > Emails**, also check "Keep my email addresses private" and "Block command line pushes that expose my email".

## Repository layout

```
.
├── plugin.json                   Id, version, name and settings of the plugin
├── python-lib/                   All the code, testable without DSS
│   ├── core/                     Shared: run a macro, read the form, read a project, tags
│   ├── recap/                    Shared: the HTML recap and the summary dataset
│   └── macros/                   The code of each macro, one folder per macro and its variants
│       ├── clear_datasets_by_tags/
│       └── report_dataset_tags/
├── python-runnables/             The macros as DSS sees them, one folder per macro or variant
│   ├── clear-datasets-by-tags/
│   │   ├── long-description.md   The form intro: the text at the top of the form
│   │   ├── runnable.json         The form
│   │   └── runnable.py           The entry point
│   ├── clear-datasets-by-tags-csv/   The same three files
│   └── report-dataset-tags/      The same, with no form intro
├── tests/                        pytest tests: core/, recap/ and macros/ mirror python-lib
│   ├── core/
│   ├── recap/
│   ├── macros/
│   ├── plugin/                   The plugin files of every macro, the zip, release.py, check.py, the docs, the secrets of the config file
│   ├── integration/              The macros on a real DSS, skipped without a config file
│   ├── screenshots/              The README screenshots on a real DSS, skipped without --screenshots
│   └── support/                  Fake DSS objects and test helpers
├── docs/                         Documentation
│   ├── adr/                      The decisions that are hard to reverse, and why
│   ├── agents/                   For agents: the issue tracker, and the domain docs
│   ├── images/                   The screenshots of the README, a folder per macro
│   └── macros/                   The user guide and automation page of each macro
├── README.md                     For users and administrators: what the plugin does, install, update
├── GLOSSARY.md                   The words of the plugin, and the ones to avoid
├── CODING_STANDARDS.md           The Python conventions that ruff cannot check
├── AGENTS.md                     For agents: the docs to read, the checks to run
├── CHANGELOG.md                  The changes of each version, and the unreleased ones
├── LICENSE                       MIT License
├── build_plugin_zip.py           Builds the zip to install in DSS
├── check.py                      Runs the checks of the CI
├── release.py                    Prepares a release, reads a version, prints notes, checks a branch and a pull request
├── pyproject.toml                Development tools and their settings
├── uv.lock                       Exact versions of the tools
├── .python-version               Python 3.9, the version DSS 13 runs
├── .gitattributes                LF line endings in each file git checks out, on Windows too, as it stores them
├── .claude/                      Claude Code, for everyone who uses it
│   ├── settings.json             The hook after each edit, no attribution lines, uv copies with no hardlink warning
│   └── hooks/
│       └── ruff_after_edit.py    Checks with ruff each Python file that Claude Code edits
└── .github/
    ├── actions/setup/            The setup step of the workflows: checkout, uv, environment
    ├── workflows/                See releasing.md for the last two
    │   ├── ci.yml                Checks and tests on each pull request, and on main
    │   ├── prepare-release.yml   Opens the release pull request of a version
    │   └── release.yml           Tags and publishes a version when its release pull request is merged
    ├── rulesets/                 The rulesets of main and of the tags, as github-settings.md applies them
    ├── dependabot.yml            Updates the GitHub Actions, once a month
    ├── ISSUE_TEMPLATE/           The form of a bug report
    ├── pull_request_template.md  The checklist of a pull request
    ├── CONTRIBUTING.md           How to contribute
    └── SECURITY.md               How to report a vulnerability
```

## Run the checks

```bash
uv run python check.py
```

It runs the checks of the CI, one after the other, the tests on each Python version included. It prints `ok` or `FAIL` for each, the output of those that fail only, and ends in error if one fails. A run of the tests that passes also gives their counts, such as `ok   pytest on Python 3.13: 725 passed, 24 skipped`. The command is the same in bash and PowerShell. `check.py` gives the checks and the Python versions of the tests: the CI runs it, and so do Prepare release and Release. A new check goes in `check.py` only.

Two options run a part of the checks, as the jobs of the CI do. `--help` lists them, with the Python versions:

- `--no-tests` runs every check but the tests.
- `--tests-on <version>` runs only the tests, on that Python. Given a version it does not test, it fails, and lists the versions it tests.

Good to know:

- **One check at a time.** `check.py` lists the command of each check, such as `uv run pytest` or `uv run ruff check .`.
- **`uv run ruff format .`** fixes the format, with the line endings: LF, the ones git stores, even on Windows, where `Path.write_text` writes CRLF. In a Markdown file, ruff formats only the Python code blocks: a file with CRLF and such a block fails, and `ruff format` writes LF in the block alone, so write the whole file again with LF. `uv run ruff check --fix .` fixes what it can.
- **The conventions.** Ruff checks those it can, with the rules of `pyproject.toml`. [CODING_STANDARDS.md](../CODING_STANDARDS.md) gives the others.
- **mypy, one runnable at a time.** All runnables are named `runnable.py`, and mypy refuses two files with the same name in one run. This is why `check.py` runs mypy on each.
- **mypy 1.x.** mypy 2 cannot check code for Python 3.9 any more.
- **Another Python version.** `check.py` runs the tests on a newer Python with `uv run --isolated`, in an environment of their own: the environment of the project stays on the Python of `.python-version`.
- **Node.js.** If it is installed, a test also checks the syntax of the script of the interactive table.

## Build the zip

```bash
uv run python build_plugin_zip.py
```

The zip is in `dist/dss-plugin-clear-datasets-by-tags-<version>.zip`. It holds `plugin.json`, `README.md`, `LICENSE`, `python-lib/` and `python-runnables/`: the rest of the repository is for development. Its folders come from `PLUGIN_FOLDERS` in `build_plugin_zip.py`, which the CI also uses to check the notes of a pull request. The command is the same in bash and PowerShell, and uv installs Python 3.9 and the tools the first time.

`uv build` does not build the plugin: it only makes Python wheels, so it stops with a message.

To try the zip, install it in DSS: **Plugins > Add plugin > Upload**.

## The tests

The tests have the same layout as `python-lib`:

| Folder | Content |
|---|---|
| `tests/support/` | Tools for the tests: fake DSS objects (`fakes.py`), a fake `dataiku` package (`dataiku_stub.py`), a helper that runs a macro to its end with the runner and renders its recap, and one that makes a run record (`runs.py`), the folders of the macros, their forms and their form intros (`forms.py`), helpers to read an HTML recap (`pages.py`), a JSON file (`files.py`) and a Markdown file (`markdown.py`), the smallest possible macro (`sample_macro.py`), and the option `--recap-same-as` (`recap_same_as.py`). A helper that two test files need goes here. |
| `tests/core/` | The shared code of `core`: options, tags, project, runner. The runner is tested with `sample_macro.py`, without a real macro. |
| `tests/recap/` | The HTML recap, with a page made by hand, and the summary dataset. |
| `tests/macros/<macro>/` | One macro: its work, its options, its recap, its form, its `runnable.py`. |
| `tests/plugin/` | The plugin files, for **each** macro: form, `runnable.py`, import rules, zip, and its name in the bug report form, the README and the admin guide. A new macro gets these tests with nothing to write. `test_macro_names.py` checks that the docs for developers, the notes of the next release, the alt texts of the README, the code and the tests, with the ids of their cases, name each macro as the glossary says. `test_docs.py` checks that each link between the Markdown files leads to a file, a heading or an anchor, and that the pages for users and administrators in its list use no internal word. `test_config_secrets.py` checks that a failed test shows no API key and no password of the config file of the integration tests. |
| `tests/integration/` | The macros on a real DSS. Skipped unless you give a config file: see [integration tests](integration-tests.md). |
| `tests/screenshots/` | The README screenshots, taken on the test DSS of the integration tests, with their fixtures. Skipped unless pytest gets `--screenshots`, even with a config file: running the tests never rewrites the README images. See [screenshots](screenshots.md). |

`tests/conftest.py` shares the fixtures of the integration tests with every test folder, adds the `--screenshots` option, and names the plugin `tests/support/recap_same_as.py`, which adds `--recap-same-as`, and `pytester`, the plugin of pytest that runs pytest in a test, for `test_config_secrets.py`. pytest takes pytest plugins and options only from the `conftest.py` files it loads at startup and the plugins they name, and the one at the root of the tests is always among them.

A refactoring of the recap shows the same recap as before. To check it, give a git ref to `--recap-same-as`:

```bash
uv run pytest tests/recap tests/macros tests/core --recap-same-as=origin/main
```

Each recap that a test renders is rendered again by `render_recap_html()` of the ref, from the same run record, page and grid CDN, and a test whose recaps differ fails, with their first difference. A ref from before the run record, such as 2.1.2, takes the recap of the run, a dict, in place of the run record: the option gives it one, from the run record and the notices of the page. A ref up to 2.1.3 imports the constants of the "Summary" options by the names they had then, `RECAP_*`: the option gives it those too. A line before the summary of pytest says how many recaps were compared. Both renders take the page and the grid CDN from the working copy: a change of the pages that the macros build is not compared, nor a change of what the runner adds to them in `finish_page()` (the notices, the banners of the problems, the "Duration" figure and the fields of the JSON recap that it writes), nor a change of `build_options()` or `read_grid_cdn()`, which are in `recap/html.py` but give the page and the grid CDN. How `render_recap_html()` shows all of them is compared.

To run only a part:

```bash
uv run pytest tests/macros/clear_datasets_by_tags
```

Two test files can have the same name in two different folders (`--import-mode=importlib` in `pyproject.toml`).

The fake objects copy the shape of the DSS answers. If a real DSS answers in another way (see [verification](verification.md) and the [integration tests](integration-tests.md)), fix the fake object and the code together.

## The CI

`.github/workflows/ci.yml` runs on each pull request, and on each push to `main`. A push to another branch starts no run, since the run of its pull request does the same: to get the CI on a branch with no pull request, open a draft pull request. On a release pull request, which a workflow opens, it waits until the maintainer approves its run: see [releasing](releasing.md#release-a-version).

| Job | Steps |
|---|---|
| Lint, types and plugin zip | The setup step. Then `release.py next-release-notes` writes the notes of the next release on the summary page of the run, and `release.py check-branch` fails on a release branch that has notes of the next release. On a pull request, `release.py check-pull-request` fails when it changes the plugin and not the notes of the next release, unless it comes from a release branch or has the label `no-changelog`: see [releasing](releasing.md#while-you-develop). Then `check.py --no-tests`. The zip it builds is kept as the `plugin-zip` artifact. |
| Tests on Python `<version>` | One job for each Python that `check.py` tests: the setup step, then `check.py --tests-on <version>`. |

The matrix of the CI repeats the Python versions of `check.py`, since each tests job is a required check of `main`. A version that `check.py` does not test fails its job, and the log lists the versions it tests.

The setup step is the composite action `.github/actions/setup`. It checks out the repository, installs uv and runs `uv sync --locked`, on the Python of `.python-version`. A workflow calls it with `uses: $/.github/actions/setup`, which GitHub takes from the commit of the run: no checkout comes before it. Its inputs, optional:

- `ref`: the branch, tag or commit to check out. By default, the commit of the run.
- `fetch-depth`: how many commits of the history to fetch. By default 1, the commit alone. The job "Lint, types and plugin zip" gives 2, for the parents of the commit: on a pull request, the check of its notes compares the merge with its base.

Dependabot keeps the actions of the workflows and of the setup step current: once a month, it opens one pull request with every update. Its settings are in `.github/dependabot.yml`.

Two more workflows release a version: `prepare-release.yml` and `release.yml`. See [releasing](releasing.md).

## After a merge

GitHub deletes the branch of a merged pull request. Your local branch stays, and so can the worktree of the Claude Code session that made it, even once the session is archived. To remove them, at the root of the repository:

```bash
git switch main
git pull --ff-only --prune
git worktree list
git worktree remove <path>
git branch --merged main
git branch -d <branch>
```

- `git pull` comes first: `git branch --merged main` compares with `main` as you have it.
- `git worktree remove` takes a worktree under `.claude/worktrees/` whose session is archived. It refuses one with changes or untracked files, and deletes the files git ignores, such as a copy of `dss-integration.json`: keep yours at the root of the repository or outside it, as the [integration tests](integration-tests.md) say.
- `git branch --merged main` lists `main` and the branches whose commits are all in it: delete only those. While the upstream of a branch exists, `git branch -d` checks the branch against it, not against `main`, so it also deletes a branch that is pushed but not merged. It refuses a branch checked out in a worktree: remove the worktree first.

## Change an option

Example with an option of the Clear Datasets by Tags macro:

1. **Code:** in `macros/clear_datasets_by_tags/clearing.py`, add it to `OPTION_DEFAULTS` and `OPTION_LABELS`. The default value must be the safe side.
2. **Form:** add it to `python-runnables/clear-datasets-by-tags/runnable.json`, and to the form of its variant, `python-runnables/clear-datasets-by-tags-csv/runnable.json`, at the same place. A test checks that the default value and the label are the same as in the code, in both forms.
3. **Tests:** add it to `OPTION_PARAMS` in `tests/macros/clear_datasets_by_tags/test_form.py`, and test its effect.
4. **Docs:** the user guide of the macro, its automation page, [the design of a recap](recap-design.md), whose settings list the options, and the CHANGELOG. They describe the variant too.

The options of the "Summary" section are the same for all macros, and the "Run" section is the same for all macros that change data: they are in `core/options.py`.

## Do not rename

- **The plugin id** (`clear-datasets-by-tags` in `plugin.json`): it is part of the id of each macro and of the name of the zip. If it changes, scenarios and API calls break, and DSS sees another plugin.
- **The id of a macro** (the name of its folder): scenarios and the API use it, for example `pyrunnable_clear-datasets-by-tags_clear-datasets-by-tags`.

## Release a version

See [releasing](releasing.md). In short: write the changes under `## Unreleased` in the [CHANGELOG](../CHANGELOG.md), have an agent run the release review if the release contains several pull requests that change the plugin, run the Prepare release workflow, approve the CI of the release pull request, run the integration tests on its branch, and merge it. The merge tags the version and publishes the release with the plugin zip.
