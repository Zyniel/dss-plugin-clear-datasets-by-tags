# Category tags are typed, not picked from a list

The Clear Datasets by Tags macro had two "Cat. Tags" lists, one for the included tags and one for the excluded tags. A script filled them with the category tags of the datasets of the project, and the plugin setting "Tag categories" limited them to some categories. They are gone, with the setting and the script: a category tag is typed as DSS writes it, `<category>:<value>`, in the included or the excluded tags, in a list or as tag text. The lists gave each list of tags one more field, their setting needed an administrator, and the maintainer found that they needed an administrator account to work. The Dataiku docs do not say whose rights the script runs with ([verification](../dev/verification.md), row 19, was only checked as an administrator).

A call that still sends a value in `included_category_tags` or `excluded_category_tags` is refused, like a form that is not valid, and nothing changes. We rejected ignoring them: the excluded category tags of a scenario would vanish, and a real run would clear the datasets they protected. We rejected merging them as before: two parameters that no form shows and no doc describes would stay in the code for good.

## Consequences

- Calls that worked before are refused, so the change needs a major version: version 2, from 2.0.0-beta.
- An empty list, which old forms saved in each Cat. Tags field, is not refused.
- The Dataiku docs do not say whether a scenario step still sends the value it saved for a field that the form no longer has. If DSS drops it, the refusal cannot catch it, and the excluded category tags of the step are lost without a word. The notes of 2.0.0-beta say to move them into the excluded tags before updating, and [verification](../dev/verification.md) records what DSS does.
- A typo in a typed category tag, such as `Stage: Raw` for `Stage:Raw`, shows only as a form tag on no dataset: a notice, and the run goes on (ADR-0002). The simulation is the guard.
