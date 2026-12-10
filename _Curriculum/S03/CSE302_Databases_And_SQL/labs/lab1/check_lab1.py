#!/usr/bin/env python3
"""Grader of Lab 1.  Usage:  python check_lab1.py lab1_student.sql

Each of the 13 queries between the markers `-- q01` ... `-- q13` is run on 9 generated databases (empty tables, NULLs,
ties, retakes, a professor without courses, ...) and its rows are compared with an independent Python computation on
the same rows.  One [PASS] or [FAIL] line per query, then RESULT.  Needs the course server (it is started if needed).
"""
import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sqlgrade as G  # noqa: E402

PASS_LIMIT = Decimal("4.0")


def passed_rows(T):
    return [e for e in T["exam"] if e[3] is not None and e[3] <= PASS_LIMIT]


def q01(T):
    return [(s[0], s[1]) for s in T["student"] if s[3] >= 2023]


def q02(T):
    rows = [(c[0], c[2]) for c in T["course"] if c[2] >= 5]
    return sorted(rows, key=lambda r: (-r[1], r[0]))


def q03(T):
    return [(m,) for m in {s[2] if s[2] is not None else "undeclared" for s in T["student"]}]


def q04(T):
    return [(s[0],) for s in T["student"] if s[2] != "CS"]          # Python: None != 'CS' is True, as IS DISTINCT FROM


def q05(T):
    return [(s[0], sum(1 for e in T["enrolment"] if e[0] == s[0])) for s in T["student"]]


def q06(T):
    taken = {e[1] for e in T["enrolment"]}
    return [(c[0],) for c in T["course"] if c[0] not in taken]


def q07(T):
    teaching = {c[3] for c in T["course"] if c[3] is not None}
    return [(p[0],) for p in T["professor"] if p[0] not in teaching]


def q08(T):
    names = {p[0]: p[1] for p in T["professor"]}
    rows = [(c[0], names[c[3]] if c[3] in names else "unstaffed") for c in T["course"]]
    return sorted(rows, key=lambda r: r[0])


def q09(T):
    ps = passed_rows(T)
    return [(c[0], len({e[0] for e in ps if e[1] == c[0]})) for c in T["course"]]


def q10(T):
    mine = [c[0] for c in T["course"] if c[3] == 1]
    ps = {(e[0], e[1]) for e in passed_rows(T)}
    return [(s[0],) for s in T["student"] if all((s[0], c) in ps for c in mine)]


def q11(T):
    credits = {c[0]: c[2] for c in T["course"]}
    ps = {(e[0], e[1]) for e in passed_rows(T)}
    return [(s[0], sum(credits[c] for (sid, c) in ps if sid == s[0])) for s in T["student"]]


def q12(T):
    return [(s[0], sum(1 for e in T["enrolment"] if e[0] == s[0]), sum(1 for e in passed_rows(T) if e[0] == s[0])) for s in T["student"]]


def q13(T):
    out = []
    for c in T["course"]:
        ex = [e for e in T["exam"] if e[1] == c[0]]
        gr = [e[3] for e in ex if e[3] is not None]
        out.append((c[0], len(ex), len(gr), G.round2(sum(gr) / len(gr)) if gr else None))
    return out


CHECKS = [
    G.Check("q01", "filter and project", q01),
    G.Check("q02", "ORDER BY with a fixed order", q02, ordered=True),
    G.Check("q03", "DISTINCT and COALESCE", q03),
    G.Check("q04", "NULL in a comparison", q04),
    G.Check("q05", "outer join and count of a column", q05),
    G.Check("q06", "anti-join (course without enrolment)", q06),
    G.Check("q07", "anti-join with NULL in the subquery", q07),
    G.Check("q08", "outer join with a default", q08, ordered=True),
    G.Check("q09", "count distinct over a filtered join, zero kept", q09),
    G.Check("q10", "division: passed every course of professor 1", q10),
    G.Check("q11", "fan-out safe sum over distinct passed courses", q11),
    G.Check("q12", "two child tables of one parent", q12),
    G.Check("q13", "aggregates and NULL", q13),
]

if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.path.exists(sys.argv[1]):
        print("usage: python check_lab1.py lab1_student.sql")
        sys.exit(2)
    sys.exit(G.grade(sys.argv[1], CHECKS, G.lab1_datasets(), "lab1check"))
