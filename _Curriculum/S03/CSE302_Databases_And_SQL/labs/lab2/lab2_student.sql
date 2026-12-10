-- Lab 2: advanced SQL.  Write ONE query under each marker (-- t01 ... -- t10).  Same rules as Lab 1:
--   one SELECT / WITH statement per marker; column names do not matter, column order does;
--   rows are compared as a bag.  The tables are those of data/university.sql plus
--     txn(acct, seq, day, amount)   -- bank transactions; seq is unique per account, day may repeat
--     visit(uid, day)               -- the days on which a user visited a site; rows may repeat
-- Check with:  python check_lab2.py lab2_student.sql        (needs ../lab1/sqlgrade.py)

-- t01  All pairs (cid, req) such that cid needs req directly or through other courses (prereq(cid, req)
--      means: cid requires req).  Every pair once.  The graph can contain a cycle.  Columns: cid, req.

-- t02  The courses that are their own prerequisite (they lie on a cycle).  Column: cid.

-- t03  For every pair of t01 the smallest number of prerequisite steps.  Columns: cid, req, steps.

-- t04  For every course and every student with at least one graded exam in it: the student's best
--      (lowest) grade in that course and the rank of that grade within the course (tied grades share
--      a rank; the next rank is skipped).  Columns: cid, sid, best, rank.

-- t05  For every course its two best graded exam rows, ordered by grade, then sid, then attempt
--      (ties are broken by that order).  Columns: cid, sid, attempt, grade.

-- t06  The balance after each transaction: the sum of amounts of the account's transactions up to and
--      including this one, ordered by day and then seq.  Columns: acct, seq, day, amount, balance.

-- t07  The islands of consecutive days of every user (a day visited twice counts once).
--      Columns: uid, first_day, last_day, n_days.

-- t08  The gaps: for every user and every pair of consecutive visited days that are not adjacent,
--      the first and the last missed day.  Columns: uid, gap_first, gap_last.

-- t09  The median grade per course among the graded exam rows (for an even count, the mean of the two
--      middle values).  Courses without a graded exam are not listed.  Do not use percentile_cont,
--      percentile_disc or mode.  Columns: cid, median.

-- t10  For every transaction the average amount of this account's last three transactions by seq
--      (fewer at the beginning), rounded to 2 decimals.  Columns: acct, seq, avg3.
