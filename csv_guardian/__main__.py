"""Command-line interface."""
import argparse
import csv
import json
import sys
from . import __version__
from .workbook import audit_file
from .report import write_report
from .schema import load_schema


def main(argv=None):
    parser = argparse.ArgumentParser(description='Check CSV and XLSX files locally for common data issues.')
    parser.add_argument('--version', action='version', version=f'CSV Guardian Local {__version__}')
    parser.add_argument('file', help='CSV or XLSX file to inspect')
    parser.add_argument('--delimiter', choices=[',', ';', 'tab', '|'], help='Override detection')
    parser.add_argument('--encoding', default='utf-8-sig')
    parser.add_argument('--json', action='store_true', help='Print JSON instead of text')
    parser.add_argument('--schema', help='JSON column validation rules')
    parser.add_argument('--output', help='Create a new JSON report file (never overwrite)')
    parser.add_argument('--sheet', help='Excel worksheet name (default: active worksheet)')
    parser.add_argument('--html', help='Create a new HTML report (never overwrite)')
    args = parser.parse_args(argv)
    try:
        schema = load_schema(args.schema) if args.schema else None
        report = audit_file(args.file, delimiter='\t' if args.delimiter == 'tab' else args.delimiter,
                            encoding=args.encoding, schema=schema, sheet=args.sheet)
        if args.output:
            write_report(args.output, report)
        if args.html:
            write_report(args.html, report, format='html')
    except (OSError, UnicodeError, csv.Error, LookupError, ValueError) as exc:
        print(f'Cannot inspect file: {exc}', file=sys.stderr)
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
