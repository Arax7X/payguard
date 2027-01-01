import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import payguard


def amounts(*values):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "p.csv"
        rows = "".join(f"2027-01-04;Acme;GB82WEST12345698765432;{v}\n" for v in values)
        path.write_text("date;payee;iban;amount\n" + rows, encoding="utf-8")
        return [p["amount"] for p in payguard.read(path)]


class AmountTest(unittest.TestCase):
    def test_comma_decimals(self):
        self.assertEqual(amounts("1.234,50", "99,9", "1234.50"),
                         [Decimal("1234.50"), Decimal("99.9"), Decimal("1234.50")])

    def test_a_number_that_could_mean_two_things_is_refused(self):
        with self.assertRaises(ValueError):
            amounts("10.000")

if __name__ == "__main__":
    unittest.main()
