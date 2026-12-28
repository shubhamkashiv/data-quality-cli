import io, sys, uuid
from pathlib import Path
import pandas as pd
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from dq_cli import DataCleaner, DataQualityError, profile_df, setup_logger

app = FastAPI(title="Data Quality & Cleaning Service", version="1.0.0")
templates = Jinja2Templates(directory=str(ROOT / "app" / "templates"))
logger = setup_logger(ROOT / "logs" / "api.log")
JOBS_DIR = ROOT / "data" / "cleaned" / "jobs"
JOBS_DIR.mkdir(parents=True, exist_ok=True)

def render_ui(request: Request, result=None, error=None):
    ctx = {"request": request, "result": result, "error": error}
    try:
        return templates.TemplateResponse(request, "index.html", context=ctx)
    except TypeError:
        return templates.TemplateResponse("index.html", ctx)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return render_ui(request)

@app.post("/clean", response_class=HTMLResponse)
async def clean_csv(request: Request, file: UploadFile = File(...)):
    try:
        raw_df = pd.read_csv(io.BytesIO(await file.read()), keep_default_na=True)
        before, cleaned_df = profile_df(raw_df), DataCleaner(logger).clean(raw_df)
        after = profile_df(cleaned_df)
        job_id = uuid.uuid4().hex[:10]
        cleaned_df.to_csv(JOBS_DIR / f"{job_id}_cleaned.csv", index=False)
        return render_ui(request, result={"job_id": job_id, "rows_in": before.rows, "rows_out": after.rows, "score_before": before.quality_score, "score_after": after.quality_score})
    except DataQualityError as exc:
        return render_ui(request, error=str(exc))
    except Exception as exc:
        return render_ui(request, error=f"Invalid CSV file: {exc}")

@app.get("/download/{job_id}")
def download_cleaned(job_id: str):
    file_path = JOBS_DIR / f"{''.join(c for c in job_id if c.isalnum())}_cleaned.csv"
    if not file_path.exists():
        return HTMLResponse("Job not found", status_code=404)
    return FileResponse(path=str(file_path), filename=f"cleaned_{file_path.stem}.csv", media_type="text/csv")
