"""
pipeline.py
Data cleaning pipeline — handles missing values, duplicates,
inconsistent formats, and out-of-range values before analysis.
"""

import pandas as pd
import numpy as np
import sqlite3
import logging
import os

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("reports/pipeline.log", mode="w"),
    ],
)
log = logging.getLogger(__name__)


# ── helpers ────────────────────────────────────────────────────────────────────

def marks_to_grade(marks):
    if pd.isna(marks):
        return "N/A"
    if marks >= 90: return "S"
    if marks >= 80: return "A"
    if marks >= 70: return "B"
    if marks >= 60: return "C"
    if marks >= 50: return "D"
    if marks >= 40: return "E"
    return "F"


def grade_to_points(grade):
    gp = {"S": 10, "A": 9, "B": 8, "C": 7, "D": 6, "E": 5, "F": 0, "N/A": np.nan}
    return gp.get(grade, np.nan)


# ── step 1 : load ──────────────────────────────────────────────────────────────

def load_raw(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    log.info("LOAD  raw rows=%d  cols=%s", len(df), list(df.columns))
    return df


# ── step 2 : remove duplicates ────────────────────────────────────────────────

def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df = df.drop_duplicates()
    removed = before - len(df)
    log.info("DEDUP removed=%d  remaining=%d", removed, len(df))
    return df


# ── step 3 : standardise formats ─────────────────────────────────────────────

def standardise_formats(df: pd.DataFrame) -> pd.DataFrame:
    # Department: uppercase and strip
    df["department"] = df["department"].str.strip().str.upper()

    # Grade: uppercase
    df["grade"] = df["grade"].str.strip().str.upper()

    # Subject: title-case
    df["subject"] = df["subject"].str.strip().str.title()

    # Student name: title-case
    df["student_name"] = df["student_name"].str.strip().str.title()

    log.info("FORMAT standardised dept/grade/subject/name columns")
    return df


# ── step 4 : handle out-of-range values ──────────────────────────────────────

def fix_out_of_range(df: pd.DataFrame) -> pd.DataFrame:
    mask_bad = (df["marks"] < 0) | (df["marks"] > 100)
    n_bad = mask_bad.sum()
    df.loc[mask_bad, "marks"] = np.nan          # treat as missing; handled next
    log.info("RANGE nulled %d out-of-range mark(s) (< 0 or > 100)", n_bad)

    mask_att = (df["attendance_pct"] < 0) | (df["attendance_pct"] > 100)
    n_att = mask_att.sum()
    df.loc[mask_att, "attendance_pct"] = np.nan
    log.info("RANGE nulled %d out-of-range attendance value(s)", n_att)

    return df


# ── step 5 : impute missing values ───────────────────────────────────────────

def impute_missing(df: pd.DataFrame) -> pd.DataFrame:
    # Impute marks with subject-semester median
    before = df["marks"].isna().sum()
    df["marks"] = df.groupby(["subject", "semester"])["marks"].transform(
        lambda s: s.fillna(s.median())
    )
    # Fallback: subject median
    df["marks"] = df.groupby("subject")["marks"].transform(
        lambda s: s.fillna(s.median())
    )
    after = df["marks"].isna().sum()
    log.info("IMPUTE marks: filled %d missing (remaining=%d)", before - after, after)

    # Impute attendance with dept median
    before_att = df["attendance_pct"].isna().sum()
    df["attendance_pct"] = df.groupby("department")["attendance_pct"].transform(
        lambda s: s.fillna(s.median())
    )
    after_att = df["attendance_pct"].isna().sum()
    log.info("IMPUTE attendance: filled %d missing (remaining=%d)", before_att - after_att, after_att)

    return df


# ── step 6 : re-derive grade & grade point ───────────────────────────────────

def derive_grade(df: pd.DataFrame) -> pd.DataFrame:
    df["grade"] = df["marks"].apply(marks_to_grade)
    df["grade_points"] = df["grade"].apply(grade_to_points)
    df["pass"] = (df["marks"] >= 40).astype(int)
    log.info("DERIVE grade, grade_points, pass columns updated")
    return df


# ── step 7 : save cleaned data ───────────────────────────────────────────────

def save_outputs(df: pd.DataFrame, csv_path: str, db_path: str):
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    df.to_csv(csv_path, index=False)
    log.info("SAVE  cleaned CSV → %s  (%d rows)", csv_path, len(df))

    conn = sqlite3.connect(db_path)
    df.to_sql("student_records", conn, if_exists="replace", index=False)

    conn.execute("""
        CREATE VIEW IF NOT EXISTS dept_summary AS
        SELECT department,
               COUNT(DISTINCT student_id)                          AS total_students,
               ROUND(AVG(marks), 2)                               AS avg_marks,
               ROUND(100.0 * SUM(pass) / COUNT(*), 2)             AS pass_rate_pct,
               ROUND(AVG(attendance_pct), 2)                      AS avg_attendance
        FROM student_records
        GROUP BY department
    """)

    conn.execute("""
        CREATE VIEW IF NOT EXISTS subject_summary AS
        SELECT subject,
               COUNT(*)                                            AS total_attempts,
               ROUND(AVG(marks), 2)                               AS avg_marks,
               ROUND(100.0 * SUM(pass) / COUNT(*), 2)             AS pass_rate_pct,
               MIN(marks)                                          AS min_marks,
               MAX(marks)                                          AS max_marks
        FROM student_records
        GROUP BY subject
    """)

    conn.execute("""
        CREATE VIEW IF NOT EXISTS grade_dist AS
        SELECT grade, COUNT(*) AS count
        FROM student_records
        GROUP BY grade
        ORDER BY CASE grade
            WHEN 'S' THEN 1 WHEN 'A' THEN 2 WHEN 'B' THEN 3
            WHEN 'C' THEN 4 WHEN 'D' THEN 5 WHEN 'E' THEN 6
            WHEN 'F' THEN 7 ELSE 8 END
    """)

    conn.commit()
    conn.close()
    log.info("SAVE  SQLite DB  → %s  (views: dept_summary, subject_summary, grade_dist)", db_path)


# ── main pipeline ─────────────────────────────────────────────────────────────

def run_pipeline(raw_path: str, clean_csv: str, db_path: str) -> pd.DataFrame:
    log.info("═══ Pipeline START ═══")
    df = load_raw(raw_path)
    df = remove_duplicates(df)
    df = standardise_formats(df)
    df = fix_out_of_range(df)
    df = impute_missing(df)
    df = derive_grade(df)
    save_outputs(df, clean_csv, db_path)
    log.info("═══ Pipeline END — clean rows=%d ═══", len(df))
    return df


if __name__ == "__main__":
    run_pipeline(
        raw_path="data/raw_student_records.csv",
        clean_csv="data/clean_student_records.csv",
        db_path="data/academic.db",
    )
