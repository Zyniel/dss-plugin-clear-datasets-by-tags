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

It takes about a minute. It worked when each line starts with `ok`:

```
ok   ruff
ok   ruff format
ok   mypy
ok   mypy python-runnables/clear-datasets-by-tags/runnable.py
ok   mypy python-runnables/clear-datasets-by-tags-csv/runnable.py
ok   mypy python-runnables/report-dataset-tags/runnable.py
ok   plugin zip
ok   pytest on Python 3.9: <number> passed, <number> skipped
ok   pytest on Python 3.13: <number> passed, <number> skipped
```

The tests it skips need a real DSS. One more needs [Node.js](https://nodejs.org/), which the CI has. Without it, an error in the script of the interactive table shows only on the CI.

A check that fails shows `FAIL`, then what is wrong. To fix it, or to run less:

| To | Run |
|---|---|
| Fix the format of the code | `uv run ruff format .` |
| Fix what ruff can fix | `uv run ruff check --fix .` |
| Run one folder of tests | `uv run pytest tests/macros/clear_datasets_by_tags` |
| Run the tests on one version of Python | `uv run python check.py --tests-on 3.13` |
| Run everything but the tests | `uv run python check.py --no-tests` |

**Add a new check to `check.py` only.** The CI, Prepare release and Release run this script too.

## Build the zip

```bash
uv run python build_plugin_zip.py
```

It prints the path of the zip, `dist/dss-plugin-clear-datasets-by-tags-<version>.zip`. The zip holds only what DSS needs: `plugin.json`, `README.md`, `LICENSE`, `python-lib/` and `python-runnables/`. The links of its `README.md` lead to the files of the version on GitHub, since the zip has no docs.

To try the zip, [install it](admin-guide.md#install) on a test DSS, or [update](admin-guide.md#update) the plugin that is there. It replaces the plugin for every user of that DSS.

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
│   └── macros/                   The user guide and the automation guide of each macro
├── README.md                     For users and administrators: what the plugin does, install, update
├── GLOSSARY.md                   The words of the plugin, and the ones to avoid
├── CODING_STANDARDS.md           The Python conventions that ruff cannot check
├── AGENTS.md                     For agents: the docs to read, the checks to run
├── CHANGELOG.md                  The changes of each version, and the unreleased ones
├── LICENSE                       MIT License
├── build_plugin_zip.py           Builds the zip to install in DSS
├── check.py                      Runs the checks of the CI
├── release.py                    Prepares a release, reads a version, prints notes, checks a branch and a pull request, updates the stable branch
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
    ├── workflows/                The comments of each file say what it does
    │   ├── ci.yml                Checks and tests on each pull request, and on main
    │   ├── prepare-release.yml   Opens the release pull request of a version
    │   └── release.yml           Tags and publishes a version when its release pull request is merged, and updates stable
    ├── rulesets/                 The rulesets of main, of stable and of the tags, as github-settings.md applies them
    ├── dependabot.yml            Updates the GitHub Actions, once a month
    ├── ISSUE_TEMPLATE/           The form of a bug report
    ├── pull_request_template.md  The checklist of a pull request
    ├── CONTRIBUTING.md           How to contribute
    └── SECURITY.md               How to report a vulnerability
```

## The tests

A new test goes in the folder of what it tests:

| Folder | What it tests |
|---|---|
| `tests/core/`, `tests/recap/` | The shared code. `core/` runs the runner with a minimal macro, `sample_macro.py`. |
| `tests/macros/<macro>/` | One macro: its work, its options, its recap, its form and its `runnable.py`. |
| `tests/plugin/` | The plugin files of every macro, the docs and the scripts. A new macro gets these tests with nothing to write. |
| `tests/integration/` | The macros on a real DSS. Skipped without a config file: see [integration tests](integration-tests.md). |
| `tests/screenshots/` | The screenshots of the README. Skipped without `--screenshots`: see [screenshots](screenshots.md). |
| `tests/support/` | Nothing: it holds the fake DSS objects, in `fakes.py`, and the helpers that several test files use. |

The fake objects copy the answers of DSS. If a real DSS answers in another way, fix the fake object and the code together.

### Check that a recap looks the same

After a refactoring of `recap/html.py`, compare the recaps with those of `main`:

```bash
uv run pytest tests/recap tests/macros tests/core --recap-same-as=origin/main
```

It worked when the tests pass, and the line above their count says `0 different`.

Each recap in the tests is drawn twice: by your code, and by the code of `origin/main`. If they differ, the test fails and shows the first difference. It checks how a recap is drawn, not what the macro puts in it. The exact limits are at the top of `tests/support/recap_same_as.py`.

To compare with a version, give its tag, such as `--recap-same-as=2.1.3`. It works with 2.1.1 and later.

## The CI

The CI runs `check.py` on each pull request, and on `main` after each merge. To run it on a branch that has no pull request, open a draft pull request.

| Job | What it does |
|---|---|
| Lint, types and plugin zip | Runs `check.py --no-tests`, and keeps the zip: download `plugin-zip` from the **Summary** page of the run. This page also shows the notes of the next release. The job fails when a pull request changes the plugin and not these notes, unless it has the label `no-changelog`: see [releasing](releasing.md#while-you-develop). It also fails on a release branch that still has notes of the next release. |
| Tests on Python `<version>` | Runs `check.py --tests-on <version>`, one job for each version. |

**To test on a newer Python than 3.13,** change `NEWER_PYTHON` in `check.py`, the matrix of `.github/workflows/ci.yml`, and the required checks of `main` in `.github/rulesets/protect-main.json`. Then apply this ruleset on GitHub, as [GitHub settings](github-settings.md#the-ruleset-protect-main) says. A required check that has no job any more blocks every merge.

Two more workflows release a version: [`prepare-release.yml`](../.github/workflows/prepare-release.yml) and [`release.yml`](../.github/workflows/release.yml). To use them, follow [releasing](releasing.md).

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

1. **The code:** in `python-lib/macros/clear_datasets_by_tags/clearing.py`, add it to `OPTION_DEFAULTS` and `OPTION_LABELS`. Choose a safe default: a run that gives no value, or a wrong one, takes it without an error.
2. **The forms:** add it at the same place in the `runnable.json` of the macro and of its variant, in `python-runnables/clear-datasets-by-tags/` and `python-runnables/clear-datasets-by-tags-csv/`. The default and the label are the same as in the code.
3. **The tests:** add it to `OPTION_PARAMS` in `tests/macros/clear_datasets_by_tags/test_form.py`, and test what it does.
4. **The docs:** add it to the user guide and the automation guide of the macro, to the settings in [the design of a recap](recap-design.md), and to the [CHANGELOG](../CHANGELOG.md).

The options of the "Run" and "Summary" sections are in `core/options.py`: every macro that has the section shares them.

## Do not rename

Scenarios and API calls use these names, and break when they change:

- **The id of the plugin:** `clear-datasets-by-tags`, in `plugin.json`. With another id, DSS also sees another plugin.
- **The id of a macro:** the name of its folder in `python-runnables`.

## Release a version

See [releasing](releasing.md). In short: write the changes under `## Unreleased` in the [CHANGELOG](../CHANGELOG.md), have an agent run the release review if the release contains several pull requests that change the plugin, run the Prepare release workflow, approve the CI of the release pull request, run the integration tests on its branch, and merge it. The merge tags the version and publishes the release with the plugin zip, then puts the files of the zip on the branch `stable`, for the installs from Git.
