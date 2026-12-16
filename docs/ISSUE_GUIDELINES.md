# Issue guidelines

Use GitHub issues to record reproducible defects, concrete feature proposals and bounded engineering tasks. Search existing issues first and add information to an existing discussion when it covers the same problem.

## Bug reports

Use the **Bug report** form. Include:

- A concise description of the observed defect.
- The expected and actual behaviour.
- Minimal, reproducible steps.
- The relevant commit or version.
- Operating system, Python version and relevant runtime/model details.
- A short, redacted traceback or log excerpt when useful.

A good report isolates one problem. If the behaviour is intermittent, state how often it occurs and what conditions appear to trigger it. Do not attach full databases, workbooks, CVs or private application records.

## Feature requests

Use the **Feature request** form. Explain:

1. The user need or limitation.
2. The outcome and behaviour expected.
3. Why existing functionality does not solve the problem.
4. Important compatibility, privacy, performance or migration considerations.

Separate unrelated proposals into separate issues.

## Engineering tasks

Use the **Engineering task** form for work with a defined outcome and acceptance criteria. Break large initiatives into smaller tasks where possible. Identify dependencies and risks rather than treating an unbounded idea as a single implementation task.

## Labels and discussion

Maintainers may adjust labels, scope, priority and milestones after triage. Keep discussion technical and respectful. If an issue is no longer relevant, explain why before closing it.

## Sensitive information

Do not publish secrets, tokens, passwords, private candidate details, CVs, application correspondence, production databases or unredacted logs. Replace sensitive values with placeholders. For a suspected security vulnerability, contact the repository maintainers privately instead of posting exploit instructions publicly.

## Issue readiness checklist

- [ ] The title describes one clear problem or outcome.
- [ ] Existing issues and documentation were checked.
- [ ] The report contains enough context to act on.
- [ ] Reproduction steps and expected behaviour are included for bugs.
- [ ] Acceptance criteria are included for tasks.
- [ ] Private information and secrets have been removed.
