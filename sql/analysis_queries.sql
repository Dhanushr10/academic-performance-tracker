-- ============================================================
-- Academic Performance Tracker — SQL Analysis Queries
-- Run against data/academic.db (SQLite)
-- ============================================================

-- ── 1. Overall Statistics ────────────────────────────────────
SELECT
    COUNT(DISTINCT student_id)                           AS total_students,
    COUNT(*)                                             AS total_records,
    ROUND(AVG(marks), 2)                                 AS overall_avg_marks,
    ROUND(100.0 * SUM(pass) / COUNT(*), 2)               AS overall_pass_rate_pct,
    ROUND(AVG(attendance_pct), 2)                        AS avg_attendance
FROM student_records;


-- ── 2. Department-wise Summary ───────────────────────────────
SELECT * FROM dept_summary ORDER BY avg_marks DESC;


-- ── 3. Subject-wise Summary ──────────────────────────────────
SELECT * FROM subject_summary ORDER BY pass_rate_pct ASC;


-- ── 4. Grade Distribution ────────────────────────────────────
SELECT * FROM grade_dist;


-- ── 5. Top 10 Students by Average Marks ─────────────────────
SELECT
    student_id,
    student_name,
    department,
    ROUND(AVG(marks), 2)  AS avg_marks,
    COUNT(DISTINCT subject) AS subjects_taken
FROM student_records
GROUP BY student_id, student_name, department
ORDER BY avg_marks DESC
LIMIT 10;


-- ── 6. Bottom 10 Students (At-Risk) ─────────────────────────
SELECT
    student_id,
    student_name,
    department,
    ROUND(AVG(marks), 2)                         AS avg_marks,
    ROUND(100.0 * SUM(pass) / COUNT(*), 2)        AS pass_rate_pct,
    ROUND(AVG(attendance_pct), 2)                 AS avg_attendance
FROM student_records
GROUP BY student_id, student_name, department
HAVING avg_marks < 50
ORDER BY avg_marks ASC
LIMIT 10;


-- ── 7. Semester-wise Trend ───────────────────────────────────
SELECT
    semester,
    COUNT(DISTINCT student_id)                    AS students,
    ROUND(AVG(marks), 2)                          AS avg_marks,
    ROUND(100.0 * SUM(pass) / COUNT(*), 2)         AS pass_rate_pct
FROM student_records
GROUP BY semester
ORDER BY semester;


-- ── 8. Outlier Detection (marks > 2 std devs from mean) ──────
WITH stats AS (
    SELECT AVG(marks) AS mu, AVG(marks * marks) - AVG(marks) * AVG(marks) AS var
    FROM student_records
)
SELECT
    sr.student_id,
    sr.student_name,
    sr.subject,
    sr.marks,
    ROUND(mu, 2)                         AS subject_mean,
    ROUND((sr.marks - mu) / (SELECT SQRT(var) FROM stats), 2) AS z_score
FROM student_records sr, stats
WHERE ABS(sr.marks - mu) > 2 * SQRT((SELECT var FROM stats))
ORDER BY ABS(sr.marks - mu) DESC
LIMIT 20;


-- ── 9. Attendance vs Pass Rate Correlation ───────────────────
SELECT
    CASE
        WHEN attendance_pct < 60 THEN '<60%'
        WHEN attendance_pct < 70 THEN '60-70%'
        WHEN attendance_pct < 80 THEN '70-80%'
        WHEN attendance_pct < 90 THEN '80-90%'
        ELSE '>=90%'
    END                                          AS attendance_band,
    COUNT(*)                                     AS records,
    ROUND(AVG(marks), 2)                         AS avg_marks,
    ROUND(100.0 * SUM(pass) / COUNT(*), 2)        AS pass_rate_pct
FROM student_records
GROUP BY attendance_band
ORDER BY attendance_band;


-- ── 10. Hardest Subjects (lowest pass rate) ──────────────────
SELECT subject, pass_rate_pct, avg_marks
FROM subject_summary
ORDER BY pass_rate_pct ASC
LIMIT 5;
