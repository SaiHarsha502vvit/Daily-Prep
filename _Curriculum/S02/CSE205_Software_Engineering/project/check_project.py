#!/usr/bin/env python3
"""Verify that a versioned summary format preserves the existing booking CLI."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submission", type=Path)
    submission = parser.parse_args().submission.resolve()
    course = Path(__file__).resolve().parents[1]
    previous = subprocess.run([sys.executable, course / "labs/check_lab1.py", submission], timeout=120)
    if previous.returncode != 0:
        print("[FAIL] existing CLI contracts")
        print("RESULT: SOME FAILED")
        return 1

    with tempfile.TemporaryDirectory(prefix="b2-se-release-") as folder:
        root = Path(folder).resolve(strict=True)
        if root.parent != Path(tempfile.gettempdir()).resolve(strict=True) or not root.name.startswith("b2-se-release-"):
            raise RuntimeError("Could not validate project scratch directory")
        classes = root / "classes"
        classes.mkdir()
        subprocess.run(["javac", "-d", classes, *sorted(submission.glob("*.java"))], check=True, timeout=30)
        jar = root / "booking-candidate.jar"
        subprocess.run(["jar", "--create", "--file", jar, "--main-class", "BatchCli", "-C", classes, "."], check=True, timeout=30)
        batch = root / "batch.txt"
        batch.write_text("A,3\nB,2\nE,2\nA,1\n", encoding="utf-8")
        command = ["java", "-jar", jar, "--summary-json", "4"]
        report = subprocess.run([*command, batch], capture_output=True, text=True, timeout=30)
        expected = {"remaining": 1, "accepted": 1, "refused": 2, "invalid": 1}
        try:
            values = json.loads(report.stdout)
        except json.JSONDecodeError:
            values = None
        valid = (report.returncode == 0 and not report.stderr and len(report.stdout.splitlines()) == 1
                 and isinstance(values, dict) and values == expected and all(type(value) is int for value in values.values()))
        print(f"[{'PASS' if valid else 'FAIL'}] packaged JSON summary contains only the expected integer fields")
        if not valid:
            print(f"  exit={report.returncode}, stdout={report.stdout!r}, stderr={report.stderr!r}")

        missing = subprocess.run([*command, root / "missing.txt"], capture_output=True, text=True, timeout=30)
        error_ok = (missing.returncode, missing.stdout, missing.stderr) == (2, "", "cannot read file\n")
        print(f"[{'PASS' if error_ok else 'FAIL'}] missing JSON input preserves error and exit status")
    print("RESULT: ALL PASS" if valid and error_ok else "RESULT: SOME FAILED")
    return 0 if valid and error_ok else 1


if __name__ == "__main__":
    sys.exit(main())
