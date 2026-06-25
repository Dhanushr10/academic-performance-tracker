"""
main.py
Entry point — runs the full Academic Performance Tracker pipeline:
  1. Generate synthetic raw data
  2. Clean & load into SQLite
  3. Analyse & produce charts + Excel report
"""

import os
import sys

# make sure src/ is on path when running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from generate_data import generate_records
from pipeline import run_pipeline
from analyse import (
    chart_grade_dist, chart_dept_avg, chart_dept_pass_rate,
    chart_subject_performance, chart_semester_trend,
    chart_attendance_vs_pass, chart_marks_histogram,
    chart_top_students, chart_dept_attendance,
    generate_excel_report,
)

RAW_CSV   = "data/raw_student_records.csv"
CLEAN_CSV = "data/clean_student_records.csv"
DB_PATH   = "data/academic.db"


def main():
    print("=" * 55)
    print("  Academic Performance Tracker")
    print("=" * 55)

    # ── Step 1 : generate synthetic raw data ──────────────────
    print("\n[1/3] Generating raw data …")
    os.makedirs("data", exist_ok=True)
    os.makedirs("reports", exist_ok=True)
    df_raw = generate_records()
    df_raw.to_csv(RAW_CSV, index=False)
    print(f"      → {len(df_raw)} raw rows saved to {RAW_CSV}")
    print(f"      → Missing marks : {df_raw['marks'].isna().sum()}")
    print(f"      → Duplicates    : {df_raw.duplicated().sum()}")

    # ── Step 2 : clean + load ─────────────────────────────────
    print("\n[2/3] Running cleaning pipeline …")
    df_clean = run_pipeline(RAW_CSV, CLEAN_CSV, DB_PATH)
    print(f"      → Clean rows : {len(df_clean)}")

    # ── Step 3 : analyse + visualise ─────────────────────────
    print("\n[3/3] Generating charts and report …")
    chart_grade_dist()
    chart_dept_avg()
    chart_dept_pass_rate()
    chart_subject_performance()
    chart_semester_trend()
    chart_attendance_vs_pass()
    chart_marks_histogram()
    chart_top_students()
    chart_dept_attendance()
    generate_excel_report()

    print("\n" + "=" * 55)
    print("  Pipeline complete!")
    print("  charts/   → 9 PNG visualisations")
    print("  reports/  → academic_performance_report.xlsx")
    print("             pipeline.log")
    print("  data/     → raw CSV, clean CSV, SQLite DB")
    print("=" * 55)


if __name__ == "__main__":
    main()
