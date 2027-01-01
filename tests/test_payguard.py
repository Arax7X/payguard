import unittest
from datetime import datetime
from decimal import Decimal

import payguard

NL = "NL91ABNA0417164300"
DE = "DE89370400440532013000"


def pay(payee="Acme BV", iban=NL, amount="100", day=1, line=2):
    return {"line": line, "payee": payee, "iban": iban, "amount": Decimal(amount), "when": datetime(2027, 1, day)}


def rules(*payments, **kw):
    return [r for _, r, _ in payguard.check(list(payments), **kw)]


class PayguardTest(unittest.TestCase):
    def test_iban(self):
        self.assertTrue(payguard.iban_ok(NL))
        self.assertEqual(rules(pay(iban="NL91ABNA0417164301")), ["bad-iban"])

    def test_changed_account(self):
        self.assertEqual(rules(pay(iban=DE), history=[pay()]), ["changed-account"])
        self.assertEqual(rules(pay(payee="ACME B.V."), history=[pay()]), [])

    def test_lookalike_and_new_payee(self):
        history = [pay(payee="Northwind Traders")]
        self.assertEqual(rules(pay(payee="Northwind Tradres", iban=DE), history=history), ["lookalike-payee"])
        self.assertEqual(rules(pay(payee="Zed", amount="20000"), history=history), ["new-payee", "shared-account"])

    def test_limit(self):
        limit = Decimal(10000)
        self.assertEqual(rules(pay(amount="9500"), limit=limit), ["just-under-limit"])
        self.assertEqual(rules(pay(amount="6000"), pay(amount="6000", day=2, line=3), limit=limit), ["split-payment"])
        self.assertEqual(rules(pay(amount="6000"), pay(amount="6000", day=20, line=3), limit=limit), [])

    def test_repeated(self):
        self.assertEqual(rules(pay(), pay(line=3)), ["repeated"])
        self.assertEqual(rules(pay(), pay(line=3, day=2)), [])


class DamagedFileTest(unittest.TestCase):
    def test_a_file_the_csv_reader_rejects_is_an_error_not_a_crash(self):
        import contextlib, io, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "payments.csv"
            # One field longer than the reader accepts, as a lost quote produces.
            path.write_text("date,payee,iban,amount\n2027-01-04," + "x" * 200000 + ",NL,1\n", encoding="utf-8")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                self.assertEqual(payguard.main([str(path)]), 2)
        self.assertIn("payguard:", errors.getvalue())


class SplitWindowTest(unittest.TestCase):
    def test_only_payments_within_three_days_are_added(self):
        from datetime import datetime
        from decimal import Decimal
        def pay(line, day, amount):
            return {"line": line, "when": datetime(2027, 1, day), "payee": "Acme",
                    "amount": Decimal(amount), "iban": "NL91ABNA0417164300"}
        spread = [pay(2, 1, 4000), pay(3, 5, 4000), pay(4, 9, 4000)]
        self.assertNotIn("split-payment", [r for _, r, _ in payguard.check(spread, limit=Decimal(10000))])
        close = spread + [pay(5, 10, 3000), pay(6, 11, 3500)]
        found = [(l, e) for l, r, e in payguard.check(close, limit=Decimal(10000)) if r == "split-payment"]
        self.assertEqual(found, [(6, "3 payments within 3 days add up to 10500, over the limit 10000")])

    def test_a_long_history_for_one_payee_is_quick(self):
        import time
        from datetime import datetime
        from decimal import Decimal
        many = [{"line": n, "when": datetime(2027, 1, 1), "payee": "Acme", "amount": Decimal("0.01"),
                 "iban": "NL91ABNA0417164300"} for n in range(20000)]
        start = time.monotonic()
        payguard.check(many, limit=Decimal(1000000))
        self.assertLess(time.monotonic() - start, 10)


if __name__ == "__main__":
    unittest.main()
