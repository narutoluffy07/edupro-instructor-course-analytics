"""
utils/ml_analysis.py
----------------------
OPTIONAL machine learning components — clearly separated from the core
statistical analytics per project rules. Not loaded or run automatically;
pages opt in explicitly.

Dataset size reality check: only 60 teachers and 60 courses exist at the
instructor/course level (Transactions has 10,000 rows, but those are
repeated observations of the same 60 teachers/courses, not independent
units for a 60-row model). This is genuinely small for supervised ML:
- A Random Forest or other high-capacity model would almost certainly
  overfit 60 rows and its "importance" scores would be unstable.
- We therefore use it only as an ILLUSTRATIVE / EXPLORATORY tool, never
  presented as a validated predictive system, with cross-validation used
  wherever possible and results always shown alongside their spread
  (never a single point estimate treated as ground truth).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import cross_val_score, KFold
from sklearn.preprocessing import StandardScaler

from utils.logger import get_logger

logger = get_logger(__name__)

MIN_ROWS_FOR_ML = 30  # below this, we refuse to run and explain why


@dataclass
class MLDisclaimer:
    text: str = (
        "Machine learning results on this page are exploratory, based on only ~60 instructors. "
        "With this few observations, model estimates have wide uncertainty and should not be "
        "treated as validated predictions — they illustrate patterns already visible in the "
        "statistical analysis, not new, more-trustworthy conclusions."
    )


def course_rating_estimation(instructor_df: pd.DataFrame) -> dict:
    """
    Small illustrative linear regression: can YearsOfExperience + TeacherRating
    explain AvgCourseRating? Uses k-fold cross-validation (not a single train/test
    split, given the tiny sample) and reports the R² distribution across folds
    rather than one number.
    """
    data = instructor_df[["YearsOfExperience", "TeacherRating", "AvgCourseRating"]].dropna()
    n = len(data)
    if n < MIN_ROWS_FOR_ML:
        return {
            "ran": False,
            "reason": f"Only {n} complete rows available; at least {MIN_ROWS_FOR_ML} are needed "
                      f"for even an illustrative cross-validated model.",
        }

    X = data[["YearsOfExperience", "TeacherRating"]].values
    y = data["AvgCourseRating"].values

    model = LinearRegression()
    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(model, X, y, cv=cv, scoring="r2")

    model.fit(X, y)

    return {
        "ran": True,
        "n": n,
        "cv_r2_scores": [round(float(s), 3) for s in scores],
        "cv_r2_mean": round(float(scores.mean()), 3),
        "cv_r2_std": round(float(scores.std()), 3),
        "coefficients": {
            "YearsOfExperience": round(float(model.coef_[0]), 4),
            "TeacherRating": round(float(model.coef_[1]), 4),
        },
        "intercept": round(float(model.intercept_), 4),
    }


def instructor_clustering(instructor_df: pd.DataFrame, n_clusters: int = 3) -> dict:
    """
    K-Means segmentation of instructors on standardized [TeacherRating,
    YearsOfExperience, EnrollmentCount, RatingConsistencyIndex]. Purely a
    descriptive segmentation tool for exploring natural groupings — cluster
    labels are arbitrary integers, not a quality ranking.
    """
    features = ["TeacherRating", "YearsOfExperience", "EnrollmentCount", "RatingConsistencyIndex"]
    data = instructor_df[features].copy()
    data["RatingConsistencyIndex"] = data["RatingConsistencyIndex"].fillna(data["RatingConsistencyIndex"].median())
    data = data.dropna()
    n = len(data)
    if n < MIN_ROWS_FOR_ML:
        return {
            "ran": False,
            "reason": f"Only {n} complete rows available; at least {MIN_ROWS_FOR_ML} are needed "
                      f"for a meaningful clustering exercise.",
        }

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(data.values)

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(X_scaled)

    result_df = instructor_df.loc[data.index].copy()
    result_df["Cluster"] = labels

    cluster_summary = result_df.groupby("Cluster")[features].mean().round(2)

    return {
        "ran": True,
        "n": n,
        "assignments": result_df[["TeacherID", "TeacherName", "Cluster"]],
        "cluster_summary": cluster_summary,
    }
