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

## Need multi-file overlap removal, split debit/credit columns, or budget limits?

`bank-csv-lite` is intentionally minimal (single UTF-8 file, `YYYY-MM-DD`, signed single amount column, substring rules only).

If you work with real-world bank exports that have overlapping monthly downloads, separate debit/credit columns, European decimal commas (`cp1252`/`utf-16`), regex rules, transfer ignores, budget limit tracking, or formula-safe CSV exports, see the full local kit:

- **Bank CSV to Monthly Budget Report ($14, instant download):**
  - Payhip: https://payhip.com/b/DxPfZ
  - Gumroad: https://loaitayem.gumroad.com/l/ypjah
- **Need a messy CSV cleaned for you ($25 flat, up to 50,000 rows / 2 MB)?** Fixed-price One-File CSV Cleanup (cleaned UTF-8 CSV + isolated rejects + duplicate audit report privately by email within 2 business days; static non-personal/redacted exports only, AI-assisted deterministic Python workflow, 14-day fix-or-refund guarantee): https://payhip.com/b/HNqL6 (or DIY offline `$5` CLI: https://payhip.com/b/x6Qqh).

## Notes & license

- Made with AI tools and verified locally with Python 3.12 unit tests.
- Summarizes existing CSV files only; not financial, tax, or bookkeeping advice.
- Free to use, not to resell (see `LICENSE`).

© 2026 FABROQ LLC. Terms of use: see [LICENSE](LICENSE).
