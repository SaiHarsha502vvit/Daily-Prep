#!/usr/bin/env python3
"""Shared machinery of the SQL graders (Lab 1 and Lab 2) of B3-DB.

* generates several small databases ("datasets") with different properties (empty tables, NULLs, ties, duplicates),
  each in its own schema `ds1`, `ds2`, ... of one database;
* extracts the student's queries from a file with markers such as `-- q01`;
* runs every query on every dataset inside a read-only session with a statement timeout;
* compares the rows with an independent Python computation on the same rows (bag or ordered comparison) and
  reports the first difference and the property of the dataset where it happened.

It never prints the reference solution.  Run by check_lab1.py and check_lab2.py; not a lab task itself.
"""
import os
import random
import re
import sys
import tempfile
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import pgcourse as pg  # noqa: E402

UNIVERSITY = os.path.join(HERE, "..", "data", "university.sql")

COLS = {"professor": ["pid", "name", "dept"], "course": ["cid", "title", "credits", "pid"], "prereq": ["cid", "req"],
        "student": ["sid", "name", "major", "start_year"], "enrolment": ["sid", "cid", "term"],
        "exam": ["sid", "cid", "attempt", "grade"],
        "txn": ["acct", "seq", "day", "amount"], "visit": ["uid", "day"]}
KINDS = {"professor": "iss", "course": "ssii", "prereq": "ss", "student": "issi", "enrolment": "iss", "exam": "isin",
         "txn": "iiii", "visit": "ii"}
EXTRA_DDL = """
create table txn   (acct int not null, seq int not null, day int not null, amount int not null, primary key (acct, seq));
create table visit (uid int not null, day int not null);
"""
LAB2_TABLES = ("txn", "visit")


# ------------------------------------------------------------------ values
def sql_literal(v):
    if v is None:
        return "NULL"
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    return str(v)


def convert(kind, text):
    if text is None:
        return None
    return int(text) if kind == "i" else Decimal(text) if kind == "n" else text


_NUM = re.compile(r"-?\d+(\.\d+)?$")


def norm(x):
    """Canonical text of a value, so that 2, '2', 2.0 and Decimal('2.00') compare equal."""
    if x is None:
        return None
    s = str(x)
    if _NUM.match(s):
        return format(Decimal(s).normalize(), "f")
    return s


def canon_rows(rows):
    return [tuple(norm(c) for c in r) for r in rows]


def show_row(r):
    return "(" + ", ".join("NULL" if c is None else str(c) for c in r) + ")"


def round2(x):
    return None if x is None else Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ------------------------------------------------------------------ data generation
def gen(seed, ns=20, nc=8, np_=4, p_enrol=0.35, p_exam=0.8, p_retake=0.3, grades=("1.0", "1.7", "2.3", "3.0", "3.7", "5.0"),
        p_null_grade=0.1, p_null_major=0.1, p_null_pid=0.15, cyc=False, na=4, nu=4):
    rnd = random.Random(seed)
    T = {k: [] for k in COLS}
    T["professor"] = [(i, "P%d" % i, rnd.choice(["CS", "Math", "Phys"])) for i in range(1, np_ + 1)]
    titles = ["T%d" % i for i in range(1, nc + 1)]
    rnd.shuffle(titles)
    for i in range(1, nc + 1):
        pid = None if (np_ == 0 or rnd.random() < p_null_pid) else rnd.randint(1, np_)
        T["course"].append(("C%d" % i, titles[i - 1], rnd.choice([2, 3, 4, 5, 5, 6]), pid))
    edges = set()
    for i in range(2, nc + 1):
        for _ in range(rnd.choice([0, 1, 1, 2])):
            edges.add(("C%d" % i, "C%d" % rnd.randint(1, i - 1)))
    if cyc and nc >= 3:
        edges.add(("C1", "C%d" % nc))
    T["prereq"] = sorted(edges)
    T["student"] = [(i, "S%d" % i, None if rnd.random() < p_null_major else rnd.choice(["CS", "Math", "Physics"]), rnd.randint(2021, 2025))
                    for i in range(1, ns + 1)]
    for s in range(1, ns + 1):
        for c in range(1, nc + 1):
            if rnd.random() < p_enrol:
                T["enrolment"].append((s, "C%d" % c, rnd.choice(["2023W", "2024S", "2024W"])))
                if rnd.random() < p_exam:
                    for attempt in range(1, 3 if rnd.random() < p_retake else 2):
                        g = None if rnd.random() < p_null_grade else Decimal(rnd.choice(grades))
                        T["exam"].append((s, "C%d" % c, attempt, g))
    for a in range(1, na + 1):
        for seq in range(1, rnd.randint(0, 8) + 1):
            T["txn"].append((a, seq, rnd.randint(1, 4) + seq // 3, rnd.randint(-50, 100)))
        T["txn"].sort(key=lambda r: (r[0], r[1]))
    for u in range(1, nu + 1):
        for _ in range(rnd.randint(0, 9)):
            T["visit"].append((u, rnd.randint(1, 14)))
    return T


class Dataset:
    def __init__(self, name, prop, tables=None, from_university=False):
        self.name, self.prop, self.tables, self.from_university = name, prop, tables, from_university
        self.schema = None


def lab1_datasets():
    D = [Dataset("university", "the 55-row example database of L01", from_university=True)]
    D.append(Dataset("empty", "every table is empty", {k: [] for k in COLS}))
    t = gen(21, ns=10, nc=6, np_=3)
    t["exam"] = []
    D.append(Dataset("no_exams", "students and enrolments exist, the exam table is empty", t))
    t = gen(22, ns=14, nc=7, np_=4, p_null_grade=0.45, p_null_major=0.4, p_null_pid=0.5)
    t["course"][0] = (t["course"][0][0], t["course"][0][1], t["course"][0][2], None)    # at least one NULL professor
    t["professor"].append((len(t["professor"]) + 1, "Pidle", "CS"))                      # a professor who teaches nothing
    D.append(Dataset("nulls", "NULL grades, NULL majors, courses with pid NULL, a professor without courses", t))
    t = gen(23, ns=12, nc=6, np_=3, p_enrol=0.6, p_retake=0.6, grades=("2.3", "5.0"), p_null_grade=0.0)
    for i, c in enumerate(t["course"]):
        t["course"][i] = (c[0], c[1], 5, c[3])                                          # equal credits everywhere
    D.append(Dataset("ties", "only the grades 2.3 and 5.0, many retakes, all credits equal (ties everywhere)", t))
    D.append(Dataset("random_a", "random data, seed 11: 25 students, 9 courses", gen(11, ns=25, nc=9, np_=4)))
    D.append(Dataset("random_b", "random data, seed 12: 30 students, 10 courses, every course has a professor",
                     gen(12, ns=30, nc=10, np_=5, p_null_pid=0.0, p_enrol=0.3)))
    t = gen(24, ns=8, nc=5, np_=2, p_null_pid=0.0)
    t["course"] = [(c[0], c[1], c[2], 2) for c in t["course"]]                            # professor 1 teaches nothing
    D.append(Dataset("prof1_vacuous", "professor 1 exists but teaches no course ('every course of professor 1' is an empty set)", t))
    t = gen(25, ns=9, nc=5, np_=2, p_null_pid=0.0, p_enrol=0.0)
    t["course"] = [(c[0], c[1], c[2], 1 if i < 2 else 2) for i, c in enumerate(t["course"])]
    for s in range(1, 10):
        for c in ("C1", "C2"):
            t["enrolment"].append((s, c, "2024W"))
            t["exam"].append((s, c, 1, Decimal("5.0") if (s % 3 == 0 and c == "C2") else Decimal("2.0")))
            if s % 3 == 0 and c == "C2":
                t["exam"].append((s, c, 2, Decimal("3.7")))                                # failed, then passed on the retake
    t["exam"].append((1, "C1", 2, Decimal("1.0")))                                         # a second passing attempt
    t["enrolment"].append((2, "C3", "2024W"))
    D.append(Dataset("prof1_all", "every student passed both courses of professor 1, some only on a retake, one passed twice", t))
    return D


def lab2_datasets():
    D = [Dataset("university", "the 55-row example database of L01 (acyclic prerequisites)", from_university=True)]
    D.append(Dataset("empty", "every table is empty", {k: [] for k in COLS}))
    t = gen(31, ns=12, nc=8, np_=3, cyc=True)
    t["prereq"] = sorted(set(t["prereq"]) | {("C2", "C1"), ("C3", "C2"), ("C4", "C3"), ("C1", "C4")})
    D.append(Dataset("cycle", "prerequisites contain the cycle C1 -> C4 -> C3 -> C2 -> C1", t))
    t = gen(32, ns=14, nc=9, np_=3, p_retake=0.5, grades=("1.7", "2.3"), p_null_grade=0.15)
    D.append(Dataset("ties", "only the grades 1.7 and 2.3, retakes, NULL grades: ties everywhere", t))
    t = gen(33, ns=10, nc=6, np_=3, na=5, nu=5)
    t["txn"] = [(a, s, 1, 10 * s - a) for a in range(1, 4) for s in range(1, 6)]            # same day for every transaction of an account
    t["visit"] = [(1, 1), (1, 1), (1, 2), (2, 5), (3, 1), (3, 2), (3, 4), (3, 4), (3, 5), (3, 9)]
    D.append(Dataset("same_day", "all transactions of an account on one day; duplicate visits", t))
    D.append(Dataset("random_a", "random data, seed 41", gen(41, ns=22, nc=10, np_=4, na=6, nu=6)))
    D.append(Dataset("random_b", "random data, seed 42 (odd and even numbers of graded exams per course)", gen(42, ns=17, nc=7, np_=3, na=5, nu=5)))
    D.append(Dataset("random_c", "random data, seed 43, mostly NULL grades", gen(43, ns=15, nc=8, np_=3, p_null_grade=0.6, na=3, nu=3)))
    return D


# ------------------------------------------------------------------ loading
BASE_DDL = None


def base_ddl():
    """The CREATE TABLE statements of data/university.sql (everything before the first insert)."""
    text = open(UNIVERSITY, encoding="utf-8").read()
    return text[:text.index("insert into professor")].replace("drop table if exists exam, enrolment, prereq, student, course, professor cascade;", "")


def load_datasets(db, datasets):
    pg.ensure_started()
    pg.recreate_db(db)
    uni = open(UNIVERSITY, encoding="utf-8").read()
    for i, d in enumerate(datasets, 1):
        d.schema = "ds%d" % i
        script = ["create schema %s;\nset search_path = %s;\n" % (d.schema, d.schema)]
        if d.from_university:
            script.append(uni + "\n" + EXTRA_DDL + "\ninsert into txn values (1,1,1,40),(1,2,1,-15),(1,3,2,25),(2,1,3,100),(2,2,5,-30);\n"
                          "insert into visit values (1,1),(1,2),(1,3),(1,6),(2,2),(2,2),(2,3);\n")
        else:
            script.append(base_ddl() + EXTRA_DDL)
            for t in COLS:
                rows = d.tables.get(t, [])
                for k in range(0, len(rows), 200):
                    script.append("insert into %s values %s;\n" % (t, ", ".join("(" + ", ".join(sql_literal(v) for v in r) + ")" for r in rows[k:k + 200])))
        fd, path = tempfile.mkstemp(suffix=".sql")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("".join(script))
        try:
            pg.run_file(path, db)
        finally:
            os.remove(path)
        if d.from_university:
            d.tables = {}
            for t, cols in COLS.items():
                rows = pg.query("select %s from %s.%s" % (", ".join(cols), d.schema, t), db)
                d.tables[t] = [tuple(convert(k, v) for k, v in zip(KINDS[t], r)) for r in rows]


# ------------------------------------------------------------------ extracting and running student SQL
def extract(path, ids):
    """Return {id: sql text} for the markers `-- <id>` in the file."""
    text = open(path, encoding="utf-8", errors="replace").read()
    marks = [(m.start(), m.end(), m.group(1)) for m in re.finditer(r"(?im)^[ \t]*--[ \t]*([qt]\d\d)\b[^\n]*$", text)]
    out = {}
    for i, (s, e, name) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        out.setdefault(name, text[e:end])
    return out


def strip_comments(sql):
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return re.sub(r"--[^\n]*", " ", sql).strip()


def check_sql_shape(sql):
    """Return an error text if the query is not one read-only SELECT/WITH statement, else None."""
    body = strip_comments(sql)
    if not body:
        return "no query written (the part after the marker is empty)"
    stripped = re.sub(r"'(?:[^']|'')*'", "''", body)
    stripped = stripped.rstrip().rstrip(";").rstrip()
    if ";" in stripped:
        return "more than one statement between the markers (one query per marker)"
    if not re.match(r"(?is)\s*(select|with|\()", stripped):
        return "a query must start with SELECT or WITH"
    return None


def run_query(db, schema, sql, timeout_ms=5000):
    """Run the student's SQL in a read-only session with a statement timeout. Raises pg.PgError."""
    body = strip_comments(sql).rstrip().rstrip(";")
    return pg.query(body, db, timeout=60,
                    settings={"search_path": schema, "default_transaction_read_only": "on", "statement_timeout": str(timeout_ms)})


def compare(got, want, ordered):
    """Return None if equal, else a text naming the first difference. Both are lists of tuples of canonical text."""
    if got and want and len(got[0]) != len(want[0]):
        return "the query returns %d columns, expected %d" % (len(got[0]), len(want[0]))
    if ordered:
        for i, (g, w) in enumerate(zip(got, want)):
            if g != w:
                return "row %d differs: got %s, expected %s" % (i + 1, show_row(g), show_row(w))
        if len(got) != len(want):
            extra = got[len(want)] if len(got) > len(want) else want[len(got)]
            return "got %d rows, expected %d (first %s row: %s)" % (len(got), len(want), "unexpected" if len(got) > len(want) else "missing", show_row(extra))
        return None
    cg, cw = Counter(got), Counter(want)
    if cg == cw:
        return None
    key = lambda r: tuple((c is None, c or "") for c in r)
    missing = sorted((cw - cg).elements(), key=key)
    unexpected = sorted((cg - cw).elements(), key=key)
    msg = "got %d rows, expected %d" % (len(got), len(want))
    if missing:
        msg += "; first missing row %s%s" % (show_row(missing[0]), " (expected %d times, got %d)" % (cw[missing[0]], cg[missing[0]]) if cg[missing[0]] else "")
    if unexpected:
        msg += "; first unexpected row %s" % show_row(unexpected[0])
    return msg


class Check:
    def __init__(self, qid, label, expected, ordered=False, forbid=None, forbid_name=None):
        self.qid, self.label, self.expected, self.ordered, self.forbid, self.forbid_name = qid, label, expected, ordered, forbid, forbid_name


def grade(path, checks, datasets, db):
    """Run all checks; print one line per check and the RESULT line; return the exit code."""
    ids = [c.qid for c in checks]
    found = extract(path, ids)
    try:
        load_datasets(db, datasets)
    except (pg.PgError, OSError, SystemExit) as e:
        print("[FAIL] setup: could not build the test databases (%s). Is the course server running? python pgcourse.py start" % str(e).splitlines()[0])
        print("RESULT: SOME FAILED")
        return 1
    ok_all = True
    for c in checks:
        verdict = None
        sql = found.get(c.qid)
        if sql is None:
            verdict = "marker `-- %s` not found in the file" % c.qid
        else:
            verdict = check_sql_shape(sql)
            if verdict is None and c.forbid and re.search(c.forbid, strip_comments(sql), re.I):
                verdict = "this task forbids using %s" % c.forbid_name
        if verdict is None:
            for d in datasets:
                try:
                    got = canon_rows(run_query(db, d.schema, sql))
                except pg.PgError as e:
                    msg = str(e).splitlines()[0]
                    verdict = "dataset '%s' (%s): %s" % (d.name, d.prop, "timeout after 5 s" if "statement timeout" in msg else "SQL error: " + msg)
                    break
                except Exception as e:                      # a hung psql, an encoding problem: never a traceback
                    verdict = "dataset '%s': could not run the query (%s)" % (d.name, type(e).__name__)
                    break
                want = canon_rows(c.expected(d.tables))
                diff = compare(got, want, c.ordered)
                if diff:
                    verdict = "dataset '%s' (%s): %s" % (d.name, d.prop, diff)
                    break
        if verdict is None:
            print("[PASS] %s %s: correct on all %d datasets" % (c.qid, c.label, len(datasets)))
        else:
            ok_all = False
            print("[FAIL] %s %s: %s" % (c.qid, c.label, verdict))
    print("RESULT: ALL PASS" if ok_all else "RESULT: SOME FAILED")
    return 0 if ok_all else 1


# ------------------------------------------------------------------ testing the grader itself
def reference_from_page(page, first_marker):
    """The SQL block of the lab page's <details> section that contains `-- <first_marker>`."""
    text = open(page, encoding="utf-8").read()
    for d in re.findall(r"<details>.*?</details>", text, flags=re.S):
        for block in re.findall(r"```sql\n(.*?)```", d, flags=re.S):
            if re.search(r"(?m)^--\s*%s\b" % first_marker, block):
                return block
    raise SystemExit("no reference solution with marker %s found in %s" % (first_marker, page))


def self_test(page, starter, mutants_dir, check_script, ids):
    """Run the three tests of the course standard: the empty starter fails every task, every mutant fails exactly its
    task, the reference solution (taken from the lab page) passes."""
    import glob
    import subprocess
    ref = reference_from_page(page, ids[0])
    tmp = tempfile.mkdtemp(prefix="sqlgrade_")
    ok = True

    def run(path):
        r = subprocess.run([sys.executable, check_script, path], capture_output=True, text=True, encoding="utf-8", errors="replace")
        return [l for l in r.stdout.splitlines() if l.startswith(("[PASS]", "[FAIL]", "RESULT"))]

    lines = run(starter)
    nfail = sum(l.startswith("[FAIL]") for l in lines)
    good = nfail == len(ids) and "RESULT: SOME FAILED" in lines
    ok &= good
    print("%s empty starter: %d of %d tasks fail" % ("[ok]" if good else "[BAD]", nfail, len(ids)))
    refpath = os.path.join(tmp, "reference.sql")
    open(refpath, "w", encoding="utf-8").write(ref)
    lines = run(refpath)
    good = lines and lines[-1] == "RESULT: ALL PASS"
    ok &= bool(good)
    print("%s reference solution from the page: %s" % ("[ok]" if good else "[BAD]", lines[-1] if lines else "no output"))
    base = extract(refpath, ids)
    for m in sorted(glob.glob(os.path.join(mutants_dir, "*.sql"))):
        mq = extract(m, ids)
        (qid, body), = mq.items()
        merged = dict(base)
        merged[qid] = body
        mp = os.path.join(tmp, os.path.basename(m))
        open(mp, "w", encoding="utf-8").write("".join("-- %s\n%s\n" % (k, merged[k]) for k in ids))
        lines = run(mp)
        fails = [l for l in lines if l.startswith("[FAIL]")]
        good = len(fails) == 1 and fails[0].split()[1] == qid
        ok &= good
        print("%s %s: %s" % ("[ok]" if good else "[BAD]", os.path.basename(m), fails[0] if fails else "NOT DETECTED"))
    print("RESULT: SELF-TEST PASSED" if ok else "RESULT: SELF-TEST FAILED")
    return 0 if ok else 1
