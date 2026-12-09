#!/usr/bin/env python3
"""Grader for Lab 1 (B2-ADS).  Usage:  python check_lab1.py [Lab1Student.java]

Copies your Lab1Student.java and the provided Mem.java and Lab1Check.java into a temporary
folder, compiles them with javac and runs one test per JVM under a timeout.  Complexity is
measured by COUNTING element copies (Mem.copy), never by wall-clock time.
Prints one [PASS]/[FAIL] line per check, then RESULT: ALL PASS or RESULT: SOME FAILED (exit 0 / 1).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = 60  # seconds per check; a hang or an accidental O(n^2) is reported as FAIL

CHECKS = [
    ("ga_basic",         "GrowableArray: append, get, set, removeLast on 1000 elements"),
    ("ga_bounds",        "GrowableArray: bad indices and empty removal throw the right exceptions"),
    ("ga_capacity",      "GrowableArray: capacity doubles when full and halves at size <= capacity/4"),
    ("ga_random",        "GrowableArray: 200000 random operations match java.util.ArrayList, copies <= 2/op"),
    ("ga_append_copies", "GrowableArray: 100000 appends need at most 2n element copies"),
    ("ga_thrash",        "GrowableArray: operations on the shrink boundaries do not thrash"),
    ("dq_basic",         "CircularDeque: queue, stack and reverse-queue order"),
    ("dq_wrap_first",    "CircularDeque: addFirst wraps below index 0 and growth keeps the order"),
    ("dq_empty",         "CircularDeque: empty and full are told apart; exceptions on empty"),
    ("dq_wrap_resize",   "CircularDeque: resizing a wrapped, full buffer keeps the logical order"),
    ("dq_random",        "CircularDeque: 300000 random operations match java.util.ArrayDeque, copies <= 2/op"),
    ("dq_steady_queue",  "CircularDeque: a steady queue of 50000 elements needs no copying"),
    ("dq_thrash",        "CircularDeque: operations on the shrink boundaries do not thrash"),
]
RULES = "Rules: arrays come from Mem.alloc and elements move with Mem.copy only"


def strip_comments_and_strings(src):
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    src = re.sub(r"//[^\n]*", " ", src)
    return re.sub(r'"(\\.|[^"\\])*"', '""', src)


def rule_violations(src):
    code = strip_comments_and_strings(src)
    bad = []
    for pattern, label in [(r"\barraycopy\b", "System.arraycopy"), (r"\bcopyOf(Range)?\b", "Arrays.copyOf"),
                           (r"\.clone\s*\(", "clone()"), (r"\bnew\s+int\s*\[", "new int[...]")]:
        if re.search(pattern, code):
            bad.append(label)
    return bad


def main():
    student = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "Lab1Student.java")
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

    work = tempfile.mkdtemp(prefix="lab1_")
    try:
        for name in ("Mem.java", "Lab1Check.java"):
            shutil.copy(os.path.join(HERE, name), os.path.join(work, name))
        with open(os.path.join(work, "Lab1Student.java"), "w", encoding="utf-8") as f:
            f.write(src)
        try:
            comp = subprocess.run([javac, "-encoding", "UTF-8", "-nowarn", "Mem.java", "Lab1Check.java", "Lab1Student.java"],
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
                    run = subprocess.run([java, "-Xmx512m", "-cp", work, "Lab1Check", key], cwd=work,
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
