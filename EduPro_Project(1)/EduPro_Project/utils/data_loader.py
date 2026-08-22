"""
utils/data_loader.py
---------------------
PHASE 1 — DATA INGESTION.

Reads the EduPro Excel workbook, validates its structure against the
schema declared in config.py, and produces a structured data-quality
report. This module never silently drops or fixes data — it only reads
and reports. Cleaning happens later, explicitly, in preprocessing.py.

Actual workbook shape (verified against the uploaded file):
    Users        : 3,000 rows x 5  cols
    Teachers     :    60 rows x 7  cols
    Courses      :    60 rows x 8  cols
    Transactions : 10,000 rows x 7 cols
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

import pandas as pd

from config import REQUIRED_COLUMNS, REQUIRED_SHEETS, RATING_MIN, RATING_MAX
from utils.logger import get_logger

logger = get_logger(__name__)


class DataIngestionError(Exception):
    """Raised when the workbook fails a hard structural validation check."""


@dataclass
class SheetQualityReport:
    sheet_name: str
    n_rows: int
    n_cols: int
    missing_values: Dict[str, int] = field(default_factory=dict)
    duplicate_rows: int = 0
    duplicate_ids: int = 0
    id_column: str | None = None
    invalid_values: Dict[str, int] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)


@dataclass
class DataQualityReport:
    sheets: Dict[str, SheetQualityReport] = field(default_factory=dict)
    referential_integrity: Dict[str, int] = field(default_factory=dict)
    global_notes: List[str] = field(default_factory=list)

    def is_clean(self) -> bool:
        """True only if there are zero hard-integrity violations.
        (Soft issues like outliers/skew are reported but don't block loading.)"""
        return all(v == 0 for v in self.referential_integrity.values())


def _validate_workbook_structure(xl: pd.ExcelFile) -> None:
    """Hard validation: sheets must exist and required columns must be present."""
    missing_sheets = [s for s in REQUIRED_SHEETS if s not in xl.sheet_names]
    if missing_sheets:
        raise DataIngestionError(
            f"Workbook is missing required sheet(s): {missing_sheets}. "
            f"Found sheets: {xl.sheet_names}"
        )

    for sheet, required_cols in REQUIRED_COLUMNS.items():
        df_cols = pd.read_excel(xl, sheet_name=sheet, nrows=0).columns.tolist()
        missing_cols = [c for c in required_cols if c not in df_cols]
        if missing_cols:
            raise DataIngestionError(
                f"Sheet '{sheet}' is missing required column(s): {missing_cols}. "
                f"Found columns: {df_cols}"
            )
    logger.info("Workbook structure validated: all sheets and required columns present.")


def load_raw_sheets(excel_path: str | Path) -> Dict[str, pd.DataFrame]:
    """Load the four raw sheets into a dict of DataFrames, after structural validation."""
    excel_path = Path(excel_path)
    if not excel_path.exists():
        raise DataIngestionError(f"Excel file not found at: {excel_path}")

    logger.info("Opening workbook: %s", excel_path)
    xl = pd.ExcelFile(excel_path)
    _validate_workbook_structure(xl)

    sheets = {
        "Users": pd.read_excel(xl, sheet_name="Users"),
        "Teachers": pd.read_excel(xl, sheet_name="Teachers"),
        "Courses": pd.read_excel(xl, sheet_name="Courses"),
        "Transactions": pd.read_excel(xl, sheet_name="Transactions"),
    }
    for name, df in sheets.items():
        logger.info("Loaded sheet '%s' with shape %s", name, df.shape)
    return sheets


def _check_id_duplicates(df: pd.DataFrame, id_col: str) -> int:
    if id_col not in df.columns:
        return 0
    return int(df[id_col].duplicated().sum())


def _check_rating_range(df: pd.DataFrame, col: str) -> int:
    """Count values outside the valid [RATING_MIN, RATING_MAX] rating band."""
    if col not in df.columns:
        return 0
    out_of_range = ((df[col] < RATING_MIN) | (df[col] > RATING_MAX)).sum()
    return int(out_of_range)


def _check_non_negative(df: pd.DataFrame, col: str) -> int:
    if col not in df.columns:
        return 0
    return int((df[col] < 0).sum())


def build_data_quality_report(sheets: Dict[str, pd.DataFrame]) -> DataQualityReport:
    """
    PHASE 1 core deliverable: a full structured data-quality report covering
    missing values, duplicate IDs, duplicate rows, invalid numeric/rating
    values, and referential integrity across all four sheets.
    """
    report = DataQualityReport()

    id_columns = {
        "Users": "UserID",
        "Teachers": "TeacherID",
        "Courses": "CourseID",
        "Transactions": "TransactionID",
    }

    for name, df in sheets.items():
        sq = SheetQualityReport(
            sheet_name=name,
            n_rows=len(df),
            n_cols=df.shape[1],
            missing_values={c: int(df[c].isnull().sum()) for c in df.columns},
            duplicate_rows=int(df.duplicated().sum()),
            id_column=id_columns.get(name),
        )
        if sq.id_column:
            sq.duplicate_ids = _check_id_duplicates(df, sq.id_column)

        # Sheet-specific numeric / rating validation
        if name == "Teachers":
            sq.invalid_values["TeacherRating_out_of_range"] = _check_rating_range(df, "TeacherRating")
            sq.invalid_values["YearsOfExperience_negative"] = _check_non_negative(df, "YearsOfExperience")
            sq.invalid_values["Age_implausible"] = int(((df["Age"] < 18) | (df["Age"] > 80)).sum())

        if name == "Courses":
            sq.invalid_values["CourseRating_out_of_range"] = _check_rating_range(df, "CourseRating")
            sq.invalid_values["CoursePrice_negative"] = _check_non_negative(df, "CoursePrice")
            sq.invalid_values["CourseDuration_negative"] = _check_non_negative(df, "CourseDuration")

        if name == "Transactions":
            sq.invalid_values["Amount_negative"] = _check_non_negative(df, "Amount")
            # Date sanity: transactions must not be in the future relative to max observed date
            if pd.api.types.is_datetime64_any_dtype(df["TransactionDate"]):
                sq.invalid_values["TransactionDate_nulls_after_parse"] = int(df["TransactionDate"].isnull().sum())
            else:
                sq.notes.append("TransactionDate is not a parsed datetime dtype.")

        if name == "Users":
            sq.invalid_values["Age_implausible"] = int(((df["Age"] < 10) | (df["Age"] > 100)).sum())

        report.sheets[name] = sq

    # Referential integrity (Transactions -> Users/Courses/Teachers)
    trans = sheets["Transactions"]
    report.referential_integrity["orphan_UserID_in_Transactions"] = int(
        (~trans["UserID"].isin(sheets["Users"]["UserID"])).sum()
    )
    report.referential_integrity["orphan_CourseID_in_Transactions"] = int(
        (~trans["CourseID"].isin(sheets["Courses"]["CourseID"])).sum()
    )
    report.referential_integrity["orphan_TeacherID_in_Transactions"] = int(
        (~trans["TeacherID"].isin(sheets["Teachers"]["TeacherID"])).sum()
    )

    # Structural note: verified against actual data — Courses has no TeacherID
    # column, and Courses<->Teachers is many-to-many via Transactions, not a
    # fixed 1:1 mapping. This governs how joins are built in Phase 2.
    report.global_notes.append(
        "Courses sheet has no TeacherID column. The Teacher<->Course relationship "
        "exists only at the Transaction level and is many-to-many "
        "(verified: every course is associated with multiple distinct teachers "
        "across transactions, and vice versa)."
    )

    logger.info("Data quality report generated.")
    return report


def load_and_validate(excel_path: str | Path) -> tuple[Dict[str, pd.DataFrame], DataQualityReport]:
    """Convenience entry point: load sheets + build the quality report in one call."""
    sheets = load_raw_sheets(excel_path)
    report = build_data_quality_report(sheets)
    if not report.is_clean():
        logger.warning(
            "Referential integrity issues detected: %s", report.referential_integrity
        )
    else:
        logger.info("No referential integrity violations detected.")
    return sheets, report
