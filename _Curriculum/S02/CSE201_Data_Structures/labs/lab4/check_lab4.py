#!/usr/bin/env python3
"""Grader for Lab 4 (B2-ADS).  Usage:  python check_lab4.py [IndexedMinHeap.java]

Copies your IndexedMinHeap.java and the provided PrioCounter.java and Lab4Check.java into a temporary folder,
compiles them with javac and runs one test per JVM under a timeout.  Work is measured by COUNTING priority
comparisons (PrioCounter.less), never by wall-clock time; the timeout only stops endless loops.
Prints one [PASS]/[FAIL] line per check, then RESULT: ALL PASS or RESULT: SOME FAILED (exit 0 / 1).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = 90  # seconds per check; a hang or an accidental O(n^2) is reported as FAIL
JVM_FLAGS = ["-Xss1m", "-Xmx512m"]

CHECKS = [
    ("basic",           "Task 1-3 basics: hand-made scenario, misuse rejected, re-insertion"),
    ("random_small",    "Task 1-3 correctness: 300 random runs against a plain-array model, structure checked after every operation"),
    ("insert_bounds",   "Task 1 insert: n=100,000, each insert at most floor(log2 size) comparisons"),
    ("extract_bounds",  "Task 2 extractMin: n=100,000 in sorted order, each at most 2*floor(log2 size) comparisons"),
    ("decrease_bounds", "Task 3 decreaseKey: 200,000 decreases, each at most floor(log2 size) comparisons"),
    ("heapify_bounds",  "Task 4 heapify: n=100,000 random, increasing, decreasing, at most 2n comparisons"),
]
RULES = "Rules: comparisons through PrioCounter, no library queues or sorts, no threads, no reflection"


def strip_comments_and_strings(src):
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    src = re.sub(r"//[^\n]*", " ", src)
    return re.sub(r'"(\\.|[^"\\])*"', '""', src)


def rule_violations(src):
    code = strip_comments_and_strings(src)
    bad = []
    for pattern, label in [(r"\bPriorityQueue\b", "java.util.PriorityQueue"),
                           (r"\bArrays\s*\.\s*(parallel)?[sS]ort\b|\bCollections\s*\.\s*sort\b|\.sort\s*\(", "library sorts"),
                           (r"\bTreeMap\b|\bTreeSet\b", "TreeMap/TreeSet"),
                           (r"\bThread\b", "Thread"), (r"\bExecutor\w*\b", "executors"), (r"\bForkJoin\w*\b", "fork/join"),
                           (r"\bparallelStream\b|\.parallel\s*\(", "parallel streams"),
                           (r"\bjava\.lang\.reflect\b|\bsetAccessible\b|\bgetDeclaredField\b", "reflection")]:
        if re.search(pattern, code):
            bad.append(label)
    return bad


def main():
    student = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "IndexedMinHeap.java")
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

    work = tempfile.mkdtemp(prefix="lab4_")
    try:
        for name in ("PrioCounter.java", "Lab4Check.java"):
            shutil.copy(os.path.join(HERE, name), os.path.join(work, name))
        with open(os.path.join(work, "IndexedMinHeap.java"), "w", encoding="utf-8") as f:
            f.write(src)
        try:
            comp = subprocess.run([javac, "-encoding", "UTF-8", "-nowarn", "PrioCounter.java", "Lab4Check.java", "IndexedMinHeap.java"],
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
                    run = subprocess.run([java] + JVM_FLAGS + ["-cp", work, "Lab4Check", key], cwd=work,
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
