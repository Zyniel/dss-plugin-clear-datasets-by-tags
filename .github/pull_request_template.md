<!-- What the pull request changes, and why. Link its issue, such as "Closes #12". -->

## Checklist

- [ ] **The notes of the next release:** each change is described under `## Unreleased` in `CHANGELOG.md`: for users in their sections, or under `### For developers` when users cannot notice it, as `docs/releasing.md` says in "While you develop". The CI fails when the pull request changes the plugin (`plugin.json`, `python-lib/` or `python-runnables/`) and not these notes. When the change adds nothing to them, the maintainer adds the label `no-changelog` instead.
- [ ] **The review:** an agent ran the skill `mattpocock-skills:code-review` from `main`, and both reviewers, Standards and Spec, have nothing open. Its spec is the one that `AGENTS.md` gives, in "Spec of a review". With no issue, say in the description above why there is none.
- [ ] **The screenshots,** when the recap or a form of a macro changes: refreshed on the test DSS and committed in this pull request, as `docs/screenshots.md` says. A release does not refresh them.
- [ ] **The integration tests,** when the code DSS runs changes: they pass on the test DSS, as `docs/integration-tests.md` says. Write the result below.
- [ ] **The checks:** `uv run python check.py` passes.

**The review:** <!-- What each reviewer found, and the commits that fixed it, each reviewed again by its reviewer until nothing was open. Or: nothing found. -->

**The integration tests:** <!-- "<N> passed on the test DSS, with `install_plugin: true`, on <commit>." Or why they are not needed: no code that DSS runs changes. -->
