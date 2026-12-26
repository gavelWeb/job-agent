# Contributing to Job Agent

Thank you for considering a contribution. Job Agent is developed as a practical, Linux-first, local-AI-assisted vacancy collection and application-tracking project. Contributions should preserve data integrity, privacy and user control.

## Start here

1. Read the [README](README.md) for the project scope, architecture and setup.
2. Check [open issues](https://github.com/gavelWeb/job-agent/issues) and existing pull requests before starting work.
3. For defects, use the [bug report template](.github/ISSUE_TEMPLATE/bug_report.yml). For proposals, use the [feature request template](.github/ISSUE_TEMPLATE/feature_request.yml). For bounded work, use the [engineering task template](.github/ISSUE_TEMPLATE/task.yml).
4. Discuss significant design or schema changes in an issue before implementing them.

## Development principles

- Keep the application Linux-first and avoid unnecessary infrastructure dependencies.
- Prefer small, reviewable changes over unrelated rewrites.
- Keep local AI inference and model configuration separable from application logic.
- Treat extracted AI facts as untrusted until validated against source evidence.
- Preserve stable vacancy identity and user-maintained application information.
- Keep SQLite as the persistent data store unless a change is explicitly designed and reviewed.
- Keep users in control of vacancy selection and application submission.
- Document configuration, migration and operational consequences.

## Local development

Follow the installation and configuration steps in the README. Use an isolated Python environment and do not commit local runtime state.

Typical setup:

```bash
git clone --branch alpha https://github.com/gavelWeb/job-agent.git
cd job-agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Install any additional browser or system dependencies required by the component being changed. Use the project's current test suite and relevant commands; do not assume that a test has passed unless you ran it.

## Branch and commit workflow

1. Start from an up-to-date `alpha`.
2. Create a focused branch, for example `fix/parser-timeout`, `feature/export-validation` or `docs/contribution-guide`.
3. Make one logical change per commit where practical.
4. Use clear commit messages describing the change.
5. Keep generated databases, workbooks, logs, caches, virtual environments, credentials and personal documents out of commits.
6. Push the branch and open a pull request against `alpha`.

Do not force-push shared branches. Do not commit directly to `alpha` for normal feature or maintenance work; use a focused topic branch and a pull request.

## Tests and quality checks

- Run the tests relevant to the changed code.
- Add regression tests for fixed defects when practical.
- Check database and Excel synchronization changes for preservation of user-maintained fields.
- For parser changes, verify evidence validation and failure handling; do not weaken validation merely to make a test pass.
- For scraping changes, consider pagination, duplicate handling, rate limits and source availability.
- For configuration changes, update examples and documentation.
- Report exactly which checks were run and any that could not be run.

## Pull request review and merge

Read [Pull request guidelines](docs/PULL_REQUEST_GUIDELINES.md) and [review and merge instructions](docs/REVIEW_AND_MERGE.md). A pull request should be focused, explain its rationale, link related issues, document risks and provide test evidence.

A pull request is not considered ready merely because the code has been pushed. It must be reviewed, have required checks pass and satisfy the repository's merge policy.

## Security and privacy

Never commit passwords, API keys, access tokens, private candidate profiles, CVs, application correspondence, production/local SQLite databases, spreadsheets containing personal data or unredacted logs. Use synthetic data in tests and examples. Report security-sensitive issues privately to the repository maintainers rather than publishing exploit details in an issue.

## Documentation links

- [Issue guidelines](docs/ISSUE_GUIDELINES.md)
- [Pull request guidelines](docs/PULL_REQUEST_GUIDELINES.md)
- [Review and merge instructions](docs/REVIEW_AND_MERGE.md)
- [Issue templates](.github/ISSUE_TEMPLATE/)
- [Pull request template](.github/pull_request_template.md)
