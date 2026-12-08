import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from csv_guardian.audit import audit_rows
from csv_guardian.workbook import audit_file
from csv_guardian.report import render_html
from csv_guardian.__main__ import main


class ContextTests(unittest.TestCase):
    rows = [['id', 'secret', 'score'], ['customer-abc', 'hidden-value', 'bad'],
            ['customer-abc', 'other-secret', 'bad'], ['customer-xyz', 'private', '10']]
    schema = {'column_types': {'score': 'integer'}}

    def check(self, mode='private', columns=None):
        return audit_rows(self.rows, schema=self.schema, context_mode=mode, context_columns=columns)

    def test_private_unchanged(self):
        r = self.check()
        self.assertNotIn('context_policy', r)
        self.assertNotIn('context', r['issues'][0])
        self.assertNotIn('customer-abc', json.dumps(r))

    def test_masked_equal_values(self):
        r = self.check('masked', [' ID '])
        self.assertEqual(r['issues'][0]['context']['1']['token'], r['issues'][1]['context']['1']['token'])
        self.assertNotIn('customer-abc', json.dumps(r))
        self.assertNotIn('hidden-value', json.dumps(r))
        self.assertEqual(len(r['issues']), 2)

    def test_full_only_selected_flagged(self):
        r = self.check('full', ['id'])
        self.assertEqual(r['issues'][0]['context']['1']['value'], 'customer-abc')
        encoded = json.dumps(r)
        for text in ('hidden-value', 'customer-xyz', 'other-secret'):
            self.assertNotIn(text, encoded)

    def test_invalid_selections(self):
        for mode, columns in [('private', ['id']), ('masked', []), ('full', ['missing']), ('unknown', ['id'])]:
            with self.subTest(mode=mode, columns=columns), self.assertRaises(ValueError):
                self.check(mode, columns)

    def test_duplicate_headers_rejected(self):
        with self.assertRaises(ValueError):
            audit_rows([['id','ID'], ['x','y']], context_mode='masked', context_columns=['id'])

    def test_blank_missing_states(self):
        r = audit_rows([['id','note'],[''],['x','']], context_mode='masked', context_columns=['id','note'])
        self.assertEqual(r['issues'][0]['context']['1'], {'state':'blank'})
        self.assertEqual(r['issues'][0]['context']['2'], {'state':'missing'})

    def test_header_issue_has_no_context(self):
        r = audit_rows([['id',''],['x','1']], context_mode='masked', context_columns=['id'])
        self.assertNotIn('context', r['issues'][0])

    def test_html_escapes_full_values(self):
        r = audit_rows([['id','score'],['<script>','bad']], schema=self.schema,
                       context_mode='full', context_columns=['id'])
        html = render_html(r)
        self.assertIn('&lt;script&gt;',html)
        self.assertNotIn('<script>',html)
        self.assertIn('Context mode: full',html)

    def test_cli_masked_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'data.csv'
            p.write_text('id,score\nprivate-id,\n',encoding='utf-8')
            out = StringIO()
            with redirect_stdout(out), redirect_stderr(StringIO()):
                self.assertEqual(main([str(p),'--json','--context','masked','--context-column','id']),1)
            r = json.loads(out.getvalue())
            self.assertEqual(r['issues'][0]['context']['1']['token'],'VALUE-1')
            self.assertNotIn('private-id',out.getvalue())

    def test_xlsx_context(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest('Excel extra not installed')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'data.xlsx'
            book = Workbook()
            book.active.append(['id','score'])
            book.active.append(['secret-id',None])
            book.save(path)
            book.close()
            r = audit_file(path, context_mode='masked', context_columns=['id'])
            self.assertEqual(r['issues'][0]['context']['1']['token'],'VALUE-1')
            self.assertNotIn('secret-id',json.dumps(r))
