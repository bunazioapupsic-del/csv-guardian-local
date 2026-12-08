"""Compile optional JSON rules for CSV and XLSX columns."""
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

TYPES = {'string', 'integer', 'number', 'boolean'}
RULES = {'unique', 'min', 'max', 'allowed_values'}


def normalize(name):
    return name.strip().casefold()


def numeric_value(value):
    try:
        number = Decimal(value)
        return number if number.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def _bound(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('Range bounds must be finite JSON numbers')
    number = numeric_value(str(value))
    if number is None:
        raise ValueError('Range bounds must be finite JSON numbers')
    return number


def compile_schema(schema):
    """Validate and normalize column definitions without modifying the input."""
    if not isinstance(schema, dict) or set(schema) - {'required_columns', 'column_types', 'column_rules'}:
        raise ValueError('Schema must contain only required_columns, column_types and/or column_rules')
    required = schema.get('required_columns', [])
    types = schema.get('column_types', {})
    rules = schema.get('column_rules', {})
    if not isinstance(required, list) or not all(isinstance(x, str) and normalize(x) for x in required):
        raise ValueError('required_columns must be a list of nonblank strings')
    if not isinstance(types, dict):
        raise ValueError('column_types must be an object')
    if not isinstance(rules, dict):
        raise ValueError('column_rules must be an object')
    normalized = {}
    for name, kind in types.items():
        if not isinstance(name, str) or not normalize(name) or not isinstance(kind, str) or kind not in TYPES:
            raise ValueError('Invalid column name or type in column_types')
        key = normalize(name)
        if key in normalized:
            raise ValueError('Duplicate normalized column name in column_types')
        normalized[key] = kind

    compiled = {}
    for name, settings in rules.items():
        if not isinstance(name, str) or not normalize(name):
            raise ValueError('Invalid column name in column_rules')
        key = normalize(name)
        if key in compiled:
            raise ValueError('Duplicate normalized column name in column_rules')
        if not isinstance(settings, dict) or not settings or set(settings) - RULES:
            raise ValueError('Invalid or empty column rule')
        rule = {}
        if 'unique' in settings:
            if not isinstance(settings['unique'], bool):
                raise ValueError('unique must be a boolean')
            rule['unique'] = settings['unique']
        for bound in ('min', 'max'):
            if bound in settings:
                rule[bound] = _bound(settings[bound])
        if 'min' in rule and 'max' in rule and rule['min'] > rule['max']:
            raise ValueError('min cannot be greater than max')
        if ('min' in rule or 'max' in rule) and normalized.get(key) in {'string', 'boolean'}:
            raise ValueError('Numeric range rules require an integer or number column type, or no explicit type')
        if 'allowed_values' in settings:
            values = settings['allowed_values']
            if not isinstance(values, list) or not values or not all(isinstance(v, str) and v.strip() for v in values):
                raise ValueError('allowed_values must be a nonempty list of nonblank strings')
            rule['allowed_values'] = frozenset(v.strip() for v in values)
        compiled[key] = rule
    return set(map(normalize, required)) | set(normalized) | set(compiled), normalized, compiled


def validate_schema(schema):
    """Return required columns and types, retaining the original API."""
    required, types, _ = compile_schema(schema)
    return required, types


def load_schema(path):
    with Path(path).open(encoding='utf-8-sig') as stream:
        schema = json.load(stream)
    compile_schema(schema)
    return schema


def matches(value, kind):
    value = value.strip()
    if kind == 'string':
        return True
    if kind == 'integer':
        return re.fullmatch(r'[+-]?[0-9]+', value) is not None
    if kind == 'boolean':
        return value.casefold() in {'true', 'false'}
    return numeric_value(value) is not None
