"""Run a local Python assessment in a child and confirm the tests finished."""
import importlib.util
from pathlib import Path
import secrets
import subprocess
import sys
import unittest


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(checker_path, tests, setup):
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "--worker":
        sys.dont_write_bytecode = True
        setup(load_module("candidate", Path(args[1])))
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests)
        expected = suite.countTestCases()
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful() or result.testsRun != expected:
            return 1
        print(sys.stdin.readline().strip(), flush=True)
        return 0

    if args in (["-h"], ["--help"]):
        print(f"Usage: python {Path(checker_path).name} PATH_TO_YOUR_COPY")
        return 0
    if len(args) != 1:
        raise SystemExit(f"Usage: python {Path(checker_path).name} PATH_TO_YOUR_COPY")
    marker = f"Completed assessment {secrets.token_hex(16)}"
    try:
        process = subprocess.run(
            [sys.executable, str(Path(checker_path).resolve()), "--worker", args[0]],
            input=marker + "\n", stdout=subprocess.PIPE, text=True, timeout=15,
        )
    except subprocess.TimeoutExpired:
        raise SystemExit("Submission timed out after 15 seconds.") from None

    lines = process.stdout.splitlines()
    completed = bool(lines) and lines[-1] == marker
    for line in lines[:-1] if completed else lines:
        print(line)
    if process.returncode != 0 or not completed:
        raise SystemExit("Submission did not complete the assessment successfully.")
    print("Assessment checks passed.")
    return 0
