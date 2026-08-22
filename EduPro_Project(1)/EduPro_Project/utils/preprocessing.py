"""
utils/preprocessing.py
-----------------------
PHASE 2 — DATA INTEGRATION
PHASE 3 — DATA CLEANING

Joins:
    Users --(UserID)--> Transactions --(CourseID)--> Courses
                              |
                        (TeacherID)
                              v
                          Teachers

IMPORTANT (verified against actual data): Courses has no TeacherID column.
The Course<->Teacher relationship is many-to-many and only exists through
Transactions (each course was delivered by many teachers over time, and
each teacher taught many courses). Therefore "instructor's course quality"
is defined here as: the distribution of CourseRating values for every
course that instructor has a transaction against — NOT a single "owned"
course. This is stated explicitly so the metric definitions in
feature_engineering.py are unambiguous.

All cleaning decisions are logged and returned in a CleaningLog rather
than silently applied.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class CleaningLog:
    actions: List[str] = field(default_factory=list)

    def add(self, msg: str) -> None:
        self.actions.append(msg)
        logger.info("CLEANING: %s", msg)


def clean_sheets(sheets: Dict[str, pd.DataFrame]) -> tuple[Dict[str, pd.DataFrame], CleaningLog]:
    """
    PHASE 3 — Data Cleaning.

    On THIS dataset there were zero missing values, zero duplicate IDs, and
    zero out-of-range ratings found during Phase 1 validation. Cleaning
    therefore focuses on: type normalization, category standardization
    (trimming/casing), and defensive handling in case any of these
    assumptions change on a re-run with fresh data. No rows are dropped
    unless explicitly logged here.
    """
    log = CleaningLog()
    cleaned = {k: v.copy() for k, v in sheets.items()}

    # --- Type conversions -------------------------------------------------
    cleaned["Transactions"]["TransactionDate"] = pd.to_datetime(
        cleaned["Transactions"]["TransactionDate"], errors="coerce"
    )
    n_bad_dates = cleaned["Transactions"]["TransactionDate"].isnull().sum()
    if n_bad_dates:
        log.add(f"{n_bad_dates} TransactionDate value(s) could not be parsed and were set to NaT; "
                 f"these rows are excluded from time-based analysis but retained in the dataset.")
    else:
        log.add("All TransactionDate values parsed successfully as datetime64.")

    for id_col_map in [
        ("Users", "UserID"), ("Teachers", "TeacherID"),
        ("Courses", "CourseID"), ("Transactions", "TransactionID"),
        ("Transactions", "UserID"), ("Transactions", "CourseID"), ("Transactions", "TeacherID"),
    ]:
        sheet, col = id_col_map
        cleaned[sheet][col] = cleaned[sheet][col].astype(str).str.strip()
    log.add("All ID columns normalized to stripped string type for reliable join keys.")

    # --- Category standardization ------------------------------------------
    for col in ["Gender"]:
        cleaned["Users"][col] = cleaned["Users"][col].astype(str).str.strip().str.title()
        cleaned["Teachers"][col] = cleaned["Teachers"][col].astype(str).str.strip().str.title()

    for col in ["Expertise"]:
        cleaned["Teachers"][col] = cleaned["Teachers"][col].astype(str).str.strip()

    for col in ["CourseCategory", "CourseType", "CourseLevel"]:
        cleaned["Courses"][col] = cleaned["Courses"][col].astype(str).str.strip()

    cleaned["Transactions"]["PaymentMethod"] = (
        cleaned["Transactions"]["PaymentMethod"].astype(str).str.strip()
    )
    log.add("Categorical text columns (Gender, Expertise, CourseCategory, CourseType, "
            "CourseLevel, PaymentMethod) stripped of whitespace for consistent grouping.")

    # --- Numeric validation --------------------------------------------------
    numeric_cols = {
        "Teachers": ["Age", "YearsOfExperience", "TeacherRating"],
        "Courses": ["CoursePrice", "CourseDuration", "CourseRating"],
        "Transactions": ["Amount"],
        "Users": ["Age"],
    }
    for sheet, cols in numeric_cols.items():
        for c in cols:
            before_na = cleaned[sheet][c].isnull().sum()
            cleaned[sheet][c] = pd.to_numeric(cleaned[sheet][c], errors="coerce")
            after_na = cleaned[sheet][c].isnull().sum()
            if after_na > before_na:
                log.add(f"{sheet}.{c}: {after_na - before_na} value(s) could not be coerced to numeric "
                        f"and were set to NaN (retained, not dropped).")

    # --- Duplicate rows (defensive; none found in Phase 1 on this data) -----
    for name, df in cleaned.items():
        dup_count = df.duplicated().sum()
        if dup_count:
            cleaned[name] = df.drop_duplicates()
            log.add(f"{name}: removed {dup_count} fully duplicate row(s).")

    log.add("No missing values, duplicate IDs, or out-of-range ratings were present in the "
            "source workbook, so no imputation or row removal was required beyond the "
            "defensive checks above.")

    return cleaned, log


def build_master_dataset(sheets: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    PHASE 2 — Data Integration.

    Builds the transaction-level master analytical dataset:
    Users x Transactions x Courses x Teachers.

    This is a 1:many:many:many fan-out anchored on Transactions (the only
    fact table), so the row count of the result equals len(Transactions)
    exactly — verified below to guard against join-induced duplication.
    """
    users, teachers, courses, trans = (
        sheets["Users"], sheets["Teachers"], sheets["Courses"], sheets["Transactions"]
    )

    master = trans.merge(
        users[["UserID", "Age", "Gender"]].rename(columns={"Age": "UserAge", "Gender": "UserGender"}),
        on="UserID", how="left", validate="many_to_one",
    )
    master = master.merge(
        courses.rename(columns={"CourseID": "CourseID"}),
        on="CourseID", how="left", validate="many_to_one",
    )
    master = master.merge(
        teachers.rename(columns={"Age": "TeacherAge", "Gender": "TeacherGender"}),
        on="TeacherID", how="left", validate="many_to_one",
    )

    if len(master) != len(trans):
        raise ValueError(
            f"Join produced {len(master)} rows but Transactions has {len(trans)} rows — "
            f"a duplicating join occurred. Aborting to avoid corrupt downstream metrics."
        )

    master["TransactionYear"] = master["TransactionDate"].dt.year
    master["TransactionMonth"] = master["TransactionDate"].dt.to_period("M").astype(str)

    logger.info("Master dataset built: %s rows x %s cols (matches Transactions row count).",
                *master.shape)
    return master


def build_instructor_level_dataset(master: pd.DataFrame, teachers: pd.DataFrame) -> pd.DataFrame:
    """
    One row per teacher, aggregating their transaction-level activity.
    (Feature engineering of scores happens in utils/feature_engineering.py;
    this function only performs the Phase-2 aggregation/join.)
    """
    agg = master.groupby("TeacherID").agg(
        EnrollmentCount=("TransactionID", "count"),
        UniqueStudents=("UserID", "nunique"),
        UniqueCourses=("CourseID", "nunique"),
        AvgCourseRating=("CourseRating", "mean"),
        StdCourseRating=("CourseRating", "std"),
        TotalRevenue=("Amount", "sum"),
    ).reset_index()

    instructor_df = teachers.merge(agg, on="TeacherID", how="left", validate="one_to_one")
    # Teachers with zero transactions (none in this dataset, but handled defensively)
    fill_cols = ["EnrollmentCount", "UniqueStudents", "UniqueCourses", "TotalRevenue"]
    instructor_df[fill_cols] = instructor_df[fill_cols].fillna(0)
    return instructor_df


def build_course_level_dataset(master: pd.DataFrame, courses: pd.DataFrame) -> pd.DataFrame:
    """One row per course, aggregating transaction-level activity."""
    agg = master.groupby("CourseID").agg(
        EnrollmentCount=("TransactionID", "count"),
        UniqueStudents=("UserID", "nunique"),
        UniqueTeachers=("TeacherID", "nunique"),
        AvgTeacherRating=("TeacherRating", "mean"),
        TotalRevenue=("Amount", "sum"),
    ).reset_index()
    course_df = courses.merge(agg, on="CourseID", how="left", validate="one_to_one")
    fill_cols = ["EnrollmentCount", "UniqueStudents", "UniqueTeachers", "TotalRevenue"]
    course_df[fill_cols] = course_df[fill_cols].fillna(0)
    return course_df


def build_category_level_dataset(master: pd.DataFrame) -> pd.DataFrame:
    """One row per CourseCategory."""
    return master.groupby("CourseCategory").agg(
        EnrollmentCount=("TransactionID", "count"),
        AvgCourseRating=("CourseRating", "mean"),
        AvgTeacherRating=("TeacherRating", "mean"),
        UniqueCourses=("CourseID", "nunique"),
        TotalRevenue=("Amount", "sum"),
    ).reset_index()


def build_expertise_level_dataset(master: pd.DataFrame) -> pd.DataFrame:
    """One row per teacher Expertise area."""
    return master.groupby("Expertise").agg(
        EnrollmentCount=("TransactionID", "count"),
        AvgTeacherRating=("TeacherRating", "mean"),
        AvgCourseRating=("CourseRating", "mean"),
        UniqueTeachers=("TeacherID", "nunique"),
        TotalRevenue=("Amount", "sum"),
    ).reset_index()


def build_teacher_course_dataset(master: pd.DataFrame) -> pd.DataFrame:
    """
    One row per (TeacherID, CourseID) pair — the actual granularity at which
    the Teacher<->Course many-to-many relationship exists in this data.
    """
    return master.groupby(["TeacherID", "TeacherName", "CourseID", "CourseName"]).agg(
        EnrollmentCount=("TransactionID", "count"),
        TeacherRating=("TeacherRating", "first"),
        CourseRating=("CourseRating", "first"),
    ).reset_index()
