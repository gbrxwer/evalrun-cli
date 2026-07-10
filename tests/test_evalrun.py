import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import evalrun


CASES = '''[greeting]
prompt = Say hello
expected = hello
stub = hello

[farewell]
prompt = Say bye
expected = bye
stub = goodbye
'''


class ParseCasesTest(unittest.TestCase):
    def write_cases(self, text: str) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / 'cases.ini'
        path.write_text(text, encoding='utf-8')
        return path

    def test_reads_all_fields(self):
        cases = evalrun.parse_cases(self.write_cases(CASES))
        self.assertEqual([case.name for case in cases], ['greeting', 'farewell'])
        self.assertEqual(cases[0].prompt, 'Say hello')
        self.assertEqual(cases[1].stub, 'goodbye')

    def test_rejects_missing_field(self):
        path = self.write_cases('''[broken]
prompt = x
expected = y
''')
        with self.assertRaises(evalrun.CaseError) as caught:
            evalrun.parse_cases(path)
        self.assertIn('stub', str(caught.exception))

    def test_rejects_empty_file(self):
        with self.assertRaises(evalrun.CaseError):
            evalrun.parse_cases(self.write_cases(''))


class ScoringTest(unittest.TestCase):
    def test_exact_match(self):
        self.assertEqual(evalrun.score_exact('hello', 'hello'), 1.0)

    def test_exact_match_is_case_sensitive(self):
        self.assertEqual(evalrun.score_exact('Hello', 'hello'), 0.0)

    def test_exact_match_does_not_trim(self):
        self.assertEqual(evalrun.score_exact('hello', 'hello '), 0.0)


class RunnerTest(unittest.TestCase):
    def test_run_cases_uses_stub(self):
        case = evalrun.Case(name='one', prompt='ping', expected='pong', stub='pong')
        results = evalrun.run_cases([case], evalrun.score_exact)
        self.assertTrue(results[0].passed)
        self.assertEqual(results[0].actual, 'pong')

    def test_blank_prompt_returns_blank_answer(self):
        case = evalrun.Case(name='blank', prompt='  ', expected='', stub='ignored')
        result = evalrun.run_cases([case], evalrun.score_exact)[0]
        self.assertTrue(result.passed)


class CliTest(unittest.TestCase):
    def write_cases(self, text: str) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / 'cases.ini'
        path.write_text(text, encoding='utf-8')
        return path

    def test_successful_run_returns_zero(self):
        path = self.write_cases('''[ok]
prompt = hi
expected = hi
stub = hi
''')
        out = io.StringIO()
        with redirect_stdout(out):
            code = evalrun.main([str(path), '--scorer', 'exact'])
        self.assertEqual(code, 0)
        self.assertIn('summary: 1/1 passed', out.getvalue())

    def test_mismatch_returns_one(self):
        path = self.write_cases('''[bad]
prompt = hi
expected = hi
stub = nope
''')
        out = io.StringIO()
        with redirect_stdout(out):
            code = evalrun.main([str(path)])
        self.assertEqual(code, 1)
        self.assertIn('FAIL bad', out.getvalue())

    def test_missing_file_returns_two(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / 'missing.ini'
        err = io.StringIO()
        with redirect_stderr(err):
            code = evalrun.main([str(path)])
        self.assertEqual(code, 2)
        self.assertIn('cannot read', err.getvalue())


if __name__ == '__main__':
    unittest.main()
