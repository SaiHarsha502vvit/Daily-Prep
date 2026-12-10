-- Lab 1: SQL queries.  Write ONE query under each marker (-- q01 ... -- q13).  Rules:
--   * exactly one SELECT (or WITH ... SELECT) statement per marker, no other statements;
--   * column NAMES do not matter, column ORDER and the number of columns do;
--   * rows are compared as a bag (duplicates count) unless the task says "in this order";
--   * the schema is data/university.sql (professor, course, prereq, student, enrolment, exam).
--     "passed" means an exam row with grade <= 4.0; a NULL grade is not graded yet, so not passed.
-- Check with:  python check_lab1.py lab1_student.sql

-- q01  Students who started in 2023 or later.  Columns: sid, name.

-- q02  Courses with at least 5 credits, best-paying first.  Columns: cid, credits.
--      In this order: credits descending, ties by cid ascending.

-- q03  The majors that occur among the students, each once; students without a major
--      count as the text 'undeclared'.  One column.

-- q04  Students whose major is not 'CS' (a student without a major is not in CS).  Column: sid.

-- q05  For every student, the number of courses the student is enrolled in (0 if none).
--      Columns: sid, n.

-- q06  Courses nobody is enrolled in.  Column: cid.

-- q07  Professors who teach no course.  Column: pid.  (Some course.pid values are NULL.)

-- q08  For every course its professor's name, or the text 'unstaffed' when it has none.
--      Columns: cid, name.  In this order: by cid ascending.

-- q09  For every course the number of DIFFERENT students who passed it (0 if none).
--      Columns: cid, n.  A student who failed first and passed on a retake counts once.

-- q10  Students who passed EVERY course taught by professor 1 (a student who passed all of
--      them on a retake counts).  If professor 1 teaches no course, every student qualifies.
--      Column: sid.

-- q11  For every student the total credits of the DIFFERENT courses the student has passed
--      (0 if none).  Passing a course twice counts its credits once.  Columns: sid, credits.

-- q12  For every student: the number of enrolments, and the number of passed exam rows
--      (every passing attempt counts).  Columns: sid, n_enrol, n_passed.

-- q13  For every course: the number of exam rows, the number of exam rows with a grade, and the
--      average grade rounded to 2 decimals (NULL when no grade exists).
--      Columns: cid, n_exams, n_graded, avg_grade.
