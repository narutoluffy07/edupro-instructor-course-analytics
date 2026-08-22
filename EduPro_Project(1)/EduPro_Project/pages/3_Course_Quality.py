"""
pages/3_Course_Quality.py
----------------------------
Course leaderboard, rating distribution, category/level comparison,
duration and price vs rating, teacher rating vs course rating, and an
individual-course drill-down.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from config import APP_ICON
from app import load_pipeline
from utils.analytics import top_courses
from utils.ui_components import load_css, render_header, render_footer, empty_state, apply_common_filters, filter_course_df
from utils.visualization import bar_chart, histogram, box_plot, scatter_plot

st.set_page_config(page_title="Course Quality", page_icon=APP_ICON, layout="wide")
load_css()
render_header("Course Quality")

artifacts = load_pipeline()
course_df = artifacts["course_df"]
instructor_df = artifacts["instructor_df"]

filters = apply_common_filters(instructor_df, course_df=course_df, key_prefix="course")
filtered = filter_course_df(course_df, filters)

if filtered.empty:
    empty_state()
    render_footer()
    st.stop()

st.markdown("### 📚 Course Leaderboard")
cols = ["CourseID", "CourseName", "CourseCategory", "CourseLevel", "CourseType",
        "CoursePrice", "CourseRating", "EnrollmentCount", "CourseQualityScore", "CourseQualityTier"]
search = st.text_input("🔍 Search course by name or ID")
display_df = filtered[cols].sort_values("CourseQualityScore", ascending=False)
if search:
    mask = (
        display_df["CourseName"].str.contains(search, case=False, na=False)
        | display_df["CourseID"].str.contains(search, case=False, na=False)
    )
    display_df = display_df[mask]
st.dataframe(display_df, use_container_width=True, hide_index=True)

st.markdown("---")
c1, c2 = st.columns(2)
with c1:
    st.markdown("#### Top Courses by Quality Score")
    st.plotly_chart(bar_chart(top_courses(filtered, n=15), x="CourseName", y="CourseQualityScore",
                               title="", orientation="h"), use_container_width=True)
with c2:
    st.markdown("#### Course Rating Distribution")
    st.plotly_chart(histogram(filtered, x="CourseRating", title="", nbins=15), use_container_width=True)

c3, c4 = st.columns(2)
with c3:
    st.markdown("#### Rating by Category")
    st.plotly_chart(box_plot(filtered, x="CourseCategory", y="CourseRating", title=""),
                     use_container_width=True)
with c4:
    st.markdown("#### Rating by Level")
    st.plotly_chart(box_plot(filtered, x="CourseLevel", y="CourseRating", title=""),
                     use_container_width=True)

c5, c6 = st.columns(2)
with c5:
    st.markdown("#### Paid vs Free — Rating Comparison")
    st.plotly_chart(box_plot(filtered, x="CourseType", y="CourseRating", title=""),
                     use_container_width=True)
with c6:
    st.markdown("#### Duration vs Rating")
    st.plotly_chart(scatter_plot(filtered, x="CourseDuration", y="CourseRating", title="",
                                  color="CourseLevel", hover_name="CourseName", trendline="ols"),
                     use_container_width=True)

c7, c8 = st.columns(2)
with c7:
    st.markdown("#### Price vs Rating")
    st.plotly_chart(scatter_plot(filtered, x="CoursePrice", y="CourseRating", title="",
                                  color="CourseType", hover_name="CourseName", trendline="ols"),
                     use_container_width=True)
with c8:
    st.markdown("#### Instructor Rating vs Course Rating")
    st.plotly_chart(scatter_plot(filtered, x="AvgTeacherRating", y="CourseRating", title="",
                                  hover_name="CourseName", trendline="ols"),
                     use_container_width=True)

st.markdown("---")
st.markdown("### 📖 Course Drill-Down")
selected_name = st.selectbox("Select a course", options=filtered.sort_values("CourseName")["CourseName"].tolist())
if selected_name:
    row = filtered[filtered["CourseName"] == selected_name].iloc[0]
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Course Rating", f"{row['CourseRating']:.2f}")
    d2.metric("Price", f"${row['CoursePrice']:.2f}" if row["CourseType"] == "Paid" else "Free")
    d3.metric("Duration (hrs)", f"{row['CourseDuration']:.1f}")
    d4.metric("Enrollment Count", f"{int(row['EnrollmentCount']):,}")

    e1, e2, e3 = st.columns(3)
    e1.metric("Quality Score", f"{row['CourseQualityScore']:.1f}/100")
    e2.metric("Unique Teachers", int(row["UniqueTeachers"]))
    e3.metric("Avg Teacher Rating", f"{row['AvgTeacherRating']:.2f}" if pd.notna(row["AvgTeacherRating"]) else "N/A")

    st.markdown(f"**Category:** {row['CourseCategory']}  |  **Level:** {row['CourseLevel']}  |  "
                f"**Quality Tier:** {row['CourseQualityTier']}")

render_footer()
