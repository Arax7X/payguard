# payguard

Hold suspicious outgoing payments for a second look before they are sent.

**Why:** Fraudsters change a bank account number or split a payment so nobody looks twice.

## Install

```sh
pip install git+https://github.com/Arax7X/payguard
```

## Use

```sh
payguard payments.csv --history paid.csv --limit 10000
```

## What it does

The CSV needs `date,payee,iban,amount`. Flags a failing IBAN, a changed account for a known payee, lookalike names, large first payments, amounts just under your limit and split payments. Everything stays on your machine.

## Licence

MIT
