#!/usr/bin/env python3
"""Grader for Lab 6 (B3-DB).  Usage:  python check_lab6.py [lab6_student.py [lab6_optimiser.py [lab6_tuning.sql]]]   (a file name `-` skips that part)

Part A runs your sort and joins on the page-counting engine: bag-correct output on empty, tiny, skewed and random inputs, never more
than B frames, every frame released, and page transfers inside the band the lecture derives.  Part B compares your join order
with brute force (up to 7 relations) and with the optimum of a reference search (12 relations, where only dynamic
programming finishes), and counts your cost evaluations.  Part C builds two databases with different data and checks that
every rewritten query returns the same rows as the original and stays within its page budget.
Each check runs in its own process with a time limit; one [PASS]/[FAIL] line per check, then RESULT: ALL PASS or SOME FAILED.
"""
import collections
import importlib.util
import itertools
import math
import os
import random
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, ".."))
TIMEOUT = {"A": 120, "B": 180, "C": 900}


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ============================================================================================ Part A
def passes(n, B):
    if n == 0:
        return 0
    runs, p = -(-n // B), 1
    while runs > 1:
        runs, p = -(-runs // (B - 1)), p + 1
    return p


def sort_cost(n, B):
    return 2 * n * passes(n, B)


def make_engine(P, B, r=None, s=None):
    from engine import Engine
    eng = Engine(P, B)
    if r is not None:
        eng.load("R", r)
    if s is not None:
        eng.load("S", s)
    return eng


def guarded(eng, what, fn):
    """Run fn(); turn the engine's complaints into failures with a readable reason."""
    from engine import OutOfMemory
    try:
        return fn()
    except OutOfMemory as e:
        raise Fail("%s: %s: you held more pages than the memory has frames" % (what, e))
    except (IndexError, ValueError, KeyError) as e:
        raise Fail("%s: the engine refused: %s: %s" % (what, type(e).__name__, e))


def rows(rnd, n, keys, tag):
    return [(rnd.randrange(keys), "%s%d" % (tag, i)) for i in range(n)]


def a_sort(path):
    st = load_module(path, "student_a")
    cases = [(4, 3, 0), (4, 3, 1), (4, 3, 5), (4, 3, 12), (4, 4, 16), (5, 5, 4), (5, 5, 5), (5, 5, 6), (5, 5, 20), (5, 5, 21),
             (3, 6, 30), (6, 4, 30), (4, 8, 56), (4, 8, 57), (10, 3, 33)]
    rnd = random.Random(61)
    total = 0
    for P, B, n in cases:
        for tail in (0, P // 2 if P > 1 else 0):
            tuples = rows(rnd, max(0, n * P - (tail if n else 0)), max(2, n * 2), "t")
            eng = make_engine(P, B, tuples)
            n_pages = eng.num_pages("R")
            before = [list(p) for p in eng.files["R"]]
            where = "external_sort with %d pages, page size %d, B = %d" % (n_pages, P, B)
            guarded(eng, where, lambda: st.external_sort(eng, "R", "OUT", 0))
            out = eng.tuples("OUT")
            need(sorted(out, key=lambda t: t[1]) == sorted(tuples, key=lambda t: t[1]), "%s: the output is not the same tuples as the input (%d in, %d out)" % (where, len(tuples), len(out)))
            need(all(out[i][0] <= out[i + 1][0] for i in range(len(out) - 1)), "%s: the output is not sorted by column 0" % where)
            pages = eng.files["OUT"]
            need(all(len(p) == P for p in pages[:-1]) and (not pages or 0 < len(pages[-1]) <= P), "%s: pages of the output are not packed (all full except the last)" % where)
            need(eng.files["R"] == before, "%s: the input file was changed" % where)
            need(eng.frames == 0, "%s: %d frames were never released" % (where, eng.frames))
            want = sort_cost(n_pages, B)
            need(eng.transfers == want, "%s: %d page transfers (%d reads, %d writes), the formula 2 * N * passes = 2 * %d * %d gives %d%s"
                 % (where, eng.transfers, eng.reads, eng.writes, n_pages, passes(n_pages, B), want,
                    ": fewer than any sort within B frames can do, so tuples were kept outside the frames" if eng.transfers < want else ""))
            total += 1
    return "%d inputs from empty to 57 pages, memory 3 to 8 frames: sorted, packed, and exactly 2*N*passes transfers" % total


def brute_join(r, s, rc, sc):
    return collections.Counter(a + b for a in r for b in s if a[rc] == b[sc])


def join_case(st, fn_name, P, B, r, s, rc=0, sc=0, band=None, label=""):
    eng = make_engine(P, B, r, s)
    nr, ns = eng.num_pages("R"), eng.num_pages("S")
    where = "%s%s (R %d pages, S %d pages, page size %d, B = %d)" % (fn_name, label, nr, ns, P, B)
    box = {}

    def go():
        box["out"] = collections.Counter(getattr(st, fn_name)(eng, "R", "S", rc, sc))
    guarded(eng, where, go)
    want = brute_join(r, s, rc, sc)
    got = box["out"]
    if got != want:
        extra, missing = sum((got - want).values()), sum((want - got).values())
        raise Fail("%s: wrong output: %d pairs expected, %d wrong or repeated, %d missing" % (where, sum(want.values()), extra, missing))
    need(eng.frames == 0, "%s: %d frames were never released" % (where, eng.frames))
    need(eng.files["R"] == [list(r[i:i + P]) for i in range(0, len(r), P)] and eng.files["S"] == [list(s[i:i + P]) for i in range(0, len(s), P)],
         "%s: an input file was changed" % where)
    if band:
        lo, hi, what = band(eng, nr, ns, r, s)
        need(eng.transfers >= lo, "%s: only %d page transfers, at least %d are needed (%s): you kept more than B pages in memory somewhere" % (where, eng.transfers, lo, what))
        need(eng.transfers <= hi, "%s: %d page transfers, the formula allows at most %d (%s)" % (where, eng.transfers, hi, what))
    return eng


def smj_band(eng, nr, ns, r, s):
    B, P = eng.memory, eng.page_size
    base = sort_cost(nr, B) + sort_cost(ns, B) + nr + ns
    sorted_r = sorted(t[0] for t in r)
    group = collections.Counter(t[0] for t in s)
    extra = sum(-(-group.get(k, 0) // P) + 1 for prev, k in zip(sorted_r, sorted_r[1:]) if prev == k and group.get(k, 0) > 0)
    return base, base + extra, "sort(R) + sort(S) + N_R + N_S = %d, plus at most %d for re-reading groups of equal keys, is the band %d to %d" % (base, extra, base, base + extra)


def ghj_band(eng, nr, ns, r, s):
    B = eng.memory
    if nr <= B - 1:
        return nr + ns, nr + ns, "R fits in B - 1 = %d pages: read both once, N_R + N_S" % (B - 1)
    hi = 3 * (nr + ns) + 4 * (B - 1)
    lo = nr + ns + (nr - B)
    return lo, hi, "R does not fit, so it must spill: at least N_R + N_S + (N_R - B) = %d, at most 3 * (N_R + N_S) + 4 * (B - 1) = %d" % (lo, hi)


def uniform_cases(rnd, specs, keyfactor=1.0):
    for P, B, nr, ns in specs:
        keys = max(2, int(nr * P * keyfactor))
        yield P, B, rows(rnd, nr * P, keys, "r"), rows(rnd, ns * P, keys, "s")


def a_smj(path):
    st = load_module(path, "student_a")
    rnd = random.Random(62)
    specs = [(4, 4, 6, 9), (4, 5, 10, 25), (5, 6, 12, 30), (4, 8, 40, 60), (3, 3, 9, 7), (4, 4, 16, 3), (4, 12, 30, 90), (6, 5, 20, 20)]
    n = 0
    for P, B, r, s in uniform_cases(rnd, specs, 1.5):
        join_case(st, "sort_merge_join", P, B, r, s, band=smj_band)
        n += 1
    # R with unique keys, S with several tuples per key
    r = [(i, "r%d" % i) for i in range(48)]
    s = rows(rnd, 120, 48, "s")
    join_case(st, "sort_merge_join", 4, 6, r, s, band=smj_band, label=" with unique keys in R")
    return "%d random joins and one key/foreign-key join: right pairs, <= B frames, transfers inside sort(R)+sort(S)+N_R+N_S (+ re-reads)" % (n + 1)


def degenerate(st, fn):
    rnd = random.Random(63)
    P, B = 4, 5
    cases = [("R empty", [], rows(rnd, 20, 5, "s")), ("S empty", rows(rnd, 20, 5, "r"), []), ("both empty", [], []),
             ("one tuple each, same key", [(1, "r0")], [(1, "s0")]), ("one tuple each, different keys", [(1, "r0")], [(2, "s0")]),
             ("no key in common", [(i, "r%d" % i) for i in range(20)], [(i + 100, "s%d" % i) for i in range(20)]),
             ("one key only", [(7, "r%d" % i) for i in range(30)], [(7, "s%d" % i) for i in range(30)]),
             ("heavy skew in R", [(7 if i % 10 < 7 else i, "r%d" % i) for i in range(60)], rows(rnd, 40, 30, "s") + [(7, "s%d" % i) for i in range(100, 108)]),
             ("heavy skew in both", [(7 if i % 10 < 7 else i, "r%d" % i) for i in range(50)], [(7 if i % 10 < 6 else i + 3, "s%d" % i) for i in range(50)]),
             ("every key twice on each side", [(i // 2, "r%d" % i) for i in range(40)], [(i // 2, "s%d" % i) for i in range(40)]),
             ("keys are strings", [(("k%d" % (i % 9)), "r%d" % i) for i in range(30)], [(("k%d" % (i % 7)), "s%d" % i) for i in range(30)])]
    for label, r, s in cases:
        join_case(st, fn, P, B, r, s, label=" [%s]" % label)
    # small memory with a big skewed input: must still terminate and stay inside B
    r = [(7 if i % 4 else i, "r%d" % i) for i in range(80)]
    s = [(7 if i % 3 else i, "s%d" % i) for i in range(40)]
    join_case(st, fn, 4, 3, r, s, label=" [B = 3, skew]")
    return len(cases) + 1


def a_smj_degenerate(path):
    n = degenerate(load_module(path, "student_a"), "sort_merge_join")
    return "%d degenerate inputs (empty, one key, heavy skew, strings, B = 3): right pairs and <= B frames" % n


def a_ghj(path):
    st = load_module(path, "student_a")
    rnd = random.Random(64)
    specs = [(4, 6, 4, 9), (4, 6, 10, 30), (5, 8, 20, 50), (4, 12, 40, 100), (4, 8, 7, 20), (3, 10, 30, 30), (6, 9, 16, 40), (4, 20, 150, 150)]
    n = 0
    for P, B, r, s in uniform_cases(rnd, specs, 1.0):
        join_case(st, "grace_hash_join", P, B, r, s, band=ghj_band)
        n += 1
    return "%d random joins, R fitting and not fitting: right pairs, <= B frames, transfers N_R+N_S in memory, <= 3(N_R+N_S) + partial pages when partitioned" % n


def a_ghj_degenerate(path):
    n = degenerate(load_module(path, "student_a"), "grace_hash_join")
    return "%d degenerate inputs (empty, one key, heavy skew, strings, B = 3): right pairs, <= B frames, and it terminates" % n


# ============================================================================================ Part B
class StudentModel:
    """What the student sees: n, cards, predicates and join_cost (counted).  No size()."""

    def __init__(self, model, limit=None):
        self._m = model
        self._limit = limit
        self.n = model.n
        self.cards = list(model.cards)
        self.predicates = list(model.predicates)

    def join_cost(self, left, right):
        if self._limit is not None and self._m.calls >= self._limit:
            raise Fail("more than %d calls of join_cost with %d relations: that is far more than dynamic programming needs (n * 2^(n-1) = %d)" % (self._limit, self.n, self.n * 2 ** (self.n - 1)))
        return self._m.join_cost(left, right)


def random_model(rnd, n, kind):
    from optimiser import Model
    cards = [rnd.choice([3, 10, 50, 200, 1000, 5000, 20000]) for _ in range(n)]
    if kind == "chain":
        pairs = [(i, i + 1) for i in range(n - 1)]
    elif kind == "star":
        pairs = [(0, i) for i in range(1, n)]
    elif kind == "cycle":
        pairs = [(i, (i + 1) % n) for i in range(n)] if n > 2 else [(0, 1)]
    else:
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n) if rnd.random() < 0.35]
    preds = [(i, j, rnd.choice([2, 5, 10, 50, 100, 1000]), rnd.choice([2, 5, 10, 50, 100, 1000])) for i, j in pairs]
    return Model(cards, preds)


def check_source_b(path):
    src = open(path, encoding="utf-8").read()
    need(not re.search(r"^\s*(import|from)\s+optimiser\b", src, re.M), "your file imports optimiser.py, which holds the answer: write the search yourself")


def run_student_b(path, model, limit=None):
    st = load_module(path, "student_b")
    sm = StudentModel(model, limit)
    try:
        order = st.best_left_deep_order(sm)
    except NotImplementedError as e:
        raise Fail(str(e) or "not written yet")
    need(isinstance(order, (list, tuple)) and sorted(order) == list(range(model.n)), "the result %r is not a list holding each of the relations 0..%d exactly once" % (order, model.n - 1))
    return list(order)


def b_basic(path):
    from optimiser import Model, exhaustive_left_deep, plan_cost
    check_source_b(path)
    cases = [Model([5], []), Model([5, 7], []), Model([5, 7], [(0, 1, 5, 7)]), Model([100, 3, 50], []), Model([10, 20, 30], [(0, 1, 10, 20), (1, 2, 20, 30)]),
             Model([2, 5000, 2], [(0, 1, 2, 5000), (1, 2, 5000, 2)]), Model([9, 9, 9, 9], [(0, 1, 3, 3), (2, 3, 3, 3)])]
    for m in cases:
        order = run_student_b(path, m)
        best = exhaustive_left_deep(m)[0]
        need(plan_cost(m, order) == best, "relations %s, predicates %s: your order %s costs %s, the best costs %s" % (m.cards, m.predicates, order, plan_cost(m, order), best))
    return "%d small queries: one relation, two, no predicates (cross products), a pair of disconnected pairs" % len(cases)


def b_random(path):
    from optimiser import exhaustive_left_deep, plan_cost
    check_source_b(path)
    rnd = random.Random(65)
    n_ok = 0
    for t in range(150):
        n = rnd.randint(3, 7)
        kind = rnd.choice(["chain", "star", "cycle", "random"])
        m = random_model(rnd, n, kind)
        order = run_student_b(path, m)
        best = exhaustive_left_deep(m)[0]
        need(plan_cost(m, order) == best, "%s query, relations %s, predicates %s: your order %s costs %s, the best order costs %s" % (kind, m.cards, m.predicates, order, plan_cost(m, order), best))
        n_ok += 1
    return "%d random chain, star, cycle and random-graph queries with 3 to 7 relations: your order always costs as little as the best of all n! orders" % n_ok


def b_twelve(path):
    from optimiser import Model, dp_left_deep, plan_cost
    check_source_b(path)
    rnd = random.Random(66)
    worst = 0
    for kind in ("chain", "star", "cycle", "random"):
        m = random_model(rnd, 12, kind)
        want = dp_left_deep(Model(m.cards, m.predicates))[0]
        m.calls = 0
        order = run_student_b(path, m, 50000)
        need(plan_cost(m, order) == want, "%s query with 12 relations: your order costs %s, the best costs %s" % (kind, plan_cost(m, order), want))
        need(m.calls <= 50000, "%s query with 12 relations: %d calls of join_cost, at most 50,000 are allowed (n * 2^(n-1) = 24,576 is what the dynamic program needs)" % (kind, m.calls))
        worst = max(worst, m.calls)
    return "four queries with 12 relations: optimal, at most %d calls of join_cost (limit 50,000)" % worst


# ============================================================================================ Part C
def c_dataset(path, ds):
    import lab6_data as data
    import pgcourse as pg
    names = ["C%d.%d dataset %d: %s" % (ds, i, ds, t) for i, t in enumerate(("your file is valid", "q1 missing statistics, correlated predicates", "q2 function on the column", "q3 deep OFFSET", "q4 NOT IN"), 0)]
    out = []
    try:
        setup, queries = data.parse_file(path)
        data.check_setup(setup)
        for n in data.QUERY_NAMES:
            data.check_query(n, queries[n])
    except ValueError as e:
        return [(names[0], False, str(e))] + [(nm, False, "not checked: the file is not valid") for nm in names[1:]]
    db = "lab6_grade%d" % ds
    data.load(db, ds)
    # the expected answers, from the original queries (q4: from the reference rewrite, the original takes minutes)
    expected = {}
    for n in data.QUERY_NAMES:
        ref = data.REFERENCE_Q4 if n == "q4" else data.ORIGINAL[n]
        expected[n] = data.run_query(db, data.substitute(ref, ds))
    try:
        data.apply_setup(db, setup)
    except pg.PgError as e:
        return [(names[0], False, "your -- @setup failed: %s" % e)] + [(nm, False, "not checked") for nm in names[1:]]
    out.append((names[0], True, "%d setup statements" % len(setup)))
    for i, n in enumerate(data.QUERY_NAMES, 1):
        sql = data.substitute(queries[n], ds)
        try:
            got = data.run_query(db, sql)
            if sorted(got) != sorted(expected[n]) or (n == "q3" and got != expected[n]):
                out.append((names[i], False, "%s returns %s, the original returns %s" % (n, got[:3], expected[n][:3])))
                continue
            pages = data.pages(db, sql)
        except pg.PgError as e:
            out.append((names[i], False, "%s failed: %s" % (n, e)))
            continue
        if pages > data.BUDGET[n]:
            out.append((names[i], False, "%s touches %d pages, the budget is %d" % (n, pages, data.BUDGET[n])))
        else:
            out.append((names[i], True, "%s: same rows, %d pages (budget %d)" % (n, pages, data.BUDGET[n])))
    return out


# ============================================================================================ driver
CHECKS = [
    ("A1 external_sort: 2*N*passes transfers, packed output", "A", a_sort),
    ("A2 sort_merge_join: duplicates on both sides, transfer band", "A", a_smj),
    ("A3 sort_merge_join: empty, one key, heavy skew", "A", a_smj_degenerate),
    ("A4 grace_hash_join: in memory and partitioned, transfer band", "A", a_ghj),
    ("A5 grace_hash_join: empty, one key, heavy skew", "A", a_ghj_degenerate),
    ("B1 join order: tiny and degenerate queries", "B", b_basic),
    ("B2 join order: 150 random queries against brute force", "B", b_random),
    ("B3 join order: 12 relations, counted cost evaluations", "B", b_twelve),
    ("C dataset 1", "C", lambda p: c_dataset(p, 1)),
    ("C dataset 2", "C", lambda p: c_dataset(p, 2)),
]


def worker(index, path):
    name, part, fn = CHECKS[index]
    try:
        res = fn(path)
        if isinstance(res, list):
            for nm, ok, detail in res:
                print("%s\t%s\t%s" % ("OK" if ok else "FAIL", nm, detail.replace("\n", " ")))
        else:
            print("OK\t%s\t%s" % (name, res))
    except Fail as e:
        print("FAIL\t%s\t%s" % (name, e))
    except NotImplementedError as e:
        print("FAIL\t%s\t%s" % (name, str(e) or "not written yet"))
    except BaseException as e:
        print("FAIL\t%s\t%s: %s" % (name, type(e).__name__, str(e)[:240].replace("\n", " ")))


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--one":
        worker(int(sys.argv[2]), sys.argv[3])
        return 0
    args = sys.argv[1:]
    paths = {"A": args[0] if len(args) > 0 else os.path.join(HERE, "lab6_student.py"),
             "B": args[1] if len(args) > 1 else os.path.join(HERE, "lab6_optimiser.py"),
             "C": args[2] if len(args) > 2 else os.path.join(HERE, "lab6_tuning.sql")}
    ok_all = True
    for i, (name, part, fn) in enumerate(CHECKS):
        p = paths[part]
        if p == "-":                       # `-` instead of a file name: leave this part out (used when testing one part)
            continue
        if not os.path.exists(p):
            print("[FAIL] %s: file not found" % name)
            ok_all = False
            continue
        try:
            r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--one", str(i), os.path.abspath(p)], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=TIMEOUT[part], cwd=HERE)
            lines = [l for l in r.stdout.splitlines() if l.startswith(("OK\t", "FAIL\t"))]
            if not lines:
                lines = ["FAIL\t%s\tthe check printed nothing: %s" % (name, (r.stderr.strip().splitlines() or ["crashed"])[-1][:200])]
        except subprocess.TimeoutExpired:
            lines = ["FAIL\t%s\tstopped after %d seconds: an endless loop, or far too slow (for the joins: a partition that never gets smaller?)" % (name, TIMEOUT[part])]
        for l in lines:
            status, nm, detail = l.split("\t", 2)
            print("[%s] %s: %s" % ("PASS" if status == "OK" else "FAIL", nm, detail))
            ok_all = ok_all and status == "OK"
    print("RESULT: ALL PASS" if ok_all else "RESULT: SOME FAILED")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
