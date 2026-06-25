"""
analyse.py
Runs all SQL queries against the cleaned SQLite DB and generates
charts + an Excel summary report.
"""

import os
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

DB_PATH    = "data/academic.db"
CHARTS_DIR = "charts"
REPORTS_DIR = "reports"

os.makedirs(CHARTS_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

PALETTE = {
    "blue":   "#2E86AB",
    "green":  "#27AE60",
    "orange": "#E67E22",
    "red":    "#E74C3C",
    "purple": "#8E44AD",
    "teal":   "#1ABC9C",
    "gray":   "#7F8C8D",
}

GRADE_COLORS = {
    "S": "#1ABC9C", "A": "#27AE60", "B": "#2ECC71",
    "C": "#F1C40F", "D": "#E67E22", "E": "#E74C3C", "F": "#C0392B",
}


def query(sql: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(sql, conn)
    conn.close()
    return df


# ── Chart helpers ─────────────────────────────────────────────────────────────

def save(fig, name: str):
    path = os.path.join(CHARTS_DIR, name)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  ✓ {path}")


def styled_fig(w=10, h=5):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_facecolor("#FAFAFA")
    fig.patch.set_facecolor("white")
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


# ── 1. Grade Distribution (bar) ───────────────────────────────────────────────

def chart_grade_dist():
    df = query("SELECT * FROM grade_dist")
    colors = [GRADE_COLORS.get(g, PALETTE["gray"]) for g in df["grade"]]

    fig, ax = styled_fig(9, 5)
    bars = ax.bar(df["grade"], df["count"], color=colors, width=0.6, zorder=3)
    ax.bar_label(bars, fmt="%d", padding=4, fontsize=10, fontweight="bold")
    ax.set_title("Grade Distribution", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Grade", fontsize=11)
    ax.set_ylabel("Number of Records", fontsize=11)
    ax.yaxis.grid(True, linestyle="--", alpha=0.5, zorder=0)
    ax.set_axisbelow(True)
    save(fig, "01_grade_distribution.png")


# ── 2. Department-wise Average Marks (horizontal bar) ────────────────────────

def chart_dept_avg():
    df = query("SELECT * FROM dept_summary WHERE department IS NOT NULL ORDER BY avg_marks ASC")
    df = df.dropna(subset=["department"])
    df["department"] = df["department"].astype(str)
    colors = [PALETTE["blue"] if m >= 70 else PALETTE["orange"] for m in df["avg_marks"]]

    fig, ax = styled_fig(10, 5)
    bars = ax.barh(df["department"], df["avg_marks"], color=colors, height=0.5, zorder=3)
    ax.bar_label(bars, fmt="%.1f", padding=5, fontsize=10, fontweight="bold")
    ax.axvline(x=40, color=PALETTE["red"], linestyle="--", linewidth=1.5, label="Pass Mark (40)")
    ax.set_title("Department-wise Average Marks", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Average Marks", fontsize=11)
    ax.set_xlim(0, 105)
    ax.xaxis.grid(True, linestyle="--", alpha=0.5, zorder=0)
    ax.legend(fontsize=10)
    save(fig, "02_dept_avg_marks.png")


# ── 3. Department Pass Rate ───────────────────────────────────────────────────

def chart_dept_pass_rate():
    df = query("SELECT * FROM dept_summary ORDER BY pass_rate_pct DESC")
    df["department"] = df["department"].astype(str)
    df = df.dropna(subset=["department"])
    df = df[df["department"] != "nan"]

    fig, ax = styled_fig(10, 5)
    bars = ax.bar(df["department"], df["pass_rate_pct"],
                  color=PALETTE["green"], width=0.5, zorder=3)
    ax.bar_label(bars, fmt="%.1f%%", padding=4, fontsize=10, fontweight="bold")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_ylim(0, 110)
    ax.set_title("Department-wise Pass Rate", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Department", fontsize=11)
    ax.set_ylabel("Pass Rate (%)", fontsize=11)
    ax.yaxis.grid(True, linestyle="--", alpha=0.5, zorder=0)
    save(fig, "03_dept_pass_rate.png")


# ── 4. Subject-wise Performance (scatter) ────────────────────────────────────

def chart_subject_performance():
    df = query("SELECT * FROM subject_summary")

    fig, ax = styled_fig(11, 6)
    scatter = ax.scatter(
        df["avg_marks"], df["pass_rate_pct"],
        c=df["total_attempts"], cmap="viridis",
        s=120, zorder=4, edgecolors="white", linewidths=0.6,
    )
    plt.colorbar(scatter, ax=ax, label="Total Attempts")
    for _, row in df.iterrows():
        ax.annotate(row["subject"], (row["avg_marks"], row["pass_rate_pct"]),
                    textcoords="offset points", xytext=(6, 4), fontsize=8, alpha=0.9)
    ax.axvline(x=40, color=PALETTE["red"], linestyle="--", linewidth=1.2, alpha=0.7, label="Pass Mark")
    ax.axhline(y=75, color=PALETTE["orange"], linestyle="--", linewidth=1.2, alpha=0.7, label="75% Pass Target")
    ax.set_title("Subject Performance: Avg Marks vs Pass Rate", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Average Marks", fontsize=11)
    ax.set_ylabel("Pass Rate (%)", fontsize=11)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.legend(fontsize=9)
    ax.grid(True, linestyle="--", alpha=0.35)
    save(fig, "04_subject_performance_scatter.png")


# ── 5. Semester-wise Trend (line) ────────────────────────────────────────────

def chart_semester_trend():
    df = query("""
        SELECT semester,
               ROUND(AVG(marks), 2)                         AS avg_marks,
               ROUND(100.0 * SUM(pass) / COUNT(*), 2)        AS pass_rate_pct
        FROM student_records
        GROUP BY semester
        ORDER BY semester
    """)

    fig, ax1 = styled_fig(10, 5)
    ax2 = ax1.twinx()

    ax1.plot(df["semester"], df["avg_marks"], color=PALETTE["blue"],
             marker="o", linewidth=2.5, markersize=7, label="Avg Marks")
    ax2.plot(df["semester"], df["pass_rate_pct"], color=PALETTE["green"],
             marker="s", linewidth=2.5, markersize=7, linestyle="--", label="Pass Rate %")

    ax1.set_xlabel("Semester", fontsize=11)
    ax1.set_ylabel("Average Marks", color=PALETTE["blue"], fontsize=11)
    ax2.set_ylabel("Pass Rate (%)", color=PALETTE["green"], fontsize=11)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax1.set_xticks(df["semester"])
    ax1.set_title("Semester-wise Performance Trend", fontsize=14, fontweight="bold", pad=15)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, fontsize=10, loc="lower right")
    ax1.grid(True, linestyle="--", alpha=0.4)
    save(fig, "05_semester_trend.png")


# ── 6. Attendance vs Pass Rate (grouped bar) ─────────────────────────────────

def chart_attendance_vs_pass():
    df = query("""
        SELECT
            CASE
                WHEN attendance_pct < 60 THEN '1.<60%'
                WHEN attendance_pct < 70 THEN '2.60-70%'
                WHEN attendance_pct < 80 THEN '3.70-80%'
                WHEN attendance_pct < 90 THEN '4.80-90%'
                ELSE '5.≥90%'
            END AS band,
            ROUND(AVG(marks), 2) AS avg_marks,
            ROUND(100.0 * SUM(pass) / COUNT(*), 2) AS pass_rate_pct
        FROM student_records
        GROUP BY band ORDER BY band
    """)
    df["band"] = df["band"].str[2:]   # strip sort prefix

    x = np.arange(len(df))
    w = 0.38

    fig, ax = styled_fig(11, 5)
    b1 = ax.bar(x - w/2, df["avg_marks"], w, color=PALETTE["blue"],  label="Avg Marks", zorder=3)
    b2 = ax.bar(x + w/2, df["pass_rate_pct"], w, color=PALETTE["green"], label="Pass Rate %", zorder=3)
    ax.bar_label(b1, fmt="%.1f", padding=3, fontsize=9)
    ax.bar_label(b2, fmt="%.1f%%", padding=3, fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels(df["band"], fontsize=10)
    ax.set_xlabel("Attendance Band", fontsize=11)
    ax.set_title("Attendance vs Academic Performance", fontsize=14, fontweight="bold", pad=15)
    ax.yaxis.grid(True, linestyle="--", alpha=0.4, zorder=0)
    ax.legend(fontsize=10)
    save(fig, "06_attendance_vs_performance.png")


# ── 7. Marks Distribution (histogram) ────────────────────────────────────────

def chart_marks_histogram():
    df = query("SELECT marks FROM student_records")

    fig, ax = styled_fig(10, 5)
    n, bins, patches = ax.hist(df["marks"], bins=25, color=PALETTE["blue"],
                               edgecolor="white", linewidth=0.6, zorder=3)
    # colour bins by grade
    grade_thresholds = [0, 40, 50, 60, 70, 80, 90, 100]
    grade_cols = [PALETTE["red"], PALETTE["orange"], "#F1C40F",
                  "#A8D8A8", PALETTE["green"], PALETTE["teal"], PALETTE["blue"]]
    for patch, left_edge in zip(patches, bins[:-1]):
        for i, t in enumerate(grade_thresholds[:-1]):
            if t <= left_edge < grade_thresholds[i + 1]:
                patch.set_facecolor(grade_cols[i])
                break

    ax.axvline(x=df["marks"].mean(), color=PALETTE["purple"], linewidth=2,
               linestyle="--", label=f"Mean: {df['marks'].mean():.1f}")
    ax.axvline(x=df["marks"].median(), color=PALETTE["orange"], linewidth=2,
               linestyle=":", label=f"Median: {df['marks'].median():.1f}")
    ax.axvline(x=40, color=PALETTE["red"], linewidth=1.5, linestyle="-", label="Pass Mark (40)", alpha=0.8)
    ax.set_title("Marks Distribution", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Marks", fontsize=11)
    ax.set_ylabel("Frequency", fontsize=11)
    ax.legend(fontsize=10)
    ax.yaxis.grid(True, linestyle="--", alpha=0.4, zorder=0)
    save(fig, "07_marks_distribution.png")


# ── 8. Top-10 Students ────────────────────────────────────────────────────────

def chart_top_students():
    df = query("""
        SELECT student_name, department, ROUND(AVG(marks), 2) AS avg_marks
        FROM student_records
        GROUP BY student_id
        ORDER BY avg_marks DESC LIMIT 10
    """)
    labels = [f"{r['student_name']}\n({r['department']})" for _, r in df.iterrows()]

    fig, ax = styled_fig(12, 5)
    bars = ax.barh(labels[::-1], df["avg_marks"][::-1], color=PALETTE["teal"], height=0.55, zorder=3)
    ax.bar_label(bars, fmt="%.1f", padding=4, fontsize=10, fontweight="bold")
    ax.set_title("Top 10 Students by Average Marks", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Average Marks", fontsize=11)
    ax.set_xlim(0, 105)
    ax.xaxis.grid(True, linestyle="--", alpha=0.4, zorder=0)
    save(fig, "08_top_students.png")


# ── 9. Department Attendance ──────────────────────────────────────────────────

def chart_dept_attendance():
    df = query("SELECT department, avg_attendance FROM dept_summary ORDER BY avg_attendance DESC")
    df["department"] = df["department"].astype(str)
    df = df.dropna(subset=["department"])
    df = df[df["department"] != "nan"]

    fig, ax = styled_fig(9, 5)
    colors = [PALETTE["green"] if a >= 75 else PALETTE["orange"] for a in df["avg_attendance"]]
    bars = ax.bar(df["department"], df["avg_attendance"], color=colors, width=0.5, zorder=3)
    ax.bar_label(bars, fmt="%.1f%%", padding=4, fontsize=10, fontweight="bold")
    ax.axhline(y=75, color=PALETTE["red"], linestyle="--", linewidth=1.5, label="75% Attendance Norm")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_ylim(0, 110)
    ax.set_title("Department-wise Average Attendance", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Department", fontsize=11)
    ax.set_ylabel("Avg Attendance (%)", fontsize=11)
    ax.legend(fontsize=10)
    ax.yaxis.grid(True, linestyle="--", alpha=0.4, zorder=0)
    save(fig, "09_dept_attendance.png")


# ── 10. Excel summary report ─────────────────────────────────────────────────

def generate_excel_report():
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils.dataframe import dataframe_to_rows
        from openpyxl.chart import BarChart, Reference
    except ImportError:
        print("  ⚠  openpyxl not installed — skipping Excel report")
        return

    wb = openpyxl.Workbook()

    sheets = {
        "Overview":      query("""
            SELECT COUNT(DISTINCT student_id) AS total_students,
                   COUNT(*) AS total_records,
                   ROUND(AVG(marks), 2) AS overall_avg_marks,
                   ROUND(100.0 * SUM(pass) / COUNT(*), 2) AS pass_rate_pct,
                   ROUND(AVG(attendance_pct), 2) AS avg_attendance
            FROM student_records"""),
        "Dept Summary":  query("SELECT * FROM dept_summary ORDER BY avg_marks DESC"),
        "Subject Perf":  query("SELECT * FROM subject_summary ORDER BY pass_rate_pct"),
        "Grade Dist":    query("SELECT * FROM grade_dist"),
        "Top Students":  query("""
            SELECT student_name, department,
                   ROUND(AVG(marks), 2) AS avg_marks,
                   COUNT(DISTINCT subject) AS subjects_taken
            FROM student_records
            GROUP BY student_id ORDER BY avg_marks DESC LIMIT 20"""),
        "At-Risk":       query("""
            SELECT student_name, department,
                   ROUND(AVG(marks), 2) AS avg_marks,
                   ROUND(100.0 * SUM(pass) / COUNT(*), 2) AS pass_rate_pct
            FROM student_records
            GROUP BY student_id
            HAVING avg_marks < 50
            ORDER BY avg_marks ASC LIMIT 20"""),
        "Semester Trend": query("""
            SELECT semester,
                   ROUND(AVG(marks), 2) AS avg_marks,
                   ROUND(100.0 * SUM(pass) / COUNT(*), 2) AS pass_rate_pct
            FROM student_records
            GROUP BY semester ORDER BY semester"""),
    }

    HEADER_FILL  = PatternFill("solid", fgColor="2E86AB")
    HEADER_FONT  = Font(bold=True, color="FFFFFF", size=11)
    ALT_FILL     = PatternFill("solid", fgColor="EAF4FB")
    BORDER       = Border(
        bottom=Side(style="thin", color="CCCCCC"),
        right=Side(style="thin", color="CCCCCC"),
    )

    first = True
    for sheet_name, df_s in sheets.items():
        if first:
            ws = wb.active
            ws.title = sheet_name
            first = False
        else:
            ws = wb.create_sheet(sheet_name)

        for r_idx, row in enumerate(dataframe_to_rows(df_s, index=False, header=True), 1):
            for c_idx, val in enumerate(row, 1):
                cell = ws.cell(row=r_idx, column=c_idx, value=val)
                cell.border = BORDER
                if r_idx == 1:
                    cell.font  = HEADER_FONT
                    cell.fill  = HEADER_FILL
                    cell.alignment = Alignment(horizontal="center")
                elif r_idx % 2 == 0:
                    cell.fill = ALT_FILL

        for col in ws.columns:
            max_len = max(len(str(c.value or "")) for c in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 30)

        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    out = os.path.join(REPORTS_DIR, "academic_performance_report.xlsx")
    wb.save(out)
    print(f"  ✓ {out}")


# ── run all ───────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\nGenerating charts…")
    chart_grade_dist()
    chart_dept_avg()
    chart_dept_pass_rate()
    chart_subject_performance()
    chart_semester_trend()
    chart_attendance_vs_pass()
    chart_marks_histogram()
    chart_top_students()
    chart_dept_attendance()

    print("\nGenerating Excel report…")
    generate_excel_report()

    print("\nDone! Check the charts/ and reports/ directories.")
