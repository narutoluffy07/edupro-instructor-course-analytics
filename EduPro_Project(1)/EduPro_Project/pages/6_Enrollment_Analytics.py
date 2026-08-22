"""
pages/6_Enrollment_Analytics.py
----------------------------------
Transaction volume, unique users, enrollment ranking by instructor/course/
category, enrollment trends over time, and rating vs enrollment.
"""

from __future__ import annotations

import streamlit as st

from config import APP_ICON
from app import load_pipeline
from utils.ui_components import load_css, render_header, render_footer, empty_state
from utils.visualization import bar_chart, line_chart, scatter_plot

st.set_page_config(page_title="Enrollment Analytics", page_icon=APP_ICON, layout="wide")
load_css()
render_header("Enrollment Analytics")

artifacts = load_pipeline()
master = artifacts["master"]
instructor_df = artifacts["instructor_df"]
course_df = artifacts["course_df"]

if master.empty:
    empty_state()
    render_footer()
    st.stop()

st.markdown("### 📌 Note on 'Enrollment'")
st.caption(
    "Each row in Transactions is treated as one enrollment event. A single user CAN enroll in "
    "multiple different courses (each counted separately), but this dataset shows zero repeat "
    "(user, course) pairs, so 'Total Transactions' and 'Unique Course Enrollments' are equal here. "
    "Both Total Transactions and Unique Users are reported below since they answer different questions."
)

c1, c2, c3 = st.columns(3)
c1.metric("Total Transactions", f"{len(master):,}")
c2.metric("Unique Users", f"{master['UserID'].nunique():,}")
c3.metric("Total Revenue", f"${master['Amount'].sum():,.2f}")

st.markdown("---")
c4, c5 = st.columns(2)
with c4:
    st.markdown("#### Enrollment Ranking — Top 15 Instructors")
    top_instr_enroll = instructor_df.sort_values("EnrollmentCount", ascending=False).head(15)
    st.plotly_chart(bar_chart(top_instr_enroll, x="TeacherName", y="EnrollmentCount",
                               title="", orientation="h"), use_container_width=True)
with c5:
    st.markdown("#### Enrollment Ranking — Top 15 Courses")
    top_course_enroll = course_df.sort_values("EnrollmentCount", ascending=False).head(15)
    st.plotly_chart(bar_chart(top_course_enroll, x="CourseName", y="EnrollmentCount",
                               title="", orientation="h"), use_container_width=True)

st.markdown("---")
c6, c7 = st.columns(2)
with c6:
    st.markdown("#### Enrollment by Category")
    cat_enroll = master.groupby("CourseCategory").size().rename_axis("CourseCategory").reset_index(name="EnrollmentCount")
    st.plotly_chart(bar_chart(cat_enroll, x="CourseCategory", y="EnrollmentCount", title="",
                               orientation="h"), use_container_width=True)
with c7:
    st.markdown("#### Enrollment by Expertise")
    exp_enroll = master.groupby("Expertise").size().rename_axis("Expertise").reset_index(name="EnrollmentCount")
    st.plotly_chart(bar_chart(exp_enroll, x="Expertise", y="EnrollmentCount", title="",
                               orientation="h"), use_container_width=True)

st.markdown("---")
st.markdown("### 📈 Enrollment Trend Over Time")
trend = master.groupby("TransactionMonth").size().rename_axis("Month").reset_index(name="EnrollmentCount").sort_values("Month")
st.plotly_chart(line_chart(trend, x="Month", y="EnrollmentCount", title=""), use_container_width=True)

st.markdown("---")
st.markdown("### 🔗 Teacher Rating vs Enrollment Count")
st.caption(
    "Each point is one instructor. This tests whether more highly rated instructors tend to "
    "attract more enrollment volume — an association, not a guaranteed outcome."
)
st.plotly_chart(
    scatter_plot(instructor_df, x="TeacherRating", y="EnrollmentCount", title="",
                 color="Expertise", hover_name="TeacherName", trendline="ols"),
    use_container_width=True,
)
corr = instructor_df[["TeacherRating", "EnrollmentCount"]].corr().iloc[0, 1]
st.metric("Correlation (Teacher Rating vs Enrollment)", f"{corr:.3f}")
st.caption(
    "A correlation near zero suggests rating and enrollment volume are largely independent in "
    "this dataset — note also the extreme enrollment outliers flagged on the Data Quality page, "
    "which can distort this relationship."
)

render_footer()
