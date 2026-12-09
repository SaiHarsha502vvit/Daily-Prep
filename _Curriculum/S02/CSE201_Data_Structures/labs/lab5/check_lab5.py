#!/usr/bin/env python3
"""Grader for Lab 5 (B2-ADS).  Usage:  python check_lab5.py [Lab5Student.java]

Copies your Lab5Student.java and the provided Node.java, Rot.java, AvlMap.java and Lab5Check.java into a
temporary folder, compiles them with javac and runs one test per JVM under a timeout, with a 1 MB thread
stack (-Xss1m).  Correctness is compared with java.util.TreeMap; the tree is inspected through Node.
Work is measured by COUNTING rotations (Rot.count), never by wall-clock time.  Prints one [PASS]/[FAIL] line
per check, then RESULT: ALL PASS or RESULT: SOME FAILED (exit 0 / 1).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = 120  # seconds per check; only stops hangs and accidental O(n^2) behaviour
JVM_FLAGS = ["-Xss1m", "-Xmx1g"]

CHECKS = [
    ("shapes",       "Task 1 shapes: four rotation cases, empty map, replace, removal kinds"),
    ("random_small", "Task 2 random: 300 random sequences vs TreeMap, structure after every operation"),
    ("adversarial",  "Task 3 adversarial: ascending, descending, alternating, organ pipe; insert then remove"),
    ("removals",     "Task 4 removals: random-order removal with structure check, sliding window"),
    ("perfect",      "Task 5 rotations: ascending 2^k-1 keys give perfect trees, replacement never rotates"),
    ("large",        "Task 6 large: 1,000,000 keys, height bound, keys(), remove half, ceiling"),
]
RULES = "Rules: rotate only through Rot, no library trees, threads or reflection"


def strip_comments_and_strings(src):
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    src = re.sub(r"//[^\n]*", " ", src)
    return re.sub(r'"(\\.|[^"\\])*"', '""', src)


def rule_violations(src):
    code = strip_comments_and_strings(src)
    bad = []
    for pattern, label in [(r"\bThread\b", "Thread"), (r"\bExecutor\w*\b", "executors"), (r"\bForkJoin\w*\b", "fork/join"),
                           (r"\bparallelStream\b|\.parallel\s*\(", "parallel streams"),
                           (r"\bjava\.lang\.reflect\b|\bsetAccessible\b|\bgetDeclaredField\b", "reflection"),
                           (r"\bTreeMap\b|\bTreeSet\b|\bConcurrentSkipList\w*\b|\bNavigableMap\b|\bSortedMap\b", "a library tree")]:
        if re.search(pattern, code):
            bad.append(label)
    if not (re.search(r"\bRot\s*\.\s*rotateLeft\b", code) and re.search(r"\bRot\s*\.\s*rotateRight\b", code)):
        bad.append("no calls of Rot.rotateLeft and Rot.rotateRight")
    return bad


def main():
    student = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "Lab5Student.java")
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

    work = tempfile.mkdtemp(prefix="lab5_")
    try:
        provided = ("Node.java", "Rot.java", "AvlMap.java", "Lab5Check.java")
        for name in provided:
            shutil.copy(os.path.join(HERE, name), os.path.join(work, name))
        with open(os.path.join(work, "Lab5Student.java"), "w", encoding="utf-8") as f:
            f.write(src)
        try:
            comp = subprocess.run([javac, "-encoding", "UTF-8", "-nowarn"] + list(provided) + ["Lab5Student.java"],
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
                    run = subprocess.run([java] + JVM_FLAGS + ["-cp", work, "Lab5Check", key], cwd=work,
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
