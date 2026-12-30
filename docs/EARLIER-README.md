# bank-csv-lite

Zero-dependency Python 3 CLI that turns a single UTF-8 bank transaction CSV (`date,description,amount`) into a monthly cashflow and category Markdown summary using exact `Decimal` math. Runs 100% locally with no network calls and no bank login.

## Quick start

```sh
python3 bank_csv_lite.py examples/checking-sample.csv \
  --rule grocery=Groceries \
  --rule electric=Utilities \
  --rule coffee=Dining
```

Example output on `examples/checking-sample.csv`:

```markdown
# Monthly Cashflow Summary — checking-sample.csv

- Usable rows: 8
- Rejected rows: 1

## Monthly Totals

| Month | Rows | Inflow | Outflow | Net |
|---|---:|---:|---:|---:|
| 2026-11 | 5 | 3200.00 | 373.70 | 2826.30 |
| 2026-12 | 3 | 3200.00 | 221.90 | 2978.10 |

## Spending by Category (Outflows Only)

| Category | Total Outflow |
|---|---:|
| Groceries | 417.45 |
| Utilities | 98.40 |
| Uncategorized | 65.00 |
| Dining | 14.75 |

## Rejected Rows

- Line 10: bad amount: 'not-a-number'
```

## Run tests

```sh
python3 -I -m unittest discover -s tests
```

## Notes & license

- Made with AI tools and verified locally with Python 3.12 unit tests.
- Summarizes existing CSV files only; not financial, tax, or bookkeeping advice.
- Free to use, not to resell (see `LICENSE`).

© 2026 FABROQ LLC. Terms of use: see [LICENSE](../LICENSE).
