# Publishing to PyPI

The distribution name is `csv-guardian-local`. Check that it is available before registering it. If the name belongs to another project, do not publish under that name.

The repository maintainer must create and verify a PyPI account with two-factor authentication. Add a pending Trusted Publisher at https://pypi.org/manage/account/publishing/:

- PyPI project name: csv-guardian-local
- Repository owner: bunazioapupsic-del
- Repository name: cvs-guardian-local (current GitHub slug; use csv-guardian-local if corrected before publishing)
- Workflow filename: publish-pypi.yml
- Environment name: pypi

Review the repository's GitHub Actions environment settings and restrict publishing to the main branch. Enable deployment approval if available. After reviewing the code and tests, manually run the Publish to PyPI workflow on main. Never share credentials or API tokens. A successful upload makes that version public; the same version cannot be uploaded again.

Before each later publication, update the version and changelog, verify tests, and review the source and build dependencies.

Official instructions: https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/

## Planned repository rename

Current slug: cvs-guardian-local. Proposed spelling correction: csv-guardian-local. The PyPI package name stays csv-guardian-local in either case. Do not change package name or publish during migration.

1. Confirm the new slug is available in GitHub Settings > General. Rename the repository there (maintainer only).
2. Update PyPI's existing project Trusted Publisher configuration to the new exact repository name; retain owner, workflow filename and environment. Remove the old publisher only after the new entry is configured. If necessary use the PyPI project settings to perform the migration.
3. Verify the new GitHub Pages address and update repository/website links in source, metadata, documentation and promotion drafts. GitHub repository redirects do not guarantee Pages redirects.
4. Recheck CI, Pages, security settings and publishing environment. Publish the next reviewed version only after the new publisher is configured. Do not attempt to overwrite an already published version.
5. Update public announcement links where feasible; do not recreate the old repository name.
