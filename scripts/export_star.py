"""Export the daily report's star schema from the database, as CSV a BI tool can load.

The day's takings are already in the database (app/service.py seeds it); this writes them out as a
star: a fact per sale, expense, deposit and digest, and a dimension per thing you filter by. Nothing
here is typed by hand.

    python -m scripts.export_star            # writes data/star/
    python -m scripts.export_star --out /tmp/star
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # so `python scripts/export_star.py` works as well as -m
    sys.path.insert(0, str(ROOT))

from app import db as appdb  # noqa: E402

DEFAULT_OUT = ROOT / "data" / "star"

# Dimensions first, then the facts that point at them. Each dimension is written from what the
# facts reference, so the model never carries a key with no row behind it.
FILES: list[tuple[str, str]] = [
    ("dim_date", """
        SELECT d AS date_key,
               CAST(SUBSTR(d, 1, 4) AS INTEGER) AS year,
               CAST(SUBSTR(d, 6, 2) AS INTEGER) AS month_num
        FROM (SELECT sale_date AS d FROM sales
              UNION SELECT expense_date FROM expenses
              UNION SELECT deposit_date FROM deposits
              UNION SELECT report_date FROM digests) AS dates
        ORDER BY 1
    """),
    ("dim_branch", "SELECT DISTINCT branch FROM sales ORDER BY branch"),
    ("dim_channel", "SELECT DISTINCT channel FROM sales ORDER BY channel"),
    ("dim_category", "SELECT DISTINCT category FROM expenses ORDER BY category"),
    ("dim_vendor", "SELECT DISTINCT vendor FROM expenses ORDER BY vendor"),
    ("fact_sales", """
        SELECT id AS sale_id, sale_date AS date_key, branch, channel, invoice_no, net_cents,
               returned FROM sales ORDER BY sale_date, id
    """),
    ("fact_expense", """
        SELECT id AS expense_id, expense_date AS date_key, category, vendor, amount_cents,
               has_receipt, receipt_no FROM expenses ORDER BY expense_date, id
    """),
    ("fact_deposit", """
        SELECT id AS deposit_id, deposit_date AS date_key, amount_cents, reference
        FROM deposits ORDER BY deposit_date, id
    """),
    ("fact_digest", """
        SELECT report_date AS date_key, sales_cents, expenses_cents, net_cents, orders,
               discrepancies, delivery_state
        FROM digests ORDER BY report_date
    """),
]

# A table that happens to be empty still gets its header, so a BI tool sees the columns.
EMPTY_HEADERS = {
    "fact_expense": ["expense_id", "date_key", "category", "vendor", "amount_cents", "has_receipt", "receipt_no"],
    "fact_deposit": ["deposit_id", "date_key", "amount_cents", "reference"],
    "fact_digest": ["date_key", "sales_cents", "expenses_cents", "net_cents", "orders", "discrepancies",
                    "delivery_state"],
}


def _cell(value):
    """A driver can hand back bytes on a database whose encoding it cannot read; CSV needs text."""
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else value


def _rows(sql: str) -> list[dict]:
    """The app's own connection helper returns rows already keyed by column name."""
    with appdb.connection() as cur:
        return cur.execute(sql).fetchall()


def export(out: Path) -> dict:
    """Write every file above and return the row count written for each."""
    appdb.init_db()
    out.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for name, sql in FILES:
        rows = _rows(sql)
        with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            if rows:
                writer.writerow(list(rows[0].keys()))
                for row in rows:
                    writer.writerow([_cell(row[k]) for k in rows[0].keys()])
            elif name in EMPTY_HEADERS:
                writer.writerow(EMPTY_HEADERS[name])
        counts[name] = len(rows)
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export the daily-report star schema as CSV")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)
    counts = export(Path(args.out))
    for name, n in counts.items():
        print(f"{name}: {n} rows")
    if not counts.get("fact_sales"):
        print("no sales: the database is empty", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
