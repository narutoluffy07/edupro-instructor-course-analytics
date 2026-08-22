"""
pages/10_Data_Quality.py
----------------------------
Data quality report: row counts, missing values, duplicates, invalid
values, referential integrity, and validation status.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from config import APP_ICON
from app import load_pipeline
from utils.ui_components import load_css, render_header, render_footer

st.set_page_config(page_title="Data Quality", page_icon=APP_ICON, layout="wide")
load_css()
render_header("Data Quality")

artifacts = load_pipeline()
report = artifacts["report"]
cleaning_log = artifacts["cleaning_log"]
master = artifacts["master"]

st.markdown("### ✅ Overall Validation Status")
if report.is_clean():
    st.success("✅ No referential integrity violations detected across Users, Teachers, Courses, and Transactions.")
else:
    st.error("❌ Referential integrity issues were detected — see below.")

st.markdown("---")
st.markdown("### 📋 Per-Sheet Summary")
for name, sq in report.sheets.items():
    with st.expander(f"**{name}** — {sq.n_rows:,} rows × {sq.n_cols} columns", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Missing Values**")
            missing_df = pd.DataFrame(
                [{"Column": k, "Missing Count": v} for k, v in sq.missing_values.items()]
            )
            st.dataframe(missing_df, use_container_width=True, hide_index=True)
            st.metric("Duplicate Rows", sq.duplicate_rows)
            if sq.id_column:
                st.metric(f"Duplicate {sq.id_column}s", sq.duplicate_ids)
        with col2:
            st.markdown("**Invalid Values**")
            if sq.invalid_values:
                invalid_df = pd.DataFrame(
                    [{"Check": k, "Count": v} for k, v in sq.invalid_values.items()]
                )
                st.dataframe(invalid_df, use_container_width=True, hide_index=True)
            else:
                st.caption("No sheet-specific validation checks flagged.")
        if sq.notes:
            for note in sq.notes:
                st.info(note)

st.markdown("---")
st.markdown("### 🔗 Referential Integrity")
ref_df = pd.DataFrame(
    [{"Check": k, "Orphan Records": v} for k, v in report.referential_integrity.items()]
)
st.dataframe(ref_df, use_container_width=True, hide_index=True)

st.markdown("---")
st.markdown("### 📌 Structural Notes")
for note in report.global_notes:
    st.markdown(f'<div class="insight-box">{note}</div>', unsafe_allow_html=True)

st.markdown("---")
st.markdown("### 🧹 Cleaning Log")
for action in cleaning_log.actions:
    st.markdown(f"- {action}")

st.markdown("---")
st.markdown("### 📈 Enrollment Volume Outliers (Statistical Flag)")
st.caption(
    "Transaction counts per teacher are heavily right-skewed on this dataset — flagged here as a "
    "data-quality/interpretation caveat, not silently corrected, since it can distort naive "
    "enrollment leaderboards and the Teacher Rating vs Enrollment relationship."
)
txn_per_teacher = master.groupby("TeacherID").size()
mean, std = txn_per_teacher.mean(), txn_per_teacher.std()
z_scores = (txn_per_teacher - mean) / std if std > 0 else txn_per_teacher * 0
outlier_teachers = txn_per_teacher[z_scores.abs() > 3]
if len(outlier_teachers):
    st.warning(f"{len(outlier_teachers)} teacher(s) show transaction volume more than 3 standard "
               f"deviations from the mean (mean={mean:.1f}, std={std:.1f}).")
    st.dataframe(outlier_teachers.rename("TransactionCount").reset_index(),
                 use_container_width=True, hide_index=True)
else:
    st.info("No extreme statistical outliers detected in per-teacher transaction volume.")

render_footer()
