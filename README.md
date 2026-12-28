# Data Quality & Cleaning CLI & Studio

End-to-end Python, Pandas, and FastAPI data quality service with a CLI workflow and interactive web UI for schema checks, deduplication, imputation, outlier flagging, and CSV export. Live: https://data-quality-cli.onrender.com/ | Repo: https://github.com/shubhamkashiv/data-quality-cli

![Dashboard Preview](dashboard/dashboard_overview.png)

## Project Overview

Raw operational CSVs often bring duplicates, missing amounts, bad dates, negative values, and extreme delivery outliers into pipelines. This project pairs `dq_cli` with a FastAPI studio (`app/main.py` + `app/templates/index.html`) exposing `/health`, `/clean`, `/download/{job_id}`, and `/docs`.

## Key Metrics / KPIs

- Sample run (`sample_messy_orders_v2.csv`): 10 -> 9 rows, Quality Score 69.33 -> 100.0 (Job `68c42d4867`)
- Earlier sample verification: 10 -> 9 rows, Quality Score 69.33 -> 100.0 (Job `ad708fc7b9`)
- API status: `/health` returns `ok`; `/clean` returns HTTP `200` on valid CSVs and schema-error responses
- Latest commit on `main`: `da38db6` (drag-drop, Choose File, spinner, KPI cards, Home/Reset, Clean Another File)

## Key Insights from the Dashboard

- **Duplicate Removal (10 -> 9 rows):** Removed duplicate `ORD-101` before aggregation.
- **Missing Value Imputation (`310` on `ORD-102`):** Filled missing `amount` without dropping context.
- **Audit Flags (5 pills shown in Studio):** Duplicate Removal, Median / Group Imputation, `is_date_invalid` Flag, `is_negative_amount` Flag, and `is_invalid_delivery` Flag.
- **Quality Score Lift (+30.67 pts):** Improved from 69.33 to 100.0 with full-width progression bar.

## Actionable Recommendations

- Enforce required columns (`order_id`, `order_date`, `city`, `category`, `amount`, `delivery_mins`) upstream.
- Quarantine `is_negative_amount = TRUE` and `is_date_invalid = TRUE` rows before BI refresh.
- Prune old `data/cleaned/jobs/` exports and avoid re-saving CSVs in Excel.

## UI & Overview Screenshots

- ![Studio Upload Home](dashboard/ui_home.png)
- ![Pipeline Results & KPI Dashboard](dashboard/dashboard_overview.png)

## Tools & Tech Stack

- **Python & Pandas:** Profiling, deduplication, imputation, outlier flags, CSV export
- **FastAPI & Jinja2:** API routes and interactive web UI
- **SQL:** Schema and warehouse readiness checks
- **Power BI / Studio KPIs:** Executive score & row-count reporting
- **Git / GitHub & Render:** Version control (`main`) and cloud hosting

## Repository Structure

```text
data-quality-cli/
├── app/main.py & templates/index.html
├── dashboard/ (ui_home.png, dashboard_overview.png)
├── data/ (raw/messy_orders.csv, cleaned/jobs/)
├── notebooks/03_report_and_cli.ipynb
├── src/dq_cli/
├── .gitignore
└── README.md
```
