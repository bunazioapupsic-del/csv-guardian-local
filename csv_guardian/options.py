"""Small helpers shared by the CLI and the desktop app (no GUI imports)."""
from pathlib import Path

# Desktop labels -> delimiter characters. 'Auto' keeps automatic detection.
DELIMITER_LABELS = {'Auto': None, 'Comma (,)': ',', 'Semicolon (;)': ';', 'Tab': '\t', 'Pipe (|)': '|'}


def resolve_delimiter(label, path):
    """Return the delimiter for audit_file, or None for automatic detection.

    A fixed delimiter only applies to CSV files; XLSX inputs must use Auto.
    """
    if label not in DELIMITER_LABELS:
        raise ValueError(f'Unknown delimiter option: {label}')
    delimiter = DELIMITER_LABELS[label]
    if delimiter is not None and Path(path).suffix.lower() == '.xlsx':
        raise ValueError('A delimiter only applies to CSV files. Choose Auto for Excel workbooks.')
    return delimiter
