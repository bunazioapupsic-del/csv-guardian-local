import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path

from csv_guardian.batch import expand_inputs, main as batch_main
from csv_guardian.compare import compare_files, compare_tables, main as compare_main
from csv_guardian.options import DELIMITER_LABELS, resolve_delimiter
from csv_guardian.workbook import audit_file

try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None


class CompareTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.old = self.root / 'old.csv'
        self.new = self.root / 'new.csv'
        self.old.write_text('id,name,score\n1,Ana,10\n2,Ion,20\n3,Maria,30\n', encoding='utf-8')
        self.new.write_text('id,name,score,city\n1,Ana,15,X\n3,Maria,30,Y\n4,Dan,40,Z\n', encoding='utf-8')

    def test_key_mode_detects_added_removed_changed(self):
        result = compare_files(self.old, self.new, key='ID')
        self.assertEqual(result['columns'], {'added': ['city'], 'removed': []})
        self.assertEqual(result['added_records'], [4])
        self.assertEqual(result['removed_records'], [3])
        self.assertEqual(result['changed_records'], [{'old_record': 2, 'new_record': 2, 'columns': ['score']}])
        self.assertFalse(result['identical'])

    def test_report_never_contains_cell_values(self):
        text = json.dumps(compare_files(self.old, self.new, key='id'))
        for value in ('Ana', 'Ion', 'Maria', 'Dan', '"15"', '"40"'):
            self.assertNotIn(value, text)

    def test_row_mode_multiset(self):
        old = (['a'], [['x'], ['x'], ['y']])
        new = (['a'], [['x'], ['z']])
        result = compare_tables(old, new)
        self.assertEqual(result['removed_records'], [3, 4])
        self.assertEqual(result['added_records'], [3])
        self.assertEqual(result['changed_records'], [])

    def test_identical_and_reordered(self):
        same = self.root / 'same.csv'
        same.write_text('score,id,name\n30,3,Maria\n10,1,Ana\n20,2,Ion\n', encoding='utf-8')
        self.assertTrue(compare_files(self.old, same)['identical'])
        self.assertTrue(compare_files(self.old, same, key='id')['identical'])

    def test_key_problems_reported(self):
        self.new.write_text('id,name,score\n1,Ana,10\n1,Ana,11\n,Ion,20\n', encoding='utf-8')
        result = compare_files(self.old, self.new, key='id')
        self.assertEqual(result['key_problems']['duplicate_keys']['new'], [3])
        self.assertEqual(result['key_problems']['blank_keys']['new'], [4])
        self.assertEqual(result['summary']['key_problems'], 2)

    def test_missing_or_ambiguous_key_rejected(self):
        with self.assertRaises(ValueError):
            compare_files(self.old, self.new, key='nope')
        self.new.write_text('id,ID\n1,1\n', encoding='utf-8')
        with self.assertRaises(ValueError):
            compare_files(self.old, self.new, key='id')

    def test_semicolon_and_multiline(self):
        self.old.write_text('id;note\n1;"a\nb"\n', encoding='utf-8')
        self.new.write_text('id;note\n1;"a\nc"\n', encoding='utf-8')
        result = compare_files(self.old, self.new, key='id')
        self.assertEqual(result['changed_records'][0]['columns'], ['note'])

    def test_cli_exit_codes_and_exclusive_output(self):
        out = self.root / 'diff.json'
        with redirect_stdout(StringIO()) as printed, redirect_stderr(StringIO()):
            self.assertEqual(compare_main([str(self.old), str(self.new), '--key', 'id', '--output', str(out)]), 1)
            self.assertIn('Changed: old record 2 -> new record 2 (score)', printed.getvalue())
            before = out.read_bytes()
            self.assertEqual(compare_main([str(self.old), str(self.new), '--output', str(out)]), 2)
            self.assertEqual(compare_main([str(self.old), str(self.old)]), 0)
            self.assertEqual(compare_main([str(self.old), str(self.root / 'missing.csv')]), 2)
        self.assertEqual(out.read_bytes(), before)
        self.assertEqual(json.loads(before)['summary']['changed_records'], 1)

    def test_blank_header_rejected(self):
        self.new.write_text(',\n1,2\n', encoding='utf-8')
        with self.assertRaises(ValueError):
            compare_files(self.old, self.new)

    @unittest.skipIf(Workbook is None, 'openpyxl not installed')
    def test_csv_against_xlsx(self):
        book = Workbook()
        sheet = book.active
        for row in (['id', 'name', 'score'], [1, 'Ana', 10], [2, 'Ion', 25], [3, 'Maria', 30]):
            sheet.append(row)
        path = self.root / 'new.xlsx'
        book.save(path)
        result = compare_files(self.old, path, key='id')
        self.assertEqual(result['changed_records'], [{'old_record': 3, 'new_record': 3, 'columns': ['score']}])


class BatchFolderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'b.csv').write_text('id\n1\n1\n', encoding='utf-8')
        (self.root / 'a.csv').write_text('id\n1\n', encoding='utf-8')
        (self.root / 'notes.txt').write_text('ignore', encoding='utf-8')
        (self.root / 'sub').mkdir()
        (self.root / 'sub' / 'c.csv').write_text('id\n2\n', encoding='utf-8')

    def test_folder_expands_sorted_non_recursive(self):
        names = [path.name for path in expand_inputs([self.root])]
        self.assertEqual(names, ['a.csv', 'b.csv'])

    def test_text_summary_default_and_json_flag(self):
        with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()):
            self.assertEqual(batch_main([str(self.root)]), 1)
        self.assertIn('Files: 2 | Clean: 1 | With findings: 1 | Errors: 0', out.getvalue())
        self.assertIn('#2 b.csv: findings', out.getvalue())
        with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()):
            batch_main([str(self.root), '--json'])
        data = json.loads(out.getvalue())
        self.assertEqual(data['summary'], {'clean': 1, 'findings': 1, 'error': 0})
        self.assertNotIn('b.csv', out.getvalue())

    def test_empty_folder_is_error(self):
        empty = self.root / 'empty'
        empty.mkdir()
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(batch_main([str(empty)]), 2)


class DelimiterOptionTests(unittest.TestCase):
    def test_labels_resolve(self):
        self.assertIsNone(resolve_delimiter('Auto', 'data.csv'))
        self.assertEqual(resolve_delimiter('Semicolon (;)', 'data.csv'), ';')
        self.assertEqual(resolve_delimiter('Tab', 'data.CSV'), '\t')
        self.assertIsNone(resolve_delimiter('Auto', 'book.xlsx'))
        self.assertEqual(list(DELIMITER_LABELS)[0], 'Auto')

    def test_fixed_delimiter_rejected_for_xlsx_and_unknown(self):
        with self.assertRaises(ValueError):
            resolve_delimiter('Comma (,)', 'book.xlsx')
        with self.assertRaises(ValueError):
            resolve_delimiter('Colon', 'data.csv')

    def test_selected_delimiter_overrides_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'data.csv'
            path.write_text('a;b,c\n1;2,3\n', encoding='utf-8')
            auto = audit_file(path)
            forced = audit_file(path, delimiter=resolve_delimiter('Semicolon (;)', path))
        self.assertEqual(forced['columns'], ['a', 'b,c'])
        self.assertEqual(forced['delimiter'], ';')
        self.assertIn(auto['delimiter'], {',', ';'})


if __name__ == '__main__':
    unittest.main()
