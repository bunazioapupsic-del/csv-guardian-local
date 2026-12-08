# Release preparation — v0.5.0

The v0.5.0 source passed the six automated workflows at commit 8c383c498de9cbc707afc6df1e2c61184aa45a96. The Windows artifact for that commit is approximately 13 MB compressed, unsigned and not manually verified.

## Highlights

- Opt-in masked or explicitly selected raw report context, private mode by default.
- Headless CLI examples for automation and pre-import checks.
- Transparent project policies, keyboard shortcuts, accessible report markup and clear-results control.
- 61 configured automated tests, including privacy and website checks.
- All features remain free, offline and MIT-licensed.

## Maintainer checklist

- Repository spelling corrected; links updated. Verify the hosted site and any external announcement links.
- Configure the existing PyPI project's Trusted Publisher with the exact final GitHub repository name.
- Check the latest main-branch CI and verify GitHub Pages at the new URL.
- Review and manually smoke-test the Windows build; keep the unsigned warning visible.
- Manually run Publish to PyPI on main once, after the above reviews. Do not publish the same version twice.
- Create a GitHub prerelease with tag v0.5.0 targeting the reviewed main commit; optionally attach the reviewed executable ZIP from that commit.
- Keep v0.6.0 changes in their separate development PR until v0.5.0 is published.

Current verified Windows build: https://github.com/bunazioapupsic-del/csv-guardian-local/actions/runs/48103854566

PyPI: https://pypi.org/project/csv-guardian-local/
