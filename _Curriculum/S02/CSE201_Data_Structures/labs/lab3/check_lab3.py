"""Checker for Lab 3.  Usage:  python check_lab3.py Lab3Student.java

Copies your .java file and the provided classes to a temporary folder, compiles them with javac,
runs the harness with java under a timeout, and checks correctness and comparison COUNTS
(never wall time).  Prints one [PASS]/[FAIL] line per check, then RESULT: ALL PASS or
RESULT: SOME FAILED, and exits 0 or 1.
"""
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROVIDED = ["Item.java", "CountingComparator.java", "Lab3Harness.java"]
RUN_TIMEOUT = 30      # seconds per harness launch: a hang counts as FAIL, never blocks the grader
hung = set()          # algorithms that already timed out: later checks for them fail at once
BIG = 2_000_000       # comparison limit used for pure correctness runs (stops quadratic code early)

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print("[%s] %s%s" % ("PASS" if ok else "FAIL", name, (": " + detail) if detail else ""))


def harness(tmp, algo, kind, n, seeds, limit):
    """Run one harness launch. Returns ('OK', avg, max) or ('FAIL', reason)."""
    if algo in hung:
        return ("FAIL", "skipped: an earlier run of %s timed out" % algo)
    try:
        p = subprocess.run(["java", "-cp", tmp, "Lab3Harness", algo, kind, str(n), str(seeds), str(limit)],
                           capture_output=True, text=True, timeout=RUN_TIMEOUT)
    except subprocess.TimeoutExpired:
        hung.add(algo)
        return ("FAIL", "timed out after %d s (infinite loop?)" % RUN_TIMEOUT)
    out = (p.stdout.strip().splitlines() or [""])[-1]
    if out.startswith("OK "):
        _, avg, mx = out.split()
        return ("OK", int(avg), int(mx))
    return ("FAIL", out[5:] if out.startswith("FAIL ") else (out or p.stderr.strip()[:200] or "no output"))


def strip_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


def main():
    if len(sys.argv) < 2:
        print("usage: python check_lab3.py Lab3Student.java")
        return 2
    student = os.path.abspath(sys.argv[1])
    with open(student, encoding="utf-8") as f:
        src = f.read()
    tmp = tempfile.mkdtemp(prefix="lab3_")
    try:
        for name in PROVIDED:
            shutil.copy(os.path.join(HERE, name), tmp)
        shutil.copy(student, os.path.join(tmp, "Lab3Student.java"))   # the class is always Lab3Student
        try:
            comp = subprocess.run(["javac", "-encoding", "UTF-8", "-d", tmp] +
                                  [os.path.join(tmp, f) for f in PROVIDED + ["Lab3Student.java"]],
                                  capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            check("compiles", False, "javac timed out")
            return finish()
        if comp.returncode != 0:
            check("compiles", False, "\n" + comp.stderr.strip()[:600])
            return finish()
        check("compiles", True, "javac accepted Lab3Student.java")

        banned = re.search(r"\bArrays\s*\.\s*(parallelSort|sort)\b|\bCollections\s*\.\s*sort\b|\.sort\s*\(|\bsorted\s*\("
                           r"|\bPriorityQueue\b|\bTreeMap\b|\bTreeSet\b", strip_comments(src))
        check("no library sort used", banned is None, banned.group(0) if banned else "")

        # ---- A: merge sort ----
        for kind, n in [("empty", 0), ("one", 1), ("equal", 1000), ("sorted", 1000), ("reverse", 1000),
                        ("dups", 1000), ("random", 1000)]:
            r = harness(tmp, "merge", kind, n, 3, BIG)
            check("A mergeSort correct and stable, %s (n=%d)" % (kind, n), r[0] == "OK", r[1] if r[0] == "FAIL" else "")
        bad, worst = [], 0
        for kind, n in [("sorted", 1000), ("reverse", 1000), ("equal", 1000), ("dups", 1000), ("random", 1000), ("random", 1001)]:
            bound = n * math.ceil(math.log2(n))
            r = harness(tmp, "merge", kind, n, 5, bound)
            if r[0] != "OK":
                bad.append("%s n=%d: %s" % (kind, n, r[1]))
            else:
                worst = max(worst, r[2])
        check("A mergeSort uses at most n*ceil(log2 n) comparisons (bound 10000 for n=1000)", not bad,
              bad[0] if bad else "largest count seen %d" % worst)
        r = harness(tmp, "merge", "random", 1000, 5, BIG)
        lower = 8500         # at most 2**8500 of the 1000! > 2**8529 orders can be sorted with 8500 comparisons or fewer (L06, section 11)
        check("A mergeSort count on random input is at least %d (you must count through c.compare; log2 1000! = 8529.4)" % lower,
              r[0] == "OK" and r[1] >= lower, ("average %d" % r[1]) if r[0] == "OK" else r[1])

        # ---- B: quicksort ----
        for kind, n in [("empty", 0), ("one", 1), ("equal", 1000), ("sorted", 1000), ("reverse", 1000),
                        ("dups", 1000), ("random", 1000)]:
            r = harness(tmp, "quick", kind, n, 3, BIG)
            check("B quickSort correct, %s (n=%d)" % (kind, n), r[0] == "OK", r[1] if r[0] == "FAIL" else "")
        n = 10000
        lim = int(2.5 * n * math.log2(n))
        for kind in ["sorted", "reverse", "random"]:
            r = harness(tmp, "quick", kind, n, 5, lim)
            check("B quickSort %s, n=%d: at most 2.5*n*log2 n = %d comparisons per run" % (kind, n, lim), r[0] == "OK",
                  ("max %d" % r[2]) if r[0] == "OK" else r[1])
        r = harness(tmp, "quick", "equal", n, 5, 3 * n)
        check("B quickSort all equal, n=%d: at most 3n = %d comparisons (3-way partition)" % (n, 3 * n), r[0] == "OK",
              ("max %d" % r[2]) if r[0] == "OK" else r[1])
        r = harness(tmp, "quick", "dups", n, 5, 8 * n)
        check("B quickSort 10 distinct keys, n=%d: at most 8n = %d comparisons" % (n, 8 * n), r[0] == "OK",
              ("max %d" % r[2]) if r[0] == "OK" else r[1])

        # ---- C: quickselect ----
        for kind, n in [("one", 1), ("equal", 1000), ("sorted", 1000), ("reverse", 1000),
                        ("dups", 1000), ("random", 1000)]:
            r = harness(tmp, "select", kind, n, 40, BIG)
            check("C quickSelect correct, %s (n=%d, 40 trials)" % (kind, n), r[0] == "OK", r[1] if r[0] == "FAIL" else "")
        n = 10000
        for kind in ["random", "sorted", "reverse", "dups"]:
            r = harness(tmp, "select", kind, n, 40, 15 * n)
            good = r[0] == "OK" and r[1] <= 6 * n
            check("C quickSelect %s, n=%d: average over 40 trials at most 6n = %d" % (kind, n, 6 * n), good,
                  ("average %d, max %d" % (r[1], r[2])) if r[0] == "OK" else r[1])
        r = harness(tmp, "select", "equal", n, 40, 3 * n)
        check("C quickSelect all equal, n=%d: at most 3n = %d comparisons" % (n, 3 * n), r[0] == "OK",
              ("max %d" % r[2]) if r[0] == "OK" else r[1])
        return finish()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def finish():
    passed = all(results)
    print("RESULT:", "ALL PASS" if passed else "SOME FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
