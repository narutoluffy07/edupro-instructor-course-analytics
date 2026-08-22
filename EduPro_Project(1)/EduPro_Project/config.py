"""
config.py
---------
Central configuration for the EduPro Instructor Performance and
Course Quality Evaluation platform.

All thresholds defined here are DATA-DRIVEN: they were computed from
the actual uploaded workbook (see docs/METHODOLOGY.md for the derivation),
not chosen arbitrarily. If the underlying dataset changes materially,
these should be recomputed (utils/feature_engineering.py exposes a
`recompute_thresholds()` helper for that).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_DIR = BASE_DIR / "database"
REPORTS_DIR = BASE_DIR / "reports"
ASSETS_DIR = BASE_DIR / "assets"

RAW_EXCEL_PATH = DATA_DIR / "edupro.xlsx"
SQLITE_DB_PATH = DATABASE_DIR / "edupro.db"

for _dir in (DATA_DIR, DATABASE_DIR, REPORTS_DIR, ASSETS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Expected workbook schema (source of truth = actual uploaded file)
# ---------------------------------------------------------------------------
REQUIRED_SHEETS = ["Users", "Teachers", "Courses", "Transactions"]

REQUIRED_COLUMNS = {
    "Users": ["UserID", "UserName", "Age", "Gender", "Email"],
    "Teachers": [
        "TeacherID", "TeacherName", "Age", "Gender",
        "Expertise", "YearsOfExperience", "TeacherRating",
    ],
    "Courses": [
        "CourseID", "CourseName", "CourseCategory", "CourseType",
        "CourseLevel", "CoursePrice", "CourseDuration", "CourseRating",
    ],
    "Transactions": [
        "TransactionID", "UserID", "CourseID", "TransactionDate",
        "Amount", "PaymentMethod", "TeacherID",
    ],
}

RATING_MIN, RATING_MAX = 1.0, 5.0  # valid rating bounds on this platform

# ---------------------------------------------------------------------------
# Data-driven thresholds
# (Computed once from the real workbook: Teachers.TeacherRating,
#  Courses.CourseRating, Teachers.YearsOfExperience quartiles.)
# Rationale: quartile-based tiers avoid arbitrary cutoffs and adapt to
# whatever the actual rating distribution looks like, rather than assuming
# a universal "4.5 = great" scale that may not fit this data's spread
# (this dataset's ratings range from ~1.0 to ~5.0 with a median near 3.1-3.3).
# ---------------------------------------------------------------------------
RATING_TIER_THRESHOLDS = {
    # Instructor rating tiers, based on TeacherRating quartiles
    "high_rated_min": 3.83,   # >= Q3
    "low_rated_max": 2.49,    # <= Q1
    # Mid-rated = everything in between
}

EXPERIENCE_GROUP_THRESHOLDS = {
    # Based on YearsOfExperience quartiles: Q1=3, median=6, Q3=8
    "beginner_max": 3,        # 0-3 yrs: Beginner / Early Career
    "mid_career_max": 6,      # 4-6 yrs: Mid Career
    "experienced_max": 8,     # 7-8 yrs: Experienced
    # >8 yrs: Highly Experienced
}

COURSE_RATING_TIER_THRESHOLDS = {
    "high_quality_min": 4.10,  # >= Q3 of CourseRating
    "low_quality_max": 2.11,   # <= Q1 of CourseRating
}

# Minimum number of associated courses/transactions before a "consistency"
# metric is considered statistically meaningful; below this we flag the
# metric as low-confidence rather than presenting a misleading number.
MIN_SAMPLE_FOR_CONSISTENCY = 5

# Enrollment volume above which a single instructor's transaction count is
# flagged as a statistical outlier in the Data Quality report (derived from
# this dataset: median txns/teacher ~57, but two teachers show 3000+).
ENROLLMENT_OUTLIER_ZSCORE = 3.0

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "edupro.log"
LOG_LEVEL = os.environ.get("EDUPRO_LOG_LEVEL", "INFO")

# ---------------------------------------------------------------------------
# App metadata
# ---------------------------------------------------------------------------
APP_TITLE = "EduPro Instructor Performance & Course Quality Intelligence"
APP_ICON = "🎓"

@dataclass
class AppSettings:
    """Bundled settings object, importable as a single object where convenient."""
    app_title: str = APP_TITLE
    app_icon: str = APP_ICON
    raw_excel_path: Path = RAW_EXCEL_PATH
    sqlite_db_path: Path = SQLITE_DB_PATH
    rating_tiers: dict = field(default_factory=lambda: dict(RATING_TIER_THRESHOLDS))
    experience_groups: dict = field(default_factory=lambda: dict(EXPERIENCE_GROUP_THRESHOLDS))
    course_rating_tiers: dict = field(default_factory=lambda: dict(COURSE_RATING_TIER_THRESHOLDS))


settings = AppSettings()
