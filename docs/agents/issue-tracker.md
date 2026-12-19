# Issue tracker: GitHub

Issues and specs are GitHub issues. Use the `gh` CLI from the clone, which gives it the repo.

- **Read an issue**: `gh issue view <number> --json number,title,body,labels,comments`. Use `--json`. Piped, as in the shell of an agent, `gh issue view <number> --comments` prints only the comments, without the title and the body: for an issue with none, it prints nothing and exits 0. Issues and PRs share one number sequence: when `#42` is no issue, it is `gh pr view 42`.
- **List issues**: `gh issue list --state open --json number,title,body,labels,comments --jq '[.[] | {number, title, body, labels: [.labels[].name], comments: [.comments[].body]}]'`, with `--label` and `--state` filters.
- **Sub-issue**: `gh issue create --parent <parent>`, or `gh issue edit <parent> --add-sub-issue <child>` afterwards.
- **Blocking**: GitHub's native issue dependencies, which its UI shows: `gh issue create --blocked-by <blocker>`, or `gh issue edit <child> --add-blocked-by <blocker>` afterwards. `gh issue view <n> --json blockedBy` lists the blockers.
- **Close an issue**: work closes through pull requests. The merge into `main` closes each issue that the description names with its own keyword: `Closes #42`, or, for a spec built on one integration branch, the spec and all its tickets, `Closes #42, closes #43, closes #44`. GitHub links 10 issues at most to a pull request: close the others by hand after the merge. When each ticket of a spec has its own pull request, the last one also closes the spec. An issue that no pull request resolves, such as a ticket of Wayfinding, below, closes by hand.

When a skill says "publish to the issue tracker", create a GitHub issue. "Fetch the ticket" is **Read an issue** above.

**PRs as a request surface: no.** `/triage` reads this flag: it triages issues only, not external PRs.

## Wayfinding

The map of `/wayfinder` is one issue labelled `wayfinder:map`. Its tickets are its sub-issues, blocked by each other through native dependencies.

- **Frontier**: the open sub-issues of the map (`gh issue view <map> --json subIssues`) with no assignee and no open issue in their `blockedBy`. The first in map order wins.
- **Claim**: `gh issue edit <n> --add-assignee @me`, the first write of the session.
- **Resolve**: `gh issue comment <n> --body "<answer>"`, then `gh issue close <n>`, then a pointer to it, its gist and its link, in the Decisions-so-far of the map.
