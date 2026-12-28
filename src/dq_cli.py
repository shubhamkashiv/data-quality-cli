import argparse
import logging
from dataclasses import asdict, dataclass
from pathlib import Path
import numpy as np
import pandas as pd
from jinja2 import Template


class DataQualityError(Exception):
    """Raised when input dataset fails validation."""


def setup_logger(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("dq_cli")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    fh = logging.FileHandler(log_path, mode="a", encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


@dataclass
class ProfileSummary:
    rows: int
    duplicate_ids: int
    missing_cells: int
    negative_amounts: int
    invalid_delivery_mins: int
    quality_score: float


def profile_df(df: pd.DataFrame) -> ProfileSummary:
    missing_cells = int(df.isna().sum().sum())
    dup_ids = int(df["order_id"].duplicated().sum()) if "order_id" in df.columns else 0
    amt_num = pd.to_numeric(df["amount"], errors="coerce") if "amount" in df.columns else pd.Series(dtype="float64")
    neg_amt = int((amt_num < 0).sum())
    deliv_num = pd.to_numeric(df["delivery_mins"], errors="coerce") if "delivery_mins" in df.columns else pd.Series(dtype="float64")
    bad_deliv = int(((deliv_num <= 0) | (deliv_num > 180)).sum())
    total_cells = max(1, df.shape[0] * max(1, df.shape[1]))
    penalty = (missing_cells / total_cells) * 40 + min(30.0, (dup_ids / max(1, len(df))) * 100) + min(30.0, ((neg_amt + bad_deliv) / max(1, len(df))) * 100)
    return ProfileSummary(
        rows=int(df.shape[0]),
        duplicate_ids=dup_ids,
        missing_cells=missing_cells,
        negative_amounts=neg_amt,
        invalid_delivery_mins=bad_deliv,
        quality_score=round(max(0.0, 100.0 - penalty), 2),
    )


class DataCleaner:
    REQUIRED_COLS = {"order_id", "city", "category", "order_date", "amount", "delivery_mins"}

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            raise DataQualityError("Input CSV is empty.")
        missing_cols = self.REQUIRED_COLS - set(df.columns)
        if missing_cols:
            raise DataQualityError(f"Missing required columns: {sorted(missing_cols)}")

        out = df.drop_duplicates(subset=["order_id"], keep="first").copy()
        for col in ["city", "category"]:
            out[col] = out[col].astype("string").str.strip().replace({"": pd.NA, "None": pd.NA, "nan": pd.NA, "NaN": pd.NA}).str.title()
        out["city"] = out["city"].fillna("Unknown")
        out["category"] = out["category"].fillna("Uncategorized")

        parsed_dates = pd.to_datetime(out["order_date"], format="mixed", errors="coerce")
        out["order_date"] = parsed_dates.dt.strftime("%Y-%m-%d").fillna("1970-01-01")
        out["is_date_imputed"] = parsed_dates.isna()

        amt_num = pd.to_numeric(out["amount"].astype("string").str.strip(), errors="coerce")
        out["is_negative_amount"] = amt_num.lt(0).fillna(False)
        amt_clean = amt_num.where(amt_num >= 0, np.nan)
        out["amount"] = amt_clean.fillna(round(float(amt_clean.median()) if amt_clean.notna().any() else 0.0, 2))

        deliv_num = pd.to_numeric(out["delivery_mins"], errors="coerce")
        valid_mask = deliv_num.between(1, 180, inclusive="both")
        out["is_invalid_delivery"] = (~valid_mask).fillna(True)
        out["delivery_mins"] = deliv_num.where(valid_mask, round(float(deliv_num[valid_mask].median()) if valid_mask.any() else 30.0, 1))

        self.logger.info(f"Cleaned rows={len(out)}")
        return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Automated Data Quality & Cleaning CLI")
    parser.add_argument("--input", required=True, help="Path to messy input CSV")
    parser.add_argument("--output", required=True, help="Path to cleaned output CSV")
    parser.add_argument("--report", required=True, help="Path to HTML report")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    logger = setup_logger(root / "logs" / "pipeline.log")

    try:
        raw_df = pd.read_csv(args.input, keep_default_na=True)
        before = profile_df(raw_df)
        cleaned_df = DataCleaner(logger).clean(raw_df)
        after = profile_df(cleaned_df)

        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        cleaned_df.to_csv(args.output, index=False)

        html = Template("<h1>DQ Report</h1><p>Score: {{b}} -> {{a}}</p><p>Rows: {{r}}</p>").render(
            b=before.quality_score, a=after.quality_score, r=after.rows
        )
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(html, encoding="utf-8")
        logger.info(f"CLI finished | score {before.quality_score} -> {after.quality_score}")
    except DataQualityError as exc:
        logger.error(f"Validation failed: {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
