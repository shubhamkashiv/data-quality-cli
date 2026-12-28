import sys
from pathlib import Path
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from dq_cli import DataCleaner, DataQualityError, setup_logger


def test_cleaner_dedup_and_flags(tmp_path: Path):
    logger = setup_logger(tmp_path / "test.log")
    df = pd.DataFrame({
        "order_id": ["ORD-1", "ORD-1", "ORD-2"],
        "city": [" indore ", None, "BHOPAL"],
        "category": ["Dairy", "", None],
        "order_date": ["2026-12-01", "2026-12-01", "bad-date"],
        "amount": ["200", "200", "-50"],
        "delivery_mins": [20, 20, 500],
    })
    cleaned = DataCleaner(logger).clean(df)
    assert len(cleaned) == 2
    assert cleaned.loc[cleaned["order_id"] == "ORD-2", "is_negative_amount"].iloc[0]
    assert cleaned.loc[cleaned["order_id"] == "ORD-2", "is_invalid_delivery"].iloc[0]


def test_cleaner_missing_columns_raises(tmp_path: Path):
    logger = setup_logger(tmp_path / "err.log")
    df = pd.DataFrame({"order_id": ["ORD-1"], "city": ["Indore"]})
    with pytest.raises(DataQualityError):
        DataCleaner(logger).clean(df)
