"""
utils/ui_components.py
------------------------
Shared Streamlit UI helpers: page header, KPI cards, CSS loader,
data-driven filter widgets, and empty-state messaging. Keeping these
here avoids duplicating layout code across the 10 pages.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd
import streamlit as st

from config import APP_ICON, APP_TITLE, ASSETS_DIR


def load_css() -> None:
    css_path = ASSETS_DIR / "css" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text()}</style>", unsafe_allow_html=True)


def render_header(subtitle: str = "") -> None:
    st.markdown(
        f"""
        <div class="edupro-header">
            <h1>{APP_ICON} {APP_TITLE}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    st.markdown(
        """
        <div class="edupro-footer">
            EduPro Instructor Performance & Course Quality Intelligence ·
            Statistical associations shown do not imply causation ·
            Built on live data from the uploaded workbook
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(kpis: list[tuple[str, str]], n_cols: int = 4) -> None:
    """kpis: list of (label, value) tuples."""
    cols = st.columns(n_cols)
    for i, (label, value) in enumerate(kpis):
        with cols[i % n_cols]:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">{label}</div>
                    <div class="kpi-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def empty_state(message: str = "No records match the current filter selection. "
                               "Try widening your filters.") -> None:
    st.info(f"ℹ️ {message}")


def tier_badge(tier: str) -> str:
    css_class = {
        "High-rated": "tier-high", "High-quality": "tier-high",
        "Mid-rated": "tier-mid", "Average-quality": "tier-mid",
        "Low-rated": "tier-low", "Low-quality": "tier-low",
    }.get(tier, "")
    return f'<span class="{css_class}">{tier}</span>'


def apply_common_filters(
    instructor_df: pd.DataFrame,
    course_df: Optional[pd.DataFrame] = None,
    master: Optional[pd.DataFrame] = None,
    key_prefix: str = "flt",
) -> dict:
    """
    Renders the standard sidebar filter set and returns the selected values
    as a dict. Pages apply these to their own DataFrames as needed (courses,
    instructors, master) since not every filter applies to every dataset.
    """
    st.sidebar.markdown("### 🔎 Filters")

    expertise_opts = sorted(instructor_df["Expertise"].dropna().unique().tolist())
    selected_expertise = st.sidebar.multiselect(
        "Expertise", expertise_opts, default=[], key=f"{key_prefix}_expertise"
    )

    if course_df is not None:
        category_opts = sorted(course_df["CourseCategory"].dropna().unique().tolist())
        level_opts = sorted(course_df["CourseLevel"].dropna().unique().tolist())
        type_opts = sorted(course_df["CourseType"].dropna().unique().tolist())
    else:
        category_opts, level_opts, type_opts = [], [], []

    selected_category = st.sidebar.multiselect("Course Category", category_opts, default=[], key=f"{key_prefix}_cat")
    selected_level = st.sidebar.multiselect("Course Level", level_opts, default=[], key=f"{key_prefix}_level")
    selected_type = st.sidebar.multiselect("Course Type", type_opts, default=[], key=f"{key_prefix}_type")

    rating_min, rating_max = float(instructor_df["TeacherRating"].min()), float(instructor_df["TeacherRating"].max())
    teacher_rating_range = st.sidebar.slider(
        "Teacher Rating Range", min_value=round(rating_min, 1), max_value=round(rating_max, 1),
        value=(round(rating_min, 1), round(rating_max, 1)), key=f"{key_prefix}_trating"
    )

    if course_df is not None and len(course_df):
        cr_min, cr_max = float(course_df["CourseRating"].min()), float(course_df["CourseRating"].max())
    else:
        cr_min, cr_max = 1.0, 5.0
    course_rating_range = st.sidebar.slider(
        "Course Rating Range", min_value=round(cr_min, 1), max_value=round(cr_max, 1),
        value=(round(cr_min, 1), round(cr_max, 1)), key=f"{key_prefix}_crating"
    )

    exp_min, exp_max = float(instructor_df["YearsOfExperience"].min()), float(instructor_df["YearsOfExperience"].max())
    experience_range = st.sidebar.slider(
        "Experience Range (yrs)", min_value=int(exp_min), max_value=int(exp_max),
        value=(int(exp_min), int(exp_max)), key=f"{key_prefix}_exp"
    )

    if course_df is not None and len(course_df):
        price_min, price_max = float(course_df["CoursePrice"].min()), float(course_df["CoursePrice"].max())
    else:
        price_min, price_max = 0.0, 500.0
    price_range = st.sidebar.slider(
        "Course Price Range ($)", min_value=round(price_min, 0), max_value=round(price_max, 0),
        value=(round(price_min, 0), round(price_max, 0)), key=f"{key_prefix}_price"
    )

    date_range = None
    if master is not None and "TransactionDate" in master.columns:
        min_date, max_date = master["TransactionDate"].min(), master["TransactionDate"].max()
        date_range = st.sidebar.date_input(
            "Transaction Date Range", value=(min_date.date(), max_date.date()),
            min_value=min_date.date(), max_value=max_date.date(), key=f"{key_prefix}_date"
        )

    return dict(
        expertise=selected_expertise, category=selected_category, level=selected_level,
        course_type=selected_type, teacher_rating_range=teacher_rating_range,
        course_rating_range=course_rating_range, experience_range=experience_range,
        price_range=price_range, date_range=date_range,
    )


def filter_instructor_df(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    out = df.copy()
    if filters.get("expertise"):
        out = out[out["Expertise"].isin(filters["expertise"])]
    if filters.get("teacher_rating_range"):
        lo, hi = filters["teacher_rating_range"]
        out = out[(out["TeacherRating"] >= lo) & (out["TeacherRating"] <= hi)]
    if filters.get("experience_range"):
        lo, hi = filters["experience_range"]
        out = out[(out["YearsOfExperience"] >= lo) & (out["YearsOfExperience"] <= hi)]
    return out


def filter_course_df(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    out = df.copy()
    if filters.get("category"):
        out = out[out["CourseCategory"].isin(filters["category"])]
    if filters.get("level"):
        out = out[out["CourseLevel"].isin(filters["level"])]
    if filters.get("course_type"):
        out = out[out["CourseType"].isin(filters["course_type"])]
    if filters.get("course_rating_range"):
        lo, hi = filters["course_rating_range"]
        out = out[(out["CourseRating"] >= lo) & (out["CourseRating"] <= hi)]
    if filters.get("price_range"):
        lo, hi = filters["price_range"]
        out = out[(out["CoursePrice"] >= lo) & (out["CoursePrice"] <= hi)]
    return out


def filter_master_df(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    out = df.copy()
    if filters.get("expertise"):
        out = out[out["Expertise"].isin(filters["expertise"])]
    if filters.get("category"):
        out = out[out["CourseCategory"].isin(filters["category"])]
    if filters.get("level"):
        out = out[out["CourseLevel"].isin(filters["level"])]
    if filters.get("course_type"):
        out = out[out["CourseType"].isin(filters["course_type"])]
    if filters.get("teacher_rating_range"):
        lo, hi = filters["teacher_rating_range"]
        out = out[(out["TeacherRating"] >= lo) & (out["TeacherRating"] <= hi)]
    if filters.get("course_rating_range"):
        lo, hi = filters["course_rating_range"]
        out = out[(out["CourseRating"] >= lo) & (out["CourseRating"] <= hi)]
    if filters.get("price_range"):
        lo, hi = filters["price_range"]
        out = out[(out["CoursePrice"] >= lo) & (out["CoursePrice"] <= hi)]
    date_range = filters.get("date_range")
    if date_range and isinstance(date_range, tuple) and len(date_range) == 2:
        start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
        out = out[(out["TransactionDate"] >= start) & (out["TransactionDate"] <= end)]
    return out
