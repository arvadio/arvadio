## What changes for someone using Arvadio?
<!-- Give a before-and-after example. Link an issue with “Fixes #…” if applicable. -->

## How can a reviewer try it?
<!-- List commands, sample input, expected results and checks you couldn't run. Include screenshots for UI changes. -->

## Compatibility and data handling
<!-- For changes to storage, sharing, identity or the public API, describe migration and rollback. Omit this section if unrelated. -->

- [ ] I reviewed the changes, including any generated files, and signed off my commits with `git commit -s`.
- [ ] I included relevant tests or explained how I verified a documentation-only change.

## Review checklist

- [ ] I linked a reproducible example and listed the Python and provider versions I tested.
- [ ] For a streaming change I checked the first chunk, completion, cancellation and the next turn.
- [ ] For a recovery change I checked both the successful fallback and a failure that must propagate.
- [ ] I removed prompts, personal data, credentials and temporary share links from examples and logs.
- [ ] I updated affected guides and included a screenshot for visible changes.

Mark unrelated checks as N/A in the review notes.
