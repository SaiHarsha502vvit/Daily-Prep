#!/usr/bin/env python3
"""Grader of Lab 2.  Usage:  python check_lab2.py lab2_student.sql

Each of the 10 queries between the markers `-- t01` ... `-- t10` is run on 8 generated databases (one with a cycle in
the prerequisites, ties, duplicates, empty tables) and compared with an independent Python computation on the same
rows.  One [PASS] or [FAIL] line per task, then RESULT.  Needs ../lab1/sqlgrade.py and the course server.
"""
import os
import sys
from collections import deque
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lab1"))
import sqlgrade as G  # noqa: E402


def distances(T):
    """Shortest number of prerequisite steps from every cid to every course it needs (BFS; a cycle gives (c, c))."""
    adj = {}
    for c, r in T["prereq"]:
        adj.setdefault(c, []).append(r)
    out = {}
    for c in adj:
        seen, q = {}, deque((r, 1) for r in adj[c])
        while q:
            node, d = q.popleft()
            if node in seen:
                continue
            seen[node] = d
            for nxt in adj.get(node, []):
                q.append((nxt, d + 1))
        for r, d in seen.items():
            out[(c, r)] = d
    return out


def t01(T):
    return list(distances(T))


def t02(T):
    return [(c,) for (c, r) in distances(T) if c == r]


def t03(T):
    return [(c, r, d) for (c, r), d in distances(T).items()]


def best_grades(T):
    best = {}
    for s, c, a, g in T["exam"]:
        if g is not None:
            best[(c, s)] = min(best.get((c, s), g), g)
    return best


def t04(T):
    best = best_grades(T)
    out = []
    for (c, s), g in best.items():
        rank = 1 + sum(1 for (c2, s2), g2 in best.items() if c2 == c and g2 < g)
        out.append((c, s, g, rank))
    return out


def t05(T):
    out = []
    for c in {e[1] for e in T["exam"]}:
        rows = sorted((e for e in T["exam"] if e[1] == c and e[3] is not None), key=lambda e: (e[3], e[0], e[2]))
        out += [(c, e[0], e[2], e[3]) for e in rows[:2]]
    return out


def t06(T):
    out = []
    for a in {t[0] for t in T["txn"]}:
        total = 0
        for t in sorted((t for t in T["txn"] if t[0] == a), key=lambda t: (t[2], t[1])):
            total += t[3]
            out.append((a, t[1], t[2], t[3], total))
    return out


def islands(T):
    out = []
    for u in sorted({v[0] for v in T["visit"]}):
        days = sorted({v[1] for v in T["visit"] if v[0] == u})
        start = prev = days[0]
        for d in days[1:] + [None]:
            if d is None or d != prev + 1:
                out.append((u, start, prev, len([x for x in days if start <= x <= prev])))
                start = d
            prev = d
    return out


def t07(T):
    return islands(T)


def t08(T):
    out = []
    for u in sorted({v[0] for v in T["visit"]}):
        days = sorted({v[1] for v in T["visit"] if v[0] == u})
        out += [(u, a + 1, b - 1) for a, b in zip(days, days[1:]) if b - a > 1]
    return out


def t09(T):
    out = []
    for c in {e[1] for e in T["exam"] if e[3] is not None}:
        gs = sorted(e[3] for e in T["exam"] if e[1] == c and e[3] is not None)
        n = len(gs)
        out.append((c, gs[n // 2] if n % 2 else (gs[n // 2 - 1] + gs[n // 2]) / 2))
    return out


def t10(T):
    out = []
    for a in {t[0] for t in T["txn"]}:
        rows = sorted((t for t in T["txn"] if t[0] == a), key=lambda t: t[1])
        for i, t in enumerate(rows):
            win = [r[3] for r in rows[max(0, i - 2):i + 1]]
            out.append((a, t[1], G.round2(Decimal(sum(win)) / len(win))))
    return out


CHECKS = [
    G.Check("t01", "transitive prerequisites (cycle in one dataset)", t01),
    G.Check("t02", "courses that are their own prerequisite", t02),
    G.Check("t03", "fewest steps between two courses", t03),
    G.Check("t04", "rank with ties inside a group", t04),
    G.Check("t05", "top 2 per group with a tie-break", t05),
    G.Check("t06", "running balance with equal days", t06),
    G.Check("t07", "islands of consecutive days", t07),
    G.Check("t08", "gaps between visits", t08),
    G.Check("t09", "median without percentile functions", t09, forbid=r"percentile_|\bmode\s*\(", forbid_name="percentile_cont, percentile_disc or mode"),
    G.Check("t10", "moving average over the last 3 rows", t10),
]

if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.path.exists(sys.argv[1]):
        print("usage: python check_lab2.py lab2_student.sql")
        sys.exit(2)
    sys.exit(G.grade(sys.argv[1], CHECKS, G.lab2_datasets(), "lab2check"))
