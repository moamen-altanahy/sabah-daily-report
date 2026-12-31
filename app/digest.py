"""Yesterday, computed and written down.

The report answers three questions for one day: what came in, what went out, and
what does not add up. Every discrepancy names the rows behind it, so the morning
message is a short read and the detail is one click away.
"""
from datetime import date, timedelta

from .db import connection
from .money import fmt


def _rows(sql, params):
    with connection() as cur:
        return cur.execute(sql, params).fetchall()


def compute(day: str) -> dict:
    """Everything the report needs for one date, in piastres."""
    sales = _rows("SELECT branch, channel, net_cents, invoice_no FROM sales WHERE sale_date = %s", (day,))
    expenses = _rows("SELECT category, vendor, amount_cents, has_receipt, receipt_no FROM expenses WHERE expense_date = %s", (day,))
    deposits = _rows("SELECT amount_cents, reference FROM deposits WHERE deposit_date = %s", (day,))

    total_sales = sum(r["net_cents"] for r in sales)
    total_expenses = sum(r["amount_cents"] for r in expenses)
    by_channel = {}
    by_branch = {}
    for row in sales:
        by_channel[row["channel"]] = by_channel.get(row["channel"], 0) + row["net_cents"]
        by_branch[row["branch"]] = by_branch.get(row["branch"], 0) + row["net_cents"]
    by_category = {}
    for row in expenses:
        by_category[row["category"]] = by_category.get(row["category"], 0) + row["amount_cents"]
    deposited = sum(r["amount_cents"] for r in deposits)

    problems = []
    for row in expenses:
        if not row["has_receipt"]:
            problems.append({
                "kind": "expense_without_receipt",
                "detail": "%s from %s, %s EGP, no receipt attached" % (row["category"], row["vendor"], fmt(row["amount_cents"])),
                "detail_ar": "%s من %s، %s ج.م، بدون إيصال" % (row["category"], row["vendor"], fmt(row["amount_cents"])),
                "amount_cents": row["amount_cents"],
            })
    duplicates = {}
    for row in expenses:
        if row["receipt_no"]:
            duplicates.setdefault(row["receipt_no"], []).append(row)
    for receipt, rows in duplicates.items():
        if len(rows) > 1:
            problems.append({
                "kind": "duplicate_expense",
                "detail": "%s entered %d times (%s EGP each, receipt %s)" % (rows[0]["vendor"], len(rows), fmt(rows[0]["amount_cents"]), receipt),
                "detail_ar": "%s مسجّل %d مرات (%s ج.م للمرة، إيصال %s)" % (rows[0]["vendor"], len(rows), fmt(rows[0]["amount_cents"]), receipt),
                "amount_cents": rows[0]["amount_cents"] * (len(rows) - 1),
            })
    for row in sales:
        if row["net_cents"] <= 0:
            problems.append({
                "kind": "zero_value_invoice",
                "detail": "invoice %s went through the till at %s EGP" % (row["invoice_no"], fmt(row["net_cents"])),
                "detail_ar": "فاتورة %s عدّت على الكاشير بـ %s ج.م" % (row["invoice_no"], fmt(row["net_cents"])),
                "amount_cents": 0,
            })
    if sales and deposited != total_sales:
        gap = total_sales - deposited
        problems.append({
            "kind": "deposit_short",
            "detail": "the bank deposit is %s EGP and the till says %s EGP, a gap of %s" % (fmt(deposited), fmt(total_sales), fmt(gap)),
            "detail_ar": "الإيداع البنكي %s ج.م والخزنة %s ج.م، فرق %s ج.م" % (fmt(deposited), fmt(total_sales), fmt(gap)),
            "amount_cents": gap,
        })
    if not sales:
        problems.append({"kind": "no_sales", "detail": "no sales recorded at all for this day",
                         "detail_ar": "مفيش مبيعات مسجّلة خالص في اليوم ده", "amount_cents": 0})

    return {
        "date": day,
        "sales_cents": total_sales,
        "expenses_cents": total_expenses,
        "net_cents": total_sales - total_expenses,
        "orders": len(sales),
        "deposited_cents": deposited,
        "by_channel": by_channel,
        "by_branch": by_branch,
        "by_category": by_category,
        "problems": problems,
    }


def _lines(d: dict, lang: str) -> list:
    if lang == "ar":
        out = ["تقرير %s" % d["date"],
               "المبيعات: %s ج.م (%d فاتورة)" % (fmt(d["sales_cents"]), d["orders"]),
               "المصروفات: %s ج.م" % fmt(d["expenses_cents"]),
               "الصافي: %s ج.م" % fmt(d["net_cents"]),
               "المودع في البنك: %s ج.م" % fmt(d["deposited_cents"])]
        if d["by_channel"]:
            out.append("بالقناة: " + " · ".join("%s %s" % (k, fmt(v)) for k, v in sorted(d["by_channel"].items())))
        if d["by_branch"]:
            out.append("بالفرع: " + " · ".join("%s %s" % (k, fmt(v)) for k, v in sorted(d["by_branch"].items())))
    else:
        out = ["Report for %s" % d["date"],
               "Sales: %s EGP (%d invoices)" % (fmt(d["sales_cents"]), d["orders"]),
               "Expenses: %s EGP" % fmt(d["expenses_cents"]),
               "Net: %s EGP" % fmt(d["net_cents"]),
               "Deposited at the bank: %s EGP" % fmt(d["deposited_cents"])]
        if d["by_channel"]:
            out.append("By channel: " + " · ".join("%s %s" % (k, fmt(v)) for k, v in sorted(d["by_channel"].items())))
        if d["by_branch"]:
            out.append("By branch: " + " · ".join("%s %s" % (k, fmt(v)) for k, v in sorted(d["by_branch"].items())))
    return out


def render(d: dict, lang: str) -> str:
    lines = _lines(d, lang)
    if d["problems"]:
        lines.append("")
        lines.append("يحتاج مراجعة (%d):" % len(d["problems"]) if lang == "ar" else "Needs a look (%d):" % len(d["problems"]))
        for p in d["problems"]:
            lines.append("  - " + (p.get("detail_ar") or p["detail"] if lang == "ar" else p["detail"]))
    else:
        lines.append("")
        lines.append("مفيش فروق النهاردة." if lang == "ar" else "Nothing out of place today.")
    return "\n".join(lines)


def previous_day(today: str = None) -> str:
    base = date.fromisoformat(today) if today else date.today()
    return (base - timedelta(days=1)).isoformat()
