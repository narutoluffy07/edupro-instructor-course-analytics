"""
pages/4_Experience_Analysis.py
---------------------------------
YearsOfExperience vs TeacherRating / CourseRating: correlation, regression,
experience groups, and a diminishing-returns check.
"""

from __future__ import annotations

import numpy as np
import streamlit as st

from config import APP_ICON
from app import load_pipeline
from utils.statistics import compute_correlation, compute_simple_regression
from utils.ui_components import load_css, render_header, render_footer, empty_state
from utils.visualization import scatter_plot, box_plot, bar_chart

st.set_page_config(page_title="Experience Analysis", page_icon=APP_ICON, layout="wide")
load_css()
render_header("Experience Analysis")

artifacts = load_pipeline()
instructor_df = artifacts["instructor_df"]

if instructor_df.empty:
    empty_state()
    render_footer()
    st.stop()

st.markdown("### 📊 Experience Distribution")
exp_group_counts = (
    instructor_df["ExperienceGroup"].value_counts().rename_axis("ExperienceGroup").reset_index(name="Count")
)
st.plotly_chart(bar_chart(exp_group_counts, x="ExperienceGroup", y="Count", title=""),
                 use_container_width=True)

st.markdown("---")
st.markdown("### 🔗 Experience vs Teacher Rating")
corr1 = compute_correlation(instructor_df, "YearsOfExperience", "TeacherRating")
reg1 = compute_simple_regression(instructor_df, "YearsOfExperience", "TeacherRating")
c1, c2 = st.columns([2, 1])
with c1:
    st.plotly_chart(scatter_plot(instructor_df, x="YearsOfExperience", y="TeacherRating", title="",
                                  color="ExperienceGroup", hover_name="TeacherName", trendline="ols"),
                     use_container_width=True)
with c2:
    if corr1.insufficient_data:
        st.warning(corr1.interpretation)
    else:
        st.metric("Pearson r", f"{corr1.pearson_r:.3f}")
        st.metric("Spearman ρ", f"{corr1.spearman_r:.3f}")
        st.metric("p-value", f"{corr1.pearson_p:.4f}")
        st.caption(corr1.interpretation)
    if not reg1.insufficient_data:
        st.caption(reg1.interpretation)

st.markdown("---")
st.markdown("### 🔗 Experience vs Course Rating")
st.caption(
    "Course Rating here is the instructor's average across all courses linked to them via "
    "transactions (see Data Quality page for why Teacher↔Course is many-to-many in this dataset)."
)
corr2 = compute_correlation(instructor_df, "YearsOfExperience", "AvgCourseRating")
reg2 = compute_simple_regression(instructor_df, "YearsOfExperience", "AvgCourseRating")
c3, c4 = st.columns([2, 1])
with c3:
    st.plotly_chart(scatter_plot(instructor_df, x="YearsOfExperience", y="AvgCourseRating", title="",
                                  color="ExperienceGroup", hover_name="TeacherName", trendline="ols"),
                     use_container_width=True)
with c4:
    if corr2.insufficient_data:
        st.warning(corr2.interpretation)
    else:
        st.metric("Pearson r", f"{corr2.pearson_r:.3f}")
        st.metric("Spearman ρ", f"{corr2.spearman_r:.3f}")
        st.metric("p-value", f"{corr2.pearson_p:.4f}")
        st.caption(corr2.interpretation)
    if not reg2.insufficient_data:
        st.caption(reg2.interpretation)

st.markdown("---")
st.markdown("### 📦 Rating by Experience Group")
group_order = ["Beginner / Early Career", "Mid Career", "Experienced", "Highly Experienced"]
plot_df = instructor_df.copy()
plot_df["ExperienceGroup"] = plot_df["ExperienceGroup"].astype("category").cat.set_categories(
    [g for g in group_order if g in plot_df["ExperienceGroup"].unique()], ordered=True
)
st.plotly_chart(box_plot(plot_df.sort_values("ExperienceGroup"), x="ExperienceGroup", y="TeacherRating", title=""),
                 use_container_width=True)

st.markdown("---")
st.markdown("### 📉 Diminishing Returns Check")
group_means = instructor_df.groupby("ExperienceGroup")["TeacherRating"].mean().reindex(
    [g for g in group_order if g in instructor_df["ExperienceGroup"].unique()]
)
if len(group_means.dropna()) >= 3:
    diffs = group_means.diff().dropna()
    if len(diffs) >= 2 and diffs.iloc[-1] < diffs.iloc[0]:
        st.markdown(
            '<div class="insight-box">The average rating gain per experience group is smaller '
            'between the later groups than between the earlier groups — consistent with '
            'diminishing returns to additional experience on this dataset. This is descriptive, '
            'not a formally tested non-linear model.</div>', unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="insight-box">No clear diminishing-returns pattern is visible in the '
            'group averages on this dataset — the rating gain per experience group does not '
            'consistently shrink at higher experience levels.</div>', unsafe_allow_html=True
        )
    st.dataframe(group_means.round(3).reset_index().rename(
        columns={"index": "ExperienceGroup", "TeacherRating": "AvgTeacherRating"}),
        hide_index=True, use_container_width=True)
else:
    st.info("Not enough distinct experience groups with data to assess a diminishing-returns pattern.")

render_footer()
