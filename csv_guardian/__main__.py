"""Command-line interface."""
import argparse
import csv
import json
import sys
from .audit import audit


def main(argv=None):
    parser = argparse.ArgumentParser(description='Check CSV files locally for common data issues.')
    parser.add_argument('file', help='CSV file to inspect')
    parser.add_argument('--delimiter', choices=[',', ';', 'tab', '|'], help='Override detection')
    parser.add_argument('--encoding', default='utf-8-sig')
    parser.add_argument('--json', action='store_true', help='Print JSON instead of text')
    args = parser.parse_args(argv)
    try:
        report = audit(args.file, '\t' if args.delimiter == 'tab' else args.delimiter, args.encoding)
    except (OSError, UnicodeError, csv.Error, LookupError) as exc:
        print(f'Cannot inspect CSV: {exc}', file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        print(f"Rows: {report['rows']} | Columns: {len(report['columns'])} | Issues: {len(report['issues'])}")
        for issue in report['issues']:
            details = ', '.join(f'{k}={v}' for k, v in issue.items() if k not in ('type', 'record'))
            print(f"Record {issue['record']}: {issue['type']}" + (f' ({details})' if details else ''))
    return int(bool(report['issues']))


if __name__ == '__main__':
    sys.exit(main())
