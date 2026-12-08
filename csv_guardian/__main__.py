"""Command-line interface."""
import argparse
import csv
import json
import sys
from pathlib import Path
from .audit import audit
from .schema import load_schema


def main(argv=None):
    parser = argparse.ArgumentParser(description='Check CSV files locally for common data issues.')
    parser.add_argument('file', help='CSV file to inspect')
    parser.add_argument('--delimiter', choices=[',', ';', 'tab', '|'], help='Override detection')
    parser.add_argument('--encoding', default='utf-8-sig')
    parser.add_argument('--json', action='store_true', help='Print JSON instead of text')
    parser.add_argument('--schema', help='JSON column validation rules')
    parser.add_argument('--output', help='Create a new JSON report file (never overwrite)')
    args = parser.parse_args(argv)
    try:
        schema = load_schema(args.schema) if args.schema else None
        report = audit(args.file, '\t' if args.delimiter == 'tab' else args.delimiter, args.encoding, schema)
        if args.output:
            with Path(args.output).open('x', encoding='utf-8') as stream:
                json.dump(report, stream, ensure_ascii=True, indent=2)
                stream.write('\n')
    except (OSError, UnicodeError, csv.Error, LookupError, ValueError) as exc:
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
