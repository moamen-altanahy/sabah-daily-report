# API

Base URL: `https://sabah-daily-report.vercel.app`

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/health` | liveness and database |
| GET | `/api/status` | checks, schedule, delivery state, month totals |
| GET | `/api/digests` | the archive, newest first |
| GET | `/api/digests/{date}` | one report, Arabic and English, with its delivery state |
| POST | `/api/reports/{date}` | generate (or regenerate) the report for a date |
| GET | `/api/cron/daily` | the job the schedule calls: yesterday's report |
| GET | `/api/month` | sales, expenses, net, trading days |

## Example

```bash
curl -s https://sabah-daily-report.vercel.app/api/digests/2026-12-28 | jq -r '.body_ar'
```

```
تقرير 2026-12-28
المبيعات: 38,725.96 ج.م (33 فاتورة)
المصروفات: 7,901.04 ج.م
الصافي: 30,824.92 ج.م
المودع في البنك: 38,305.96 ج.م

يحتاج مراجعة (3):
  - supplies from Nile Supplies, 1,850.00 EGP, no receipt attached
  - invoice INV-20261228-0000 went through the till at 0.00 EGP
  - the bank deposit is 38,305.96 EGP and the till says 38,725.96 EGP, a gap of 420.00
```

## Scheduling it

`vercel.json`:

```json
{ "crons": [{ "path": "/api/cron/daily", "schedule": "0 5 * * *" }] }
```

05:00 UTC is 07:00 in Cairo. The endpoint is idempotent per day: calling it twice
regenerates the same stored row instead of adding another.
