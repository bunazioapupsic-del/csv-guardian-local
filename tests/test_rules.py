import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from csv_guardian import __version__
from csv_guardian.__main__ import main
from csv_guardian.audit import audit, audit_rows
from csv_guardian.schema import compile_schema, load_schema, validate_schema


class ColumnRulesTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / 'data.csv'

    def check(self, content, rules, types=None):
        self.path.write_text(content, encoding='utf-8')
        return audit(self.path, delimiter=',', schema={'column_rules': rules, 'column_types': types or {}})

    def test_unique_normalized_header_and_trimmed_values(self):
        r = self.check(' ID ,note\nx,1\n x ,2\nX,3\n', {'id': {'unique': True}})
        self.assertEqual(r['issues'], [{'type':'duplicate_value','record':3,'column':1,'first_record':2}])

    def test_unique_false(self):
        r = self.check('id,note\nx,1\nx,2\n', {'id': {'unique': False}})
        self.assertEqual(r['issues'], [])

    def test_allowed_case_sensitive(self):
        r = self.check('status,note\n active ,1\nActive,2\n', {'status': {'allowed_values':['active','inactive']}})
        self.assertEqual(r['issues'], [{'type':'disallowed_value','record':3,'column':1}])

    def test_inclusive_range(self):
        r = self.check('score,note\n0,a\n100,b\n-1,c\n100.1,d\n', {'score': {'min':0,'max':100}})
        self.assertEqual(r['issues'], [{'type':'out_of_range','record':4,'column':1},
                                       {'type':'out_of_range','record':5,'column':1}])

    def test_range_numeric_without_explicit_type(self):
        r = self.check('score,note\nNaN,a\nhello,b\n1e2,c\n', {'score': {'max':100}})
        self.assertEqual(r['issue_counts'], {'invalid_type':2})

    def test_no_duplicate_type_diagnostic(self):
        r = self.check('score,note\nbad,a\n10.5,b\n', {'score': {'min':0}}, {'score':'integer'})
        self.assertEqual(r['issue_counts'], {'invalid_type':2})

    def test_missing_rule_column(self):
        r = self.check('a,b\n1,2\n', {'missing':{'unique':True}})
        self.assertEqual(r['issue_counts'], {'missing_required_column':1})

    def test_blank_values_skipped(self):
        r = self.check('score,note\n,a\n ,b\n', {'score':{'unique':True,'min':0,'allowed_values':['1']}})
        self.assertEqual(r['issue_counts'], {'blank_cell':2})

    def test_duplicate_header_skips_rule(self):
        r = self.check('a,A\nx,x\n', {'a':{'min':0}})
        self.assertEqual(r['issue_counts'], {'duplicate_header':2})

    def test_invalid_configurations(self):
        bad = [
            {'column_rules': []},
            {'column_rules': {'a':{}}},
            {'column_rules': {'a':{'unknown':True}}},
            {'column_rules': {'a':{'unique':1}}},
            {'column_rules': {'a':{'allowed_values':[]}}},
            {'column_rules': {'a':{'allowed_values':[1]}}},
            {'column_rules': {'a':{'min':True}}},
            {'column_rules': {'a':{'min':'1'}}},
            {'column_rules': {'a':{'max':float('inf')}}},
            {'column_rules': {'a':{'min':2,'max':1}}},
            {'column_rules': {'a':{'unique':True},' A ':{'unique':True}}},
            {'column_rules': {'a':{'min':0}},'column_types':{'a':'boolean'}},
        ]
        for schema in bad:
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                compile_schema(schema)

    def test_original_schema_api(self):
        required, types = validate_schema({'column_types':{' Age ':'integer'}})
        self.assertEqual(required, {'age'})
        self.assertEqual(types, {'age':'integer'})

    def test_shared_row_engine(self):
        r = audit_rows([['id'],['A'],['B'],['A']], schema={'column_rules':{'id':{'unique':True}}})
        self.assertEqual(r['issue_counts'], {'duplicate_row':1,'duplicate_value':1})

    def test_advanced_example(self):
        root = Path(__file__).parent.parent / 'examples'
        r = audit(root/'advanced.csv', schema=load_schema(root/'advanced-schema.json'))
        self.assertEqual(r['rows'],4)
        self.assertEqual(r['issue_counts'],{'disallowed_value':1,'duplicate_value':1,'out_of_range':1})

    def test_version_flag(self):
        out = StringIO()
        with redirect_stdout(out), self.assertRaises(SystemExit) as cm:
            main(['--version'])
        self.assertEqual(cm.exception.code,0)
        self.assertIn(__version__,out.getvalue())

    def test_report_does_not_include_cell_values(self):
        r = self.check('id,score\nsecret,9999\nsecret,8888\n', {'id':{'unique':True},'score':{'max':100}})
        encoded = json.dumps(r)
        for secret in ('secret','9999','8888'):
            self.assertNotIn(secret,encoded)
