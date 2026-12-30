def test_health_and_status(client):
    assert client.get("/api/health").json()["status"] == "ok"
    body = client.get("/api/status").json()
    assert body["service"] == "sabah"
    assert body["delivery"]["archive"] == "live"
    assert "05:00 UTC" in body["schedule"]
    assert body["totals"]["invoices"] > 1000


def test_index_and_case_study_are_served(client):
    assert client.get("/").status_code == 200
    assert "Sabah" in client.get("/case-study").text


def test_archive_lists_the_delivered_reports(client):
    body = client.get("/api/digests").json()
    assert body["count"] == 7
    first = body["digests"][0]
    assert first["delivery_state"] == "archive"
    assert first["report_date"] == "2026-12-28"


def test_one_report_carries_both_languages_and_its_issues(client):
    body = client.get("/api/digests/2026-12-28").json()
    assert "Report for 2026-12-28" in body["body_en"]
    assert "تقرير 2026-12-28" in body["body_ar"]
    assert body["discrepancies"] == 3
    assert body["delivery_state"] == "archive"


def test_an_unknown_date_is_a_404(client):
    assert client.get("/api/digests/1999-01-01").status_code == 404


def test_a_report_can_be_generated_over_http(client):
    body = client.post("/api/reports/2026-12-26").json()
    assert body["date"] == "2026-12-26"
    assert body["delivery"]["state"] == "archive"
    assert body["data"]["net_cents"] == body["data"]["sales_cents"] - body["data"]["expenses_cents"]


def test_the_cron_endpoint_answers_and_is_idempotent(client):
    # The cron writes the report for the day it runs, so the stored count grows
    # with the calendar. The test states the rule instead of a number that goes
    # stale overnight: the second run of the same day replaces the row, not adds one.
    before = client.get("/api/digests").json()["count"]
    first = client.get("/api/cron/daily").json()
    after_first = client.get("/api/digests").json()["count"]
    second = client.get("/api/cron/daily").json()
    after_second = client.get("/api/digests").json()["count"]

    assert first["generated"] == second["generated"]
    assert after_first - before in (0, 1)
    assert after_second == after_first
    assert client.get("/api/digests/" + first["generated"]).status_code == 200


def test_month_endpoint_ties_out(client):
    body = client.get("/api/month").json()
    assert body["net_cents"] == body["sales_cents"] - body["expenses_cents"]
    assert body["trading_days"] >= 28
