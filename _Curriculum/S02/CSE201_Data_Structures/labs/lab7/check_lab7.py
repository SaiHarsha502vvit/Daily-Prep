#!/usr/bin/env python3
"""Grader for Lab 7 (B2-ADS).  Usage:  python check_lab7.py [Lab7Student.java]

Copies your Lab7Student.java and the provided WeightedDigraph.java, ParentArray.java and Lab7Check.java into a
temporary folder, compiles them with javac and runs one test per JVM under a timeout (-Xss1m, -Xmx1g).  Work is
measured by COUNTING edge reads (WeightedDigraph.target) and by inspecting the union-find trees, never by
wall-clock time.  Prints one [PASS]/[FAIL] line per check, then RESULT: ALL PASS or RESULT: SOME FAILED
(exit 0 / 1).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = 90  # seconds per check; a hang or an accidental O(n^2) is reported as FAIL
JVM_FLAGS = ["-Xss1m", "-Xmx1g"]

CHECKS = [
    ("dij_small",      "A1 dijkstra: L12 examples, self-loops, parallel and zero-weight edges, unreachable vertices"),
    ("dij_random",     "A1 dijkstra: 400 random graphs certified, at most m edge reads"),
    ("dij_large",      "A1 dijkstra: n=100,000 m=500,000 certified, at most m edge reads"),
    ("dij_stale",      "A1 dijkstra: estimates improved many times, at most m edge reads (stale entries skipped)"),
    ("bf_small",       "A2 bellmanFord: L12 examples, unreachable cycles and edges, a path needing all n-1 rounds"),
    ("bf_random",      "A2 bellmanFord: 500 random graphs with negative weights, cycles confirmed independently"),
    ("uf_basic",       "B3 UnionFind: 10 elements, union return values and find answers"),
    ("uf_rank",        "B3 UnionFind: n=65,536, every tree height <= log2 n on three sequences"),
    ("uf_compress",    "B3 UnionFind: after find(x), x points directly at its root"),
    ("kruskal_small",  "B4 kruskal: L12 example, disconnected graph, negative weights, self-loop, parallel edges"),
    ("kruskal_random", "B4 kruskal: 300 random graphs with ties, forests checked against Prim"),
    ("kruskal_large",  "B4 kruskal: n=100,000 m=500,000 with weights anywhere in the int range"),
]
RULES = "Rules: no threads, no reflection"


def strip_comments_and_strings(src):
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    src = re.sub(r"//[^\n]*", " ", src)
    return re.sub(r'"(\\.|[^"\\])*"', '""', src)


def rule_violations(src):
    code = strip_comments_and_strings(src)
    bad = []
    for pattern, label in [(r"\bThread\b", "Thread"), (r"\bExecutor\w*\b", "executors"), (r"\bForkJoin\w*\b", "fork/join"),
                           (r"\bparallelStream\b|\.parallel\s*\(", "parallel streams"),
                           (r"\bjava\.lang\.reflect\b|\bsetAccessible\b|\bgetDeclaredField\b", "reflection")]:
        if re.search(pattern, code):
            bad.append(label)
    return bad


def main():
    student = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "Lab7Student.java")
    results = []
    javac, java = shutil.which("javac"), shutil.which("java")
    if not javac or not java:
        print("javac/java not found on the PATH: install a JDK 8 or newer")
        return 2
    try:
        with open(student, encoding="utf-8") as f:
            src = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print("cannot read %s: %s" % (student, e))
        return 2

    bad = rule_violations(src)
    results.append((RULES, not bad, "ok" if not bad else "found " + ", ".join(bad)))

    work = tempfile.mkdtemp(prefix="lab7_")
    try:
        for name in ("WeightedDigraph.java", "ParentArray.java", "Lab7Check.java"):
            shutil.copy(os.path.join(HERE, name), os.path.join(work, name))
        with open(os.path.join(work, "Lab7Student.java"), "w", encoding="utf-8") as f:
            f.write(src)
        try:
            comp = subprocess.run([javac, "-encoding", "UTF-8", "-nowarn", "WeightedDigraph.java", "ParentArray.java", "Lab7Check.java", "Lab7Student.java"],
                                  cwd=work, capture_output=True, text=True, timeout=120)
            compiled, msg = comp.returncode == 0, (comp.stdout + comp.stderr).strip()
        except subprocess.TimeoutExpired:
            compiled, msg = False, "javac timed out"
        if not compiled:
            first = msg.splitlines()[0] if msg else "compile error"
            print("compile error: " + first.encode("ascii", "replace").decode())
            for _, title in CHECKS:
                results.append((title, False, "does not compile"))
        else:
            for key, title in CHECKS:
                try:
                    run = subprocess.run([java] + JVM_FLAGS + ["-cp", work, "Lab7Check", key], cwd=work,
                                         capture_output=True, text=True, timeout=TIMEOUT)
                    lines = [l for l in run.stdout.splitlines() if l.startswith(("OK ", "FAIL "))]
                    if lines:
                        good, detail = lines[-1].startswith("OK "), lines[-1].split(" ", 1)[1]
                    else:
                        good, detail = False, "no result line (crash?): " + (run.stderr.strip().splitlines() or ["?"])[-1]
                except subprocess.TimeoutExpired:
                    good, detail = False, "timed out after %d s (too slow or an endless loop)" % TIMEOUT
                results.append((title, good, detail))
    finally:
        shutil.rmtree(work, ignore_errors=True)

    for title, good, detail in results:
        line = "[%s] %s: %s" % ("PASS" if good else "FAIL", title, detail)
        print(line.encode("ascii", "replace").decode())
    ok = all(good for _, good, _ in results)
    print("RESULT: " + ("ALL PASS" if ok else "SOME FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
