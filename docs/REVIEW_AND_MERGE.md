# Review and merge instructions

These instructions define the expected review path for changes proposed to `main`. Repository branch protection and required status checks, when configured, take precedence over this document.

## Author responsibilities

Before requesting review, the author should:

1. Confirm the PR targets the correct base branch.
2. Explain the problem, implementation and user-visible impact.
3. Link related issues.
4. Provide exact test commands and results.
5. Document configuration, schema, migration, privacy and operational implications.
6. Remove generated files, secrets and personal data.
7. Resolve straightforward review feedback and explain any proposed alternative.

Keep the PR focused. Split unrelated work rather than expanding the review indefinitely.

## Reviewer checklist

Reviewers should assess:

- **Correctness:** Does the change solve the stated problem without introducing regressions?
- **Evidence and data integrity:** Are source facts validated? Are stable identifiers and user-maintained records preserved?
- **Security and privacy:** Are inputs handled safely? Are secrets and personal information excluded?
- **Reliability:** Are errors, retries, partial failures and edge cases handled appropriately?
- **Compatibility:** Are configuration, dependencies, database changes and existing workflows considered?
- **Tests:** Do tests cover the changed behaviour and important regressions?
- **Maintainability:** Is the implementation understandable and consistent with the existing architecture?
- **Documentation:** Are user and operator instructions accurate and complete?

Reviewers should distinguish blocking defects from optional suggestions. Explain blocking requests with a concrete reason and, where possible, a reproducible example.

## Review outcomes

- **Approve:** The change is acceptable and required checks pass.
- **Request changes:** A correctness, security, data-integrity, compatibility or quality issue must be addressed before merge.
- **Comment:** Feedback is non-blocking or requests clarification.

The author should respond to review comments and resolve threads only after the concern has been addressed. A reviewer should re-check material follow-up changes.

## Merge requirements

Merge only when:

- The PR is not a draft.
- Required reviews have been obtained, if configured.
- Required CI/status checks pass.
- Blocking review comments are resolved.
- Conflicts with the base branch are resolved.
- The PR description and linked issue accurately describe the delivered work.

Use the repository's enabled merge strategy. Prefer squash merging for a focused PR when it preserves a clear project history; use another strategy when maintainers have a reason to retain individual commits. Do not bypass required checks or branch protection.

## After merge

- Confirm the PR is merged into the intended base branch.
- Confirm linked issues close as expected.
- Delete the feature branch when it is no longer needed.
- Follow up on release notes, migrations or operational steps documented in the PR.
- Do not delete historical records or user data as part of routine cleanup.
