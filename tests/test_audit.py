import csv
import tempfile
import unittest
from pathlib import Path
from csv_guardian.audit import audit
from csv_guardian.__main__ import main
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'test.csv'

    def check(self, content, **kwargs):
        self.path.write_bytes(content.encode('utf-8'))
        return audit(self.path, **kwargs)

    def test_clean(self):
        self.assertEqual(self.check('name,age\nAna,18\nIon,20\n')['issues'], [])

    def test_duplicate(self):
        r = self.check('a,b\n1,2\n1,2\n')
        self.assertEqual(r['issues'], [{'type':'duplicate_row','record':3,'first_record':2}])

    def test_missing_cell(self):
        self.assertEqual(self.check('a,b\n1,\n')['issue_counts'], {'blank_cell':1})

    def test_wrong_width(self):
        self.assertEqual(self.check('a,b\n1\n', delimiter=',')['issue_counts'], {'wrong_column_count':1})

    def test_empty(self):
        self.assertEqual(self.check('')['issue_counts'], {'missing_header':1})

    def test_header(self):
        self.assertEqual(self.check('a,A,\n1,2,3\n')['issue_counts'], {'blank_header':1,'duplicate_header':2})

    def test_semicolon_bom(self):
        r = self.check('\ufeffname;age\nAna;18\n')
        self.assertEqual(r['delimiter'], ';')
        self.assertEqual(r['columns'], ['name','age'])

    def test_multiline_quoted_field(self):
        r = self.check('a,b\n"hello\nworld",2\n')
        self.assertEqual(r['rows'],1)
        self.assertEqual(r['issues'],[])

    def test_multiline_example_record_number(self):
        example = Path(__file__).parent.parent / 'examples' / 'multiline.csv'
        r = audit(example)
        self.assertEqual(r['rows'], 2)
        self.assertEqual(r['issues'], [{'type':'blank_cell','record':3,'column':3}])

    def test_blank_row(self):
        r = self.check('a,b\n,\n', delimiter=',')
        self.assertEqual(r['issue_counts'], {'blank_cell':2,'blank_row':1})

    def test_malformed(self):
        with self.assertRaises(csv.Error):
            self.check('a,b\n"unclosed,2\n', delimiter=',')

    def test_cli_codes(self):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.check('a,b\n1,2\n')
            self.assertEqual(main([str(self.path),'--json']),0)
            self.check('a,b\n1,\n')
            self.assertEqual(main([str(self.path)]),1)
            self.assertEqual(main([str(self.path)+'.missing']),2)

if __name__ == '__main__':
    unittest.main()
