"""The star schema is exported from the database, and its keys hold."""
import csv
from pathlib import Path

import pytest

from app import db as appdb
from scripts.export_star import export


@pytest.fixture(autouse=True)
def _a_seeded_shop():
    """The export needs the shop's rows; a fresh database fills itself the way the app does."""
    appdb.init_db(force=True)
    with appdb.connection() as cur:
        empty = not cur.execute("SELECT COUNT(*) FROM sales").scalar()
    if empty:
        if appdb.using_postgres():
            # Seeding here would leave a meta row behind and break the restore drill that runs after
            # the suite, so on Postgres this file leaves the database alone and the SQLite job,
            # which does seed, is the one that exercises the export.
            pytest.skip("the export is exercised against SQLite; this job leaves its database alone")
        from app.service import seed_demo

        seed_demo()
    yield


def _read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _count(sql):
    with appdb.connection() as cur:
        return cur.execute(sql).scalar()


def test_the_export_writes_one_row_per_row_in_the_database(tmp_path):
    appdb.init_db(force=True)
    counts = export(tmp_path)
    assert counts["fact_sales"] == _count("SELECT COUNT(*) FROM sales")
    assert counts["fact_expense"] == _count("SELECT COUNT(*) FROM expenses")
    assert counts["fact_deposit"] == _count("SELECT COUNT(*) FROM deposits")
    assert counts["fact_digest"] == _count("SELECT COUNT(*) FROM digests")
    assert counts["dim_branch"] == _count("SELECT COUNT(DISTINCT branch) FROM sales")


def test_every_fact_key_has_its_dimension_row(tmp_path):
    export(tmp_path)
    dates = {r["date_key"] for r in _read(tmp_path / "dim_date.csv")}
    branches = {r["branch"] for r in _read(tmp_path / "dim_branch.csv")}
    channels = {r["channel"] for r in _read(tmp_path / "dim_channel.csv")}
    categories = {r["category"] for r in _read(tmp_path / "dim_category.csv")}
    vendors = {r["vendor"] for r in _read(tmp_path / "dim_vendor.csv")}

    sales = _read(tmp_path / "fact_sales.csv")
    assert sales, "the sales fact is empty"
    assert {r["date_key"] for r in sales} <= dates
    assert {r["branch"] for r in sales} <= branches
    assert {r["channel"] for r in sales} <= channels

    expenses = _read(tmp_path / "fact_expense.csv")
    assert {r["category"] for r in expenses} <= categories
    assert {r["vendor"] for r in expenses} <= vendors

    for name in ("fact_deposit", "fact_digest"):
        assert {r["date_key"] for r in _read(tmp_path / f"{name}.csv")} <= dates


def test_the_day_s_digest_reconciles_with_the_rows_behind_it(tmp_path):
    """The digest is the report the shop trusts: its net has to equal its sales minus its expenses."""
    export(tmp_path)
    for row in _read(tmp_path / "fact_digest.csv"):
        assert int(row["net_cents"]) == int(row["sales_cents"]) - int(row["expenses_cents"])


def test_no_value_came_back_as_a_python_bytes_literal(tmp_path):
    counts = export(tmp_path)
    for name in counts:
        for row in _read(tmp_path / f"{name}.csv"):
            for value in row.values():
                assert not value.startswith("b'") and not value.startswith('b"'), f"{name}.csv carries {value!r}"


def test_the_committed_files_have_the_columns_the_export_writes(tmp_path):
    counts = export(tmp_path)
    committed = Path(__file__).resolve().parents[1] / "data" / "star"

    def header(file):
        with open(file, newline="", encoding="utf-8") as fh:
            return next(csv.reader(fh))

    for name in counts:
        assert header(committed / f"{name}.csv") == header(tmp_path / f"{name}.csv"), f"data/star/{name}.csv has the wrong columns"
