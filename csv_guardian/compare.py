"""Compare two CSV/XLSX files locally. Reports positions and column names, never cell values."""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from .report import write_report
from .schema import normalize

CELL_LIMIT = 2_000_000


def read_table(path, *, delimiter=None, encoding='utf-8-sig', sheet=None):
    """Return (header, rows) for a CSV file or one XLSX worksheet. Nothing is modified."""
    path = Path(path)
    if path.suffix.lower() == '.xlsx':
        if delimiter is not None:
            raise ValueError('A delimiter does not apply to XLSX files')
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise ValueError('Excel support requires: pip install ".[excel]"') from exc
        from zipfile import BadZipFile
        from openpyxl.utils.exceptions import InvalidFileException
        try:
            book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
        except (BadZipFile, InvalidFileException, KeyError) as exc:
            raise ValueError('Invalid or unsupported XLSX workbook') from exc
        try:
            if sheet is not None and sheet not in book.sheetnames:
                raise ValueError(f'Worksheet not found: {sheet}')
            ws = book[sheet] if sheet is not None else book.active
            if ws is None or not hasattr(ws, 'iter_rows'):
                raise ValueError('Selected sheet is not a worksheet')
            rows, cells = [], 0
            for row in ws.iter_rows(values_only=True):
                cells += len(row)
                if cells > CELL_LIMIT:
                    raise ValueError('Worksheet exceeds the 2 million cell inspection limit')
                rows.append(['' if value is None else str(value) for value in row])
        finally:
            book.close()
    else:
        if sheet is not None:
            raise ValueError('A worksheet can only be selected for XLSX files')
        with path.open(encoding=encoding, newline='') as stream:
            if delimiter is None:
                sample = stream.read(8192)
                stream.seek(0)
                try:
                    delimiter = csv.Sniffer().sniff(sample, delimiters=',;\t|').delimiter
                except csv.Error:
                    delimiter = ','
            rows = list(csv.reader(stream, delimiter=delimiter, strict=True))
    if not rows or not any(cell.strip() for cell in rows[0]):
        raise ValueError('File must have a nonblank header')
    return rows[0], rows[1:]


def _column_index(header, name):
    matches = [col for col, value in enumerate(header) if normalize(value) == normalize(name)]
    if len(matches) != 1:
        raise ValueError(f'Key column must match exactly one header: {name}')
    return matches[0]


def _cell(row, col):
    return row[col] if col < len(row) else ''


def compare_tables(old, new, *, key=None):
    """Compare (header, rows) pairs. Record numbers are logical and include the header (first data record = 2)."""
    old_header, old_rows = old
    new_header, new_rows = new
    old_names = {normalize(name): col for col, name in enumerate(old_header) if name.strip()}
    new_names = {normalize(name): col for col, name in enumerate(new_header) if name.strip()}
    result = {
        'mode': 'key' if key else 'row',
        'columns': {
            'added': [name for name in new_header if name.strip() and normalize(name) not in old_names],
            'removed': [name for name in old_header if name.strip() and normalize(name) not in new_names],
        },
        'rows': {'old': len(old_rows), 'new': len(new_rows)},
    }
    shared = [name for name in old_names if name in new_names]
    if key:
        result['key_column'] = old_header[_column_index(old_header, key)].strip()
        old_key, new_key = _column_index(old_header, key), _column_index(new_header, key)
        problems = {'blank_keys': {'old': [], 'new': []}, 'duplicate_keys': {'old': [], 'new': []}}

        def index(rows, col, side):
            found = {}
            for record, row in enumerate(rows, 2):
                value = _cell(row, col).strip()
                if not value:
                    problems['blank_keys'][side].append(record)
                elif value in found:
                    problems['duplicate_keys'][side].append(record)
                else:
                    found[value] = record
            return found

        old_index, new_index = index(old_rows, old_key, 'old'), index(new_rows, new_key, 'new')
        changed = []
        for value, old_record in old_index.items():
            new_record = new_index.get(value)
            if new_record is None:
                continue
            old_row, new_row = old_rows[old_record - 2], new_rows[new_record - 2]
            columns = [old_header[old_names[name]].strip() for name in shared
                       if _cell(old_row, old_names[name]) != _cell(new_row, new_names[name])]
            if columns:
                changed.append({'old_record': old_record, 'new_record': new_record, 'columns': columns})
        result['added_records'] = sorted(record for value, record in new_index.items() if value not in old_index)
        result['removed_records'] = sorted(record for value, record in old_index.items() if value not in new_index)
        result['changed_records'] = changed
        result['key_problems'] = problems
        unmatched = sum(len(v) for group in problems.values() for v in group.values())
    else:
        # Row mode compares whole records on shared columns as multisets.
        def keyed(header, rows, names):
            groups = defaultdict(list)
            for record, row in enumerate(rows, 2):
                groups[tuple(_cell(row, names[name]) for name in shared)].append(record)
            return groups
        old_groups, new_groups = keyed(old_header, old_rows, old_names), keyed(new_header, new_rows, new_names)
        removed, added = [], []
        for value, records in old_groups.items():
            extra = len(records) - len(new_groups.get(value, ()))
            if extra > 0:
                removed.extend(records[-extra:])
        for value, records in new_groups.items():
            extra = len(records) - len(old_groups.get(value, ()))
            if extra > 0:
                added.extend(records[-extra:])
        result['added_records'] = sorted(added)
        result['removed_records'] = sorted(removed)
        result['changed_records'] = []
        unmatched = 0
    result['summary'] = {
        'added_columns': len(result['columns']['added']),
        'removed_columns': len(result['columns']['removed']),
        'added_records': len(result['added_records']),
        'removed_records': len(result['removed_records']),
        'changed_records': len(result['changed_records']),
        'key_problems': unmatched,
    }
    result['identical'] = not any(result['summary'].values())
    return result


def compare_files(old_path, new_path, *, key=None, delimiter=None, encoding='utf-8-sig', sheet=None):
    old = read_table(old_path, delimiter=None if Path(old_path).suffix.lower() == '.xlsx' else delimiter,
                     encoding=encoding, sheet=sheet if Path(old_path).suffix.lower() == '.xlsx' else None)
    new = read_table(new_path, delimiter=None if Path(new_path).suffix.lower() == '.xlsx' else delimiter,
                     encoding=encoding, sheet=sheet if Path(new_path).suffix.lower() == '.xlsx' else None)
    return compare_tables(old, new, key=key)


def _records(numbers, limit=20):
    shown = ', '.join(str(number) for number in numbers[:limit])
    return shown + (f' (+{len(numbers) - limit} more)' if len(numbers) > limit else '')


def format_summary(result):
    s = result['summary']
    if result['identical']:
        return f"Identical: {result['rows']['old']} records, same columns."
    lines = [f"Records: {result['rows']['old']} -> {result['rows']['new']} | Added: {s['added_records']} | "
             f"Removed: {s['removed_records']} | Changed: {s['changed_records']}"]
    if result['columns']['added']:
        lines.append('New columns: ' + ', '.join(result['columns']['added']))
    if result['columns']['removed']:
        lines.append('Removed columns: ' + ', '.join(result['columns']['removed']))
    if result['added_records']:
        lines.append('Added records (new file): ' + _records(result['added_records']))
    if result['removed_records']:
        lines.append('Removed records (old file): ' + _records(result['removed_records']))
    for item in result['changed_records'][:20]:
        lines.append(f"Changed: old record {item['old_record']} -> new record {item['new_record']} "
                     f"({', '.join(item['columns'])})")
    if len(result['changed_records']) > 20:
        lines.append(f"... {len(result['changed_records']) - 20} more changed records; use --json or --output.")
    if s['key_problems']:
        lines.append(f"Key problems (blank or repeated keys, not compared): {s['key_problems']}")
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Compare two CSV or XLSX files locally (no cell values are shown).')
    parser.add_argument('old', help='Earlier CSV or XLSX file')
    parser.add_argument('new', help='Later CSV or XLSX file')
    parser.add_argument('--key', help='Column that identifies a record (e.g. id); enables changed-cell detection')
    parser.add_argument('--delimiter', choices=[',', ';', 'tab', '|'])
    parser.add_argument('--encoding', default='utf-8-sig')
    parser.add_argument('--sheet', help='Worksheet name for XLSX inputs')
    parser.add_argument('--json', action='store_true', help='Print JSON instead of a summary')
    parser.add_argument('--output', help='New JSON report file; never overwrites')
    args = parser.parse_args(argv)
    try:
        result = compare_files(args.old, args.new, key=args.key, encoding=args.encoding, sheet=args.sheet,
                               delimiter='\t' if args.delimiter == 'tab' else args.delimiter)
        if args.output:
            write_report(args.output, result)
    except (OSError, UnicodeError, csv.Error, LookupError, ValueError) as exc:
        print(f'Cannot compare files: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, indent=2) if args.json else format_summary(result))
    return 0 if result['identical'] else 1


if __name__ == '__main__':
    sys.exit(main())
