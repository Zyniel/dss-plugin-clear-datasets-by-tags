# Releasing

How to release a version of the plugin. You run one workflow, Prepare release, which opens the release pull request. You test it, then you merge it: the merge tags the version and publishes its release ([ADR-0003](adr/0003-a-release-is-published-when-its-release-pull-request-is-merged.md)). The words are those of the [glossary](../GLOSSARY.md#releases).

The settings of GitHub that a release needs are applied already, except the ruleset of the branch `stable`, to create once: see [GitHub settings](github-settings.md#the-ruleset-protect-stable). To know how the two workflows work, read the comments of [`prepare-release.yml`](../.github/workflows/prepare-release.yml) and [`release.yml`](../.github/workflows/release.yml).

## Release a version

Release once `main` holds a change that users can notice in DSS. Changes to the docs, or for developers alone, wait for the next release. An urgent fix takes the same path: merge it into `main`, then release.

Two rules protect a release:

- **While the release pull request is open, merge nothing else into `main`,** not even a pull request of Dependabot. It would ship untested.
- **Never push a tag, and never publish with "Draft a new release" on GitHub.** The Release workflow does both. Nobody can delete a tag, so the version it names would be abandoned ([ADR-0004](adr/0004-a-released-version-never-changes.md)).

The steps:

1. Choose the version. Read the notes of the next release, `## Unreleased` in the [CHANGELOG](../CHANGELOG.md), and count from the last release:

   | The notes have | The next version | After `2.1.3` |
   |---|---|---|
   | Only fixes | Add 1 to the last number | `2.1.4` |
   | A new feature | Add 1 to the second number | `2.2.0` |
   | A change that can break a scenario or a script | Add 1 to the first number | `3.0.0` |

   For a pre-release, add `-beta`, such as `2.2.0-beta`. After it, the version planned is the same one without `-beta`: `2.2.0`. If you choose another version than the one planned, first record why in an ADR, as [ADR-0008](adr/0008-2-1-0-follows-2-0-0-beta-and-2-0-0-is-never-released.md) does for 2.1.0.
2. Run the release review, only if the release contains several pull requests that change the plugin: `plugin.json`, `python-lib/` or `python-runnables/`. A single one already had its own review ([ADR-0009](adr/0009-the-release-review-runs-only-for-several-pull-requests-that-change-the-plugin.md)). To count them, with the version of the last release, such as `2.1.3`, in place of `<last version>`:

   ```powershell
   git fetch origin
   ```

   ```powershell
   git log --first-parent --oneline <last version>..origin/main -- plugin.json python-lib python-runnables
   ```

   Each line is a pull request. Do not count one from a `release/` branch: its release failed.

   - One pull request, or none: go to step 3.
   - Several pull requests: ask an agent to "Run the release review". Fix what it finds on `main`, in a pull request: the agent reviews the fixes too. The points that change nothing for users can wait until after the release: ask the agent to file them all in one issue. Go to step 3 when nothing else is open.
   - If the release review ran already since the last release, ask the agent to review only what changed after it. If nothing changed, go to step 3.
3. Run Prepare release. In **Actions > Prepare release**, click **Run workflow**, keep the branch `main`, type the version, and click **Run workflow**.

   - It worked: a minute later, the pull request "Release `<version>`" is open. Merge nothing else into `main` from now on. This pull request tracks the release: tick each box of its checklist once it is done.
   - If the step "Set the version and date the CHANGELOG" is red, open it: its message says what to do. Nothing was changed or pushed. Fix the cause and run Prepare release again.
   - If another step is red, [prepare the version again](#prepare-the-version-again).
4. Approve the CI of the release pull request. GitHub holds it until you do. In the merge box, at the bottom of the **Conversation** tab, click **Approve workflows to run**. You can also do it on the **Files changed** tab, under **Awaiting approval** ([GitHub docs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/approve-runs-from-forks)).

   - It worked: the merge box shows the three required checks, and they pass in about a minute.
   - If they still wait for approval, approve again.
   - If a check is red, [prepare the version again](#prepare-the-version-again).
5. Run the integration tests on the release branch, or ask an agent to.

   ```powershell
   git fetch origin
   ```

   ```powershell
   git switch -C release/<version> origin/release/<version>
   ```

   The second command takes the branch as it is on GitHub, even if you have an older copy of it. Set `"install_plugin": true` in your config file, so that the tests install the plugin of this branch. Then run them on the test DSS, as [integration tests](integration-tests.md#run-them) says.

   - It worked: every test passes.
   - If a test fails because of the test DSS or of your config file, correct that, and run the tests again.
   - If a test fails for another reason, [prepare the version again](#prepare-the-version-again).
6. Read the notes of the version, in the release pull request. To change them, edit the section of the version in `CHANGELOG.md`, on the release branch. The release takes its notes from this file, not from the description of the pull request.

   - It worked: the CI runs again, with no approval this time, and passes.
   - If a check is red after your edit, correct the edit on the branch.
7. Merge the release pull request, once every box of its checklist is ticked: **Merge pull request**, then **Confirm merge**.

   - It worked: a minute later, the version is under **Releases**, with its plugin zip and its notes, and the last commit of the branch [`stable`](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/commits/stable) has its name, unless it is a pre-release. The badge of the README can take a few minutes more.
   - If the branch is out of date, do not click **Update branch**: [prepare the version again](#prepare-the-version-again).
   - If the version is not under Releases, open **Actions > Release**. If its run is red, [re-run Release](#re-run-release).

## If something fails

Find what you see. Each case has one way out.

| What you see | What to do |
|---|---|
| In Prepare release, the step "Set the version and date the CHANGELOG" is red | Do what its message says, and run Prepare release again. |
| In Prepare release, another step is red | [Prepare the version again](#prepare-the-version-again) |
| On the release pull request, the checks still wait for approval | Approve them again, as in step 4. |
| On the release pull request, a check is red | If you just edited the notes, correct your edit. Otherwise, [prepare the version again](#prepare-the-version-again). |
| On the release pull request, the branch is out of date | Do not click **Update branch**: what was merged into `main` would ship untested. [Prepare the version again](#prepare-the-version-again). |
| An integration test fails | If the test DSS or your config file is the cause, correct it and run the tests again. Otherwise, [prepare the version again](#prepare-the-version-again). |
| After the merge, the message of Release says to release the next patch version | [Release the next patch version](#release-the-next-patch-version) |
| After the merge, the version is under Releases, but the step "Update the branch stable" is red | The release is valid. [Re-run Release](#re-run-release) |
| After the merge, the run of Release is red with another message, or with none | [Re-run Release](#re-run-release) |

### Prepare the version again

Nothing is tagged yet, so you can keep the same version.

1. Close the release pull request, if it is open.
2. If you edited the notes on the release branch, copy your edits: the next step deletes them.
3. Delete the branch `release/<version>`, if it exists: **Delete branch** on the closed pull request, or the trash icon in **Code > Branches** ([GitHub docs](https://docs.github.com/en/pull-requests/how-tos/commit-changes/managing-branches-within-your-repository#deleting-a-branch)).
4. Fix the cause on `main`, in a pull request: the log of what failed shows it. Your edits of the notes go there too, under `## Unreleased`. Skip this step if there is nothing to change, as when GitHub was down or the branch was out of date.
5. [Release the version](#release-a-version) again, from step 2.

### Re-run Release

1. In **Actions > Release**, open the red run, then its red step: the log shows the cause.
2. If its message says to release the next patch version, [do that](#release-the-next-patch-version): a re-run cannot help.
3. Otherwise, choose **Re-run jobs > Re-run failed jobs**, then **Re-run jobs** ([GitHub docs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs)). A re-run is safe: it never replaces the tag or the release if they exist ([ADR-0004](adr/0004-a-released-version-never-changes.md)).

- It worked: the version is under **Releases**.
- If the re-run is red for a cause outside the repository, such as GitHub being down or a download that failed, re-run it later. You have 30 days.
- If only the step "Update the branch stable" is red, the release is published and valid: [update `stable` yourself](#update-stable-yourself).
- If another step is red for a cause in the code or in a workflow, [release the next patch version](#release-the-next-patch-version).

### Release the next patch version

A re-run runs the same code again, so it cannot fix a cause in the code or in a workflow ([ADR-0004](adr/0004-a-released-version-never-changes.md)).

1. Fix the cause on `main`, in a pull request. In the CHANGELOG, this pull request also moves the entries of the version that failed back under `## Unreleased`, so that the next version publishes them. Keep the heading of the version that failed, with one sentence under it, such as "Never released: the next version has its changes." Without this sentence, the CI is red.
2. [Release](#release-a-version) the next patch version, from step 2: `2.2.1` after `2.2.0`, or `2.2.1-beta` after `2.2.0-beta`.

Never release the version that failed, even if it has no tag. If it has one, it is an abandoned version, and its tag stays.

### Update stable yourself

DSS installs the plugin from the branch `stable`, for the administrators who use Git ([ADR-0010](adr/0010-a-branch-that-each-release-updates-serves-the-installs-from-git.md)). Do this only when the Release workflow could not update it, and the version is under **Releases**.

1. If the cause is in the code, fix it on `main`, in a pull request.
2. On an up-to-date `main`, download the zip of the release, with its version in place of `<version>`:

   ```powershell
   gh release download <version> --pattern "*.zip" --dir dist --clobber
   ```

3. Put its files on `stable`:

   ```powershell
   uv run python release.py update-stable dist/dss-plugin-clear-datasets-by-tags-<version>.zip
   ```

- It worked: it prints "The branch stable now has `<version>`."
- If it prints "nothing to change", the branch has this version already, or a newer one: you are done.

## While you develop

The notes of the next release are in the [CHANGELOG](../CHANGELOG.md), under `## Unreleased` at the top. If the section is not there, create it: yours is the first change after a release.

- A change that users can notice goes into a section for users, such as `### Every macro` or the section of a macro. Say what changes for them, and what they must do.
- A change that users cannot notice goes into `### For developers`, the last section: one short line at most for the whole pull request. Say what changes for someone who works on the code: a command, a convention or a workflow. Do not list the functions, the helpers or the tests that changed: the pull request has them.
- A pull request that changes the plugin adds to these notes, but for the two cases of the label `no-changelog`, below. If users notice nothing, and no command, convention or workflow changes, its line says what was reworked, such as "The code that draws a recap is simpler."
- A pull request that users do not notice, and that changes neither the plugin nor a command, a convention or a workflow, adds nothing. For example, it only adds a test, or corrects a page.
- Say what the next release changes compared with the last release, not what your commit changes. If your change makes an earlier entry false, rewrite that entry.

Do not rewrite the notes of a released version. Only their links change, when a page moves.

The CI checks these notes when a pull request changes the plugin: `plugin.json`, `python-lib/` or `python-runnables/`. Without a change to them, the check "Lint, types and plugin zip" is red. If an entry already describes your change, or if you changed only comments and docstrings, put the label `no-changelog` on the pull request instead. To check your commits before you push:

```powershell
uv run python release.py check-pull-request origin/main HEAD
```

To see these notes as the release will show them, open a run in **Actions > CI**: they are on its **Summary** page.

The [pull request template](../.github/pull_request_template.md) lists what else a pull request needs.
