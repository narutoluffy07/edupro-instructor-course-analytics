"""
pages/2_Instructor_Performance.py
-----------------------------------
Instructor leaderboard, distributions, experience vs rating, enrollment vs
rating, performance quadrant, and an individual-instructor drill-down.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from config import APP_ICON
from app import load_pipeline
from utils.analytics import top_instructors, instructor_performance_quadrant
from utils.ui_components import (
    load_css, render_header, render_footer, empty_state,
    apply_common_filters, filter_instructor_df, tier_badge,
)
from utils.visualization import bar_chart, histogram, scatter_plot, quadrant_scatter

st.set_page_config(page_title="Instructor Performance", page_icon=APP_ICON, layout="wide")
load_css()
render_header("Instructor Performance")

artifacts = load_pipeline()
instructor_df = artifacts["instructor_df"]

filters = apply_common_filters(instructor_df, course_df=artifacts["course_df"], key_prefix="instr")
filtered = filter_instructor_df(instructor_df, filters)

if filtered.empty:
    empty_state()
    render_footer()
    st.stop()

st.markdown("### 🏆 Instructor Leaderboard")
leaderboard_cols = [
    "TeacherID", "TeacherName", "Expertise", "YearsOfExperience", "TeacherRating",
    "EnrollmentCount", "InstructorPerformanceScore", "InstructorRatingTier",
]
search = st.text_input("🔍 Search instructor by name or ID")
display_df = filtered[leaderboard_cols].sort_values("InstructorPerformanceScore", ascending=False)
if search:
    mask = (
        display_df["TeacherName"].str.contains(search, case=False, na=False)
        | display_df["TeacherID"].str.contains(search, case=False, na=False)
    )
    display_df = display_df[mask]
st.dataframe(display_df, use_container_width=True, hide_index=True)

st.markdown("---")
c1, c2 = st.columns(2)
with c1:
    st.markdown("#### Top Instructors by Performance Score")
    st.plotly_chart(bar_chart(top_instructors(filtered, n=15), x="TeacherName",
                               y="InstructorPerformanceScore", title="", orientation="h"),
                     use_container_width=True)
with c2:
    st.markdown("#### Instructor Rating Distribution")
    st.plotly_chart(histogram(filtered, x="TeacherRating", title="", nbins=15),
                     use_container_width=True)

c3, c4 = st.columns(2)
with c3:
    st.markdown("#### Experience Distribution")
    st.plotly_chart(histogram(filtered, x="YearsOfExperience", title="", nbins=15),
                     use_container_width=True)
with c4:
    st.markdown("#### Experience vs Rating")
    st.plotly_chart(scatter_plot(filtered, x="YearsOfExperience", y="TeacherRating",
                                  title="", color="ExperienceGroup", hover_name="TeacherName",
                                  trendline="ols"),
                     use_container_width=True)

st.markdown("---")
st.markdown("### 🎯 Performance Quadrant Analysis")
st.caption(
    "Instructors are split at the median TeacherRating and median EnrollmentCount within "
    "the current filtered population — quadrants are relative to this group, not an absolute scale."
)
quadrant_df = instructor_performance_quadrant(filtered)
st.plotly_chart(
    quadrant_scatter(quadrant_df, x="EnrollmentCount", y="TeacherRating",
                      quadrant_col="PerformanceQuadrant", title="", hover_name="TeacherName"),
    use_container_width=True,
)
qcounts = quadrant_df["PerformanceQuadrant"].value_counts()
qcols = st.columns(4)
for i, quad in enumerate(["Star Teacher", "Hidden Gem", "Popular but Risky", "Improvement Needed"]):
    with qcols[i]:
        st.metric(quad, int(qcounts.get(quad, 0)))

st.markdown("---")
st.markdown("### 👤 Instructor Drill-Down")
selected_name = st.selectbox(
    "Select an instructor", options=filtered.sort_values("TeacherName")["TeacherName"].tolist()
)
if selected_name:
    row = filtered[filtered["TeacherName"] == selected_name].iloc[0]
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Teacher Rating", f"{row['TeacherRating']:.2f}")
    d2.metric("Experience (yrs)", f"{row['YearsOfExperience']:.0f}")
    d3.metric("Enrollment Count", f"{int(row['EnrollmentCount']):,}")
    d4.metric("Performance Score", f"{row['InstructorPerformanceScore']:.1f}/100")

    e1, e2, e3, e4 = st.columns(4)
    e1.metric("Associated Courses", int(row["UniqueCourses"]))
    e2.metric("Avg Course Rating", f"{row['AvgCourseRating']:.2f}" if pd.notna(row["AvgCourseRating"]) else "N/A")
    rci = row["RatingConsistencyIndex"]
    e3.metric("Consistency Index", f"{rci:.2f}" if rci == rci else "Insufficient data")
    e4.metric("Rating Tier", row["InstructorRatingTier"])

    st.markdown(f"**Expertise:** {row['Expertise']}  |  **Gender:** {row['Gender']}")
    st.markdown(tier_badge(row["InstructorRatingTier"]), unsafe_allow_html=True)

render_footer()
