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

The CSV needs `date,payee,iban,amount`. Flags repeated payments, a failing IBAN, two payees on one account, and amounts just under your `--limit` or split to stay below it. With `--history` it also flags a changed account, a lookalike name and a large first payment. Amounts may be written `1234.50` or `1.234,50`. Everything stays on your machine.

## Licence

MIT
