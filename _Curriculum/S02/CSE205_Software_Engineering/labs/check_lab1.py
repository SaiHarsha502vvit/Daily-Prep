#!/usr/bin/env python3
"""Check old booking output and the new summary-only feature."""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submission", type=Path)
    submission = parser.parse_args().submission.resolve()
    original = Path(__file__).resolve().parents[3] / "S01" / "CSE102_Programming_Fundamentals" / "project" / "check_project.py"
    compatibility = subprocess.run([sys.executable, original, submission], timeout=90)
    if compatibility.returncode != 0:
        print("[FAIL] existing CLI contract")
        print("RESULT: SOME FAILED")
        return 1

    with tempfile.TemporaryDirectory(prefix="b2-se-cli-change-") as folder:
        root = Path(folder).resolve(strict=True)
        if root.parent != Path(tempfile.gettempdir()).resolve(strict=True) or not root.name.startswith("b2-se-cli-change-"):
            raise RuntimeError("Could not validate lab scratch directory")
        sources = sorted(submission.glob("*.java"))
        subprocess.run(["javac", "-d", root, *sources], timeout=30, check=True)
        fixture = root / "batch.txt"
        fixture.write_text("A,3\nB,2\nA,1\n", encoding="utf-8")
        cases = [
            ("summary without detail", ["--summary-only", "4", fixture],
             (0, "remaining=1 accepted=1 refused=1 invalid=1\n", "")),
            ("missing file in summary mode", ["--summary-only", "4", root / "absent.txt"],
             (2, "", "cannot read file\n")),
            ("incomplete summary invocation", ["--summary-only", "4"],
             (2, "", "usage: BatchCli CAPACITY FILE\n")),
        ]
        failures = 0
        for name, args, expected in cases:
            result = subprocess.run(["java", "-cp", root, "BatchCli", *args], capture_output=True, text=True, timeout=30)
            actual = result.returncode, result.stdout, result.stderr
            if actual == expected:
                print(f"[PASS] {name}")
            else:
                failures += 1
                print(f"[FAIL] {name}: expected {expected!r}; got {actual!r}")
    print("RESULT: ALL PASS" if failures == 0 else "RESULT: SOME FAILED")
    return int(failures != 0)


if __name__ == "__main__":
    sys.exit(main())
