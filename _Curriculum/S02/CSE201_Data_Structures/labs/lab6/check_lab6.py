#!/usr/bin/env python3
"""Grader for Lab 6 (B2-ADS).  Usage:  python check_lab6.py [Lab6Student.java]

Copies your Lab6Student.java and the provided Digraph.java and Lab6Check.java into a temporary folder,
compiles them with javac and runs one test per JVM under a timeout, with a 1 MB thread stack (-Xss1m) so that
recursion once per vertex fails on the deep tests.  Work is measured by COUNTING edge reads (Digraph.target),
never by wall-clock time.  Prints one [PASS]/[FAIL] line per check, then RESULT: ALL PASS or RESULT: SOME FAILED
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
    ("bfs_small",   "Task 1 bfs: hand-made graphs, including a long first branch and a direct edge"),
    ("bfs_random",  "Task 1 bfs: 400 random digraphs, distances certified, at most m edge reads"),
    ("bfs_large",   "Task 1 bfs: n=200,000 m=1,000,000, at most m edge reads"),
    ("topo_small",  "Task 2 topologicalOrder: course DAG, cycles, self-loop, empty and edgeless graphs"),
    ("topo_random", "Task 2 topologicalOrder: 300 random DAGs, 300 planted cycles, large DAG, at most 2m edge reads"),
    ("topo_deep",   "Task 2 topologicalOrder: path of 1,000,000 vertices, with and without a back edge"),
    ("scc_small",   "Task 3 components: lecture graph, the 2->1 trap, 400 random digraphs vs brute force"),
    ("scc_deep",    "Task 3 components: path and cycle of 1,000,000 vertices"),
    ("scc_large",   "Task 3 components: n=200,000 m=1,000,000 vs an independent algorithm, at most 3m edge reads"),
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
    student = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "Lab6Student.java")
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

    work = tempfile.mkdtemp(prefix="lab6_")
    try:
        for name in ("Digraph.java", "Lab6Check.java"):
            shutil.copy(os.path.join(HERE, name), os.path.join(work, name))
        with open(os.path.join(work, "Lab6Student.java"), "w", encoding="utf-8") as f:
            f.write(src)
        try:
            comp = subprocess.run([javac, "-encoding", "UTF-8", "-nowarn", "Digraph.java", "Lab6Check.java", "Lab6Student.java"],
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
                    run = subprocess.run([java] + JVM_FLAGS + ["-cp", work, "Lab6Check", key], cwd=work,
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
