#!/usr/bin/env python3
"""Hold suspicious outgoing payments for a second look before they are sent."""
import argparse
import csv
import difflib
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

__version__ = "0.1.0"
COLUMNS = {"date", "payee", "iban", "amount"}


def iban_ok(iban):
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", iban):
        return False
    moved = iban[4:] + iban[:4]
    return int("".join(str(int(c, 36)) for c in moved)) % 97 == 1


def money(text, semicolons):
    # Spreadsheets in much of Europe write 1.234,50.
    if re.fullmatch(r"-?(\d{1,3}(\.\d{3})+|\d+),\d{1,2}", text):
        text = text.replace(".", "").replace(",", ".")
    elif semicolons and re.fullmatch(r"-?\d{1,3}(\.\d{3})+", text):
        # "10.000" there means ten thousand; reading it as ten would let it through.
        raise InvalidOperation
    amount = Decimal(text)
    # "NaN" and "Infinity" are read as numbers, and then no limit can be compared with them.
    if not amount.is_finite():
        raise InvalidOperation
    return amount


def limit_amount(text):
    """An amount typed on the command line."""
    try:
        return money(text, False)
    except InvalidOperation:
        raise argparse.ArgumentTypeError(f"{text!r} is not an amount like 10000 or 10000.50") from None


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        sample = handle.readline()
        handle.seek(0)
        semicolons = sample.count(";") > sample.count(",")
        rows = csv.DictReader(handle, delimiter=";" if semicolons else ",")
        missing = COLUMNS - {(n or "").strip().lower() for n in rows.fieldnames or []}
        if missing:
            raise ValueError(f"{path}: missing column(s): {', '.join(sorted(missing))}")
        payments = []
        for number, row in enumerate(rows, 2):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items() if k}
            try:
                when = datetime.fromisoformat(row["date"])
                amount = money(row["amount"], semicolons)
            except (ValueError, InvalidOperation):
                raise ValueError(f"{path}, line {number}: use YYYY-MM-DD dates and amounts like 1234.50 or 1234,50")
            payments.append({"line": number, "when": when, "payee": row["payee"], "amount": amount,
                             "iban": re.sub(r"\s", "", row["iban"]).upper()})
        return payments


def name_key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def check(payments, history=(), limit=None, new_payee_limit=Decimal(10000)):
    """Return (line, rule, explanation) for payments worth a second look."""
    known = defaultdict(set)
    owners = defaultdict(dict)
    for p in history:
        known[name_key(p["payee"])].add(p["iban"])
        owners[p["iban"]][name_key(p["payee"])] = p["payee"]
    found = []
    under = defaultdict(list)
    seen = {}
    likeness = {}
    for p in payments:
        line, key, iban, amount = p["line"], name_key(p["payee"]), p["iban"], p["amount"]
        first = seen.setdefault((iban, amount, p["when"].date()), line)
        if first != line:
            found.append((line, "repeated", f"same account, amount and day as line {first}"))
        if not iban_ok(iban):
            found.append((line, "bad-iban", f"{iban} fails the IBAN check digits"))
        others = [name for owner, name in owners[iban].items() if owner != key]
        if iban and others and key not in owners[iban]:
            found.append((line, "shared-account", f"{p['payee']} has the same account as {others[0]}"))
        owners[iban][key] = p["payee"]
        if history:
            if key in known and iban not in known[key]:
                found.append((line, "changed-account", f"{p['payee']} was paid on a different account before"))
            elif key not in known:
                # Comparing with every known payee is slow, so each name is compared once.
                if key not in likeness:
                    likeness[key] = difflib.get_close_matches(key, known, n=1, cutoff=0.85)
                if likeness[key]:
                    found.append((line, "lookalike-payee", f"{p['payee']} looks like a known payee but is not the same"))
                if amount >= new_payee_limit:
                    found.append((line, "new-payee", f"first payment to {p['payee']} is {amount}"))
        if limit is not None and limit * Decimal("0.9") <= amount < limit:
            found.append((line, "just-under-limit", f"{amount} is just under the approval limit {limit}"))
        if limit is not None and amount < limit:
            under[key].append(p)
    if limit is not None:
        for group in under.values():
            group.sort(key=lambda p: p["when"])
            # The window slides along the payments, so a long history is added up once.
            end, total = 0, Decimal(0)
            for i, first in enumerate(group):
                while end < len(group) and group[end]["when"] - first["when"] <= timedelta(days=3):
                    total += group[end]["amount"]
                    end += 1
                if end - i > 1 and total >= limit:
                    found.append((group[end - 1]["line"], "split-payment",
                                  f"{end - i} payments within 3 days add up to {total}, over the limit {limit}"))
                    break
                total -= first["amount"]
    return sorted(found)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="payguard", description=__doc__)
    parser.add_argument("payments", type=Path, help="CSV with date, payee, iban, amount")
    parser.add_argument("--history", type=Path, help="CSV of earlier payments, same columns")
    parser.add_argument("--limit", type=limit_amount, help="amount from which a second approver is needed")
    parser.add_argument("--new-payee-limit", type=limit_amount, default=Decimal(10000))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    try:
        payments = read(args.payments)
        history = read(args.history) if args.history else []
    except (OSError, ValueError, csv.Error) as error:
        print(f"payguard: {error}", file=sys.stderr)
        return 2
    found = check(payments, history, args.limit, args.new_payee_limit)
    if args.json:
        print(json.dumps([{"line": l, "rule": r, "explanation": e} for l, r, e in found], indent=2))
    else:
        for line, rule, explanation in found:
            print(f"line {line}  {rule:<17} {explanation}")
        print(f"{len(found)} warning(s) in {len(payments)} payment(s)")
    return 1 if found else 0


def run():
    """main(), but quiet when the reader of a pipe stops early, as `head` does."""
    # Redirected output on Windows cannot hold every letter that a name can.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    try:
        code = main()
        sys.stdout.flush()
        return code
    except BrokenPipeError:
        # Send what is still buffered nowhere, so that exiting stays quiet too.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 141


if __name__ == "__main__":
    raise SystemExit(run())
