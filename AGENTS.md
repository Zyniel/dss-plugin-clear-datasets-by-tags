# AGENTS.md

## Agent skills

### Phase skills

The skills of `mattpocock-skills` that run a phase of the work, such as `/grill-with-docs`, `/to-spec`, `/to-tickets`, `/implement`, `/triage` and `/retro`, are user-only: they load only when the maintainer's message starts with one of them. When a request is one of these phases, such as "write the spec" or "build issue #12", ask the maintainer to send that skill as its own message, then follow the skill it loads.

### Issue tracker

Read or create an issue with the commands of `docs/agents/issue-tracker.md`: GitHub Issues of `Zyniel/dss-plugin-clear-datasets-by-tags`, through the `gh` CLI.

### Triage labels

The five default triage labels are used as-is: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`.

### Domain docs

Single-context: one `GLOSSARY.md` and one `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### Architecture

Before you read the code of a change to the runner or a macro, read `docs/architecture.md`: the map of the packages, the steps of a run, and what a macro provides.

### Coding standards

Python conventions that ruff cannot check, for writing or reviewing code: `CODING_STANDARDS.md`.

### Checks

`uv run python check.py` runs the checks of the CI and prints the output of those that fail. Run it before each commit. Before a pull request that changes the code DSS runs, also run the integration tests on the test DSS: see `docs/integration-tests.md`, "When to run them".

### Dataiku behaviour

What the Dataiku docs say about macros, scenarios and the API, with links, and what only a real DSS showed: `docs/verification.md`. Read it before searching the Dataiku docs, and add what you look up.

### Agents in a release

A release follows the runbook, `docs/releasing.md`. An agent may open the release issue, run the release review, start Prepare release, read the CI, run the integration tests on the release branch, and comment on the release pull request. The maintainer alone approves a run or a pull request, merges the release pull request, and re-runs Release; the Release workflow alone tags and publishes. An agent never does any of these.

- **The release review** runs the skill `mattpocock-skills:code-review`, with the tag of the last release as its fixed point: `gh release list --exclude-drafts --limit 1 --json tagName --jq '.[0].tagName'`. Its spec is the notes of the next release, `## Unreleased` in `CHANGELOG.md`: each change that users can notice has an entry, and each entry matches the code.
- **Prepare release** runs with the version the maintainer gives: `gh workflow run prepare-release.yml --ref main -f version=<version>`.
- **The integration tests** run on the release branch with `install_plugin: true`, as `docs/integration-tests.md` says. Their result goes in a comment on the release pull request.

### Spec of a review

What a run shows (the recap, the log, the JSON recap, the summary dataset) is specified by the user guides and automation guides in `docs/macros/`, the colours of the recap by `docs/recap-design.md`, as well as by the issue that the pull request closes, or, with no issue, by its description: a Spec review checks the diff against all of them. It also checks that the diff makes no entry of the notes of the next release false, and that its own entry says what the next release changes compared with the last release.

### Fixes of a review

The commits that fix review findings go back to the reviewer that found them, Standards or Spec, with `SendMessage`: it reviews those commits as a new diff, on its whole axis, until it has nothing open, since a fix can break what no finding named. When that reviewer is gone, a new one, given the findings and those commits, does the same.

### Merges

An agent merges a pull request other than a release pull request only when the maintainer asks it to, once its CI passes and its reviewers have nothing open.
