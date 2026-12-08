"""Explicit, opt-in context for flagged records, never used for private reports."""
from .schema import normalize


class ReportContext:
    def __init__(self, mode, columns, header):
        if mode not in ('private', 'masked', 'full'):
            raise ValueError('Unknown report context mode')
        if isinstance(columns, str):
            raise ValueError('Context columns must be a sequence of column names')
        columns = list(columns or ())
        if mode == 'private':
            if columns:
                raise ValueError('Context columns require masked or full mode')
        elif not columns:
            raise ValueError('Select at least one context column explicitly')
        self.mode = mode
        self.selected = {}
        self.tokens = {}
        for name in columns:
            if not isinstance(name, str) or not normalize(name):
                raise ValueError('Context column names must be nonblank strings')
            matches = [i for i, cell in enumerate(header or []) if normalize(cell) == normalize(name)]
            if len(matches) != 1:
                raise ValueError('Each context column must match exactly one header')
            self.selected[matches[0]] = (header or [])[matches[0]]
            self.tokens[matches[0]] = {}

    def metadata(self):
        return {'mode': self.mode, 'columns': {str(i+1): name for i, name in self.selected.items()}}

    def for_row(self, row):
        result = {}
        for i in self.selected:
            if i >= len(row):
                value = {'state': 'missing'}
            elif not row[i].strip():
                value = {'state': 'blank'}
            elif self.mode == 'full':
                value = {'state': 'present', 'value': row[i]}
            else:
                mapping = self.tokens[i]
                if row[i] not in mapping:
                    mapping[row[i]] = f'VALUE-{len(mapping)+1}'
                value = {'state': 'present', 'token': mapping[row[i]]}
            result[str(i+1)] = value
        return result
