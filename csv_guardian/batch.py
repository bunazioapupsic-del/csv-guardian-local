"""Headless batch audits with independent per-file results."""
import argparse
import csv
import json
import sys
from pathlib import Path

from .report import write_report
from .schema import load_schema
from .workbook import audit_file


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


def main(argv=None):
    parser = argparse.ArgumentParser(description='Audit multiple CSV and XLSX files locally.')
    parser.add_argument('files', nargs='+', help='Files in report order')
    parser.add_argument('--schema', help='Shared JSON validation schema')
    parser.add_argument('--encoding', default='utf-8-sig')
    parser.add_argument('--delimiter', choices=[',', ';', 'tab', '|'])
    parser.add_argument('--output', help='New JSON report file; never overwrites')
    args = parser.parse_args(argv)
    try:
        schema = load_schema(args.schema) if args.schema else None
        result = audit_batch(args.files, schema=schema, encoding=args.encoding,
                             delimiter='\t' if args.delimiter == 'tab' else args.delimiter)
        if args.output:
            write_report(args.output, result)
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (OSError, UnicodeError, csv.Error, LookupError, ValueError) as exc:
        print(f'Batch setup failed: {type(exc).__name__}', file=sys.stderr)
        return 2
    return 2 if result['summary']['error'] else int(bool(result['summary']['findings']))


if __name__ == '__main__':
    sys.exit(main())
