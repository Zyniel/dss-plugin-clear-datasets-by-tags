# A branch that each release updates serves the installs from Git

DSS can install a plugin from a Git repository. With an empty **Checkout**, it installs `main`: the docs, the tests, the release tools, and changes that are not released yet. So the Release workflow puts the files of the plugin zip on a branch of their own, `stable`, one commit per version, and an administrator types `stable` in **Checkout**. The branch takes its files from the published plugin zip, so both ways to install give the same plugin. The zip stays the recommended way.

A trial on a test DSS showed that an install and an update from such a branch work ([verification](../dev/verification.md), rows 46 to 51).

## Considered options

- **A subfolder of `main`,** typed in **Path in repository**. It moves the code, changes the build, the tests and the docs, and leaves the layout of the other Dataiku plugins. `main` would still give the changes that are not released.
- **A second repository** for the releases alone. To push to it, the workflow needs a secret, which ADR-0003 avoids, and there are two repositories to maintain.
- **Only docs,** which tell users to type the tag of a version. They get a released version, with all the other files.

## Consequences

- `stable` never gets a pre-release: an update from Git must never bring one.
- `stable` never goes back. A late re-run of an old release changes nothing, and no push is forced: a ruleset refuses it.
- The update of `stable` is the last step of the Release workflow. When it fails, the release is published and valid, and no version is abandoned.
- `stable` has no tag per version. A tag can never be deleted ([ADR-0004](0004-a-released-version-never-changes.md)), and a second one per version would clutter the list of versions. To install an older version from Git, an administrator types the hash of its commit.
- The plugin zip has no docs, so the links of its README lead to the docs of its version on GitHub.
