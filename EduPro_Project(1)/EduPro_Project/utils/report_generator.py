"""
utils/report_generator.py
----------------------------
Generates downloadable CSV, Excel, and PDF reports. The PDF report
follows the structure requested: executive summary, KPIs, top
instructors, course quality, experience, expertise, enrollment,
findings, recommendations.
"""

from __future__ import annotations

import io
from datetime import datetime

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
)

from utils.recommendations import platform_level_recommendations
from utils.logger import get_logger

logger = get_logger(__name__)


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def dataframes_to_excel_bytes(sheets: dict[str, pd.DataFrame]) -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        for name, df in sheets.items():
            safe_name = name[:31]  # Excel sheet name limit
            df.to_excel(writer, sheet_name=safe_name, index=False)
    return buffer.getvalue()


def _df_to_table(df: pd.DataFrame, max_rows: int = 10) -> Table:
    display = df.head(max_rows)
    data = [list(display.columns)] + display.astype(str).values.tolist()
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f8fb")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return table


def generate_pdf_report(kpis: dict, instructor_df: pd.DataFrame, course_df: pd.DataFrame,
                         category_df: pd.DataFrame, expertise_df: pd.DataFrame) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                             topMargin=0.6 * inch, bottomMargin=0.6 * inch)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], textColor=colors.HexColor("#1e3a5f"))
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=colors.HexColor("#2c5f8a"))
    body = styles["BodyText"]

    story = []
    story.append(Paragraph("EduPro Instructor Performance & Course Quality Report", title_style))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", body))
    story.append(Spacer(1, 0.25 * inch))

    story.append(Paragraph("Executive Summary", h2))
    story.append(Paragraph(
        f"This report analyzes {kpis['total_instructors']} instructors, {kpis['total_courses']} courses, "
        f"and {kpis['total_transactions']:,} transactions on the EduPro platform. The average teacher "
        f"rating is {kpis['avg_teacher_rating']:.2f}/5 and the average course rating is "
        f"{kpis['avg_course_rating']:.2f}/5. All relationships discussed below reflect statistical "
        f"associations observed in the data, not proven causal effects.", body
    ))
    story.append(Spacer(1, 0.2 * inch))

    story.append(Paragraph("Key Performance Indicators", h2))
    kpi_table_data = [["Metric", "Value"]] + [[k.replace("_", " ").title(), str(v)] for k, v in kpis.items()]
    kpi_table = Table(kpi_table_data, colWidths=[3.2 * inch, 2.5 * inch])
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    story.append(kpi_table)
    story.append(PageBreak())

    story.append(Paragraph("Top Instructors (by Performance Score)", h2))
    top_instr = instructor_df.sort_values("InstructorPerformanceScore", ascending=False)[
        ["TeacherName", "Expertise", "TeacherRating", "InstructorPerformanceScore"]
    ]
    story.append(_df_to_table(top_instr))
    story.append(Spacer(1, 0.2 * inch))

    story.append(Paragraph("Course Quality Leaders", h2))
    top_courses = course_df.sort_values("CourseQualityScore", ascending=False)[
        ["CourseName", "CourseCategory", "CourseRating", "CourseQualityScore"]
    ]
    story.append(_df_to_table(top_courses))
    story.append(PageBreak())

    story.append(Paragraph("Category Performance", h2))
    story.append(_df_to_table(category_df.sort_values("CategoryPerformanceScore", ascending=False)))
    story.append(Spacer(1, 0.2 * inch))

    story.append(Paragraph("Expertise Performance", h2))
    story.append(_df_to_table(expertise_df.sort_values("ExpertisePerformanceScore", ascending=False)))
    story.append(PageBreak())

    story.append(Paragraph("Major Findings & Recommendations", h2))
    notes = platform_level_recommendations(instructor_df, category_df, expertise_df)
    for note in notes:
        story.append(Paragraph(f"• {note}", body))
        story.append(Spacer(1, 0.08 * inch))

    doc.build(story)
    return buffer.getvalue()
