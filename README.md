# CSV Guardian Local

<img src="docs/logo.svg" alt="CSV Guardian shield logo" width="84">

[Windows build (v0.5.0)](https://github.com/bunazioapupsic-del/csv-guardian-local/actions/runs/48103854566) · [Open issues](https://github.com/bunazioapupsic-del/csv-guardian-local/issues) · [Website source](docs/index.html)

A lightweight, offline CSV quality checker for spreadsheet exports and data preparation. It never modifies the source file or sends data over the network. The core CSV checker has no third-party runtime dependencies. Excel support is optional.

## Quick start

Requires Python 3.10+. From the project folder:

```sh
python -m csv_guardian examples/sample.csv
python -m csv_guardian examples/sample.csv --json
python -m csv_guardian examples/sample.csv --delimiter ';'
```

Install from [PyPI](https://pypi.org/project/csv-guardian-local/):

```sh
python -m pip install "csv-guardian-local[excel]"
csv-guardian --version
csv-guardian-desktop
```

For development from a checkout, use `python -m pip install ".[excel]"`. The CSV-only package can be installed without the Excel extra.

## Checks

- Blank or repeated column headers (case-insensitive, trimmed)
- Inconsistent column counts
- Empty cells and rows
- Exact duplicate records
- Malformed quoting and decoding errors

Automatically tries comma, semicolon, tab and pipe delimiters; use `--delimiter` to override (use `tab` for tabs). UTF-8 and UTF-8 BOM are supported by default; use `--encoding cp1252` for legacy exports. The first record is treated as a header. Record numbers are logical CSV records, not physical line numbers. For example, in `examples/multiline.csv` the quoted note for Ana spans physical lines 2-3, so Ion's row on physical line 4 is record 3. Running `python -m csv_guardian examples/multiline.csv` reports `Record 3: blank_cell (column=3)` for Ion's empty score (exit code 1). By default the report does not contain cell values, but does include column names. Duplicate checks retain rows in memory; use smaller files when memory is limited. Delimiter detection is heuristic. Blank fields are warnings, not proof of invalid data.

Exit codes: 0 = no issues, 1 = issues found, 2 = input or usage error.

## Optional schema and report export (v0.2.0)

```sh
python -m csv_guardian examples/sample.csv --schema examples/schema.json --output report.json
```

Schema example:

```json
{
  "required_columns": ["name", "score"],
  "column_types": {"score": "integer"}
}
```

Column names are matched case-insensitively after trimming. Typed columns are also required. Supported types are `string` (any text), `integer` (signed or unsigned decimal digits), `number` (finite decimal, including exponent notation), and `boolean` (true/false, case-insensitive). Blank cells are reported by the original checks and skipped by type validation. Ambiguous duplicate headers are reported but not type-checked. Invalid schema files return exit code 2.

`--output` writes a UTF-8 JSON report to a new file only; existing files, including the input CSV, are never overwritten. It works independently of the `--json` console option. A new report may contain partial output if disk writes fail.

## Advanced column rules (v0.4.0)

Add `column_rules` to an optional JSON schema:

```json
{
  "required_columns": [
    "id",
    "score",
    "status"
  ],
  "column_types": {
    "score": "integer"
  },
  "column_rules": {
    "id": {
      "unique": true
    },
    "score": {
      "min": 0,
      "max": 100
    },
    "status": {
      "allowed_values": [
        "active",
        "inactive"
      ]
    }
  }
}
```

Try the example from a source checkout:

```sh
python -m csv_guardian examples/advanced.csv --schema examples/advanced-schema.json --html advanced-report.html
```

It reports three issues: a score outside the range, a repeated ID and a status outside the allowed list. The same rules work in the desktop app and for XLSX worksheets.

- `unique`: when true, reports repeated nonblank values and the first matching logical record. Comparison trims whitespace but is case-sensitive; numeric-looking text such as "01" and "1" remains distinct.
- `min` and `max`: optional inclusive finite numeric bounds; nonnumeric values are reported as invalid types. If a column type is specified, it must be integer or number.
- `allowed_values`: nonempty list of permitted strings, trimmed and case-sensitive.
- Columns with rules are required. Blank cells use the existing blank-cell check; ambiguous duplicate headers are reported but not checked against rules. Private reports omit offending cell values and allowed-value lists, but may contain column and worksheet names.
- Multiple checks can report the same record. Uniqueness checks retain distinct values in memory.

The original schema format remains supported.

## Collaboration and report privacy (v0.5.0)

Private mode remains the default. To discuss flagged records without sharing an entire spreadsheet, select only the columns needed for context:

```sh
csv-guardian examples/advanced.csv --schema examples/advanced-schema.json --context masked --context-column id --html review.html
```

Masked mode substitutes per-report, per-column opaque tokens such as VALUE-1 for nonblank values. It reveals repeated exact values and blank/missing states, but does not include any characters from the original value. Tokens are not stable across reports and do not guarantee anonymity. Full mode includes the original selected values; use it only when authorized. Both modes add context only to flagged data records, never to every row. Header names and worksheet names are still visible. Context columns must match exactly one header (case-insensitive after trimming). Use repeated `--context-column` flags for multiple columns; the GUI accepts comma-separated names (use CLI for headers containing commas).

For example, an authorized user can include a non-sensitive reference ID in full mode while leaving all other fields hidden. CLI console output and exported reports use the selected mode; review before sharing. Private mode rejects context-column options rather than silently ignoring them.

## Headless CLI and automation

No GUI, display server or Tkinter required for the CLI. Use it in CI, pre-import checks or scripts. Install `csv-guardian-local` (add the Excel extra for XLSX). Exit codes: 0 clean, 1 findings, 2 inspection or argument error. See [CI and pre-import examples](docs/automation.md). Do not upload reports containing private data to public CI artifacts.

## Batch audits, cleanup and file comparison (v0.6.0 development)

```sh
csv-guardian-batch exports/ extra.xlsx --schema schema.json --output batch.json
csv-guardian-clean incoming.csv cleaned.csv --drop-blank-rows --drop-duplicate-rows
csv-guardian-compare last-month.csv this-month.csv --key id
```

**Batch auditing** checks files one after another and independently. Pass files or folders; a folder adds its `.csv` and `.xlsx` files in name order (not subfolders). The console shows a short summary per file; `--json` prints the full result. Saved JSON reports are numbered in input order and contain no filenames or paths, including for errors. Exit codes: 0 all clean, 1 findings, 2 any failure. XLSX uses the active worksheet. Reports may still contain column and worksheet names. All reports stay in memory for the batch; keep the batch size reasonable.

**Cleanup** is CSV-only and opt-in. It removes entirely blank records and/or exact repeated data records, keeping the header and the first occurrence, and lists the logical record numbers it removed so you can review them. It never guesses missing values, changes cell strings, fixes formulas, or overwrites the input or an existing destination. CSV quoting and line endings can change. Duplicates may be intentional. Formulas are not sanitized for spreadsheet applications. A disk-write error may leave a partial new output. Re-audit the new copy before importing.

**Comparison** shows what changed between two CSV or XLSX files: added and removed columns, plus added and removed records. With `--key` (a column that identifies each record, such as `id`), it also lists changed records and which columns changed, and reports blank or repeated keys. Without `--key`, records are compared as whole rows on the shared columns, so a changed row counts as one removed and one added record. Column order and row order do not matter. Output contains record numbers and column names only, never cell values. Exit codes: 0 identical, 1 differences, 2 error. Both files are loaded into memory.

These commands are in the development branch, not in older PyPI versions.

## Desktop and native Excel (v0.3.0)

Install Python 3.10+ with Tkinter (on some Linux systems install python3-tk separately). For native XLSX support:

```sh
python -m pip install ".[excel]"
python desktop.py
```

The desktop app supports file browsing, an optional schema, worksheet selection, a CSV delimiter selector (Auto, comma, semicolon, tab or pipe; v0.6.0), a responsive background analysis task, light/dark themes and HTML/JSON report export. It shows the first 2,000 issues; exported reports contain all detected issues.

CLI example:

```sh
python -m csv_guardian workbook.xlsx --sheet Data --html report.html
```

Excel inspection uses the active worksheet unless a sheet name is given. The first row is the header. Formula expressions are treated as text, not executed or recalculated; values are converted to strings. Formatted blank rows and columns within worksheet dimensions may appear as issues. XLSX only (not legacy XLS or XLSM); worksheets over two million cells are rejected. Inspect trusted workbooks only. Reports may reveal column names and worksheet names, so review them before sharing.

HTML reports are standalone, with issue breakdown meters, an escaped details table and automatic system color scheme. No scripts or remote assets. Existing reports are never overwritten. The Windows build workflow publishes an unsigned executable as a downloadable Actions artifact after a successful run; Windows may show a SmartScreen warning. No installer or signed binary is provided.



## Tests

```sh
python -m unittest discover -s tests -v
```

## Privacy, accessibility and project policies

See [project policies](docs/policies.html) for privacy, terms, cookies, pricing, deletion and contact information. The app has no account, payment, newsletter or telemetry feature. GitHub Pages is hosted by GitHub, which logs visitor IP addresses for security. The project does not add a cookie banner for tracking it does not perform. See [launch checklist](docs/launch-checklist.md) for the scope and remaining reviews.

Desktop keyboard shortcuts: Ctrl+Enter analyzes the selected file; Ctrl+L clears the active report when available. Clearing does not delete input or exported files or guarantee secure memory erasure. Delete exports separately when no longer needed. Website and desktop accessibility improvements are not a certification.

## Security and maintenance

See [SECURITY.md](SECURITY.md) for responsible vulnerability reporting. Automated CodeQL analysis, weekly Python dependency checks and OpenSSF Scorecard assess the repository and its dependencies. Dependabot proposes weekly dependency updates for review. Workflow action references are pinned to commit SHAs; publication still requires a manual main-branch workflow run.

[Security dashboard](https://github.com/bunazioapupsic-del/csv-guardian-local/security) · [Workflow runs](https://github.com/bunazioapupsic-del/csv-guardian-local/actions) · [OpenSSF Scorecard results (once available)](https://securityscorecards.dev/viewer/?uri=github.com/bunazioapupsic-del/csv-guardian-local)

## Contributions

See CONTRIBUTING.md. This is an early-stage project; real-world samples (synthetic or anonymized only), bug fixes, tests and documentation improvements are welcome.

Initial implementation prepared with ChatGPT assistance.

License: MIT.
