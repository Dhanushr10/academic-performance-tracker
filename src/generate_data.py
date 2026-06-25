"""
generate_data.py
Generates synthetic student academic records with intentional data quality issues
(missing values, duplicates, inconsistent formats) for pipeline demonstration.
"""

import pandas as pd
import numpy as np
import random
import sqlite3
import os

np.random.seed(42)
random.seed(42)

SUBJECTS = [
    "Mathematics", "Physics", "Chemistry", "English", "Computer Science",
    "Data Structures", "DBMS", "Operating Systems", "Machine Learning", "Statistics"
]

DEPARTMENTS = ["CSE", "ECE", "ME", "Civil", "EEE"]
SEMESTERS = [1, 2, 3, 4, 5, 6, 7, 8]

def generate_usn(dept, batch, idx):
    return f"1VV{batch}{dept}{str(idx).zfill(3)}"

def inject_data_issues(df):
    """Inject realistic data quality issues for cleaning demo."""
    n = len(df)

    # Missing marks (~5%)
    missing_idx = np.random.choice(df.index, size=int(n * 0.05), replace=False)
    df.loc[missing_idx, "marks"] = np.nan

    # Missing attendance (~3%)
    missing_att = np.random.choice(df.index, size=int(n * 0.03), replace=False)
    df.loc[missing_att, "attendance_pct"] = np.nan

    # Duplicate rows (~2%)
    dup_idx = np.random.choice(df.index, size=int(n * 0.02), replace=False)
    duplicates = df.loc[dup_idx].copy()
    df = pd.concat([df, duplicates], ignore_index=True)

    # Inconsistent department formats
    df.loc[np.random.choice(df.index, 50), "department"] = df.loc[
        np.random.choice(df.index, 50), "department"
    ].str.lower()

    # Out-of-range marks (errors)
    df.loc[np.random.choice(df.index, 10), "marks"] = np.random.choice([105, -5, 999], 10)

    # Inconsistent grade formats
    df.loc[np.random.choice(df.index, 30), "grade"] = df.loc[
        np.random.choice(df.index, 30), "grade"
    ].str.lower()

    return df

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

def generate_records():
    records = []
    student_id = 1

    for dept in DEPARTMENTS:
        n_students = random.randint(40, 60)
        for i in range(1, n_students + 1):
            usn = generate_usn(dept, "21", i)
            name = f"Student_{student_id:04d}"
            cgpa_base = np.random.normal(7.5, 1.2)
            cgpa_base = max(4.0, min(10.0, cgpa_base))

            for sem in random.sample(SEMESTERS, k=random.randint(4, 8)):
                for subj in random.sample(SUBJECTS, k=random.randint(5, 8)):
                    marks = np.random.normal(cgpa_base * 9.5, 10)
                    marks = max(0, min(100, marks))
                    marks = round(marks, 1)
                    attendance = min(100, max(50, np.random.normal(78, 12)))

                    records.append({
                        "student_id": student_id,
                        "usn": usn,
                        "student_name": name,
                        "department": dept,
                        "semester": sem,
                        "subject": subj,
                        "marks": marks,
                        "attendance_pct": round(attendance, 1),
                        "grade": marks_to_grade(marks),
                        "academic_year": f"202{(sem // 2)}",
                    })
            student_id += 1

    df = pd.DataFrame(records)
    df = inject_data_issues(df)
    return df


def save_to_sqlite(df_clean, db_path):
    conn = sqlite3.connect(db_path)
    df_clean.to_sql("student_records", conn, if_exists="replace", index=False)

    # Create summary views
    conn.execute("""
        CREATE VIEW IF NOT EXISTS dept_summary AS
        SELECT department,
               COUNT(DISTINCT student_id) as total_students,
               ROUND(AVG(marks), 2) as avg_marks,
               ROUND(100.0 * SUM(CASE WHEN marks >= 40 THEN 1 ELSE 0 END) / COUNT(*), 2) as pass_rate_pct,
               ROUND(AVG(attendance_pct), 2) as avg_attendance
        FROM student_records
        GROUP BY department
    """)

    conn.execute("""
        CREATE VIEW IF NOT EXISTS subject_summary AS
        SELECT subject,
               COUNT(*) as total_attempts,
               ROUND(AVG(marks), 2) as avg_marks,
               ROUND(100.0 * SUM(CASE WHEN marks >= 40 THEN 1 ELSE 0 END) / COUNT(*), 2) as pass_rate_pct,
               MIN(marks) as min_marks,
               MAX(marks) as max_marks
        FROM student_records
        GROUP BY subject
    """)

    conn.commit()
    conn.close()
    print(f"  Saved to SQLite: {db_path}")


if __name__ == "__main__":
    print("Generating synthetic student data...")
    df_raw = generate_records()
    os.makedirs("data", exist_ok=True)
    df_raw.to_csv("data/raw_student_records.csv", index=False)
    print(f"  Raw records: {len(df_raw)} rows saved to data/raw_student_records.csv")
    print(f"  Missing marks: {df_raw['marks'].isna().sum()}")
    print(f"  Duplicates: {df_raw.duplicated().sum()}")
