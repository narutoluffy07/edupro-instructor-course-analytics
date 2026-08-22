"""
pages/8_KPI_Dashboard.py
---------------------------
Full KPI card set as specified in the project brief.
"""

from __future__ import annotations

import streamlit as st

from config import APP_ICON
from app import load_pipeline
from utils.analytics import compute_kpis
from utils.ui_components import load_css, render_header, render_footer, render_kpi_row

st.set_page_config(page_title="KPI Dashboard", page_icon=APP_ICON, layout="wide")
load_css()
render_header("KPI Dashboard")

artifacts = load_pipeline()
kpis = compute_kpis(artifacts["sheets"], artifacts["instructor_df"], artifacts["course_df"], artifacts["master"])

st.markdown("### Platform Scale")
render_kpi_row([
    ("Total Instructors", f"{kpis['total_instructors']:,}"),
    ("Total Courses", f"{kpis['total_courses']:,}"),
    ("Total Users", f"{kpis['total_users']:,}"),
    ("Total Transactions", f"{kpis['total_transactions']:,}"),
])

st.write("")
st.markdown("### Quality Metrics")
render_kpi_row([
    ("Avg Teacher Rating", f"{kpis['avg_teacher_rating']:.2f} / 5"),
    ("Avg Course Rating", f"{kpis['avg_course_rating']:.2f} / 5"),
    ("Highest Teacher Rating", f"{kpis['highest_teacher_rating']:.2f} / 5"),
    ("Highest Course Rating", f"{kpis['highest_course_rating']:.2f} / 5"),
])

st.write("")
st.markdown("### Experience & Consistency")
render_kpi_row([
    ("Avg Teaching Experience", f"{kpis['avg_experience_years']:.1f} yrs"),
    ("Median Rating Consistency", f"{kpis['median_rating_consistency']:.2f}"
     if kpis['median_rating_consistency'] == kpis['median_rating_consistency'] else "N/A"),
    ("Avg Enrollment / Instructor", f"{kpis['avg_enrollment_per_instructor']:.0f}"),
    ("Unique Transacting Students", f"{kpis['unique_students_transacting']:,}"),
])

st.write("")
st.markdown("### Revenue")
render_kpi_row([
    ("Total Revenue", f"${kpis['total_revenue']:,.2f}"),
], n_cols=1)

render_footer()
