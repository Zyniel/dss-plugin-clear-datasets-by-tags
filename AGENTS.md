# AGENTS.md

## Agent skills

### Phase skills

The skills of `mattpocock-skills` that run a phase of the work, such as `/grill-with-docs`, `/to-spec`, `/to-tickets`, `/implement`, `/implement-spec`, `/triage` and `/retro`, are user-only: they load only when a message that the maintainer types starts with one of them. This is also true in a session that you start. When a request is one of these phases, such as "write the spec" or "build issue #12", ask the maintainer to send that skill as its own message, in the session that does the work, then follow the skill it loads.

### Issue tracker

Read, list, create or close an issue as `docs/agents/issue-tracker.md` says: GitHub Issues of `Zyniel/dss-plugin-clear-datasets-by-tags`.

### Triage labels

The five default triage labels are used as-is: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`.

### Domain docs

Single-context: one `GLOSSARY.md` and one `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### Architecture

Before you read the code of a change to the runner or a macro, read `docs/dev/architecture.md`: the map of the packages, the steps of a run, and what a macro provides.

### Coding standards

Python conventions that ruff cannot check, for writing or reviewing code: `CODING_STANDARDS.md`.

### Branches

A piece of work is one branch and one pull request into `main`, so that `main` can be released after each merge:

- **An issue on its own.**
- **A whole spec.** Its tickets, built with `/implement-spec` or one by one with `/implement`, meet on one integration branch, and reach `main` together. Open its pull request as a draft with the first ticket, so that the maintainer reads the result on GitHub as it grows. Mark it ready once the last ticket is in and its reviewers have nothing open.

Name the branch after what it holds: `claude/<issue>-<short-name>`, with the number of the spec for an integration branch, and no number when there is no issue. An integration branch gets its name when you create it, any other before its first push: `git branch -m <name>` renames the branch of the session. A branch that gets no pull request keeps its name, such as that of a subagent, `prototype/…` or `research/…`, and so does a branch of the maintainer, `feat/…`, `fix/…` or `chore/…`. The prefix `release/` is for Prepare release alone: the merge of such a branch starts the Release workflow.

### Checks

`uv run python check.py` runs the checks of the CI and prints the output of those that fail. Run it before each commit. Before a pull request that changes the code DSS runs, also run the integration tests on the test DSS: see `docs/dev/integration-tests.md`, "When to run them".

### Docs

Before you write or review a page for people, read `docs/dev/writing.md`.

A spec that adds, rewrites, removes or moves a section of the README or of a guide needs a sample of that page before its tickets. Once the issue of the spec exists, create its integration branch, push the new page to it, and give the maintainer the link to the page on GitHub. Once they approve the page, ask for `/to-tickets`. The tickets continue on this branch.

### Dataiku behaviour

What the Dataiku docs say about macros, scenarios and the API, with links, and what only a real DSS showed: `docs/dev/verification.md`. Read it before searching the Dataiku docs, and add what you look up. Name the version of DSS as `docs/dev/writing.md` says, in "The voice".

### Agents in a release

A release follows the runbook, `docs/dev/releasing.md`. An agent may run the release review, start Prepare release, read the CI, run the integration tests on the release branch, and comment on the release pull request. The maintainer alone approves a run or a pull request, merges the release pull request, and re-runs Release; the Release workflow alone tags and publishes. An agent never does any of these.

- **A release is due** once `main` holds a change that users can notice in DSS. After such a merge, tell the maintainer, with the version that the runbook calls for.
- **The release review** runs only when the release contains several pull requests that change the plugin: `plugin.json`, `python-lib/` or `python-runnables/`. It runs the skill `mattpocock-skills:code-review`, with the tag of the last release as its fixed point: `gh release list --exclude-drafts --limit 1 --json tagName --jq '.[0].tagName'`. Its spec is the notes of the next release, `## Unreleased` in `CHANGELOG.md`: each change that users can notice has an entry, and each entry matches the code.
- **Prepare release** runs with the version the maintainer gives: `gh workflow run prepare-release.yml --ref main -f version=<version>`.
- **The integration tests** run on the release branch with `install_plugin: true`, as `docs/dev/integration-tests.md` says. Their result goes in a comment on the release pull request.

### Spec of a review

A Spec review checks the diff against the issue that the pull request closes, or, with no issue, against its description, and against the pages that specify what it changes:

- **What a macro does to the datasets**, which ones it selects, clears and skips: its user guide, in `docs/macros/`.
- **The parameters, the columns of the summary dataset, the run log and the JSON recap:** its automation guide, in `docs/macros/`.
- **How a recap looks**, the order of its parts, their positions, their colours and what each one shows: `docs/dev/recap-design.md`.

It also checks that the diff makes no entry of the notes of the next release false, and that its own entry says what the next release changes compared with the last release.

### Fixes of a review

The commits that fix review findings go back to the reviewer that found them, Standards or Spec, with `SendMessage`: it reviews those commits as a new diff, on its whole axis, until it has nothing open, since a fix can break what no finding named. When that reviewer is gone, a new one, given the findings and those commits, does the same.

### Merges

An agent merges a pull request other than a release pull request only when the maintainer asks it to, once its CI passes and its reviewers have nothing open.
