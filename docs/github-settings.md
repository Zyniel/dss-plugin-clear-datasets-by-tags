# GitHub settings

The settings of the repository on GitHub that a release and the security policy rely on. **They are applied already, except the ruleset ["Protect stable"](#the-ruleset-protect-stable), which you create once:** otherwise, use this page only to check them, or to apply them again. The steps of a release are in [releasing](releasing.md).

Only an administrator of the repository can change them. Run the commands from the root of the repository, in bash or PowerShell. Each setting has two: the first applies it, the second checks it. All but the ruleset "Protect stable", which is newer, were applied on 2026-11-22 (issue #44), and the checks still gave the results below on 2026-12-19.

The rulesets are in `.github/rulesets/`, as the API reads them. To list those of the repository, with their ids:

```powershell
gh api repos/Zyniel/dss-plugin-clear-datasets-by-tags/rulesets --jq '.[] | {id, name}'
```

## GitHub Actions can create pull requests

Prepare release needs it to open the release pull request. On GitHub, it is in **Settings > Actions > General > Workflow permissions**, "Allow GitHub Actions to create and approve pull requests". The token of a workflow can only read, unless the workflow asks for more.

```powershell
gh api --method PUT repos/Zyniel/dss-plugin-clear-datasets-by-tags/actions/permissions/workflow -f default_workflow_permissions=read -F can_approve_pull_request_reviews=true
```

```powershell
gh api repos/Zyniel/dss-plugin-clear-datasets-by-tags/actions/permissions/workflow
```

The check prints `{"default_workflow_permissions":"read","can_approve_pull_request_reviews":true}`.

## The ruleset "Protect main"

Its id is 27543242. It has no bypass, so it applies to you too:

- **A change reaches `main` through a pull request** whose three required checks pass: "Lint, types and plugin zip", "Tests on Python 3.9" and "Tests on Python 3.13".
- **A branch must be up to date to be merged.** So the plugin zip you tested is the plugin zip of the release.
- **`main` accepts only merge commits.** So the commits that fix review findings stay as they are.
- **Nobody deletes `main`, or forces a push on it.**

```powershell
gh api --method PUT repos/Zyniel/dss-plugin-clear-datasets-by-tags/rulesets/27543242 --input .github/rulesets/protect-main.json
```

```powershell
gh api repos/Zyniel/dss-plugin-clear-datasets-by-tags/rulesets/27543242 --jq '{bypass_actors, rules}'
```

The check prints the bypass actors and the rules of `protect-main.json`: no bypass actor, `"allowed_merge_methods":["merge"]` and `"strict_required_status_checks_policy":true`.

## The ruleset "Protect release tags"

Its id is 27543928. Nobody deletes, moves or forces a tag, not even you, since it has no bypass ([ADR-0004](adr/0004-a-released-version-never-changes.md)).

```powershell
gh api --method PUT repos/Zyniel/dss-plugin-clear-datasets-by-tags/rulesets/27543928 --input .github/rulesets/protect-release-tags.json
```

```powershell
gh api repos/Zyniel/dss-plugin-clear-datasets-by-tags/rulesets/27543928 --jq '{bypass_actors, rules}'
```

The check prints `{"bypass_actors":[],"rules":[{"type":"deletion"},{"type":"non_fast_forward"},{"type":"update"}]}`.

## The ruleset "Protect stable"

DSS installs the plugin from the branch `stable`, for the administrators who use Git ([ADR-0010](adr/0010-a-branch-that-each-release-updates-serves-the-installs-from-git.md)). Nobody deletes this branch, or forces a push on it, not even you.

**Never push to `stable` by hand.** The Release workflow updates it, or the command of [releasing](releasing.md#update-stable-yourself). The ruleset cannot check it: a rule that asks for a pull request would refuse the push of the workflow too.

The first command creates the ruleset. Run it once: if the ruleset exists, GitHub refuses it, since its name is taken, and changes nothing.

```powershell
gh api --method POST repos/Zyniel/dss-plugin-clear-datasets-by-tags/rulesets --input .github/rulesets/protect-stable.json
```

```powershell
gh api repos/Zyniel/dss-plugin-clear-datasets-by-tags/rules/branches/stable --jq '[.[].type]'
```

The check prints `["deletion","non_fast_forward"]`, in any order.

## No rule against creating a tag

**Never push a tag, and never add a rule on who can create one:**

- **A tag you push cannot be deleted.** If it names a version, this version is abandoned: Prepare release refuses it. Nothing stops you, or anyone else who can write to the repository.
- **A rule would also refuse the tags of the Release workflow,** whoever its bypass is, such as the administrator.

GitHub does not accept GitHub Actions as the bypass actor of such a rule. We tried on 2026-11-22 (issue #44), with a ruleset "Create release tags": the rule `{"type":"creation"}` on every tag, and the bypass actor `{"actor_id":15368,"actor_type":"Integration","bypass_mode":"always"}`, which is GitHub Actions. We sent it with `gh api --method POST repos/Zyniel/dss-plugin-clear-datasets-by-tags/rulesets --input <the ruleset>`. GitHub answered `422 Validation Failed`, "Actor GitHub Actions integration must be part of the ruleset source or owner organization", and created nothing.

## Private vulnerability reporting

The [security policy](../.github/SECURITY.md) relies on it.

```powershell
gh api --method PUT repos/Zyniel/dss-plugin-clear-datasets-by-tags/private-vulnerability-reporting
```

```powershell
gh api repos/Zyniel/dss-plugin-clear-datasets-by-tags/private-vulnerability-reporting
```

The check prints `{"enabled":true}`.
