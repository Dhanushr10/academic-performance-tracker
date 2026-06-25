# Academic Performance Tracker — Data Analytics Dashboard

> **Tech Stack:** Python · SQL (SQLite) · MS Excel · Data Visualization (Matplotlib)

A complete end-to-end data pipeline that ingests raw student academic records, cleans them, loads them into a relational database, and generates charts + an Excel summary report.

---

## Features

| Layer | What it does |
|---|---|
| **Data Generation** | Creates realistic synthetic student records (5 depts, 8 semesters, 10 subjects) with intentional data quality issues |
| **Data Cleaning** | Removes duplicates, standardises formats, fixes out-of-range values, imputes missing data |
| **SQL Analysis** | 10 parameterised queries covering grade distribution, pass rates, outliers, and trends |
| **Visualisations** | 9 publication-ready PNG charts |
| **Excel Report** | Multi-sheet workbook with formatted tables and auto-filter |

---

## Project Structure

```
academic-performance-tracker/
├── main.py                        # Entry point — runs the full pipeline
├── requirements.txt
├── src/
│   ├── generate_data.py           # Synthetic data generator
│   ├── pipeline.py                # Cleaning & SQLite loading pipeline
│   └── analyse.py                 # SQL queries + chart generation
├── sql/
│   └── analysis_queries.sql       # All 10 SQL queries (standalone reference)
├── data/                          # Created at runtime
│   ├── raw_student_records.csv
│   ├── clean_student_records.csv
│   └── academic.db                # SQLite database with views
├── charts/                        # Created at runtime — 9 PNG charts
└── reports/                       # Created at runtime
    ├── academic_performance_report.xlsx
    └── pipeline.log
```

---

## Quick Start

```bash
# 1. Clone
git clone https://github.com/dhanushr10/academic-performance-tracker.git
cd academic-performance-tracker

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the full pipeline
python main.py
```

---

## Data Cleaning Steps

The pipeline (`src/pipeline.py`) handles common real-world data quality issues in order:

1. **Remove Duplicates** — `drop_duplicates()` on the raw DataFrame
2. **Standardise Formats** — uppercase departments & grades, title-case names
3. **Fix Out-of-Range Values** — marks outside `[0, 100]` are nulled before imputation
4. **Impute Missing Marks** — subject-semester median → subject median fallback
5. **Impute Missing Attendance** — department median
6. **Re-derive Grades** — grade and grade points recalculated from cleaned marks

All steps are logged to `reports/pipeline.log`.

---

## SQL Queries (analysis_queries.sql)

| # | Query |
|---|---|
| 1 | Overall statistics |
| 2 | Department-wise summary |
| 3 | Subject-wise summary |
| 4 | Grade distribution |
| 5 | Top 10 students by average marks |
| 6 | Bottom 10 at-risk students |
| 7 | Semester-wise performance trend |
| 8 | Outlier detection (z-score > 2) |
| 9 | Attendance band vs pass rate |
| 10 | Hardest subjects (lowest pass rate) |

---

## Charts Generated

| File | Description |
|---|---|
| `01_grade_distribution.png` | Bar chart of grade counts (S → F) |
| `02_dept_avg_marks.png` | Horizontal bar — department average marks |
| `03_dept_pass_rate.png` | Department pass rates |
| `04_subject_performance_scatter.png` | Scatter: avg marks vs pass rate per subject |
| `05_semester_trend.png` | Dual-axis line: avg marks & pass rate by semester |
| `06_attendance_vs_performance.png` | Grouped bar: attendance bands vs marks & pass rate |
| `07_marks_distribution.png` | Histogram with mean/median lines |
| `08_top_students.png` | Top 10 students by average marks |
| `09_dept_attendance.png` | Average attendance by department |

---

## Excel Report Sheets

- **Overview** — single-row KPI summary
- **Dept Summary** — per-department stats
- **Subject Perf** — subject-wise pass rates
- **Grade Dist** — grade counts
- **Top Students** — top 20 performers
- **At-Risk** — students with avg marks < 50
- **Semester Trend** — semester-wise progression

---

## Grade Scale

| Grade | Marks Range | Grade Points |
|---|---|---|
| S | 90 – 100 | 10 |
| A | 80 – 89 | 9 |
| B | 70 – 79 | 8 |
| C | 60 – 69 | 7 |
| D | 50 – 59 | 6 |
| E | 40 – 49 | 5 |
| F | < 40 | 0 |

---

## Author

**Dhanush R**  
B.E. Computer Science Engineering, VVCE Mysuru (2026)  
[LinkedIn](www.linkedin.com/in/dhanush-r-dhanu) · [Portfolio](https://dhanushr10.github.io)
