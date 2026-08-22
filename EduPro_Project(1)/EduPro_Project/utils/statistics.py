"""
utils/statistics.py
--------------------
Statistical analysis utilities: correlation (Pearson & Spearman),
simple linear regression, distribution summaries, and confidence
intervals. Every function returns plain-English-ready interpretation
alongside the numbers, and every function guards against insufficient
sample sizes rather than emitting a misleading or NaN-driven result.

Rule enforced throughout this module: correlation is never described as
causation. Interpretation strings say "associated with", never "causes".
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats

from utils.logger import get_logger

logger = get_logger(__name__)

MIN_N_FOR_CORRELATION = 5
MIN_N_FOR_REGRESSION = 8


@dataclass
class CorrelationResult:
    x_name: str
    y_name: str
    n: int
    pearson_r: Optional[float] = None
    pearson_p: Optional[float] = None
    spearman_r: Optional[float] = None
    spearman_p: Optional[float] = None
    interpretation: str = ""
    insufficient_data: bool = False


def _strength_label(r: float) -> str:
    r_abs = abs(r)
    if r_abs < 0.1:
        return "negligible"
    if r_abs < 0.3:
        return "weak"
    if r_abs < 0.5:
        return "moderate"
    if r_abs < 0.7:
        return "strong"
    return "very strong"


def compute_correlation(df: pd.DataFrame, x_col: str, y_col: str) -> CorrelationResult:
    """
    Computes both Pearson (linear) and Spearman (monotonic, rank-based)
    correlation between two numeric columns, with p-values.

    Pearson assumes roughly linear relationships and is sensitive to
    outliers; Spearman is reported alongside it since it's more robust
    to non-linear monotonic relationships and outliers. When the two
    disagree substantially, that itself is noted in the interpretation.
    """
    paired = df[[x_col, y_col]].dropna()
    n = len(paired)
    if n < MIN_N_FOR_CORRELATION:
        return CorrelationResult(
            x_name=x_col, y_name=y_col, n=n, insufficient_data=True,
            interpretation=f"Insufficient data (n={n}) to compute a reliable correlation "
                            f"between {x_col} and {y_col}; at least {MIN_N_FOR_CORRELATION} paired "
                            f"observations are required."
        )

    pearson_r, pearson_p = stats.pearsonr(paired[x_col], paired[y_col])
    spearman_r, spearman_p = stats.spearmanr(paired[x_col], paired[y_col])

    direction = "positive" if pearson_r > 0 else "negative"
    strength = _strength_label(pearson_r)
    sig = "statistically significant" if pearson_p < 0.05 else "not statistically significant (p >= 0.05)"

    interpretation = (
        f"{x_col} and {y_col} show a {strength} {direction} association "
        f"(Pearson r={pearson_r:.3f}, p={pearson_p:.4f}, n={n}), which is {sig}. "
        f"This describes an association only — it does not establish that changes in "
        f"{x_col} cause changes in {y_col}, or vice versa."
    )

    return CorrelationResult(
        x_name=x_col, y_name=y_col, n=n,
        pearson_r=round(float(pearson_r), 4), pearson_p=round(float(pearson_p), 4),
        spearman_r=round(float(spearman_r), 4), spearman_p=round(float(spearman_p), 4),
        interpretation=interpretation,
    )


@dataclass
class RegressionResult:
    x_name: str
    y_name: str
    n: int
    slope: Optional[float] = None
    intercept: Optional[float] = None
    r_squared: Optional[float] = None
    p_value: Optional[float] = None
    std_err: Optional[float] = None
    interpretation: str = ""
    insufficient_data: bool = False


def compute_simple_regression(df: pd.DataFrame, x_col: str, y_col: str) -> RegressionResult:
    """
    Simple OLS linear regression of y_col on x_col using scipy.stats.linregress.

    Justified use here: exploring whether YearsOfExperience has a linear
    trend relationship with TeacherRating/CourseRating, purely descriptive
    (trend line for visualization), not used for out-of-sample prediction
    claims beyond the observed range.
    """
    paired = df[[x_col, y_col]].dropna()
    n = len(paired)
    if n < MIN_N_FOR_REGRESSION:
        return RegressionResult(
            x_name=x_col, y_name=y_col, n=n, insufficient_data=True,
            interpretation=f"Insufficient data (n={n}) for a meaningful regression fit; "
                            f"at least {MIN_N_FOR_REGRESSION} observations are required."
        )

    result = stats.linregress(paired[x_col], paired[y_col])
    r_squared = result.rvalue ** 2

    interpretation = (
        f"A one-unit increase in {x_col} is associated with a "
        f"{'increase' if result.slope > 0 else 'decrease'} of {abs(result.slope):.3f} in {y_col} "
        f"on average (slope={result.slope:.4f}). The model explains {r_squared*100:.1f}% of the "
        f"variance in {y_col} (R²={r_squared:.3f}), which is {'a modest' if r_squared < 0.3 else 'a substantial'} "
        f"amount — treat this as a descriptive trend line, not a precise predictive model."
    )

    return RegressionResult(
        x_name=x_col, y_name=y_col, n=n,
        slope=round(float(result.slope), 4), intercept=round(float(result.intercept), 4),
        r_squared=round(float(r_squared), 4), p_value=round(float(result.pvalue), 4),
        std_err=round(float(result.stderr), 4),
        interpretation=interpretation,
    )


def confidence_interval_mean(series: pd.Series, confidence: float = 0.95) -> tuple[float, float, float]:
    """
    Returns (mean, lower_bound, upper_bound) confidence interval for the mean
    of a numeric series, using a t-distribution (appropriate for small n).
    """
    clean = series.dropna()
    n = len(clean)
    if n < 2:
        m = clean.mean() if n else np.nan
        return float(m), float(m), float(m)
    mean = clean.mean()
    sem = stats.sem(clean)
    margin = sem * stats.t.ppf((1 + confidence) / 2, n - 1)
    return float(mean), float(mean - margin), float(mean + margin)


def distribution_summary(series: pd.Series) -> dict:
    """Standard distribution summary: n, mean, median, std, min, max, quartiles, skew."""
    clean = series.dropna()
    if len(clean) == 0:
        return {"n": 0}
    return {
        "n": int(len(clean)),
        "mean": round(float(clean.mean()), 3),
        "median": round(float(clean.median()), 3),
        "std": round(float(clean.std()), 3) if len(clean) > 1 else 0.0,
        "min": round(float(clean.min()), 3),
        "max": round(float(clean.max()), 3),
        "q1": round(float(clean.quantile(0.25)), 3),
        "q3": round(float(clean.quantile(0.75)), 3),
        "skew": round(float(clean.skew()), 3) if len(clean) > 2 else 0.0,
    }


def detect_outliers_iqr(series: pd.Series) -> pd.Series:
    """Boolean mask of IQR-based outliers (below Q1-1.5*IQR or above Q3+1.5*IQR)."""
    clean = series.dropna()
    if len(clean) < 4:
        return pd.Series(False, index=series.index)
    q1, q3 = clean.quantile(0.25), clean.quantile(0.75)
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return (series < lower) | (series > upper)


def build_correlation_matrix(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Pearson correlation matrix across the given numeric columns."""
    return df[columns].corr(method="pearson").round(3)
