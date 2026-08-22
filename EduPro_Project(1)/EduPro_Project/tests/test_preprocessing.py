"""tests/test_preprocessing.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils.data_loader import load_and_validate
from utils.preprocessing import clean_sheets, build_master_dataset, build_instructor_level_dataset
from config import RAW_EXCEL_PATH


def _load_cleaned():
    sheets, _ = load_and_validate(RAW_EXCEL_PATH)
    cleaned, log = clean_sheets(sheets)
    return cleaned, log


def test_clean_sheets_preserves_row_counts():
    cleaned, _ = _load_cleaned()
    sheets, _ = load_and_validate(RAW_EXCEL_PATH)
    for name in sheets:
        assert len(cleaned[name]) == len(sheets[name]), f"{name} row count changed unexpectedly"


def test_transaction_date_is_datetime():
    cleaned, _ = _load_cleaned()
    import pandas as pd
    assert pd.api.types.is_datetime64_any_dtype(cleaned["Transactions"]["TransactionDate"])


def test_master_dataset_row_count_matches_transactions():
    cleaned, _ = _load_cleaned()
    master = build_master_dataset(cleaned)
    assert len(master) == len(cleaned["Transactions"])


def test_master_dataset_has_no_null_teacher_or_course_rating():
    cleaned, _ = _load_cleaned()
    master = build_master_dataset(cleaned)
    # every transaction should join successfully given verified referential integrity
    assert master["CourseRating"].isnull().sum() == 0
    assert master["TeacherRating"].isnull().sum() == 0


def test_instructor_level_dataset_one_row_per_teacher():
    cleaned, _ = _load_cleaned()
    master = build_master_dataset(cleaned)
    instr = build_instructor_level_dataset(master, cleaned["Teachers"])
    assert len(instr) == len(cleaned["Teachers"])
    assert instr["TeacherID"].is_unique
