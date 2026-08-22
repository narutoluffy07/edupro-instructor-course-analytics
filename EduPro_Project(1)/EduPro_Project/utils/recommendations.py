"""
utils/recommendations.py
--------------------------
Rule-based recommendation engine, driven entirely by the actual calculated
metrics (InstructorPerformanceScore, EnrollmentCount, quadrant assignment).
No ML, no fabricated logic — pure business rules as specified.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import pandas as pd

from utils.analytics import instructor_performance_quadrant


@dataclass
class Recommendation:
    teacher_id: str
    teacher_name: str
    quadrant: str
    recommendation: str
    rationale: str


QUADRANT_RULES = {
    "Star Teacher": (
        "Identify as a best-practice instructor",
        "High rating combined with high enrollment relative to peers — capture and share "
        "this instructor's course design / teaching approach as an internal best-practice example."
    ),
    "Hidden Gem": (
        "Improve visibility / marketing",
        "High rating but relatively low enrollment — the quality is there, but the course(s) "
        "aren't reaching enough learners. Consider featuring this instructor more prominently, "
        "improving course discoverability, or reviewing marketing/placement."
    ),
    "Popular but Risky": (
        "Instructor training and course-quality review",
        "High enrollment but relatively low rating — this instructor reaches many learners, "
        "so quality gaps here have outsized platform impact. Recommend a course-quality review "
        "and targeted instructor support."
    ),
    "Improvement Needed": (
        "Detailed course/instructor evaluation",
        "Both rating and enrollment are relatively low — recommend a fuller evaluation to "
        "understand whether the issue is course content, delivery, category fit, or something else."
    ),
}


def generate_instructor_recommendations(instructor_df: pd.DataFrame) -> List[Recommendation]:
    quadrant_df = instructor_performance_quadrant(instructor_df)
    recs = []
    for _, row in quadrant_df.iterrows():
        quadrant = row["PerformanceQuadrant"]
        action, rationale = QUADRANT_RULES[quadrant]
        recs.append(Recommendation(
            teacher_id=row["TeacherID"],
            teacher_name=row["TeacherName"],
            quadrant=quadrant,
            recommendation=action,
            rationale=rationale,
        ))
    return recs


def recommendations_to_dataframe(recs: List[Recommendation]) -> pd.DataFrame:
    return pd.DataFrame([r.__dict__ for r in recs]).rename(columns={
        "teacher_id": "TeacherID", "teacher_name": "TeacherName",
        "quadrant": "PerformanceQuadrant", "recommendation": "Recommendation",
        "rationale": "Rationale",
    })


def platform_level_recommendations(instructor_df: pd.DataFrame, category_df: pd.DataFrame,
                                    expertise_df: pd.DataFrame) -> List[str]:
    """High-level, aggregate recommendations for the Executive Overview page."""
    notes = []

    low_rated_share = (instructor_df["InstructorRatingTier"] == "Low-rated").mean() * 100
    notes.append(
        f"{low_rated_share:.1f}% of instructors fall in the Low-rated tier "
        f"(bottom quartile of TeacherRating) — prioritize training resources for this group."
    )

    if not category_df.empty and "CategoryPerformanceScore" in category_df.columns:
        weakest_cat = category_df.sort_values("CategoryPerformanceScore").iloc[0]
        notes.append(
            f"'{weakest_cat['CourseCategory']}' has the lowest Category Performance Score "
            f"({weakest_cat['CategoryPerformanceScore']:.1f}/100) — review course content and "
            f"instructor assignment in this category."
        )

    if not expertise_df.empty and "ExpertisePerformanceScore" in expertise_df.columns:
        weakest_exp = expertise_df.sort_values("ExpertisePerformanceScore").iloc[0]
        notes.append(
            f"'{weakest_exp['Expertise']}' is the weakest expertise area by performance score "
            f"({weakest_exp['ExpertisePerformanceScore']:.1f}/100) — consider recruiting or "
            f"upskilling instructors in this domain."
        )

    quadrant_df = instructor_performance_quadrant(instructor_df)
    risky_count = (quadrant_df["PerformanceQuadrant"] == "Popular but Risky").sum()
    if risky_count:
        notes.append(
            f"{risky_count} instructor(s) are 'Popular but Risky' (high enrollment, "
            f"relatively low rating) — these carry the highest platform-quality risk given "
            f"their reach, and should be prioritized for course-quality review."
        )

    return notes
