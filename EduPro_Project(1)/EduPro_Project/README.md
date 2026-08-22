# EduPro Instructor Performance & Course Quality Intelligence

A production-quality data analytics platform for analyzing instructor
performance and course quality on the EduPro online education platform,
built on Python, Pandas, SQLite, and Streamlit.

## 1. Project Overview

EduPro needed a structured, data-driven way to evaluate instructor
effectiveness and course quality instead of relying on ad-hoc rating
lookups. This platform ingests the platform's raw operational data
(Users, Teachers, Courses, Transactions), validates and cleans it,
engineers a set of analytical metrics, and exposes everything through
an interactive Streamlit dashboard plus downloadable reports.

## 2. Business Problem

Instructor quality and course design drive learner satisfaction,
ratings, repeat engagement, and enrollment — but EduPro had no
consistent framework for measuring or acting on this. This platform
answers, from real transaction-level data:

- Which instructors consistently deliver high-quality courses?
- Does experience associate with higher ratings?
- Which expertise areas / categories / levels perform best?
- Do highly rated instructors draw more enrollment?
- Where are the biggest quality gaps, and what should EduPro do about them?

## 3. Objectives

1. Build a validated, auditable data pipeline from the raw Excel workbook.
2. Define every derived metric mathematically and transparently.
3. Surface instructor and course performance through leaderboards, quadrant
   analysis, and drill-downs.
4. Distinguish statistical association from causation throughout.
5. Provide exportable CSV/Excel/PDF reports and a rule-based recommendation engine.

## 4. Dataset Description

Source: `data/edupro.xlsx` (4 sheets, verified against the actual file):

| Sheet | Rows | Columns |
|---|---|---|
| Users | 3,000 | UserID, UserName, Age, Gender, Email |
| Teachers | 60 | TeacherID, TeacherName, Age, Gender, Expertise, YearsOfExperience, TeacherRating |
| Courses | 60 | CourseID, CourseName, CourseCategory, CourseType, CourseLevel, CoursePrice, CourseDuration, CourseRating |
| Transactions | 10,000 | TransactionID, UserID, CourseID, TransactionDate, Amount, PaymentMethod, TeacherID |

**Important structural fact (verified, not assumed):** Courses has no
`TeacherID` column. The Teacher↔Course relationship is **many-to-many**
and exists only through Transactions — every course was delivered by
many different teachers over time, and every teacher taught many
different courses. All "instructor's course quality" metrics in this
platform are therefore defined as *the distribution of ratings across
every course an instructor has a transaction against*, not a single
"owned" course.

Two teachers (`TC00042`, `TC00040`) show transaction volumes (~3,000
each) far above the rest of the population (median ~57) — flagged, not
silently corrected, on the Data Quality page.

## 5. Architecture

```
EduPro_Project/
├── app.py                     # Entry point + Executive Overview
├── config.py                  # Paths, schema, data-driven thresholds
├── requirements.txt
├── data/edupro.xlsx
├── database/edupro.db         # Generated on first run
├── pages/                     # 2-10: Streamlit multipage app
├── utils/                     # Ingestion, cleaning, features, stats, DB, viz, reports, ML
├── tests/                     # pytest suite
└── assets/css/style.css       # Custom theme
```

**Note on `pages/1_Overview.py`:** the Executive Overview is implemented
directly in `app.py` (Streamlit's default landing page), rather than as
a separate numbered page, since Streamlit already places `app.py` first
in the sidebar navigation — an extra `1_Overview.py` would just duplicate
the same content under a second, redundant sidebar entry.

## 6. Technology Stack

Python 3.10+, Pandas, NumPy, SciPy, Statsmodels, scikit-learn, Streamlit,
Plotly, SQLite3, ReportLab (PDF), XlsxWriter (Excel), pytest.

## 7. Installation

```bash
cd EduPro_Project
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 8. How to Run

```bash
streamlit run app.py
```

Open the URL Streamlit prints (default `http://localhost:8501`). Use the
sidebar to navigate between the 9 additional pages. The full pipeline
(ingest → clean → integrate → engineer features → persist to SQLite)
runs once on first load and is cached for the session.

## 9. Dashboard Pages

1. **Executive Overview** (`app.py`) — KPIs, top instructors/courses, key insights
2. **Instructor Performance** — leaderboard, distributions, quadrant analysis, drill-down
3. **Course Quality** — leaderboard, category/level/price/duration analysis, drill-down
4. **Experience Analysis** — correlation, regression, experience groups, diminishing returns
5. **Expertise Analysis** — leaderboard, heatmap, consistency, gap analysis
6. **Enrollment Analytics** — volume, trends, rating vs enrollment
7. **Statistical Analysis** — correlation matrix, distributions, outliers, CIs, optional ML
8. **KPI Dashboard** — full KPI card set
9. **Reports** — CSV / Excel / PDF export
10. **Data Quality** — validation status, cleaning log, referential integrity, outlier flags

## 10. Analytical Methodology

All metrics are computed from the actual workbook — nothing is fabricated
or assumed. Correlation is never presented as causation; every
correlation/regression result states significance, strength, and an
explicit "association, not causation" caveat.

### KPI & Metric Definitions

| Metric | Definition |
|---|---|
| Enrollment Count | Count of transactions for the instructor/course |
| Enrollment Share | Instructor's enrollment count ÷ total enrollments × 100 |
| Rating Consistency Index | `1 − CoV(course ratings)`, CoV = std/mean; `NaN` if fewer than 5 associated courses |
| Experience Impact Score | Mean of percentile-rank(experience) and percentile-rank(rating) × 100 |
| Enrollment Influence Ratio | Instructor's enrollment share ÷ mean share within their expertise group |
| Instructor Performance Score | `100 × (0.5·pct(rating) + 0.3·pct(consistency) + 0.2·pct(experience))` |
| Course Quality Score | `100 × (0.7·pct(course rating) + 0.3·pct(avg teacher rating))` |
| Expertise / Category Performance Score | `100 ×` blended percentile of avg teacher & course rating |
| Teacher-Course Rating Gap | `TeacherRating − AvgCourseRating` |
| Instructor Rating Tier | High-rated ≥ Q3 (3.83) · Low-rated ≤ Q1 (2.49) · else Mid-rated (quartiles from this dataset) |
| Experience Group | Beginner 0–3 yrs · Mid Career 4–6 · Experienced 7–8 · Highly Experienced 9+ (quartile-based) |

### Statistical Methodology

Pearson (linear) and Spearman (monotonic, robust) correlation are both
reported; simple OLS regression is used only for descriptive trend
lines, never for out-of-sample prediction claims. Confidence intervals
use the t-distribution (appropriate for small samples). Outliers are
flagged via the IQR method. All tests require a minimum sample size
before running, and report "insufficient data" rather than a misleading
number when that minimum isn't met.

### Machine Learning (Optional)

With only 60 teachers/courses, ML is used strictly as an exploratory,
clearly-labeled add-on (5-fold cross-validated linear regression for
course-rating estimation; K-Means for instructor segmentation) — not a
validated predictive system. See `utils/ml_analysis.py`.

## 11. Database Structure

SQLite (`database/edupro.db`): `users` (no email — PII excluded),
`teachers`, `courses`, `transactions`, `instructor_metrics`,
`course_metrics`, `analytics_results`, `data_quality_logs`. Indexes on
all transaction foreign keys and category/expertise columns. All queries
are parameterized (see `utils/database.query`).

## 12. Testing

```bash
python3 -m pytest tests/ -v
```

22 tests across data loading, validation, cleaning, feature engineering,
KPI calculations, quadrant logic, and database persistence — all passing
against the real dataset.

**Manual testing:** run the app, exercise every sidebar filter
combination (including ones that return zero rows — confirm the
empty-state message appears instead of a crash), open every instructor/
course drill-down, and generate each report type from the Reports page.

## 13. Troubleshooting

- **"Workbook is missing required sheet/column"** — the uploaded file's
  structure doesn't match `config.py`'s `REQUIRED_SHEETS`/`REQUIRED_COLUMNS`; verify the sheet/column names exactly.
- **Empty charts** — check the active sidebar filters; an empty-state
  message should appear instead of an error.
- **Stale data after replacing `data/edupro.xlsx`** — clear Streamlit's
  cache (`⋮ menu → Clear cache`) or restart the app, since `load_pipeline()`
  is cached for the session.

## 14. Deployment

For Streamlit Community Cloud: push this repo, point it at `app.py`,
and ensure `requirements.txt` is present at the repo root. For a private
server: `streamlit run app.py --server.port 8501 --server.headless true`
behind a reverse proxy (e.g. nginx) with HTTPS termination.

## 15. Data Science & Privacy Rules Followed

No fabricated results or invented values. Every metric traces to the
actual workbook. Correlation vs. causation is stated explicitly
throughout. `Email` is never persisted to SQLite or displayed in the UI.
`UserName` is not used beyond what's structurally necessary. Gender is
used only in aggregate, descriptive comparisons — never for individual
ranking or discriminatory conclusions.

## 16. Refreshing With a New Dataset

If `data/edupro.xlsx` is ever replaced with a new export, do **not**
assume the hardcoded quartile thresholds in `config.py` (rating tiers,
experience groups, course quality tiers) still fit the new
distribution — they were derived from this specific snapshot. Run:

```bash
python3 -c "
from utils.data_loader import load_and_validate
from utils.feature_engineering import recompute_thresholds
sheets, _ = load_and_validate('data/edupro.xlsx')
print(recompute_thresholds(sheets['Teachers'], sheets['Courses']))
"
```

and update `config.py`'s `RATING_TIER_THRESHOLDS`,
`EXPERIENCE_GROUP_THRESHOLDS`, and `COURSE_RATING_TIER_THRESHOLDS` with
the printed values. Then clear Streamlit's cache (`⋮ menu → Clear cache`
or restart the app) so `load_pipeline()` re-runs against the new file.
