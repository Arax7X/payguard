import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import payguard


class NotANumberTest(unittest.TestCase):
    def test_nan_in_a_file_is_reported_with_its_line(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.csv"
            for bad in ("NaN", "Infinity"):
                path.write_text(f"date,payee,iban,amount\n2027-01-04,A,GB82WEST12345698765432,{bad}\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "line 2"):
                    payguard.read(path)

    def test_a_limit_that_cannot_be_read_is_a_usage_error(self):
        for bad in ("10,000", "NaN", "ten"):
            with self.subTest(bad), contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
                payguard.main(["p.csv", "--limit", bad])
            self.assertIn("is not an amount", err.getvalue())

if __name__ == "__main__":
    unittest.main()
