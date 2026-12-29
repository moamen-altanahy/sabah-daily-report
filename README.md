# Sabah — the morning report that writes itself

Every morning at 07:00 Cairo time: what came in yesterday, what went out, and
what does not add up — computed from the trading rows and delivered.

- **Live app:** https://sabah-daily-report.vercel.app
- **Case study:** https://sabah-daily-report.vercel.app/case-study
- **API docs:** https://sabah-daily-report.vercel.app/docs
- **Status:** https://sabah-daily-report.vercel.app/api/status

## What the report says

For one day: sales (with invoices), expenses, net, the amount actually deposited
at the bank, the split by channel and by branch — then a short list of anything
that does not add up:

| Discrepancy | What it means |
| --- | --- |
| `expense_without_receipt` | an expense row with no receipt attached |
| `duplicate_expense` | the same receipt number entered more than once |
| `zero_value_invoice` | an invoice that went through the till at zero |
| `deposit_short` | the bank deposit does not match the till for that day |
| `no_sales` | a day with no sales at all |

Every figure in the message comes from a row; every problem names the rows behind
it.

## Schedule

`vercel.json` carries the cron entry: `0 5 * * *` — 05:00 UTC, 07:00 in Cairo —
calling `GET /api/cron/daily`, which reports the previous day and stores it.

## Delivery

| Destination | When |
| --- | --- |
| Telegram | when `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are set |
| App archive | always; the stored report is readable at `/api/digests/{date}` |

The delivery state is stored with the report: `telegram`, `telegram_failed` or
`archive`. It is never reported as sent when it was not.

## Endpoints

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/status` | checks, schedule, delivery state, month totals |
| GET | `/api/digests` | the archive |
| GET | `/api/digests/{date}` | one report, both languages |
| POST | `/api/reports/{date}` | generate a report for any date |
| GET | `/api/cron/daily` | the job the schedule calls (idempotent per day) |
| GET | `/api/month` | sales, expenses, net and trading days |

## Run it locally

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload    # http://127.0.0.1:8000
```

Without `DATABASE_URL` it uses SQLite in `/tmp/sabah.db`.

## Tests

```bash
pytest -q                                     # 19 tests on SQLite
TEST_DATABASE_URL=postgresql://... pytest -q   # also against a real PostgreSQL
```

## Data

A month of trading for one invented company: two branches, three channels,
1,109 invoices over 29 trading days, generated from a fixed seed in
`app/data.py`. Four problems are planted on purpose — an expense with no
receipt, a duplicated expense, a zero-value invoice, and a deposit 420 EGP short
of the till. No client data is used anywhere.
