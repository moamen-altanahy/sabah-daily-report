"""The business the report is about, and a month of its trading.

One small trading company with two branches and three sales channels. The month
is generated from a fixed seed, so every number the report prints can be traced
back to a row, and the deliberate problems are planted where the generator says.
"""
import random
from datetime import date, timedelta

from .db import connection
from .service_util import new_id, now

BRANCHES = ["Maadi", "Zamalek"]
CHANNELS = ["counter", "whatsapp", "online"]
EXPENSE_CATEGORIES = ["rent", "salaries", "supplies", "delivery", "marketing", "utilities"]
SEED = 20261229


def generate_month(days: int = 30, end: date = None, seed: int = SEED) -> dict:
    """Thirty days of sales, expenses and bank deposits, with four planted problems."""
    rng = random.Random(seed)
    end = end or date(2026, 12, 28)
    start = end - timedelta(days=days - 1)
    sales, expenses, deposits = [], [], []
    day = start
    while day <= end:
        iso = day.isoformat()
        closed = day.weekday() == 4 and rng.random() < 0.15   # a rare closed Friday
        for branch in BRANCHES:
            if closed:
                continue
            for channel in CHANNELS:
                orders = rng.randint(2, 9) if channel != "online" else rng.randint(3, 14)
                for _ in range(orders):
                    net = rng.randint(18_000, 240_000)          # 180 to 2,400 EGP
                    sales.append({
                        "id": new_id("sale"), "sale_date": iso, "branch": branch, "channel": channel,
                        "invoice_no": "INV-%s-%04d" % (iso.replace("-", ""), len(sales) + 1),
                        "net_cents": net, "returned": 0,
                    })
        if day.day in (1, 15):
            for category, amount in (("rent", 1_200_000), ("salaries", 3_500_000)):
                expenses.append({
                    "id": new_id("exp"), "expense_date": iso, "category": category,
                    "vendor": "Landlord" if category == "rent" else "Payroll",
                    "amount_cents": amount, "has_receipt": 1, "receipt_no": "R-%s" % iso,
                })
        for category in ("supplies", "delivery", "marketing", "utilities"):
            if rng.random() < 0.7:
                expenses.append({
                    "id": new_id("exp"), "expense_date": iso, "category": category,
                    "vendor": rng.choice(["Nile Supplies", "Fast Delivery", "Meta Ads", "City Utilities"]),
                    "amount_cents": rng.randint(40_000, 320_000),
                    "has_receipt": 1, "receipt_no": "R-%s-%d" % (iso, len(expenses)),
                })
        day_sales = sum(s["net_cents"] for s in sales if s["sale_date"] == iso)
        if day_sales:
            deposits.append({"id": new_id("dep"), "deposit_date": iso,
                             "amount_cents": day_sales, "reference": "BNK-%s" % iso.replace("-", "")})
        day += timedelta(days=1)

    # --- four problems planted on purpose, on the last few days ---------------
    last = end.isoformat()
    before = (end - timedelta(days=1)).isoformat()
    expenses.append({  # 1. an expense with no receipt
        "id": new_id("exp"), "expense_date": last, "category": "supplies", "vendor": "Nile Supplies",
        "amount_cents": 185_000, "has_receipt": 0, "receipt_no": None,
    })
    duplicate = {  # 2. the same expense entered twice
        "expense_date": before, "category": "delivery", "vendor": "Fast Delivery",
        "amount_cents": 96_000, "has_receipt": 1, "receipt_no": "R-DUP-1",
    }
    expenses.append({"id": new_id("exp"), **duplicate})
    expenses.append({"id": new_id("exp"), **duplicate})
    sales.append({  # 3. a zero-value invoice that still went through the till
        "id": new_id("sale"), "sale_date": last, "branch": "Maadi", "channel": "counter",
        "invoice_no": "INV-%s-0000" % last.replace("-", ""), "net_cents": 0, "returned": 0,
    })
    # 4. the last day's bank deposit is short of the till by 420.00
    for dep in deposits:
        if dep["deposit_date"] == last:
            dep["amount_cents"] -= 42_000

    with connection() as cur:
        for row in sales:
            cur.execute("INSERT INTO sales (id, sale_date, branch, channel, invoice_no, net_cents, returned) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (row["id"], row["sale_date"], row["branch"], row["channel"], row["invoice_no"],
                         row["net_cents"], row["returned"]))
        for row in expenses:
            cur.execute("INSERT INTO expenses (id, expense_date, category, vendor, amount_cents, has_receipt, receipt_no) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (row["id"], row["expense_date"], row["category"], row["vendor"],
                         row["amount_cents"], row["has_receipt"], row["receipt_no"]))
        for row in deposits:
            cur.execute("INSERT INTO deposits (id, deposit_date, amount_cents, reference) VALUES (%s,%s,%s,%s)",
                        (row["id"], row["deposit_date"], row["amount_cents"], row["reference"]))
        cur.execute("INSERT INTO meta (k, v) VALUES (%s,%s)", ("seeded", now()))
    return {"sales": len(sales), "expenses": len(expenses), "deposits": len(deposits),
            "from": start.isoformat(), "to": last}
