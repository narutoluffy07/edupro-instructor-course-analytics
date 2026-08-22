"""
utils/database.py
------------------
PHASE 7 — DATABASE.

SQLite persistence layer. Tables mirror the source sheets plus derived
metrics tables, so the Streamlit app can query pre-computed analytics
without recomputing on every page load. All queries are parameterized.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pandas as pd

from config import SQLITE_DB_PATH
from utils.logger import get_logger

logger = get_logger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    UserID TEXT PRIMARY KEY,
    UserName TEXT,
    Age INTEGER,
    Gender TEXT
    -- Email intentionally excluded: PII, never persisted/displayed (project rule).
);

CREATE TABLE IF NOT EXISTS teachers (
    TeacherID TEXT PRIMARY KEY,
    TeacherName TEXT,
    Age INTEGER,
    Gender TEXT,
    Expertise TEXT,
    YearsOfExperience REAL,
    TeacherRating REAL
);

CREATE TABLE IF NOT EXISTS courses (
    CourseID TEXT PRIMARY KEY,
    CourseName TEXT,
    CourseCategory TEXT,
    CourseType TEXT,
    CourseLevel TEXT,
    CoursePrice REAL,
    CourseDuration REAL,
    CourseRating REAL
);

CREATE TABLE IF NOT EXISTS transactions (
    TransactionID TEXT PRIMARY KEY,
    UserID TEXT,
    CourseID TEXT,
    TransactionDate TEXT,
    Amount REAL,
    PaymentMethod TEXT,
    TeacherID TEXT,
    FOREIGN KEY (UserID) REFERENCES users(UserID),
    FOREIGN KEY (CourseID) REFERENCES courses(CourseID),
    FOREIGN KEY (TeacherID) REFERENCES teachers(TeacherID)
);

CREATE TABLE IF NOT EXISTS instructor_metrics (
    TeacherID TEXT PRIMARY KEY,
    EnrollmentCount INTEGER,
    UniqueStudents INTEGER,
    UniqueCourses INTEGER,
    AvgCourseRating REAL,
    RatingConsistencyIndex REAL,
    ExperienceImpactScore REAL,
    EnrollmentShare REAL,
    EnrollmentInfluenceRatio REAL,
    InstructorPerformanceScore REAL,
    TeacherCourseRatingGap REAL,
    ExperienceGroup TEXT,
    InstructorRatingTier TEXT,
    FOREIGN KEY (TeacherID) REFERENCES teachers(TeacherID)
);

CREATE TABLE IF NOT EXISTS course_metrics (
    CourseID TEXT PRIMARY KEY,
    EnrollmentCount INTEGER,
    UniqueStudents INTEGER,
    UniqueTeachers INTEGER,
    AvgTeacherRating REAL,
    CourseQualityScore REAL,
    CourseQualityTier TEXT,
    FOREIGN KEY (CourseID) REFERENCES courses(CourseID)
);

CREATE TABLE IF NOT EXISTS analytics_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    analysis_name TEXT,
    result_json TEXT,
    generated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS data_quality_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sheet_name TEXT,
    metric_name TEXT,
    metric_value TEXT,
    logged_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_transactions_userid ON transactions(UserID);
CREATE INDEX IF NOT EXISTS idx_transactions_courseid ON transactions(CourseID);
CREATE INDEX IF NOT EXISTS idx_transactions_teacherid ON transactions(TeacherID);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(TransactionDate);
CREATE INDEX IF NOT EXISTS idx_teachers_expertise ON teachers(Expertise);
CREATE INDEX IF NOT EXISTS idx_courses_category ON courses(CourseCategory);
"""


@contextmanager
def get_connection(db_path: str | Path = SQLITE_DB_PATH) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize_schema(db_path: str | Path = SQLITE_DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
    logger.info("Database schema initialized at %s", db_path)


def persist_core_tables(sheets: dict, db_path: str | Path = SQLITE_DB_PATH) -> None:
    """Writes cleaned Users(no email)/Teachers/Courses/Transactions into SQLite."""
    with get_connection(db_path) as conn:
        users_safe = sheets["Users"][["UserID", "UserName", "Age", "Gender"]]
        users_safe.to_sql("users", conn, if_exists="replace", index=False)
        sheets["Teachers"].to_sql("teachers", conn, if_exists="replace", index=False)
        sheets["Courses"].to_sql("courses", conn, if_exists="replace", index=False)

        trans = sheets["Transactions"].copy()
        trans["TransactionDate"] = trans["TransactionDate"].astype(str)
        trans.to_sql("transactions", conn, if_exists="replace", index=False)
    logger.info("Core tables persisted to SQLite.")


def persist_metrics(instructor_df: pd.DataFrame, course_df: pd.DataFrame,
                     db_path: str | Path = SQLITE_DB_PATH) -> None:
    cols_instr = [
        "TeacherID", "EnrollmentCount", "UniqueStudents", "UniqueCourses", "AvgCourseRating",
        "RatingConsistencyIndex", "ExperienceImpactScore", "EnrollmentShare",
        "EnrollmentInfluenceRatio", "InstructorPerformanceScore", "TeacherCourseRatingGap",
        "ExperienceGroup", "InstructorRatingTier",
    ]
    cols_course = [
        "CourseID", "EnrollmentCount", "UniqueStudents", "UniqueTeachers",
        "AvgTeacherRating", "CourseQualityScore", "CourseQualityTier",
    ]
    with get_connection(db_path) as conn:
        instructor_df[cols_instr].to_sql("instructor_metrics", conn, if_exists="replace", index=False)
        course_df[cols_course].to_sql("course_metrics", conn, if_exists="replace", index=False)
    logger.info("Instructor/course metrics persisted to SQLite.")


def log_data_quality(report, db_path: str | Path = SQLITE_DB_PATH) -> None:
    rows = []
    for sheet_name, sq in report.sheets.items():
        rows.append((sheet_name, "duplicate_rows", str(sq.duplicate_rows)))
        rows.append((sheet_name, "duplicate_ids", str(sq.duplicate_ids)))
        for metric, value in sq.invalid_values.items():
            rows.append((sheet_name, metric, str(value)))
    for metric, value in report.referential_integrity.items():
        rows.append(("Transactions", metric, str(value)))

    with get_connection(db_path) as conn:
        conn.executemany(
            "INSERT INTO data_quality_logs (sheet_name, metric_name, metric_value) VALUES (?, ?, ?)",
            rows,
        )
    logger.info("Data quality log written (%d rows).", len(rows))


def query(sql: str, params: tuple = (), db_path: str | Path = SQLITE_DB_PATH) -> pd.DataFrame:
    """Parameterized read query, returns a DataFrame."""
    with get_connection(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def run_full_pipeline_and_persist(excel_path: str | Path, db_path: str | Path = SQLITE_DB_PATH) -> dict:
    """
    Convenience orchestration: ingest -> clean -> integrate -> engineer features
    -> persist to SQLite. Returns all key in-memory artifacts for reuse by the
    Streamlit app (so it doesn't need to re-read SQLite immediately after).
    """
    from utils.data_loader import load_and_validate
    from utils.preprocessing import (
        clean_sheets, build_master_dataset, build_instructor_level_dataset,
        build_course_level_dataset, build_category_level_dataset,
        build_expertise_level_dataset, build_teacher_course_dataset,
    )
    from utils.feature_engineering import (
        engineer_instructor_features, engineer_course_features,
        engineer_category_features, engineer_expertise_features,
        engineer_course_level_features,
    )

    sheets, report = load_and_validate(excel_path)
    cleaned, cleaning_log = clean_sheets(sheets)
    master = build_master_dataset(cleaned)

    instructor_df = engineer_instructor_features(
        build_instructor_level_dataset(master, cleaned["Teachers"]), master
    )
    course_df = engineer_course_features(build_course_level_dataset(master, cleaned["Courses"]))
    category_df = engineer_category_features(build_category_level_dataset(master))
    expertise_df = engineer_expertise_features(build_expertise_level_dataset(master))
    level_df = engineer_course_level_features(master)
    teacher_course_df = build_teacher_course_dataset(master)

    initialize_schema(db_path)
    persist_core_tables(cleaned, db_path)
    persist_metrics(instructor_df, course_df, db_path)
    log_data_quality(report, db_path)

    return {
        "sheets": cleaned,
        "report": report,
        "cleaning_log": cleaning_log,
        "master": master,
        "instructor_df": instructor_df,
        "course_df": course_df,
        "category_df": category_df,
        "expertise_df": expertise_df,
        "level_df": level_df,
        "teacher_course_df": teacher_course_df,
    }
