from app import digest, service


def test_a_normal_day_adds_up(db):
    from app.data import generate_month
    generate_month(days=5, end=__import__("datetime").date(2026, 12, 20))
    data = digest.compute("2026-12-18")
    assert data["sales_cents"] > 0
    assert data["net_cents"] == data["sales_cents"] - data["expenses_cents"]
    assert data["orders"] > 0
    assert sum(data["by_channel"].values()) == data["sales_cents"]
    assert sum(data["by_branch"].values()) == data["sales_cents"]


def test_the_planted_problems_are_all_found(seeded):
    data = digest.compute("2026-12-28")
    kinds = {p["kind"] for p in data["problems"]}
    assert "expense_without_receipt" in kinds
    assert "zero_value_invoice" in kinds
    assert "deposit_short" in kinds
    gap = [p for p in data["problems"] if p["kind"] == "deposit_short"][0]
    assert gap["amount_cents"] == 42000


def test_the_duplicate_expense_is_named_on_its_own_day(seeded):
    data = digest.compute("2026-12-27")
    duplicates = [p for p in data["problems"] if p["kind"] == "duplicate_expense"]
    assert len(duplicates) == 1
    assert "2 times" in duplicates[0]["detail"]


def test_a_day_with_no_sales_is_reported_as_such(seeded):
    data = digest.compute("2026-12-25")
    assert data["sales_cents"] == 0
    assert any(p["kind"] == "no_sales" for p in data["problems"])


def test_the_report_reads_in_both_languages(seeded):
    data = digest.compute("2026-12-28")
    english = digest.render(data, "en")
    arabic = digest.render(data, "ar")
    assert "Report for 2026-12-28" in english
    assert "تقرير 2026-12-28" in arabic
    assert "Needs a look" in english
    assert "يحتاج مراجعة" in arabic
    assert "38,725.96" in english and "38,725.96" in arabic


def test_a_clean_day_says_so(db):
    from datetime import date
    from app.data import generate_month
    generate_month(days=3, end=date(2026, 12, 20))
    data = digest.compute("2026-12-19")
    if not data["problems"]:
        assert "Nothing out of place today." in digest.render(data, "en")
        assert "مفيش فروق النهاردة." in digest.render(data, "ar")


def test_generating_twice_replaces_the_report_instead_of_adding_one(seeded):
    service.generate("2026-12-28")
    service.generate("2026-12-28")
    rows = [d for d in service.digests(50) if d["report_date"] == "2026-12-28"]
    assert len(rows) == 1


def test_delivery_without_a_token_is_the_archive_not_telegram(seeded):
    result = service.generate("2026-12-28")
    assert result["delivery"]["state"] == "archive"
    assert result["delivery"]["to"] == "app archive"


def test_the_cron_job_reports_yesterday(seeded):
    result = service.run_daily("2026-12-29")
    assert result["date"] == "2026-12-28"
    assert result["data"]["sales_cents"] > 0


def test_month_totals_are_the_sum_of_the_rows(seeded):
    totals = service.month_totals()
    assert totals["invoices"] > 1000
    assert totals["net_cents"] == totals["sales_cents"] - totals["expenses_cents"]
    assert totals["trading_days"] >= 28


def test_seed_is_idempotent(seeded):
    from app import service as s
    assert s.seed_demo()["seeded"] is False
    assert len(s.digests(50)) == 7


def test_the_arabic_report_never_carries_an_english_problem_line(seeded):
    import re
    for day in ("2026-12-25", "2026-12-27", "2026-12-28"):
        data = digest.compute(day)
        arabic = digest.render(data, "ar")
        for p in data["problems"]:
            assert p.get("detail_ar"), p["kind"]
            assert p["detail"] not in arabic, p["kind"]
        for line in arabic.splitlines():
            if line.strip().startswith("- "):
                # a line made only of data (a vendor name, a receipt) is fine; a line with no
                # Arabic at all is the English detail leaking through again
                assert re.search(r"[\u0600-\u06FF]", line), line
