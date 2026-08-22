"""
app.py
------
Main Streamlit entry point. Runs the full data pipeline once (cached),
then renders the Executive Overview. Other pages live under pages/ and
reuse the cached pipeline output via load_pipeline().
"""

from __future__ import annotations

import streamlit as st

from config import APP_ICON, APP_TITLE, RAW_EXCEL_PATH, SQLITE_DB_PATH
from utils.database import run_full_pipeline_and_persist
from utils.analytics import compute_kpis, top_instructors, top_courses
from utils.recommendations import platform_level_recommendations
from utils.ui_components import load_css, render_header, render_footer, render_kpi_row, empty_state
from utils.visualization import bar_chart, treemap
from utils.logger import get_logger

logger = get_logger(__name__)

st.set_page_config(page_title=APP_TITLE, page_icon=APP_ICON, layout="wide",
                    initial_sidebar_state="expanded")


@st.cache_resource(show_spinner="Loading and processing EduPro data...")
def load_pipeline():
    """Runs ingestion -> cleaning -> integration -> feature engineering -> SQLite persistence.
    Cached as a resource so it only runs once per app session/deployment."""
    return run_full_pipeline_and_persist(RAW_EXCEL_PATH, SQLITE_DB_PATH)


def main() -> None:
    load_css()
    render_header("Data-driven instructor performance and course quality intelligence for EduPro Online")

    try:
        artifacts = load_pipeline()
    except Exception as e:
        st.error(f"❌ Failed to load and process the dataset: {e}")
        logger.exception("Pipeline failure in app.py")
        st.stop()

    instructor_df = artifacts["instructor_df"]
    course_df = artifacts["course_df"]
    category_df = artifacts["category_df"]
    expertise_df = artifacts["expertise_df"]
    master = artifacts["master"]
    sheets = artifacts["sheets"]

    if not artifacts["report"].is_clean():
        st.markdown(
            '<div class="warning-box">⚠️ Referential integrity issues were detected during '
            'ingestion. See the <b>Data Quality</b> page for details.</div>',
            unsafe_allow_html=True,
        )

    st.markdown("## 📊 Executive Overview")

    kpis = compute_kpis(sheets, instructor_df, course_df, master)
    render_kpi_row([
        ("Total Instructors", f"{kpis['total_instructors']:,}"),
        ("Total Courses", f"{kpis['total_courses']:,}"),
        ("Total Users", f"{kpis['total_users']:,}"),
        ("Total Transactions", f"{kpis['total_transactions']:,}"),
    ])
    st.write("")
    render_kpi_row([
        ("Avg Teacher Rating", f"{kpis['avg_teacher_rating']:.2f} / 5"),
        ("Avg Course Rating", f"{kpis['avg_course_rating']:.2f} / 5"),
        ("Avg Experience (yrs)", f"{kpis['avg_experience_years']:.1f}"),
        ("Avg Enrollment / Instructor", f"{kpis['avg_enrollment_per_instructor']:.0f}"),
    ])

    st.markdown("---")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### 🏆 Top 10 Instructors (Performance Score)")
        top_instr = top_instructors(instructor_df, n=10)
        if top_instr.empty:
            empty_state()
        else:
            fig = bar_chart(top_instr, x="TeacherName", y="InstructorPerformanceScore",
                             title="", orientation="h")
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("#### 📚 Top 10 Courses (Quality Score)")
        top_c = top_courses(course_df, n=10)
        if top_c.empty:
            empty_state()
        else:
            fig = bar_chart(top_c, x="CourseName", y="CourseQualityScore", title="", orientation="h")
            st.plotly_chart(fig, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        st.markdown("#### 🎯 Best Expertise Areas")
        if expertise_df.empty:
            empty_state()
        else:
            best_exp = expertise_df.sort_values("ExpertisePerformanceScore", ascending=False).head(8)
            fig = bar_chart(best_exp, x="Expertise", y="ExpertisePerformanceScore", title="", orientation="h")
            st.plotly_chart(fig, use_container_width=True)

    with col4:
        st.markdown("#### 📈 Highest Enrollment Categories")
        if category_df.empty:
            empty_state()
        else:
            fig = treemap(category_df, path=["CourseCategory"], values="EnrollmentCount",
                          title="", color="AvgCourseRating")
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.markdown("#### 💡 Key Insights & Recommended Actions")
    notes = platform_level_recommendations(instructor_df, category_df, expertise_df)
    for note in notes:
        st.markdown(f'<div class="insight-box">{note}</div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="insight-box">📌 Note: all relationships described on this dashboard '
        '(e.g. experience vs. rating) are statistical <b>associations</b>, not proven causal '
        'effects. See the Experience Analysis page for the underlying correlation tests.</div>',
        unsafe_allow_html=True,
    )

    render_footer()


if __name__ == "__main__":
    main()
