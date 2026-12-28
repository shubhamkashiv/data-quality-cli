import io
import sys
import uuid
from pathlib import Path
import pandas as pd
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from dq_cli import DataCleaner, DataQualityError, profile_df, setup_logger

app = FastAPI(title="Data Quality & Cleaning Service", version="1.0.0")
templates = Jinja2Templates(directory=str(ROOT / "app" / "templates"))
logger = setup_logger(ROOT / "logs" / "api.log")

JOBS_DIR = ROOT / "data" / "cleaned" / "jobs"
JOBS_DIR.mkdir(parents=True, exist_ok=True)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "result": None, "error": None})


@app.post("/clean", response_class=HTMLResponse)
async def clean_csv(request: Request, file: UploadFile = File(...)):
    try:
        raw_bytes = await file.read()
        raw_df = pd.read_csv(io.BytesIO(raw_bytes), keep_default_na=True)
        before = profile_df(raw_df)
        cleaned_df = DataCleaner(logger).clean(raw_df)
        after = profile_df(cleaned_df)

        job_id = uuid.uuid4().hex[:10]
        out_path = JOBS_DIR / f"{job_id}_cleaned.csv"
        cleaned_df.to_csv(out_path, index=False)

        result = {
            "job_id": job_id,
            "rows_in": before.rows,
            "rows_out": after.rows,
            "score_before": before.quality_score,
            "score_after": after.quality_score,
        }
        return templates.TemplateResponse("index.html", {"request": request, "result": result, "error": None})
    except DataQualityError as exc:
        return templates.TemplateResponse("index.html", {"request": request, "result": None, "error": str(exc)})
    except Exception as exc:
        logger.error(f"API error: {exc}")
        return templates.TemplateResponse("index.html", {"request": request, "result": None, "error": "Invalid CSV file."})


@app.get("/download/{job_id}")
def download_cleaned(job_id: str):
    safe_id = "".join(ch for ch in job_id if ch.isalnum())
    file_path = JOBS_DIR / f"{safe_id}_cleaned.csv"
    if not file_path.exists():
        return HTMLResponse("Job not found", status_code=404)
    return FileResponse(path=str(file_path), filename=f"cleaned_{safe_id}.csv", media_type="text/csv")
