import unittest
from datetime import datetime
from decimal import Decimal

import payguard


IBAN = "GB82WEST12345698765432"


def pay(line, payee, amount="10"):
    return {"line": line, "payee": payee, "iban": IBAN, "amount": Decimal(amount), "when": datetime(2027, 1, line)}


def shared(payments, history=()):
    return [line for line, rule, _ in payguard.check(payments, history) if rule == "shared-account"]


class SharedAccountTest(unittest.TestCase):
    def test_a_second_name_on_one_account_is_flagged_once(self):
        self.assertEqual(shared([pay(2, "Acme BV"), pay(3, "Other Ltd"), pay(4, "Other Ltd", "11")]), [3])

    def test_the_same_name_written_differently_is_not(self):
        self.assertEqual(shared([pay(2, "Acme BV"), pay(3, "ACME B.V.")]), [])

    def test_the_history_counts(self):
        self.assertEqual(shared([pay(2, "Other Ltd")], [pay(1, "Acme BV")]), [2])

if __name__ == "__main__":
    unittest.main()
