"""
pages/9_Reports.py
----------------------
Downloadable CSV, Excel, and PDF exports of the analytical datasets.
"""

from __future__ import annotations

import streamlit as st

from config import APP_ICON
from app import load_pipeline
from utils.analytics import compute_kpis
from utils.report_generator import dataframe_to_csv_bytes, dataframes_to_excel_bytes, generate_pdf_report
from utils.ui_components import load_css, render_header, render_footer

st.set_page_config(page_title="Reports", page_icon=APP_ICON, layout="wide")
load_css()
render_header("Reports")

artifacts = load_pipeline()
instructor_df = artifacts["instructor_df"]
course_df = artifacts["course_df"]
category_df = artifacts["category_df"]
expertise_df = artifacts["expertise_df"]
master = artifacts["master"]
sheets = artifacts["sheets"]

kpis = compute_kpis(sheets, instructor_df, course_df, master)

st.markdown("### 📄 CSV Exports")
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.download_button("⬇️ Instructor Metrics (CSV)", dataframe_to_csv_bytes(instructor_df),
                        file_name="instructor_metrics.csv", mime="text/csv")
with c2:
    st.download_button("⬇️ Course Metrics (CSV)", dataframe_to_csv_bytes(course_df),
                        file_name="course_metrics.csv", mime="text/csv")
with c3:
    st.download_button("⬇️ Category Metrics (CSV)", dataframe_to_csv_bytes(category_df),
                        file_name="category_metrics.csv", mime="text/csv")
with c4:
    st.download_button("⬇️ Expertise Metrics (CSV)", dataframe_to_csv_bytes(expertise_df),
                        file_name="expertise_metrics.csv", mime="text/csv")

st.markdown("---")
st.markdown("### 📊 Excel Export (All Datasets in One Workbook)")
excel_bytes = dataframes_to_excel_bytes({
    "Instructor Metrics": instructor_df,
    "Course Metrics": course_df,
    "Category Metrics": category_df,
    "Expertise Metrics": expertise_df,
})
st.download_button("⬇️ Download Full Analytics Workbook (.xlsx)", excel_bytes,
                    file_name="edupro_analytics.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

st.markdown("---")
st.markdown("### 📕 PDF Executive Report")
st.caption(
    "Includes: executive summary, KPIs, top instructors, course quality, category & expertise "
    "performance, and key findings/recommendations."
)
if st.button("Generate PDF Report"):
    with st.spinner("Generating PDF report..."):
        pdf_bytes = generate_pdf_report(kpis, instructor_df, course_df, category_df, expertise_df)
    st.download_button("⬇️ Download PDF Report", pdf_bytes, file_name="edupro_executive_report.pdf",
                        mime="application/pdf")

render_footer()
