# Publishing to PyPI

The distribution name is `csv-guardian-local`. Check that it is available before registering it. If the name belongs to another project, do not publish under that name.

The repository maintainer must create and verify a PyPI account with two-factor authentication. Add a pending Trusted Publisher at https://pypi.org/manage/account/publishing/:

- PyPI project name: csv-guardian-local
- Repository owner: bunazioapupsic-del
- Repository name: csv-guardian-local
- Workflow filename: publish-pypi.yml
- Environment name: pypi

Review the repository's GitHub Actions environment settings and restrict publishing to the main branch. Enable deployment approval if available. After reviewing the code and tests, manually run the Publish to PyPI workflow on main. Never share credentials or API tokens. A successful upload makes that version public; the same version cannot be uploaded again.

Before each later publication, update the version and changelog, verify tests, and review the source and build dependencies.

Official instructions: https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/

## Repository rename (completed)

The GitHub repository is now `bunazioapupsic-del/csv-guardian-local`. The PyPI distribution remains `csv-guardian-local`. Use the exact current GitHub slug in the existing PyPI project's Trusted Publisher settings. Once the correct publisher is registered, remove obsolete publisher entries. Verify the GitHub Pages deployment and publishing environment before the next manual release.
