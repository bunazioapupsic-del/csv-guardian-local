# CSV Guardian Local

A lightweight, offline CSV quality checker for spreadsheet exports and data preparation. It never modifies the source file or sends data over the network. No runtime dependencies.

## Quick start

Requires Python 3.10+. From the project folder:

```sh
python -m csv_guardian examples/sample.csv
python -m csv_guardian examples/sample.csv --json
python -m csv_guardian examples/sample.csv --delimiter ';'
```

Optional installation: `python -m pip install .`, then `csv-guardian file.csv`.

## Checks

- Blank or repeated column headers (case-insensitive, trimmed)
- Inconsistent column counts
- Empty cells and rows
- Exact duplicate records
- Malformed quoting and decoding errors

Automatically tries comma, semicolon, tab and pipe delimiters; use `--delimiter` to override (use `tab` for tabs). UTF-8 and UTF-8 BOM are supported by default; use `--encoding cp1252` for legacy exports. The first record is treated as a header. Record numbers are logical CSV records, not physical line numbers. The report does not contain cell values, but does include column names. Duplicate checks retain rows in memory; use smaller files when memory is limited. Delimiter detection is heuristic. Blank fields are warnings, not proof of invalid data.

Exit codes: 0 = no issues, 1 = issues found, 2 = input or usage error.

## Tests

```sh
python -m unittest discover -s tests -v
```

## Contributions

See CONTRIBUTING.md. This is an early-stage project; real-world samples (synthetic or anonymized only), bug fixes, tests and documentation improvements are welcome.

Initial implementation prepared with ChatGPT assistance.

License: MIT.
