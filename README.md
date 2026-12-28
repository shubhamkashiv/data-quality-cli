# Automated Data Quality & Cleaning Service (CLI + FastAPI)

Modular Python data-quality auditing, cleaning, logging, HTML reporting, and web upload service built with VS Code Jupyter Notebooks (`.ipynb`), exported to `src/dq_cli.py`, served via FastAPI (`app/main.py`), and verified with `pytest`.

## Features
- **Profiling & Quality Score:** Checks missing cells, duplicate `order_id`s, negative amounts, and invalid delivery SLAs.
- **OOP Cleaning & Error Handling:** `DataCleaner` + `DataQualityError` + file/console logging.
- **CLI & Web UI:** Run from terminal (`src/dq_cli.py`) or upload CSVs at `/` with `/health` and `/download/{job_id}`.
- **Docker Ready:** Dockerfile using `${PORT:-8000}` for Render/Railway/Docker.

## Quickstart (Windows PowerShell + `.venv`)
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python src\dq_cli.py --input data\raw\messy_orders.csv --output data\cleaned\cleaned_orders.csv --report reports\dq_report.html
pytest -v
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
