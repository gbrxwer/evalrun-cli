import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import evalrun


class JsonReportTest(unittest.TestCase):
    def test_json_report_has_summary(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / 'cases.ini'
        path.write_text('''[one]
prompt = hi
expected = hi
stub = hi
''', encoding='utf-8')
        out = io.StringIO()
        with redirect_stdout(out):
            code = evalrun.main([str(path), '--json'])
        payload = json.loads(out.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(payload['passed'], 1)
        self.assertEqual(payload['total'], 1)
        self.assertTrue(payload['results'][0]['passed'])
