"""tests/test_analytics.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from utils.data_loader import load_and_validate
from utils.preprocessing import clean_sheets, build_master_dataset, build_instructor_level_dataset, build_course_level_dataset
from utils.feature_engineering import (
    engineer_instructor_features, engineer_course_features,
    assign_rating_tier, assign_experience_group, compute_rating_consistency_index,
)
from utils.analytics import compute_kpis, instructor_performance_quadrant
from config import RAW_EXCEL_PATH


def _build_artifacts():
    sheets, report = load_and_validate(RAW_EXCEL_PATH)
    cleaned, _ = clean_sheets(sheets)
    master = build_master_dataset(cleaned)
    instr = engineer_instructor_features(build_instructor_level_dataset(master, cleaned["Teachers"]), master)
    course = engineer_course_features(build_course_level_dataset(master, cleaned["Courses"]))
    return cleaned, master, instr, course


def test_rating_tier_boundaries():
    assert assign_rating_tier(4.9) == "High-rated"
    assert assign_rating_tier(1.5) == "Low-rated"
    assert assign_rating_tier(3.2) == "Mid-rated"
    assert assign_rating_tier(np.nan) == "Unknown"


def test_experience_group_boundaries():
    assert assign_experience_group(0) == "Beginner / Early Career"
    assert assign_experience_group(5) == "Mid Career"
    assert assign_experience_group(7) == "Experienced"
    assert assign_experience_group(15) == "Highly Experienced"


def test_consistency_index_nan_below_min_sample():
    small_sample = pd.Series([4.0, 4.5])
    assert np.isnan(compute_rating_consistency_index(small_sample, min_n=5))


def test_consistency_index_computed_with_enough_samples():
    sample = pd.Series([4.0, 4.1, 3.9, 4.2, 4.0, 4.1])
    result = compute_rating_consistency_index(sample, min_n=5)
    assert 0 <= result <= 1


def test_instructor_features_no_negative_scores():
    _, _, instr, _ = _build_artifacts()
    assert (instr["InstructorPerformanceScore"] >= 0).all()
    assert (instr["InstructorPerformanceScore"] <= 100).all()


def test_kpis_match_raw_counts():
    cleaned, master, instr, course = _build_artifacts()
    kpis = compute_kpis(cleaned, instr, course, master)
    assert kpis["total_instructors"] == len(cleaned["Teachers"])
    assert kpis["total_courses"] == len(cleaned["Courses"])
    assert kpis["total_transactions"] == len(cleaned["Transactions"])


def test_quadrant_assignment_covers_all_instructors():
    _, _, instr, _ = _build_artifacts()
    q = instructor_performance_quadrant(instr)
    assert q["PerformanceQuadrant"].notna().all()
    assert set(q["PerformanceQuadrant"].unique()) <= {
        "Star Teacher", "Hidden Gem", "Popular but Risky", "Improvement Needed"
    }
