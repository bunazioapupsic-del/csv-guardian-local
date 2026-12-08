import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from csv_guardian.audit import audit
from csv_guardian.__main__ import main
from csv_guardian.schema import validate_schema


class SchemaTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / 'data.csv'

    def check(self, content, schema):
        self.path.write_text(content, encoding='utf-8')
        return audit(self.path, schema=schema, delimiter=',')

    def test_required_normalized(self):
        r = self.check(' Name ,score\nAna,10\n', {'required_columns': ['name', 'id']})
        self.assertEqual(r['issues'], [{'type': 'missing_required_column', 'record': 1, 'column_name': 'id'}])

    def test_valid_types(self):
        r = self.check('a,b,c,d\n-2,1e-3,TRUE,text\n', {'column_types': {'a':'integer','b':'number','c':'boolean','d':'string'}})
        self.assertEqual(r['issues'], [])

    def test_invalid_types(self):
        r = self.check('a,b,c\n2.0,NaN,yes\n', {'column_types': {'a':'integer','b':'number','c':'boolean'}})
        self.assertEqual(r['issue_counts'], {'invalid_type': 3})
        self.assertEqual([i['column'] for i in r['issues']], [1, 2, 3])

    def test_blank_not_double_counted(self):
        r = self.check('a,b\n,3\n', {'column_types': {'a':'integer'}})
        self.assertEqual(r['issue_counts'], {'blank_cell': 1})

    def test_missing_typed_column(self):
        r = self.check('a,b\n1,2\n', {'column_types': {'c':'integer'}})
        self.assertEqual(r['issue_counts'], {'missing_required_column': 1})

    def test_duplicate_header_skips_ambiguous_type(self):
        r = self.check('a,A\nx,y\n', {'column_types': {'a':'integer'}})
        self.assertEqual(r['issue_counts'], {'duplicate_header': 2})

    def test_invalid_schema(self):
        for schema in (None, [], {'unknown': []}, {'required_columns': 'x'}, {'column_types': {'a': []}}, {'column_types': {'a':'number',' A ':'integer'}}):
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                validate_schema(schema)

    def test_export_and_no_overwrite(self):
        self.path.write_text('a,b\n1,x\n', encoding='utf-8')
        schema = self.root / 'schema.json'
        schema.write_text(json.dumps({'column_types': {'b':'integer'}}), encoding='utf-8')
        out = self.root / 'report.json'
        args = [str(self.path), '--schema', str(schema), '--output', str(out)]
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(main(args), 1)
            before = out.read_bytes()
            self.assertEqual(json.loads(before)['issue_counts'], {'invalid_type': 1})
            self.assertEqual(main(args), 2)
            self.assertEqual(out.read_bytes(), before)
            self.assertEqual(main([str(self.path), '--output', str(self.path)]), 2)
            self.assertEqual(self.path.read_text(), 'a,b\n1,x\n')

    def test_bad_schema_cli(self):
        self.path.write_text('a\n1\n', encoding='utf-8')
        schema = self.root / 'schema.json'
        schema.write_text('{', encoding='utf-8')
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(main([str(self.path), '--schema', str(schema)]), 2)
