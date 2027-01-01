import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "\u0141ukasz"


class NarrowOutputTests(unittest.TestCase):
    def arguments(self, folder):
        for name, iban in (("now.csv", "NL91ABNA0417164300"), ("before.csv", "DE89370400440532013000")):
            (folder / name).write_text(f"date,payee,iban,amount\n2027-01-04,{NAME},{iban},120.00\n", encoding="utf-8")
        return ["now.csv", "--history", "before.csv"]

    def test_a_name_the_output_cannot_hold_does_not_end_the_run(self):
        # cp1252 is what redirected output is written in on many Windows machines.
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.arguments(Path(temporary))
            done = subprocess.run(
                [sys.executable, str(ROOT / "payguard.py"), *arguments], cwd=temporary,
                env={**os.environ, "PYTHONIOENCODING": "cp1252"}, capture_output=True, timeout=60)
        self.assertNotIn(b"Traceback", done.stderr)
        self.assertIn(b"\\u0141", done.stdout)


if __name__ == "__main__":
    unittest.main()
