"""Headless batch audits with independent per-file results."""
import argparse
import csv
import json
import sys
from pathlib import Path

from .report import write_report
from .schema import load_schema
from .workbook import audit_file

SUPPORTED_SUFFIXES = ('.csv', '.xlsx')


def expand_inputs(paths):
    """Expand folders into their CSV/XLSX files (sorted, not recursive); keep files as given."""
    expanded = []
    for path in paths:
        path = Path(path)
        if path.is_dir():
            expanded.extend(sorted(child for child in path.iterdir()
                                   if child.is_file() and child.suffix.lower() in SUPPORTED_SUFFIXES))
        else:
            expanded.append(path)
    return expanded


def audit_batch(paths, *, schema=None, encoding='utf-8-sig', delimiter=None):
    """Return private reports in input order, including failures."""
    results = []
    for index, path in enumerate(paths, 1):
        try:
            report = audit_file(path, schema=schema, encoding=encoding,
                                delimiter=None if Path(path).suffix.lower() == '.xlsx' else delimiter)
            results.append({'file_number': index, 'status': 'findings' if report['issues'] else 'clean',
                            'report': report})
        except (OSError, UnicodeError, csv.Error, LookupError, ValueError) as exc:
            # Avoid copying exception strings, file paths or raw values into shared reports.
            results.append({'file_number': index, 'status': 'error', 'error_type': type(exc).__name__})
    summary = {status: sum(item['status'] == status for item in results)
               for status in ('clean', 'findings', 'error')}
    return {'summary': summary, 'files': results}


def format_summary(result, paths):
    """Human-readable console summary. File names are shown locally only, never written to reports."""
    summary = result['summary']
    lines = [f"Files: {len(result['files'])} | Clean: {summary['clean']} | "
             f"With findings: {summary['findings']} | Errors: {summary['error']}"]
    for item, path in zip(result['files'], paths):
        label = f"#{item['file_number']} {Path(path).name}"
        if item['status'] == 'error':
            lines.append(f"{label}: error ({item['error_type']})")
        else:
            report = item['report']
            counts = ', '.join(f'{kind}={count}' for kind, count in report['issue_counts'].items())
            lines.append(f"{label}: {item['status']} | records={report['rows']} | issues={len(report['issues'])}"
                         + (f' ({counts})' if counts else ''))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Audit multiple CSV and XLSX files locally.')
    parser.add_argument('files', nargs='+', help='Files or folders (folders: their .csv/.xlsx files, sorted)')
    parser.add_argument('--schema', help='Shared JSON validation schema')
    parser.add_argument('--encoding', default='utf-8-sig')
    parser.add_argument('--delimiter', choices=[',', ';', 'tab', '|'])
    parser.add_argument('--json', action='store_true', help='Print the JSON result instead of a summary')
    parser.add_argument('--output', help='New JSON report file; never overwrites')
    args = parser.parse_args(argv)
    try:
        paths = expand_inputs(args.files)
        if not paths:
            raise ValueError('No CSV or XLSX files found')
        schema = load_schema(args.schema) if args.schema else None
        result = audit_batch(paths, schema=schema, encoding=args.encoding,
                             delimiter='\t' if args.delimiter == 'tab' else args.delimiter)
        if args.output:
            write_report(args.output, result)
    except (OSError, UnicodeError, csv.Error, LookupError, ValueError) as exc:
        print(f'Batch setup failed: {type(exc).__name__}', file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, indent=2) if args.json else format_summary(result, paths))
    return 2 if result['summary']['error'] else int(bool(result['summary']['findings']))


if __name__ == '__main__':
    sys.exit(main())
