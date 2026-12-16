# Pull request guidelines

Pull requests should be focused, testable and straightforward to review. Open them against `main` unless a maintainer has agreed on another target.

## Before opening a pull request

- [ ] An issue exists for non-trivial work, or the PR explains why one is unnecessary.
- [ ] The branch is based on the current `main`.
- [ ] The change addresses one coherent objective.
- [ ] Relevant tests have been added or updated.
- [ ] Relevant tests and quality checks have been run.
- [ ] Documentation, examples and configuration references are updated.
- [ ] Database/schema changes include a migration or a clearly documented migration plan.
- [ ] Excel synchronization changes preserve user-maintained application fields.
- [ ] AI extraction changes retain evidence validation and traceability.
- [ ] No generated, private or machine-specific files are included.

## Scope and implementation

Prefer minimal changes with clear boundaries. Avoid mixing formatting-only changes, dependency upgrades and functional changes unless they are inseparable. Explain any intentional behaviour change, compatibility impact, data migration or operational requirement.

Do not silently change model assumptions, scoring semantics, database schema or user-facing workflow. Describe the old and new behaviour in the PR.

## Test evidence

List the exact commands executed and summarize their results. Include relevant test output when it helps reviewers. Clearly identify checks that were not run and why. Never claim that CI or a local test passed without evidence.

## Documentation

Update the README or component documentation when setup, configuration, commands, architecture, data formats or user-visible behaviour changes. Keep examples free of real personal data and secrets.

## Ready for review

Use the repository pull request template. Link related issues, summarize the implementation, describe risks and provide validation evidence. Mark the PR as draft while work is incomplete; mark it ready only when it is reviewable.

See [review and merge instructions](REVIEW_AND_MERGE.md) for reviewer responsibilities and merge requirements.
