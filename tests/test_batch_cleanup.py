import csv
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from csv_guardian.batch import audit_batch, main as batch_main
from csv_guardian.cleanup import clean_csv, main as clean_main


class BatchCleanupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root/'data.csv'
        self.source.write_text('id,note\n1,first\n1,first\n,\n2,"line\nbreak"\n', encoding='utf-8')
        self.target = self.root/'clean.csv'

    def test_batch_keeps_order_and_errors(self):
        good = self.root/'good.csv'
        good.write_text('id\n1\n', encoding='utf-8')
        result = audit_batch([good, self.source, self.root/'secret-filename.csv'])
        self.assertEqual(result['summary'], {'clean':1,'findings':1,'error':1})
        self.assertEqual([x['file_number'] for x in result['files']], [1,2,3])
        self.assertNotIn('secret-filename',json.dumps(result))

    def test_batch_cli_status_and_export(self):
        report = self.root/'report.json'
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(batch_main([str(self.source),'--output',str(report)]),1)
            before = report.read_bytes()
            self.assertEqual(batch_main([str(self.source),'--output',str(report)]),2)
            self.assertEqual(batch_main([str(self.root/'missing.csv')]),2)
        self.assertEqual(report.read_bytes(),before)

    def test_cleanup_both_and_source_unchanged(self):
        before = self.source.read_bytes()
        result = clean_csv(self.source,self.target,drop_blank=True,drop_duplicates=True,delimiter=',')
        self.assertEqual(result,{'input_rows':4,'written_rows':2,'blank_rows_removed':1,'duplicate_rows_removed':1,
                                 'removed_records':{'blank':[4],'duplicate':[3]}})
        with self.target.open(encoding='utf-8-sig',newline='') as stream:
            self.assertEqual(list(csv.reader(stream)),[['id','note'],['1','first'],['2','line\nbreak']])
        self.assertEqual(self.source.read_bytes(),before)

    def test_duplicate_only_preserves_blank(self):
        result = clean_csv(self.source,self.target,drop_duplicates=True,delimiter=',')
        self.assertEqual(result['written_rows'],3)
        self.assertEqual(result['blank_rows_removed'],0)

    def test_blank_only_preserves_duplicates(self):
        result = clean_csv(self.source,self.target,drop_blank=True,delimiter=',')
        self.assertEqual(result['written_rows'],3)
        self.assertEqual(result['duplicate_rows_removed'],0)

    def test_existing_output_and_input_protected(self):
        self.target.write_text('keep')
        before = self.source.read_bytes()
        for dest in (self.source,self.target):
            with self.assertRaises(FileExistsError):
                clean_csv(self.source,dest,drop_blank=True,delimiter=',')
        self.assertEqual(self.target.read_text(),'keep')
        self.assertEqual(self.source.read_bytes(),before)

    def test_malformed_does_not_create_output(self):
        self.source.write_text('id,note\n1,"unclosed\n')
        with self.assertRaises(csv.Error):
            clean_csv(self.source,self.target,drop_blank=True,delimiter=',')
        self.assertFalse(self.target.exists())

    def test_no_operation_rejected(self):
        with self.assertRaises(ValueError):
            clean_csv(self.source,self.target)
        self.assertFalse(self.target.exists())

    def test_cleanup_non_csv_rejected(self):
        with self.assertRaises(ValueError):
            clean_csv(self.source,self.root/'out.xlsx',drop_blank=True)

    def test_cleanup_cli(self):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(clean_main([str(self.source),str(self.target),'--delimiter',',','--drop-blank-rows']),0)
        self.assertTrue(self.target.exists())

    def test_semicolon_and_leading_zero_preserved(self):
        self.source.write_text('id;value\n001;=1+2\n001;=1+2\n',encoding='utf-8')
        clean_csv(self.source,self.target,drop_duplicates=True,delimiter=';')
        with self.target.open(encoding='utf-8-sig',newline='') as stream:
            self.assertEqual(list(csv.reader(stream,delimiter=';')),[['id','value'],['001','=1+2']])
