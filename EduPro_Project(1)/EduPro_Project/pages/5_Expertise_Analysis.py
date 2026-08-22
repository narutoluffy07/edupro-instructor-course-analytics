"""
pages/5_Expertise_Analysis.py
--------------------------------
Expertise leaderboard, rating & enrollment comparison, heatmap
(Expertise x CourseCategory), consistency, and gap analysis.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from config import APP_ICON
from app import load_pipeline
from utils.ui_components import load_css, render_header, render_footer, empty_state
from utils.visualization import bar_chart, heatmap

st.set_page_config(page_title="Expertise Analysis", page_icon=APP_ICON, layout="wide")
load_css()
render_header("Expertise Analysis")

artifacts = load_pipeline()
expertise_df = artifacts["expertise_df"]
instructor_df = artifacts["instructor_df"]
master = artifacts["master"]

if expertise_df.empty:
    empty_state()
    render_footer()
    st.stop()

st.markdown("### 🏆 Expertise Leaderboard")
st.dataframe(
    expertise_df.sort_values("ExpertisePerformanceScore", ascending=False),
    use_container_width=True, hide_index=True,
)

st.markdown("---")
c1, c2 = st.columns(2)
with c1:
    st.markdown("#### Avg Teacher Rating by Expertise")
    st.plotly_chart(bar_chart(expertise_df, x="Expertise", y="AvgTeacherRating", title="",
                               orientation="h"), use_container_width=True)
with c2:
    st.markdown("#### Avg Course Rating by Expertise")
    st.plotly_chart(bar_chart(expertise_df, x="Expertise", y="AvgCourseRating", title="",
                               orientation="h"), use_container_width=True)

st.markdown("#### Enrollment by Expertise")
st.plotly_chart(bar_chart(expertise_df, x="Expertise", y="EnrollmentCount", title="",
                           orientation="h"), use_container_width=True)

st.markdown("---")
st.markdown("### 🔥 Expertise × Course Category Heatmap (Avg Course Rating)")
pivot = master.pivot_table(index="Expertise", columns="CourseCategory", values="CourseRating", aggfunc="mean")
st.plotly_chart(heatmap(pivot.round(2), title=""), use_container_width=True)

st.markdown("---")
st.markdown("### 📐 Expertise Consistency")
st.caption(
    "Consistency here is measured as the standard deviation of TeacherRating across all "
    "instructors within an expertise area — lower spread means instructor quality is more "
    "uniform within that domain."
)
consistency = instructor_df.groupby("Expertise")["TeacherRating"].agg(["std", "count"]).reset_index()
consistency.columns = ["Expertise", "TeacherRatingStdDev", "InstructorCount"]
consistency = consistency.sort_values("TeacherRatingStdDev")
st.dataframe(consistency, use_container_width=True, hide_index=True)

st.markdown("---")
st.markdown("### ⚠️ Expertise Gaps")
median_score = expertise_df["ExpertisePerformanceScore"].median()
weak = expertise_df[expertise_df["ExpertisePerformanceScore"] < median_score].sort_values("ExpertisePerformanceScore")
if weak.empty:
    st.info("No expertise areas fall below the median performance score in the current data.")
else:
    st.markdown(
        f'<div class="warning-box">{len(weak)} expertise area(s) fall below the median '
        f'performance score ({median_score:.1f}/100) and may need targeted improvement or '
        f'additional instructor recruitment.</div>', unsafe_allow_html=True
    )
    st.dataframe(weak[["Expertise", "AvgTeacherRating", "AvgCourseRating", "ExpertisePerformanceScore"]],
                 use_container_width=True, hide_index=True)

render_footer()
