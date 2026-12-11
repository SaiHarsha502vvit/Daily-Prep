#!/usr/bin/env python3
"""Check that a student's test suite detects three wrong booking policies."""

from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent


def main():
    tests = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else HERE / "BatchCases.java"
    policy = (HERE / "BookingPolicy.java").read_text(encoding="utf-8")
    variants = {
        "correct": policy,
        "refuses exact fit": policy.replace("request <= remaining", "request < remaining"),
        "accepts negative requests": policy.replace("request > 0 && ", ""),
        "stops on a refusal": policy.replace("remaining -= request;", "remaining -= request;\n            } else {\n                break;"),
    }
    all_pass = True
    with tempfile.TemporaryDirectory(prefix="b1-test-lab-") as folder:
        root = Path(folder).resolve(strict=True)
        if root.parent != Path(tempfile.gettempdir()).resolve(strict=True) or not root.name.startswith("b1-test-lab-"):
            raise RuntimeError("Could not validate lab scratch directory")
        for index, (label, code) in enumerate(variants.items()):
            build = root / str(index)
            build.mkdir()
            source = build / "BookingPolicy.java"
            source.write_text(code, encoding="utf-8")
            compile_result = subprocess.run(["javac", "-d", build, source, tests], capture_output=True, text=True, timeout=30)
            if compile_result.returncode != 0:
                print(compile_result.stderr, end="")
                print("RESULT: SOME FAILED")
                return 1
            result = subprocess.run(["java", "-cp", build, "BatchCases"], capture_output=True, text=True, timeout=30)
            passed = result.returncode == 0 if label == "correct" else (
                result.returncode == 1 and "AssertionError" in result.stderr
            )
            print(f"[{'PASS' if passed else 'FAIL'}] {label}")
            if not passed:
                print(result.stderr, end="")
            all_pass = all_pass and passed
    print("RESULT: ALL PASS" if all_pass else "RESULT: SOME FAILED")
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
