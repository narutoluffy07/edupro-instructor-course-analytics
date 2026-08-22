"""
pages/7_Statistical_Analysis.py
----------------------------------
Correlation matrix, distribution analysis, outlier detection, confidence
intervals, and category-instructor-dependency analysis.
"""

from __future__ import annotations

import streamlit as st

from config import APP_ICON
from app import load_pipeline
from utils.statistics import build_correlation_matrix, distribution_summary, detect_outliers_iqr, confidence_interval_mean
from utils.analytics import category_instructor_dependency
from utils.ml_analysis import course_rating_estimation, instructor_clustering, MLDisclaimer
from utils.ui_components import load_css, render_header, render_footer
from utils.visualization import correlation_matrix_heatmap, histogram, scatter_plot

st.set_page_config(page_title="Statistical Analysis", page_icon=APP_ICON, layout="wide")
load_css()
render_header("Statistical Analysis")

artifacts = load_pipeline()
instructor_df = artifacts["instructor_df"]
master = artifacts["master"]

st.markdown("### 🔗 Correlation Matrix")
numeric_cols = ["YearsOfExperience", "TeacherRating", "AvgCourseRating", "EnrollmentCount",
                 "InstructorPerformanceScore"]
corr_matrix = build_correlation_matrix(instructor_df, numeric_cols)
st.plotly_chart(correlation_matrix_heatmap(corr_matrix, title=""), use_container_width=True)
st.caption(
    "Values range from -1 (perfect negative association) to +1 (perfect positive association). "
    "All values reflect association only, never causation."
)

st.markdown("---")
st.markdown("### 📊 Distribution Analysis")
dist_col = st.selectbox("Select a variable", numeric_cols)
summary = distribution_summary(instructor_df[dist_col])
if summary.get("n", 0) > 0:
    cols = st.columns(4)
    cols[0].metric("Mean", summary["mean"])
    cols[1].metric("Median", summary["median"])
    cols[2].metric("Std Dev", summary["std"])
    cols[3].metric("Skew", summary["skew"])
    st.plotly_chart(histogram(instructor_df, x=dist_col, title="", nbins=15), use_container_width=True)
else:
    st.info("No data available for this variable.")

st.markdown("---")
st.markdown("### 🎯 Outlier Detection (IQR method)")
outlier_col = st.selectbox("Select a variable for outlier detection", numeric_cols, key="outlier_col")
outlier_mask = detect_outliers_iqr(instructor_df[outlier_col])
n_outliers = int(outlier_mask.sum())
st.metric(f"Outliers detected in {outlier_col}", n_outliers)
if n_outliers:
    st.dataframe(
        instructor_df.loc[outlier_mask, ["TeacherID", "TeacherName", outlier_col]],
        use_container_width=True, hide_index=True,
    )

st.markdown("---")
st.markdown("### 📏 Confidence Interval for the Mean")
ci_col = st.selectbox("Select a variable", numeric_cols, key="ci_col")
mean, lower, upper = confidence_interval_mean(instructor_df[ci_col])
st.metric(f"95% CI for mean {ci_col}", f"{mean:.3f}  [{lower:.3f}, {upper:.3f}]")

st.markdown("---")
st.markdown("### 🏷️ Category Instructor-Dependency")
st.caption(
    "Within each course category, how strongly does course rating track the delivering "
    "instructor's rating? Higher correlation = course quality perception in that category is "
    "more tied to who's teaching it."
)
dep = category_instructor_dependency(master)
st.dataframe(dep, use_container_width=True, hide_index=True)

st.markdown("---")
with st.expander("🧪 Optional: Machine Learning (Exploratory Only)", expanded=False):
    st.warning(MLDisclaimer().text)

    st.markdown("#### Course Rating Estimation (Cross-Validated Linear Regression)")
    reg_result = course_rating_estimation(instructor_df)
    if not reg_result["ran"]:
        st.info(reg_result["reason"] + " Statistical correlation/regression above already covers "
                                        "this relationship without the added complexity of an ML model.")
    else:
        st.write(f"n = {reg_result['n']} instructors, 5-fold cross-validation")
        st.metric("Mean CV R²", f"{reg_result['cv_r2_mean']:.3f} ± {reg_result['cv_r2_std']:.3f}")
        st.caption(f"Per-fold R² scores: {reg_result['cv_r2_scores']} — note the spread, which "
                   f"reflects genuine instability from the small sample size.")
        st.json(reg_result["coefficients"])

    st.markdown("#### Instructor Segmentation (K-Means, exploratory)")
    cluster_result = instructor_clustering(instructor_df, n_clusters=3)
    if not cluster_result["ran"]:
        st.info(cluster_result["reason"])
    else:
        st.caption("Cluster numbers are arbitrary labels, not a ranking. Use the cluster averages "
                   "below to interpret what each group represents.")
        st.dataframe(cluster_result["cluster_summary"], use_container_width=True)
        merged = instructor_df.merge(cluster_result["assignments"][["TeacherID", "Cluster"]], on="TeacherID")
        st.plotly_chart(
            scatter_plot(merged, x="YearsOfExperience", y="TeacherRating", title="",
                         color="Cluster", hover_name="TeacherName"),
            use_container_width=True,
        )

render_footer()
