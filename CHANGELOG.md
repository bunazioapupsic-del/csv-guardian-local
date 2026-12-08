# Changelog

## 0.6.0 (development)

- Add separate headless batch auditing for CSV and XLSX with per-file status.
- Add explicit CSV cleanup into a new file: remove blank and exact duplicate rows.
- Add eleven regression tests. All features remain free under MIT.

## 0.5.0

- Add project policies, keyboard navigation, accessible report markup, and a local clear-results control.

- Add opt-in selected-column context for flagged records in private, masked and full modes.
- Preserve the default private report structure. Masked tokens expose equality, not original characters.
- Add CLI and desktop context controls and HTML context notices.
- Document headless CLI integration in CI and pre-import scripts.
- Changes inspired by community feedback on r/SideProject.

## 0.4.0

- Validate unique IDs, inclusive numeric ranges and allowed column values in CSV and XLSX.
- Keep existing schema behavior and omit offending cell values from diagnostics.
- Add an advanced synthetic example, fifteen regression tests and a CLI version flag.
- Improve package metadata and installation documentation.
- Include the multiline CSV example and record-number regression test contributed by @haseemajaz in PR #3.

## 0.3.0

- Desktop app with file selection, light/dark themes and background analysis.
- Optional native XLSX inspection, worksheet selection and shared schema validation.
- Standalone escaped HTML reports with issue breakdown.
- Windows executable build workflow and eleven additional tests.

## 0.2.0

- Validate required columns and column types using optional JSON schemas.
- Export JSON reports without overwriting existing files.
- Add nine regression tests and a sample schema.
- Preserve existing CSV checks and exit codes.

## 0.1.0

- Initial offline CSV auditor, documentation, MIT license and automated tests.

Development is AI-assisted.
