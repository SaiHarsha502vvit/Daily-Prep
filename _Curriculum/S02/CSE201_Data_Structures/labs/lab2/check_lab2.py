"""Checker for Lab 2 (B2-ADS). Usage: python check_lab2.py OpenHashMap.java

Copies your OpenHashMap.java and the provided classes (Probes, ProbeTable, Lab2Hash, Lab2Check) to a
temporary folder, compiles them with javac, and runs each check in its own JVM under a timeout.
Prints one [PASS]/[FAIL] line per check, then RESULT: ALL PASS or RESULT: SOME FAILED.
Exit code 0 when everything passes, 1 otherwise.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROVIDED = ["Probes.java", "ProbeTable.java", "Lab2Hash.java", "Lab2Check.java"]
CHECKS = [
    ("basic", "put, get, overwrite, remove and size behave as specified"),
    ("random_ops", "500,000 random operations agree with java.util.HashMap"),
    ("cluster", "deleting inside a cluster, then lookup, update and reinsert"),
    ("negative_keys", "keys whose hash is negative (including Integer.MIN_VALUE)"),
    ("resize", "growth keeps every entry and keeps the live load at most 1/2"),
    ("probes_random", "average probes stay bounded for random keys"),
    ("probes_stride", "average probes stay bounded for keys that are multiples of 1024"),
    ("churn", "200,000 delete/insert steps: tombstones are cleaned, probes stay bounded"),
]
TIMEOUT_SECONDS = int(os.environ.get("LAB2_TIMEOUT", "120"))   # LAB2_TIMEOUT only shortens the wait when you test the checker itself


def main():
    student = sys.argv[1] if len(sys.argv) > 1 else "OpenHashMap.java"
    if not os.path.isfile(student):
        print("cannot find", student)
        return 1
    javac, java = shutil.which("javac"), shutil.which("java")
    if not javac or not java:
        print("javac and java must be on the PATH (a JDK 8 or newer is required)")
        return 1
    results = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for name in PROVIDED:
            shutil.copy(os.path.join(HERE, name), tmp)
        shutil.copy(student, os.path.join(tmp, "OpenHashMap.java"))
        try:
            comp = subprocess.run([javac, "-encoding", "UTF-8", "-d", tmp] + [os.path.join(tmp, f) for f in PROVIDED + ["OpenHashMap.java"]],
                                  capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            comp = None
        if comp is None or comp.returncode != 0:
            msg = "javac timed out" if comp is None else (comp.stderr.strip().splitlines() or ["compile error"])[0]
            if comp is not None:
                print(comp.stderr.strip())
            for name, _ in CHECKS:
                results.append((name, False, "does not compile: " + msg))
        else:
            for name, what in CHECKS:
                try:
                    run = subprocess.run([java, "-cp", tmp, "Lab2Check", name], capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
                    lines = [l for l in run.stdout.splitlines() if l.startswith(("PASS|", "FAIL|"))]
                    if lines:
                        verdict, detail = lines[-1].split("|", 1)
                        results.append((name, verdict == "PASS", detail))
                    else:
                        results.append((name, False, "no result printed; " + (run.stderr.strip().splitlines() or ["JVM exited silently"])[0]))
                except subprocess.TimeoutExpired:
                    results.append((name, False, "timed out after %d s (an endless loop?)" % TIMEOUT_SECONDS))
    for name, ok, detail in results:
        print("[%s] %s: %s" % ("PASS" if ok else "FAIL", name, detail))
    passed = all(ok for _, ok, _ in results)
    print("RESULT:", "ALL PASS" if passed else "SOME FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
