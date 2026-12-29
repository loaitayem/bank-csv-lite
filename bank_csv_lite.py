#!/usr/bin/env python3
"""bank_csv_lite.py — Zero-dependency single-file bank CSV monthly summary. (c) 2026 FABROQ LLC, free to use, not to resell.

Reads one UTF-8 CSV with columns (date, description, amount), parses YYYY-MM-DD
dates and signed Decimal amounts, applies simple case-insensitive substring
category rules (--rule keyword=Category), and prints a monthly Markdown summary.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import sys


def parse_rules(raw_rules: list[str]) -> list[tuple[str, str]]:
    parsed: list[tuple[str, str]] = []
    for item in raw_rules:
        if "=" not in item:
            raise ValueError(f"Invalid rule (expected keyword=Category): {item!r}")
        kw, cat = item.split("=", 1)
        kw, cat = kw.strip().lower(), cat.strip()
        if not kw or not cat:
            raise ValueError(f"Empty keyword or category in rule: {item!r}")
        parsed.append((kw, cat))
    return parsed


def classify(description: str, rules: list[tuple[str, str]]) -> str:
    low = description.lower()
    for kw, cat in rules:
        if kw in low:
            return cat
    return "Uncategorized"


def summarize_csv(
    csv_path: Path,
    rules: list[tuple[str, str]],
    date_col: str = "date",
    desc_col: str = "description",
    amt_col: str = "amount",
) -> dict:
    monthly: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: {"inflow": Decimal("0.00"), "outflow": Decimal("0.00"), "net": Decimal("0.00"), "count": Decimal("0")}
    )
    categories: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    usable = 0
    rejected: list[tuple[int, str]] = []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("CSV file has no header row.")
        missing = [c for c in (date_col, desc_col, amt_col) if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"Missing required column(s): {', '.join(missing)}")

        heads, next_line = reader.fieldnames, reader.line_num + 1
        for cells in reader.reader:
            # A quoted text may span several lines: the number is that of the line where the row begins.
            line_no, next_line = next_line, reader.reader.line_num + 1
            row = dict(zip(heads, cells))
            for head in heads[len(cells):]:
                row[head] = None
            raw_date = (row.get(date_col) or "").strip()
            raw_desc = (row.get(desc_col) or "").strip()
            raw_amt = (row.get(amt_col) or "").strip()
            if any(cell.strip() for cell in cells[len(heads):]):
                # An amount such as 1,200.00 without quotes falls into two cells and would count as 1.
                rejected.append((line_no, "more cells than headings (an amount with a comma needs quotes)"))
                continue
            if not raw_date and not raw_desc and not raw_amt:
                continue
            try:
                dt = datetime.strptime(raw_date, "%Y-%m-%d")
            except ValueError:
                rejected.append((line_no, f"bad date: {raw_date!r}"))
                continue
            try:
                amt = Decimal(raw_amt.replace(",", ""))
                if not amt.is_finite():
                    raise InvalidOperation("non-finite")
            except InvalidOperation:
                rejected.append((line_no, f"bad amount: {raw_amt!r}"))
                continue

            ym = dt.strftime("%Y-%m")
            bucket = monthly[ym]
            if amt >= 0:
                bucket["inflow"] += amt
            else:
                bucket["outflow"] += -amt
            bucket["net"] += amt
            bucket["count"] += 1

            cat = classify(raw_desc, rules)
            if amt < 0:
                categories[cat] += -amt
            usable += 1

    return {
        "usable": usable,
        "rejected": rejected,
        "monthly": dict(sorted(monthly.items())),
        "categories": dict(sorted(categories.items(), key=lambda kv: (-kv[1], kv[0]))),
    }


def render_markdown(result: dict, source_name: str) -> str:
    lines = [
        f"# Monthly Cashflow Summary — {source_name}",
        "",
        f"- Usable rows: {result['usable']}",
        f"- Rejected rows: {len(result['rejected'])}",
        "",
        "## Monthly Totals",
        "",
        "| Month | Rows | Inflow | Outflow | Net |",
        "|---|---:|---:|---:|---:|",
    ]
    for ym, data in result["monthly"].items():
        lines.append(
            f"| {ym} | {int(data['count'])} | {data['inflow']:.2f} | {data['outflow']:.2f} | {data['net']:.2f} |"
        )
    if not result["monthly"]:
        lines.append("| (none) | 0 | 0.00 | 0.00 | 0.00 |")

    lines.extend(["", "## Spending by Category (Outflows Only)", "", "| Category | Total Outflow |", "|---|---:|"])
    for cat, total in result["categories"].items():
        lines.append(f"| {cat} | {total:.2f} |")
    if not result["categories"]:
        lines.append("| (none) | 0.00 |")

    if result["rejected"]:
        lines.extend(["", "## Rejected Rows", ""])
        for ln, reason in result["rejected"]:
            lines.append(f"- Line {ln}: {reason}")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Summarize a single UTF-8 bank CSV into monthly inflows, outflows, net cashflow, and category totals."
    )
    parser.add_argument("csv_file", type=Path, help="Path to UTF-8 CSV export")
    parser.add_argument("--rule", action="append", default=[], help="Substring rule keyword=Category (repeatable)")
    parser.add_argument("--date-col", default="date", help="Date column header (default: date)")
    parser.add_argument("--desc-col", default="description", help="Description column header (default: description)")
    parser.add_argument("--amt-col", default="amount", help="Signed amount column header (default: amount)")
    parser.add_argument("-o", "--output", type=Path, help="Optional Markdown file path (default: print to stdout)")
    args = parser.parse_args(argv)

    try:
        rules = parse_rules(args.rule)
        result = summarize_csv(args.csv_file, rules, args.date_col, args.desc_col, args.amt_col)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    report = render_markdown(result, args.csv_file.name)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")
    return 0 if result["usable"] > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
