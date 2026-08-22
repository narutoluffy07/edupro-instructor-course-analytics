"""
utils/feature_engineering.py
------------------------------
PHASE 4 — FEATURE ENGINEERING.

Implements every derived metric requested, with explicit mathematical
definitions in each docstring. All thresholds are pulled from config.py
(data-driven, computed from actual quartiles of this dataset).

Metric index
------------
 1. Average Teacher Rating          -> already in Teachers.TeacherRating
 2. Average Course Rating           -> avg CourseRating across a teacher's txns
 3. Enrollment Count                -> count of transactions
 4. Enrollment Share                -> teacher's enrollments / total enrollments
 5. Rating Consistency Index        -> 1 - CoV(CourseRating) of a teacher's courses
 6. Experience Impact Score         -> experience percentile x rating percentile
 7. Enrollment Influence Ratio      -> teacher's enrollment share / expertise avg share
 8. Instructor Performance Score    -> weighted blend of rating, consistency, experience
 9. Course Quality Score            -> weighted blend of CourseRating + TeacherRating
10. Expertise Performance Score     -> avg Instructor Performance Score per expertise
11. Category Performance Score      -> avg Course Quality Score per category
12. Course Level Performance Score  -> avg CourseRating per level
13. Teacher-Course Rating Gap       -> TeacherRating - CourseRating (signed)
14. Experience Group                -> quartile-based bucket of YearsOfExperience
15. Instructor Rating Tier          -> quartile-based bucket of TeacherRating
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from config import (
    RATING_TIER_THRESHOLDS,
    EXPERIENCE_GROUP_THRESHOLDS,
    COURSE_RATING_TIER_THRESHOLDS,
    MIN_SAMPLE_FOR_CONSISTENCY,
)
from utils.logger import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Tiers / groups (categorical labels)
# ---------------------------------------------------------------------------
def assign_rating_tier(rating: float) -> str:
    """
    Instructor Rating Tier — quartile-based, computed from the actual
    TeacherRating distribution (Q1=2.49, Q3=3.83 on this dataset):
        High-rated : rating >= Q3
        Low-rated  : rating <= Q1
        Mid-rated  : otherwise
    """
    if pd.isna(rating):
        return "Unknown"
    if rating >= RATING_TIER_THRESHOLDS["high_rated_min"]:
        return "High-rated"
    if rating <= RATING_TIER_THRESHOLDS["low_rated_max"]:
        return "Low-rated"
    return "Mid-rated"


def assign_course_quality_tier(rating: float) -> str:
    """Course-level equivalent of assign_rating_tier, using CourseRating quartiles."""
    if pd.isna(rating):
        return "Unknown"
    if rating >= COURSE_RATING_TIER_THRESHOLDS["high_quality_min"]:
        return "High-quality"
    if rating <= COURSE_RATING_TIER_THRESHOLDS["low_quality_max"]:
        return "Low-quality"
    return "Average-quality"


def assign_experience_group(years: float) -> str:
    """
    Experience Group — quartile-based bucket of YearsOfExperience
    (Q1=3, median=6, Q3=8 on this dataset):
        Beginner / Early Career : 0-3 yrs
        Mid Career              : 4-6 yrs
        Experienced             : 7-8 yrs
        Highly Experienced      : 9+ yrs
    """
    if pd.isna(years):
        return "Unknown"
    if years <= EXPERIENCE_GROUP_THRESHOLDS["beginner_max"]:
        return "Beginner / Early Career"
    if years <= EXPERIENCE_GROUP_THRESHOLDS["mid_career_max"]:
        return "Mid Career"
    if years <= EXPERIENCE_GROUP_THRESHOLDS["experienced_max"]:
        return "Experienced"
    return "Highly Experienced"


# ---------------------------------------------------------------------------
# Numeric derived metrics
# ---------------------------------------------------------------------------
def compute_rating_consistency_index(course_ratings: pd.Series, min_n: int = MIN_SAMPLE_FOR_CONSISTENCY) -> float:
    """
    Rating Consistency Index (RCI).

    Definition: RCI = 1 - CoV, where CoV (coefficient of variation) =
    std(course_ratings) / mean(course_ratings), clipped to [0, 1] then
    subtracted from 1 so that HIGHER RCI = MORE consistent (less relative
    spread in the ratings of courses that instructor is linked to).

    Returns np.nan if the instructor has fewer than `min_n` associated
    courses — with too few observations, std/CoV is not a meaningful
    signal and presenting one would be misleading (per project spec).
    """
    ratings = course_ratings.dropna()
    if len(ratings) < min_n:
        return np.nan
    mean = ratings.mean()
    if mean == 0:
        return np.nan
    cov = ratings.std(ddof=1) / mean
    return float(np.clip(1 - cov, 0, 1))


def compute_experience_impact_score(years: pd.Series, ratings: pd.Series) -> pd.Series:
    """
    Experience Impact Score (EIS).

    Definition: EIS = (percentile_rank(YearsOfExperience) +
                        percentile_rank(TeacherRating)) / 2 * 100

    A blended percentile score (0-100) reflecting how an instructor's
    experience AND rating both compare to peers. This is descriptive,
    not causal — see the Experience Analysis page for the actual
    correlation test between the two variables.
    """
    exp_pct = years.rank(pct=True)
    rating_pct = ratings.rank(pct=True)
    return ((exp_pct + rating_pct) / 2 * 100).round(2)


def compute_enrollment_share(enrollment_count: pd.Series) -> pd.Series:
    """Enrollment Share = teacher's enrollment count / total enrollments across all teachers."""
    total = enrollment_count.sum()
    if total == 0:
        return enrollment_count * 0.0
    return (enrollment_count / total * 100).round(3)


def compute_enrollment_influence_ratio(df: pd.DataFrame, group_col: str,
                                        enrollment_col: str = "EnrollmentCount") -> pd.Series:
    """
    Enrollment Influence Ratio (EIR).

    Definition: EIR = teacher's EnrollmentShare / mean EnrollmentShare within
    their `group_col` peer group (e.g. Expertise). EIR > 1 means the teacher
    draws more enrollment than a typical peer in the same group; EIR < 1
    means less. Guards against divide-by-zero when a group's mean share is 0.
    """
    share = compute_enrollment_share(df[enrollment_col])
    group_mean = share.groupby(df[group_col]).transform("mean")
    eir = np.where(group_mean > 0, share / group_mean, np.nan)
    return pd.Series(eir, index=df.index).round(3)


def compute_instructor_performance_score(df: pd.DataFrame) -> pd.Series:
    """
    Instructor Performance Score (IPS), 0-100 scale.

    Definition: weighted blend of three percentile-ranked components —
        IPS = 100 * (0.5 * pct(TeacherRating)
                    + 0.3 * pct(RatingConsistencyIndex, NaN-safe)
                    + 0.2 * pct(YearsOfExperience))

    Weights: rating is the primary quality signal (50%), consistency
    rewards reliability over a single high score (30%), experience is a
    supporting signal only (20%) since experience-rating correlation is
    modest on this dataset (see Experience Analysis page). Instructors
    with NaN consistency (too few courses) get consistency percentile
    imputed at the group median so they aren't penalized for missing data.
    """
    rating_pct = df["TeacherRating"].rank(pct=True)
    consistency = df["RatingConsistencyIndex"]
    consistency_filled = consistency.fillna(consistency.median())
    consistency_pct = consistency_filled.rank(pct=True)
    exp_pct = df["YearsOfExperience"].rank(pct=True)

    score = 100 * (0.5 * rating_pct + 0.3 * consistency_pct + 0.2 * exp_pct)
    return score.round(2)


def compute_course_quality_score(df: pd.DataFrame) -> pd.Series:
    """
    Course Quality Score (CQS), 0-100 scale.

    Definition: CQS = 100 * (0.7 * pct(CourseRating) + 0.3 * pct(AvgTeacherRating))

    Course rating is weighted primary (70%) since it's the direct quality
    signal for the course itself; the average rating of teachers who
    delivered it contributes secondary context (30%).
    """
    course_pct = df["CourseRating"].rank(pct=True)
    teacher_pct = df["AvgTeacherRating"].rank(pct=True)
    score = 100 * (0.7 * course_pct + 0.3 * teacher_pct)
    return score.round(2)


def compute_teacher_course_rating_gap(teacher_rating: pd.Series, course_rating: pd.Series) -> pd.Series:
    """
    Teacher-Course Rating Gap = TeacherRating - CourseRating.

    Positive gap: the instructor is individually rated higher than the
    average course quality they're associated with (possible sign of
    strong instructors stuck with weaker course material).
    Negative gap: the reverse (course material outperforms the instructor's
    individual rating).
    """
    return (teacher_rating - course_rating).round(3)


# ---------------------------------------------------------------------------
# Orchestration: apply all Phase 4 features to the instructor-level dataset
# ---------------------------------------------------------------------------
def engineer_instructor_features(instructor_df: pd.DataFrame, master: pd.DataFrame) -> pd.DataFrame:
    """
    Applies all instructor-level derived metrics (#1-9, #13-15) to the
    instructor-level dataset produced by preprocessing.build_instructor_level_dataset.
    """
    df = instructor_df.copy()

    # Rating Consistency Index needs the raw per-course ratings each teacher touched
    rci = master.groupby("TeacherID")["CourseRating"].apply(compute_rating_consistency_index)
    df = df.merge(rci.rename("RatingConsistencyIndex"), on="TeacherID", how="left")

    df["ExperienceImpactScore"] = compute_experience_impact_score(df["YearsOfExperience"], df["TeacherRating"])
    df["EnrollmentShare"] = compute_enrollment_share(df["EnrollmentCount"])
    df["EnrollmentInfluenceRatio"] = compute_enrollment_influence_ratio(df, "Expertise")
    df["InstructorPerformanceScore"] = compute_instructor_performance_score(df)
    df["TeacherCourseRatingGap"] = compute_teacher_course_rating_gap(df["TeacherRating"], df["AvgCourseRating"])
    df["ExperienceGroup"] = df["YearsOfExperience"].apply(assign_experience_group)
    df["InstructorRatingTier"] = df["TeacherRating"].apply(assign_rating_tier)

    logger.info("Instructor-level features engineered for %d instructors.", len(df))
    return df


def engineer_course_features(course_df: pd.DataFrame) -> pd.DataFrame:
    """Applies course-level derived metrics (#9, #12) to the course-level dataset."""
    df = course_df.copy()
    df["CourseQualityScore"] = compute_course_quality_score(df)
    df["CourseQualityTier"] = df["CourseRating"].apply(assign_course_quality_tier)
    return df


def engineer_category_features(category_df: pd.DataFrame) -> pd.DataFrame:
    """Category Performance Score (#11): percentile blend of avg course & teacher rating."""
    df = category_df.copy()
    df["CategoryPerformanceScore"] = (
        100 * (0.6 * df["AvgCourseRating"].rank(pct=True) + 0.4 * df["AvgTeacherRating"].rank(pct=True))
    ).round(2)
    return df


def engineer_expertise_features(expertise_df: pd.DataFrame) -> pd.DataFrame:
    """Expertise Performance Score (#10): percentile blend of avg teacher & course rating."""
    df = expertise_df.copy()
    df["ExpertisePerformanceScore"] = (
        100 * (0.5 * df["AvgTeacherRating"].rank(pct=True) + 0.5 * df["AvgCourseRating"].rank(pct=True))
    ).round(2)
    return df


def engineer_course_level_features(master: pd.DataFrame) -> pd.DataFrame:
    """
    Course Level Performance Score (#12): one row per CourseLevel
    (Beginner/Intermediate/Advanced), with avg ratings and a percentile score.
    """
    level_df = master.groupby("CourseLevel").agg(
        EnrollmentCount=("TransactionID", "count"),
        AvgCourseRating=("CourseRating", "mean"),
        AvgTeacherRating=("TeacherRating", "mean"),
        UniqueCourses=("CourseID", "nunique"),
    ).reset_index()
    level_df["CourseLevelPerformanceScore"] = (
        100 * (0.6 * level_df["AvgCourseRating"].rank(pct=True) + 0.4 * level_df["AvgTeacherRating"].rank(pct=True))
    ).round(2)
    return level_df


def recompute_thresholds(teachers_df: pd.DataFrame, courses_df: pd.DataFrame) -> dict:
    """
    Recomputes the data-driven quartile thresholds used for rating tiers,
    experience groups, and course quality tiers, from a fresh Teachers/Courses
    dataframe. Call this (and update config.py's constants with the printed
    values) whenever the source workbook is replaced with new data — the
    hardcoded thresholds in config.py were derived from one specific snapshot
    and will not automatically track a new dataset's distribution.

    Returns a dict shaped exactly like config.py's threshold dicts, so the
    values can be copy-pasted back in, or (for a fully dynamic setup) loaded
    at runtime instead of the static config constants.
    """
    tr = teachers_df["TeacherRating"].dropna()
    yr = teachers_df["YearsOfExperience"].dropna()
    cr = courses_df["CourseRating"].dropna()

    return {
        "RATING_TIER_THRESHOLDS": {
            "high_rated_min": round(float(tr.quantile(0.75)), 2),
            "low_rated_max": round(float(tr.quantile(0.25)), 2),
        },
        "EXPERIENCE_GROUP_THRESHOLDS": {
            "beginner_max": int(yr.quantile(0.25)),
            "mid_career_max": int(yr.quantile(0.50)),
            "experienced_max": int(yr.quantile(0.75)),
        },
        "COURSE_RATING_TIER_THRESHOLDS": {
            "high_quality_min": round(float(cr.quantile(0.75)), 2),
            "low_quality_max": round(float(cr.quantile(0.25)), 2),
        },
    }
