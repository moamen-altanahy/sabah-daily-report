"""Generate the report, store it, deliver it, and remember what happened."""
import os
from datetime import date, timedelta

from . import digest
from .data import generate_month
from .db import connection, init_db
from .service_util import new_id, now


def generate(day: str, deliver: bool = True) -> dict:
    """Build the report for one day, store it, and try to deliver it.

    Re-running the same day replaces the stored copy instead of adding a second
    one: the report for a date is one row.
    """
    init_db()
    data = digest.compute(day)
    body_en = digest.render(data, "en")
    body_ar = digest.render(data, "ar")
    delivery = deliver_digest(body_ar + "\n\n---\n\n" + body_en, day) if deliver else ("not_sent", None)
    with connection() as cur:
        existing = cur.execute("SELECT id FROM digests WHERE report_date = %s", (day,)).fetchone()
        if existing:
            cur.execute(
                """UPDATE digests SET generated_at = %s, sales_cents = %s, expenses_cents = %s, net_cents = %s,
                   orders = %s, discrepancies = %s, body_en = %s, body_ar = %s, delivery_state = %s, delivered_to = %s
                   WHERE report_date = %s""",
                (now(), data["sales_cents"], data["expenses_cents"], data["net_cents"], data["orders"],
                 len(data["problems"]), body_en, body_ar, delivery[0], delivery[1], day),
            )
        else:
            cur.execute(
                """INSERT INTO digests (id, report_date, generated_at, sales_cents, expenses_cents, net_cents,
                   orders, discrepancies, body_en, body_ar, delivery_state, delivered_to)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (new_id("dig"), day, now(), data["sales_cents"], data["expenses_cents"], data["net_cents"],
                 data["orders"], len(data["problems"]), body_en, body_ar, delivery[0], delivery[1]),
            )
    return {"date": day, "data": data, "body_en": body_en, "body_ar": body_ar,
            "delivery": {"state": delivery[0], "to": delivery[1]}}


def deliver_digest(text: str, day: str):
    """Telegram when a bot token and a chat id are configured, otherwise the archive.

    The archive is a real destination: the report is stored and readable. Nothing
    is ever reported as delivered when it was not.
    """
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if token and chat_id:
        try:
            import json
            import urllib.request
            payload = json.dumps({"chat_id": chat_id, "text": text[:4000]}).encode()
            req = urllib.request.Request("https://api.telegram.org/bot%s/sendMessage" % token,
                                         data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                if resp.status == 200:
                    return ("telegram", chat_id)
            return ("telegram_failed", chat_id)
        except Exception:
            return ("telegram_failed", chat_id)
    return ("archive", "app archive")


def run_daily(today: str = None) -> dict:
    """The job the cron calls: yesterday's numbers, delivered."""
    day = digest.previous_day(today)
    return generate(day)


def seed_demo(force: bool = False) -> dict:
    """A month of trading, and the last seven reports already generated."""
    init_db()
    with connection() as cur:
        marker = cur.execute("SELECT v FROM meta WHERE k = %s", ("seeded",)).fetchone()
        if marker and not force:
            return {"seeded": False, "reason": "already seeded"}
    counts = generate_month()
    end = date(2026, 12, 28)
    generated = []
    for offset in range(7, 0, -1):
        day = (end - timedelta(days=offset - 1)).isoformat()
        generated.append(generate(day, deliver=True)["date"])
    return {"seeded": True, "generated": generated, **counts}


def digests(limit: int = 30):
    with connection() as cur:
        return cur.execute(
            "SELECT report_date, generated_at, sales_cents, expenses_cents, net_cents, orders, discrepancies, delivery_state "
            "FROM digests ORDER BY report_date DESC LIMIT %s", (limit,)).fetchall()


def digest_detail(day: str):
    with connection() as cur:
        return cur.execute("SELECT * FROM digests WHERE report_date = %s", (day,)).fetchone()


def month_totals() -> dict:
    with connection() as cur:
        sales = cur.execute("SELECT COALESCE(SUM(net_cents),0) AS s, COUNT(*) AS n FROM sales").fetchone()
        expenses = cur.execute("SELECT COALESCE(SUM(amount_cents),0) AS s FROM expenses").fetchone()
        days = cur.execute("SELECT COUNT(DISTINCT sale_date) AS n FROM sales").fetchone()
    return {"sales_cents": sales["s"], "invoices": sales["n"], "expenses_cents": expenses["s"],
            "net_cents": sales["s"] - expenses["s"], "trading_days": days["n"]}
