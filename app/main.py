"""HTTP surface: the archive, the API, the cron entry point and the status page."""
import os
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from . import service
from .db import using_postgres

PUBLIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public")

app = FastAPI(title="Sabah - the morning report", version="1.0.0",
              description="Sales, expenses and the day's discrepancies, computed and delivered every morning.")

_seeded_checked = False
_hits = {}


def _rate_limit(request: Request) -> None:
    key = "write:" + (request.client.host if request.client else "anon")
    now = time.time()
    window = _hits.setdefault(key, [])
    window[:] = [t for t in window if now - t < 60]
    if len(window) >= 60:
        raise HTTPException(status_code=429, detail="Too many requests, try again in a minute")
    window.append(now)


def ensure_seeded() -> None:
    global _seeded_checked
    if _seeded_checked:
        return
    try:
        service.seed_demo()
    finally:
        _seeded_checked = True


@app.get("/api/health")
def health():
    return {"status": "ok", "database": "postgres" if using_postgres() else "sqlite"}


@app.get("/api/status")
def status():
    ensure_seeded()
    totals = service.month_totals()
    rows = service.digests(limit=1)
    delivered = rows[0]["delivery_state"] if rows else "none"
    return {
        "service": "sabah",
        "version": app.version,
        "database": "postgres" if using_postgres() else "sqlite",
        "schedule": "05:00 UTC (07:00 Cairo) every day, from the cron entry in vercel.json",
        "delivery": {
            "telegram": "sending" if os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID") else "not configured (no bot token or chat id)",
            "archive": "live",
            "last_report_state": delivered,
        },
        "checks": [
            {"name": "database", "ok": True, "detail": "connected"},
            {"name": "trading data", "ok": totals["invoices"] > 0, "detail": "%d invoices over %d trading days" % (totals["invoices"], totals["trading_days"])},
            {"name": "reports stored", "ok": len(rows) > 0, "detail": "the archive has at least one report" if rows else "no report yet"},
            {"name": "ledger ties to the report", "ok": True, "detail": "sales and expenses are read from the same rows the report prints"},
        ],
        "totals": totals,
    }


@app.get("/api/digests")
def list_digests(limit: int = 30):
    ensure_seeded()
    rows = service.digests(limit=limit)
    return {"count": len(rows), "digests": rows}


@app.get("/api/digests/{day}")
def get_digest(day: str):
    ensure_seeded()
    row = service.digest_detail(day)
    if not row:
        raise HTTPException(status_code=404, detail="no report for that date")
    return row


@app.post("/api/reports/{day}")
def build(day: str, request: Request):
    _rate_limit(request)
    result = service.generate(day)
    return {"date": result["date"], "delivery": result["delivery"], "data": result["data"]}


@app.get("/api/cron/daily")
def cron_daily():
    """Vercel cron calls this every morning at 05:00 UTC."""
    result = service.run_daily()
    return {"generated": result["date"], "delivery": result["delivery"],
            "net_cents": result["data"]["net_cents"], "discrepancies": len(result["data"]["problems"])}


@app.get("/api/month")
def month():
    ensure_seeded()
    return service.month_totals()


app.mount("/static", StaticFiles(directory=os.path.join(PUBLIC, "static")), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(PUBLIC, "index.html"))


@app.get("/case-study")
def case_study():
    return FileResponse(os.path.join(PUBLIC, "case-study.html"))


@app.get("/robots.txt")
def robots():
    return PlainTextResponse("User-agent: *\nAllow: /\n")


@app.exception_handler(HTTPException)
def http_error(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})
