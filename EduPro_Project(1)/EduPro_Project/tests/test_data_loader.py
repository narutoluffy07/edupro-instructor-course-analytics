"""tests/test_data_loader.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from utils.data_loader import load_and_validate, DataIngestionError
from config import RAW_EXCEL_PATH


def test_load_and_validate_returns_all_sheets():
    sheets, report = load_and_validate(RAW_EXCEL_PATH)
    assert set(sheets.keys()) == {"Users", "Teachers", "Courses", "Transactions"}


def test_sheet_row_counts_match_source():
    sheets, report = load_and_validate(RAW_EXCEL_PATH)
    assert len(sheets["Users"]) == report.sheets["Users"].n_rows
    assert len(sheets["Transactions"]) == report.sheets["Transactions"].n_rows


def test_no_referential_integrity_violations():
    sheets, report = load_and_validate(RAW_EXCEL_PATH)
    assert report.is_clean(), f"Unexpected integrity issues: {report.referential_integrity}"


def test_missing_file_raises():
    with pytest.raises(DataIngestionError):
        load_and_validate("nonexistent_file.xlsx")


def test_required_columns_present():
    sheets, _ = load_and_validate(RAW_EXCEL_PATH)
    assert "TeacherRating" in sheets["Teachers"].columns
    assert "CourseRating" in sheets["Courses"].columns
    assert "TeacherID" in sheets["Transactions"].columns
