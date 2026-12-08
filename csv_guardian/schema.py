"""Validate optional JSON rules for CSV columns."""
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

TYPES = {'string', 'integer', 'number', 'boolean'}


def normalize(name):
    return name.strip().casefold()


def validate_schema(schema):
    if not isinstance(schema, dict) or set(schema) - {'required_columns', 'column_types'}:
        raise ValueError('Schema must be an object with required_columns and/or column_types')
    required = schema.get('required_columns', [])
    types = schema.get('column_types', {})
    if not isinstance(required, list) or not all(isinstance(x, str) and normalize(x) for x in required):
        raise ValueError('required_columns must be a list of nonblank strings')
    if not isinstance(types, dict):
        raise ValueError('column_types must be an object')
    normalized = {}
    for name, kind in types.items():
        if not isinstance(name, str) or not normalize(name) or not isinstance(kind, str) or kind not in TYPES:
            raise ValueError('Invalid column name or type in column_types')
        key = normalize(name)
        if key in normalized:
            raise ValueError('Duplicate normalized column name in column_types')
        normalized[key] = kind
    return set(map(normalize, required)) | set(normalized), normalized


def load_schema(path):
    with Path(path).open(encoding='utf-8-sig') as stream:
        schema = json.load(stream)
    validate_schema(schema)
    return schema


def matches(value, kind):
    value = value.strip()
    if kind == 'string':
        return True
    if kind == 'integer':
        return re.fullmatch(r'[+-]?[0-9]+', value) is not None
    if kind == 'boolean':
        return value.casefold() in {'true', 'false'}
    try:
        return Decimal(value).is_finite()
    except InvalidOperation:
        return False
