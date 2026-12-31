# The star schema, exported from the database

Written by `scripts/export_star.py`, which reads the same tables the daily report queries:

    python -m scripts.export_star            # writes data/star/
    python -m scripts.export_star --out /tmp/star

Money is in piastres, exactly as the service stores it.

| file | grain | keys |
| --- | --- | --- |
| `fact_sales.csv` | one sale | `date_key` → `dim_date`, `branch` → `dim_branch`, `channel` → `dim_channel`; net amount and the returned flag |
| `fact_expense.csv` | one expense | `date_key` → `dim_date`, `category` → `dim_category`, `vendor` → `dim_vendor`; amount and whether a receipt exists |
| `fact_deposit.csv` | one deposit | `date_key` → `dim_date`; amount and reference |
| `fact_digest.csv` | one day's report | `date_key` → `dim_date`; sales, expenses, net, orders, discrepancies, delivery state |
| `dim_date.csv` | one date the report touches | `date_key`, with its year and month |
| `dim_branch.csv` / `dim_channel.csv` / `dim_category.csv` / `dim_vendor.csv` | one value each | `branch`, `channel`, `category`, `vendor` |

In Power BI: relate each fact on `date_key` → `dim_date`, and the branch, channel, category and
vendor columns to their dimensions. Takings by branch and channel, the expense mix, the day's net
against its deposits, and the discrepancy count are then one pivot against the same slicers.

Counts from the seeded shop, not a sample: 1,109 sales, 87 expenses, 29 deposits and 7 daily digests
over 30 dates, 2 branches, 3 channels, 6 categories and 6 vendors.
