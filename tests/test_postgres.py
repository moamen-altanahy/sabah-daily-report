"""The same report code against a real PostgreSQL, when one is configured."""
import os

import pytest

DATABASE_URL = os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not DATABASE_URL or not DATABASE_URL.startswith(("postgres://", "postgresql://")),
    reason="no PostgreSQL configured (set TEST_DATABASE_URL to run this)",
)


def test_report_and_archive_on_postgres():
    import app.db as db_module
    from app import service

    os.environ["DATABASE_URL"] = DATABASE_URL
    db_module.reset_cache()
    db_module.init_db(force=True)
    result = service.generate("2026-12-28")
    assert result["data"]["net_cents"] == result["data"]["sales_cents"] - result["data"]["expenses_cents"]
    assert result["delivery"]["state"] in ("archive", "telegram", "telegram_failed")
    stored = service.digest_detail("2026-12-28")
    assert stored is not None
    assert "Report for 2026-12-28" in stored["body_en"]
