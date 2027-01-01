# Changelog

## Unreleased

- `NaN` amounts and unreadable `--limit` values give a clear error instead of a traceback.
- Warns when two different payees share one bank account.
- Accepts amounts written with a comma for the decimals, such as `1.234,50`.
- Large payment files are checked in seconds; adding up split payments no longer slows down with size.
- A damaged CSV file gives an error message instead of a crash.
- Redirected output on Windows no longer crashes on names with letters outside its codepage.
- Cutting the output short, as with `| head`, no longer ends in an error.
- Reports the same payment entered twice on one day.
## 0.1.0

- First version.
