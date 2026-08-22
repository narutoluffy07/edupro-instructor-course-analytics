# EduPro Instructor Performance and Course Quality Evaluation: A Data-Driven Analytics Framework

## 1. Abstract

This paper presents a data analytics platform built to evaluate
instructor performance and course quality on EduPro, an online
education platform. Using transaction-level data covering 60
instructors, 60 courses, 3,000 users, and 10,000 transactions, we
construct a validated data pipeline, engineer fifteen analytical
metrics, and apply statistical methods to characterize the
relationships between instructor experience, rating, course quality,
and enrollment. We find a statistically significant, moderate-to-strong
positive association between years of experience and teacher rating
(Pearson r = 0.598, p < 0.001), while teacher rating shows negligible
association with enrollment volume, suggesting demand on this platform
is not primarily rating-driven. All findings are presented as
associations, not causal claims, consistent with the observational
nature of the data.

## 2. Introduction

Online education platforms depend on instructor quality and course
design to sustain learner satisfaction and growth. EduPro lacked a
structured framework for quantifying either. This project builds that
framework directly from the platform's own operational data rather than
external benchmarks or assumptions.

## 3. Background

EduPro operates a marketplace model: users enroll in courses that are
delivered by instructors drawn from a pool of 60 teachers across 12
expertise areas. Historical enrollment data offers a natural, if
imperfect, way to evaluate instructor and course performance
retrospectively.

## 4. Problem Statement

Without a consistent measurement framework, EduPro cannot systematically
identify its strongest instructors, its weakest course categories, or
where enrollment and quality are misaligned — limiting its ability to
act on training, marketing, or curriculum decisions.

## 5. Objectives

To build an auditable ingestion-to-insight pipeline; define every
derived metric transparently; quantify the association between
experience, rating, and enrollment; and surface actionable,
rule-based recommendations grounded only in observed data.

## 6. Dataset Description

Four sheets: Users (3,000 × 5), Teachers (60 × 7), Courses (60 × 8),
Transactions (10,000 × 7). Transactions is the sole fact table, linking
Users, Courses, and Teachers. No missing values, duplicate IDs, or
out-of-range ratings were found in the source file. Courses has no
TeacherID column; the Teacher–Course relationship is many-to-many and
exists only through Transactions (each course is linked to an average
of ~14.8 distinct teachers, and vice versa).

## 7. Data Preprocessing

ID columns were normalized to stripped strings for reliable joins;
`TransactionDate` was parsed to datetime; categorical text fields were
whitespace-trimmed. No rows were dropped, since Phase 1 validation found
zero missing values, duplicate IDs, or invalid values in the source
data — all cleaning steps are therefore defensive/normalizing rather
than corrective, and are logged in full (see `utils/preprocessing.py`
`CleaningLog`).

## 8. Data Integration

The master analytical dataset joins Transactions to Users, Courses, and
Teachers on their respective foreign keys. The join was validated to
produce exactly 10,000 rows (matching Transactions), confirming no
fan-out duplication. Instructor-, course-, category-, expertise-, and
teacher-course-level datasets were then aggregated from this master
table.

## 9. Feature Engineering

Fifteen metrics were engineered, including a percentile-blended
Instructor Performance Score, a coefficient-of-variation-based Rating
Consistency Index (suppressed as `NaN` below 5 associated courses to
avoid misleading low-sample statistics), and quartile-derived
Instructor Rating Tiers and Experience Groups. Full mathematical
definitions are documented in `utils/feature_engineering.py` and the
README.

## 10. Exploratory Data Analysis

Teacher ratings range 1.05–4.97 (mean 3.13); course ratings range
1.13–4.94 (mean 3.10). Years of experience ranges 1–24 (mean 6.28).
Enrollment per instructor is heavily right-skewed, driven by two
statistical outlier instructors with ~50x the median transaction
volume.

## 11. Statistical Methodology

Pearson and Spearman correlations were computed with significance
testing; simple OLS regression provided descriptive trend lines only.
All tests enforced minimum sample sizes and reported "insufficient
data" rather than computing misleading statistics on small groups.

## 12. Instructor Performance Analysis

A 2×2 performance quadrant (median-split on rating and enrollment)
classified instructors into Star Teachers, Hidden Gems, Popular but
Risky, and Improvement Needed groups, each mapped to a specific
recommended action.

## 13. Course Quality Analysis

Course Quality Score blends course rating (70%) and the average rating
of instructors who delivered it (30%). Category and level comparisons
revealed measurable, though not extreme, variation in average ratings
across categories and course levels.

## 14. Experience Analysis

Years of experience showed a statistically significant positive
association with teacher rating (r = 0.598, p < 0.001), explaining
about 36% of rating variance in a simple linear fit — a moderate,
not deterministic, relationship.

## 15. Expertise Analysis

Expertise-level performance scores varied across the 12 domains;
expertise areas below the median score were flagged as candidates for
recruitment or upskilling focus, without attributing the gap to any
single cause.

## 16. Enrollment Analysis

Total transactions (10,000) and unique transacting users (3,000) are
reported separately since they answer different questions (enrollment
volume vs. reach). No repeat (user, course) enrollments were found in
this dataset.

## 17. Results

The platform surfaces, per instructor and course, all fifteen
engineered metrics alongside tier/group classifications, quadrant
placement, and a rule-based recommendation, fully reproducible from the
source workbook via the automated pipeline.

## 18. Business Insights

Instructor quality is meaningfully associated with experience but only
weakly with enrollment volume — suggesting other factors (marketing
placement, pricing, category demand) drive enrollment on this platform
more than instructor rating alone.

## 19. Recommendations

Prioritize training/review for "Popular but Risky" instructors given
their outsized reach; investigate marketing/visibility gaps for "Hidden
Gem" instructors; treat "Star Teachers" as internal best-practice
sources; and audit the two statistically anomalous high-transaction-
volume instructors before using raw enrollment figures in incentive
decisions.

## 20. Limitations

Sixty instructors and sixty courses is a small sample for both
statistical inference and machine learning; ML results in this
platform are explicitly exploratory, not predictive. The dataset covers
a single year and cannot speak to longer-term trends. Course-teacher
attribution is transaction-level only, so "instructor's course quality"
is necessarily an aggregate across many courses rather than a single
owned course.

## 21. Future Scope

Multi-year data would enable trend analysis and more robust ML;
richer course metadata (syllabus, format, cohort size) could isolate
instructor effect from content effect; and A/B-style natural
experiments (e.g., instructor reassignment) could move beyond
association toward causal estimates.

## 22. Conclusion

This platform delivers a transparent, reproducible, and auditable
framework for evaluating EduPro instructor performance and course
quality directly from operational data, replacing ad-hoc rating review
with a structured, statistically grounded, and actionable system.
