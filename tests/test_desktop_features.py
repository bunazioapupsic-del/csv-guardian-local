import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from csv_guardian.__main__ import main
from csv_guardian.report import render_html, write_report
from csv_guardian.workbook import audit_file

try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / 'test.csv'
        self.path.write_text('a,b\n1,\n', encoding='utf-8')

    def test_html_escapes_header_and_details(self):
        report = {'columns':['<script>alert(1)</script>'], 'rows':1,
                  'issues':[{'record':1,'type':'x','column_name':'<img src=x>'}],
                  'issue_counts':{'x':1}, 'sheet':'<sheet>'}
        html = render_html(report)
        self.assertNotIn('<script>', html)
        self.assertNotIn('<img src=x>', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('&lt;sheet&gt;', html)
        self.assertIn('<meter', html)

    def test_report_exclusive(self):
        result = audit_file(self.path)
        target = self.root / 'report.html'
        write_report(target, result, format='html')
        before = target.read_bytes()
        with self.assertRaises(FileExistsError):
            write_report(target, result, format='html')
        self.assertEqual(before, target.read_bytes())

    def test_cli_html_and_json(self):
        h, j = self.root/'report.html', self.root/'report.json'
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(main([str(self.path),'--html',str(h),'--output',str(j)]),1)
        self.assertIn('blank_cell', h.read_text())
        self.assertEqual(json.loads(j.read_text())['issue_counts'], {'blank_cell':1})

    def test_clean_report(self):
        result = {'columns':['a'], 'rows':1, 'issues':[], 'issue_counts':{}}
        self.assertIn('No issues detected', render_html(result))

    def test_sheet_rejected_for_csv(self):
        with self.assertRaises(ValueError):
            audit_file(self.path, sheet='Data')


@unittest.skipIf(Workbook is None, 'Install Excel extra to run workbook tests')
class WorkbookTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/'test.xlsx'
        book = Workbook()
        ws = book.active
        ws.title = 'Data'
        ws.append(['name','score'])
        ws.append(['Ana',10])
        ws.append(['Ion',None])
        ws.append(['Ana',10])
        second = book.create_sheet('Other')
        second.append(['id'])
        second.append([1])
        book.save(self.path)
        book.close()

    def test_active_sheet(self):
        before = self.path.read_bytes()
        result = audit_file(self.path)
        self.assertEqual(result['sheet'],'Data')
        self.assertEqual(result['rows'],3)
        self.assertEqual(result['issue_counts'],{'blank_cell':1,'duplicate_row':1})
        self.assertEqual(self.path.read_bytes(),before)

    def test_explicit_sheet(self):
        self.assertEqual(audit_file(self.path,sheet='Other')['issues'],[])

    def test_missing_sheet(self):
        with self.assertRaises(ValueError):
            audit_file(self.path,sheet='Unknown')

    def test_schema(self):
        result = audit_file(self.path,schema={'column_types':{'score':'boolean'}})
        self.assertEqual(result['issue_counts']['invalid_type'],2)

    def test_cli_excel(self):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(main([str(self.path),'--sheet','Other']),0)
            self.assertEqual(main([str(self.path),'--sheet','Missing']),2)

    def test_bad_workbook(self):
        path = self.root/'bad.xlsx'
        path.write_text('not a zip')
        with self.assertRaises(ValueError):
            audit_file(path)
