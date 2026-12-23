# 2.1.0 follows 2.0.0-beta, and 2.0.0 is never released

After 2.0.0-beta, the Clear Datasets by Tags macro changed again: its tag texts moved to a variant, the Clear Datasets by Tags (CSV) macro, which refuses a call that 2.0.0-beta accepted, and the recap of every macro got a new layout. A released version never changes (ADR-0004), so they could not join 2.0.0-beta. On 2026-12-06, the maintainer chose to release them as 2.1.0, without `-beta`: the variant and the new recap are new features since 2.0.0-beta, `Y` in the [runbook](../dev/releasing.md), and 2.1.0 needs no change to the release process. 2.1.0 is the first version 2 without `-beta`. 2.0.0 is never released.

## Considered options

- **2.0.0,** as planned since ADR-0005: the version that 2.0.0-beta came before. Not chosen.
- **A second beta, `2.0.0-beta.2`:** in semantic versioning, it comes between 2.0.0-beta and 2.0.0. But `release.py` accepts only `X.Y.Z` and `X.Y.Z-beta`: the release process would have changed first.
- **Another beta of a form the process accepts, `2.0.1-beta` or `2.1.0-beta`:** each comes after 2.0.0 too, so 2.0.0 would not have been released either, and one more pre-release would have come before a version without `-beta`.

## Consequences

- 2.1.0 refuses a tag text given to the Clear Datasets by Tags macro, which 2.0.0-beta accepted, without a major version: only a pre-release accepted it (`CODING_STANDARDS.md`, ADR-0007).
- Most users update from 1.0.3 straight to 2.1.0. The notes of 2.1.0 first send them to "[Update from version 1](../install.md#update-from-version-1)", which gives the steps that 2.0.0-beta needs too.
- No tag 2.0.0 exists, and Prepare release now refuses 2.0.0, which does not come after the version of `plugin.json`. 2.0.0 is not an abandoned version: an abandoned version has a tag.
