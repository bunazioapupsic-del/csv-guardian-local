"""Audit CSV files without changing them or uploading data."""
import csv
from collections import Counter
from pathlib import Path
from .context import ReportContext
from .schema import compile_schema, matches, normalize, numeric_value


def audit(path, delimiter=None, encoding='utf-8-sig', schema=None, *, context_mode='private', context_columns=None):
    """Return a JSON-compatible report. Record numbers include the header."""
    with Path(path).open(encoding=encoding, newline='') as stream:
        sample = stream.read(8192)
        stream.seek(0)
        if delimiter is None:
            try:
                delimiter = csv.Sniffer().sniff(sample, delimiters=',;\t|').delimiter
            except csv.Error:
                delimiter = ','
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        return audit_rows(reader, delimiter, schema, context_mode=context_mode, context_columns=context_columns)


def audit_rows(rows, delimiter=None, schema=None, *, context_mode='private', context_columns=None):
    """Audit an iterable of string records (first record is the header)."""
    required, types, rules = compile_schema(schema if schema is not None else {})
    reader = iter(rows)
    header = next(reader, None)
    report = {'delimiter': delimiter, 'columns': header or [], 'rows': 0,
              'issues': [], 'issue_counts': {}}
    context = ReportContext(context_mode, context_columns, header)
    if context_mode != 'private':
        report['context_policy'] = context.metadata()
    row = None
    row_context = None
    counts = Counter()
    def issue(kind, record, **details):
        nonlocal row_context
        if context_mode != 'private' and record > 1 and row is not None:
            if row_context is None:
                row_context = context.for_row(row)
            details['context'] = row_context
        counts[kind] += 1
        report['issues'].append({'type': kind, 'record': record, **details})
    present = {normalize(name) for name in (header or [])}
    for name in sorted(required - present):
        issue('missing_required_column', 1, column_name=name)
    if header is None:
        issue('missing_header', 1)
    else:
        names = Counter(name.strip().casefold() for name in header if name.strip())
        for col, name in enumerate(header, 1):
            if not name.strip():
                issue('blank_header', 1, column=col)
            elif names[name.strip().casefold()] > 1:
                issue('duplicate_header', 1, column=col)
        if not header:
            issue('missing_header', 1)
        typed = {col: types[normalize(name)] for col, name in enumerate(header)
                 if normalize(name) in types and names[normalize(name)] == 1}
        constrained = {col: rules[normalize(name)] for col, name in enumerate(header)
                       if normalize(name) in rules and names[normalize(name)] == 1}
        seen_values = {col: {} for col, rule in constrained.items() if rule.get('unique')}
        seen = {}
        for record, row in enumerate(reader, 2):
            row_context = None
            report['rows'] += 1
            if len(row) != len(header):
                issue('wrong_column_count', record, expected=len(header), actual=len(row))
            if not row or all(not cell.strip() for cell in row):
                issue('blank_row', record)
            for col, cell in enumerate(row, 1):
                if not cell.strip():
                    issue('blank_cell', record, column=col)
            for col, kind in typed.items():
                if col < len(row) and row[col].strip() and not matches(row[col], kind):
                    issue('invalid_type', record, column=col + 1, expected_type=kind)
            for col, rule in constrained.items():
                if col >= len(row) or not row[col].strip():
                    continue
                value = row[col].strip()
                if col in seen_values:
                    first = seen_values[col].get(value)
                    if first is not None:
                        issue('duplicate_value', record, column=col + 1, first_record=first)
                    else:
                        seen_values[col][value] = record
                if 'allowed_values' in rule and value not in rule['allowed_values']:
                    issue('disallowed_value', record, column=col + 1)
                if 'min' in rule or 'max' in rule:
                    if col in typed and not matches(value, typed[col]):
                        continue  # already reported invalid_type
                    number = numeric_value(value)
                    if number is None:
                        issue('invalid_type', record, column=col + 1, expected_type='number')
                    elif ('min' in rule and number < rule['min']) or ('max' in rule and number > rule['max']):
                        issue('out_of_range', record, column=col + 1)
            key = tuple(row)
            if key in seen:
                issue('duplicate_row', record, first_record=seen[key])
            else:
                seen[key] = record
    report['issue_counts'] = dict(sorted(counts.items()))
    return report
