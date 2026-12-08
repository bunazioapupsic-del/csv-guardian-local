"""Read native XLSX spreadsheets locally using the optional Excel extra."""
from pathlib import Path
from .audit import audit, audit_rows


def audit_file(path, *, delimiter=None, encoding='utf-8-sig', schema=None, sheet=None, context_mode='private', context_columns=None):
    """Inspect CSV or one XLSX worksheet, without saving changes."""
    if Path(path).suffix.lower() != '.xlsx':
        if sheet is not None:
            raise ValueError('A worksheet can only be selected for XLSX files')
        return audit(path, delimiter, encoding, schema, context_mode=context_mode, context_columns=context_columns)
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
        if ws.max_row and ws.max_column and ws.max_row * ws.max_column > 2_000_000:
            raise ValueError('Worksheet exceeds the 2 million cell inspection limit')

        def rows():
            count = 0
            for row in ws.iter_rows(values_only=True):
                count += len(row)
                if count > 2_000_000:
                    raise ValueError('Worksheet exceeds the 2 million cell inspection limit')
                yield ['' if value is None else str(value) for value in row]

        report = audit_rows(rows(), schema=schema, context_mode=context_mode, context_columns=context_columns)
        report['sheet'] = ws.title
        return report
    finally:
        book.close()
