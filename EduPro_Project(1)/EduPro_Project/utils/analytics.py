"""
utils/analytics.py
-------------------
Leaderboards, KPI calculations, and quadrant (performance matrix) analysis.
Consumes the feature-engineered instructor/course/category/expertise
datasets produced in feature_engineering.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from config import MIN_SAMPLE_FOR_CONSISTENCY
from utils.logger import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# KPIs
# ---------------------------------------------------------------------------
def compute_kpis(sheets: dict, instructor_df: pd.DataFrame, course_df: pd.DataFrame,
                  master: pd.DataFrame) -> dict:
    """
    KPI Dashboard values. All computed directly from the actual data —
    no fabricated or assumed figures.
    """
    kpis = {
        "total_instructors": int(len(sheets["Teachers"])),
        "total_courses": int(len(sheets["Courses"])),
        "total_users": int(len(sheets["Users"])),
        "total_transactions": int(len(sheets["Transactions"])),
        "avg_teacher_rating": round(float(sheets["Teachers"]["TeacherRating"].mean()), 3),
        "avg_course_rating": round(float(sheets["Courses"]["CourseRating"].mean()), 3),
        "avg_experience_years": round(float(sheets["Teachers"]["YearsOfExperience"].mean()), 2),
        "highest_teacher_rating": round(float(sheets["Teachers"]["TeacherRating"].max()), 3),
        "highest_course_rating": round(float(sheets["Courses"]["CourseRating"].max()), 3),
        "avg_enrollment_per_instructor": round(float(instructor_df["EnrollmentCount"].mean()), 2),
        "median_rating_consistency": round(
            float(instructor_df["RatingConsistencyIndex"].dropna().median())
            if instructor_df["RatingConsistencyIndex"].notna().any() else float("nan"), 3
        ),
        "total_revenue": round(float(master["Amount"].sum()), 2),
        "unique_students_transacting": int(master["UserID"].nunique()),
    }
    return kpis


# ---------------------------------------------------------------------------
# Leaderboards
# ---------------------------------------------------------------------------
def top_instructors(instructor_df: pd.DataFrame, n: int = 10,
                     by: str = "InstructorPerformanceScore") -> pd.DataFrame:
    return instructor_df.sort_values(by, ascending=False).head(n)


def lowest_instructors(instructor_df: pd.DataFrame, n: int = 10,
                        by: str = "InstructorPerformanceScore") -> pd.DataFrame:
    return instructor_df.sort_values(by, ascending=True).head(n)


def most_experienced_instructors(instructor_df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return instructor_df.sort_values("YearsOfExperience", ascending=False).head(n)


def most_enrolled_instructors(instructor_df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return instructor_df.sort_values("EnrollmentCount", ascending=False).head(n)


def most_consistent_instructors(instructor_df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """
    Only considers instructors with enough associated courses
    (>= MIN_SAMPLE_FOR_CONSISTENCY) for the consistency metric to be
    meaningful — instructors below that threshold are excluded here,
    not silently given a misleading score.
    """
    eligible = instructor_df[instructor_df["UniqueCourses"] >= MIN_SAMPLE_FOR_CONSISTENCY]
    return eligible.sort_values("RatingConsistencyIndex", ascending=False).head(n)


def top_courses(course_df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return course_df.sort_values("CourseQualityScore", ascending=False).head(n)


def lowest_courses(course_df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return course_df.sort_values("CourseQualityScore", ascending=True).head(n)


# ---------------------------------------------------------------------------
# Quadrant / performance matrix analysis
# ---------------------------------------------------------------------------
def instructor_performance_quadrant(instructor_df: pd.DataFrame,
                                     rating_col: str = "TeacherRating",
                                     enrollment_col: str = "EnrollmentCount") -> pd.DataFrame:
    """
    Classifies each instructor into one of four quadrants, split at the
    MEDIAN of rating and enrollment (data-driven split, not an arbitrary
    fixed cutoff):

        High rating + High enrollment -> "Star Teacher"
        High rating + Low enrollment  -> "Hidden Gem"
        Low rating  + High enrollment -> "Popular but Risky"
        Low rating  + Low enrollment  -> "Improvement Needed"

    "High"/"Low" are relative to this instructor population's median —
    they describe relative standing within the current instructor pool,
    not an absolute quality bar.
    """
    df = instructor_df.copy()
    rating_median = df[rating_col].median()
    enrollment_median = df[enrollment_col].median()

    def _quadrant(row):
        high_rating = row[rating_col] >= rating_median
        high_enrollment = row[enrollment_col] >= enrollment_median
        if high_rating and high_enrollment:
            return "Star Teacher"
        if high_rating and not high_enrollment:
            return "Hidden Gem"
        if not high_rating and high_enrollment:
            return "Popular but Risky"
        return "Improvement Needed"

    df["PerformanceQuadrant"] = df.apply(_quadrant, axis=1)
    df["_rating_median"] = rating_median
    df["_enrollment_median"] = enrollment_median
    return df


def find_high_rating_low_enrollment(instructor_df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    q = instructor_performance_quadrant(instructor_df)
    return q[q["PerformanceQuadrant"] == "Hidden Gem"].sort_values("TeacherRating", ascending=False).head(n)


def find_high_enrollment_low_rating(instructor_df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    q = instructor_performance_quadrant(instructor_df)
    return q[q["PerformanceQuadrant"] == "Popular but Risky"].sort_values("EnrollmentCount", ascending=False).head(n)


def category_instructor_dependency(master: pd.DataFrame) -> pd.DataFrame:
    """
    'Are some course categories more dependent on instructor quality?'

    Approach: within each CourseCategory, compute the correlation between
    TeacherRating and CourseRating across transactions. A higher positive
    correlation suggests course ratings in that category track instructor
    quality more closely (more instructor-dependent); a low/near-zero
    correlation suggests course ratings are driven by other factors
    (content, format, etc.) more than by who's teaching it.
    """
    results = []
    for category, group in master.groupby("CourseCategory"):
        paired = group[["TeacherRating", "CourseRating"]].dropna()
        if len(paired) >= 5:
            corr = paired["TeacherRating"].corr(paired["CourseRating"])
        else:
            corr = np.nan
        results.append({
            "CourseCategory": category,
            "InstructorRatingCourseRatingCorr": round(float(corr), 3) if pd.notna(corr) else np.nan,
            "n": len(paired),
        })
    out = pd.DataFrame(results).sort_values("InstructorRatingCourseRatingCorr", ascending=False)
    return out


def consistently_strong_instructors(instructor_df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """
    'Consistently strong rather than simply high rating' — requires BOTH
    a high InstructorRatingTier AND a high RatingConsistencyIndex (top
    tercile among instructors with enough courses to measure consistency),
    not just a high single rating number.
    """
    eligible = instructor_df[instructor_df["UniqueCourses"] >= MIN_SAMPLE_FOR_CONSISTENCY].copy()
    if eligible.empty:
        return eligible
    consistency_threshold = eligible["RatingConsistencyIndex"].quantile(0.67)
    strong = eligible[
        (eligible["InstructorRatingTier"] == "High-rated")
        & (eligible["RatingConsistencyIndex"] >= consistency_threshold)
    ]
    return strong.sort_values(["TeacherRating", "RatingConsistencyIndex"], ascending=False).head(n)


def potential_training_needs(instructor_df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """
    Flags instructors for potential training needs: Low-rated tier, OR
    (Mid-rated tier with low RatingConsistencyIndex among those with
    sufficient course samples) — i.e. either low absolute quality or
    high volatility in course outcomes.
    """
    df = instructor_df.copy()
    eligible_consistency = df["UniqueCourses"] >= MIN_SAMPLE_FOR_CONSISTENCY
    low_consistency_cutoff = df.loc[eligible_consistency, "RatingConsistencyIndex"].quantile(0.33) \
        if eligible_consistency.any() else np.nan

    flagged = df[
        (df["InstructorRatingTier"] == "Low-rated")
        | (
            eligible_consistency
            & (df["InstructorRatingTier"] == "Mid-rated")
            & (df["RatingConsistencyIndex"] <= low_consistency_cutoff)
        )
    ]
    return flagged.sort_values("TeacherRating", ascending=True).head(n)
