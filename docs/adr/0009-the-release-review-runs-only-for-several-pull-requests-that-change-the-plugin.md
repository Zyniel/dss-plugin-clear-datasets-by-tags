# The release review runs only for several pull requests that change the plugin

Since ADR-0003, an agent runs the release review before each version is prepared. On 2026-12-19, the maintainer chose to run it only when the release contains several pull requests that change the plugin: `plugin.json`, `python-lib/` or `python-runnables/`. A single one already had its own review, so the release review would read the same change a second time. With several, the release review is the only one that reads their changes together, with all the notes of the release.

## Consequences

- This replaces the last sentence of ADR-0003. The rest of ADR-0003 does not change: a release is still published when its release pull request is merged.
- The pull requests that change only docs, tests or workflows do not count. Their own review is the only one, unless the release review runs for the others.
- A fix made before the release counts as any other pull request. When it is the second one that changes the plugin, the release review runs.
- A release has no issue any more either, from the same day: its release pull request, with its checklist, tracks it.
