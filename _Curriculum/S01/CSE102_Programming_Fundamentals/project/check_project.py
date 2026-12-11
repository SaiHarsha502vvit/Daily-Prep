#!/usr/bin/env python3
"""Check a B1-PROG ticket batch CLI using fresh files and a compiled submission."""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submission", type=Path, help="directory containing BatchCli.java and any supporting sources")
    args = parser.parse_args()
    sources = sorted(args.submission.resolve().glob("*.java"))
    if not any(source.name == "BatchCli.java" for source in sources):
        print("[FAIL] Submission must contain BatchCli.java")
        print("RESULT: SOME FAILED")
        return 1

    with tempfile.TemporaryDirectory(prefix="b1-cli-project-") as folder:
        root = Path(folder).resolve(strict=True)
        if root.parent != Path(tempfile.gettempdir()).resolve(strict=True) or not root.name.startswith("b1-cli-project-"):
            raise RuntimeError("Could not validate project scratch directory")
        compiled = subprocess.run(["javac", "-d", root, *sources], capture_output=True, text=True, timeout=30)
        if compiled.returncode != 0:
            print(compiled.stderr, end="")
            print("RESULT: SOME FAILED")
            return 1

        sample = root / "sample batch.txt"
        sample.write_text("A,3\nB,8\nC,4\nA,1\nZ,0\nD,1\n", encoding="utf-8")
        empty = root / "empty.txt"
        empty.write_text("\n  \n", encoding="utf-8")
        invalid = root / "invalid.txt"
        invalid.write_text("\nE,2147483648\n E , 2 \nE,1\nF,\n9id,1\nG,1,2\n", encoding="utf-8")
        max_capacity = root / "large.txt"
        max_capacity.write_text("A,2147483647\nB,1\nA,1\n", encoding="utf-8")
        cases = [
            ("queue, exact fit and duplicates", ["7", sample], 0,
             "A ACCEPTED 4\nB REFUSED 4\nC ACCEPTED 0\nERROR line 4\nERROR line 5\nD REFUSED 0\n"
             "remaining=0 accepted=2 refused=2 invalid=2\n", ""),
            ("blank input", ["0", empty], 0, "remaining=0 accepted=0 refused=0 invalid=0\n", ""),
            ("validation and physical line numbers", ["2", invalid], 0,
             "ERROR line 2\nE ACCEPTED 0\nERROR line 4\nERROR line 5\nERROR line 6\nERROR line 7\n"
             "remaining=0 accepted=1 refused=0 invalid=5\n", ""),
            ("maximum capacity", ["2147483647", max_capacity], 0,
             "A ACCEPTED 0\nB REFUSED 0\nERROR line 3\nremaining=0 accepted=1 refused=1 invalid=1\n", ""),
            ("negative capacity", ["-1", empty], 2, "", "invalid capacity\n"),
            ("capacity overflow", ["2147483648", empty], 2, "", "invalid capacity\n"),
            ("missing file", ["5", root / "missing.txt"], 2, "", "cannot read file\n"),
            ("missing arguments", [], 2, "", "usage: BatchCli CAPACITY FILE\n"),
        ]
        failures = 0
        for name, cli_args, code, stdout, stderr in cases:
            result = subprocess.run(["java", "-cp", root, "BatchCli", *cli_args], capture_output=True, text=True, timeout=30)
            if (result.returncode, result.stdout, result.stderr) == (code, stdout, stderr):
                print(f"[PASS] {name}")
            else:
                print(f"[FAIL] {name}: expected {(code, stdout, stderr)!r}; got {(result.returncode, result.stdout, result.stderr)!r}")
                failures += 1
    print("RESULT: ALL PASS" if failures == 0 else "RESULT: SOME FAILED")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
