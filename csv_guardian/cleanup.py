"""Opt-in CSV cleanup to a new file, never in place."""
import argparse
import csv
import json
import sys
from pathlib import Path


def clean_csv(source, destination, *, drop_blank=False, drop_duplicates=False,
              delimiter=None, encoding='utf-8-sig'):
    """Keep the header and original cell strings; remove only explicitly requested rows."""
    source, destination = Path(source), Path(destination)
    if source.suffix.lower() != '.csv' or destination.suffix.lower() != '.csv':
        raise ValueError('Cleanup supports CSV input and CSV output only')
    if not drop_blank and not drop_duplicates:
        raise ValueError('Select at least one cleanup operation')
    with source.open(encoding=encoding, newline='') as stream:
        if delimiter is None:
            sample = stream.read(8192)
            stream.seek(0)
            try:
                delimiter = csv.Sniffer().sniff(sample, delimiters=',;\t|').delimiter
            except csv.Error:
                delimiter = ','
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        header = next(reader, None)
        if not header or not any(cell.strip() for cell in header):
            raise ValueError('CSV must have a nonblank header')
        rows = []
        seen = set()
        counts = {'input_rows': 0, 'written_rows': 0, 'blank_rows_removed': 0,
                  'duplicate_rows_removed': 0}
        # Logical record numbers (header = 1) so users can review exactly what was removed.
        removed = {'blank': [], 'duplicate': []}
        for record, row in enumerate(reader, 2):
            counts['input_rows'] += 1
            if drop_blank and (not row or all(not cell.strip() for cell in row)):
                counts['blank_rows_removed'] += 1
                removed['blank'].append(record)
                continue
            key = tuple(row)
            if drop_duplicates and key in seen:
                counts['duplicate_rows_removed'] += 1
                removed['duplicate'].append(record)
                continue
            if drop_duplicates:
                seen.add(key)
            rows.append(row)
    # Parse completely before creating output. Exclusive creation also refuses
    # existing symlinks/hardlinks and the original input path.
    with destination.open('x', encoding=encoding, newline='') as stream:
        writer = csv.writer(stream, delimiter=delimiter, lineterminator='\r\n')
        writer.writerow(header)
        writer.writerows(rows)
    counts['written_rows'] = len(rows)
    counts['removed_records'] = removed
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description='Create a new CSV with explicitly selected cleanup operations.')
    parser.add_argument('source')
    parser.add_argument('destination')
    parser.add_argument('--drop-blank-rows', action='store_true')
    parser.add_argument('--drop-duplicate-rows', action='store_true')
    parser.add_argument('--delimiter', choices=[',', ';', 'tab', '|'])
    parser.add_argument('--encoding', default='utf-8-sig')
    args = parser.parse_args(argv)
    try:
        result = clean_csv(args.source, args.destination, drop_blank=args.drop_blank_rows,
                           drop_duplicates=args.drop_duplicate_rows, encoding=args.encoding,
                           delimiter='\t' if args.delimiter == 'tab' else args.delimiter)
    except (OSError, UnicodeError, csv.Error, LookupError, ValueError) as exc:
        print(f'Cleanup failed: {type(exc).__name__}: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
