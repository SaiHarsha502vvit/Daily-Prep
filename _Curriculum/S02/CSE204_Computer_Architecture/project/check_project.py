"""Check integration of the three existing lab models."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest


BASELINE = {
    "clock_ps": 250, "branch_initial": 1, "branch_penalty": 4,
    "line_bytes": 8, "sets": 1, "ways": 2, "write_back": True, "write_allocate": True,
    "fill_cycles": 20, "write_byte_cycles": 2, "tlb_entries": 2, "tagged": True,
    "walk_cycles": 30, "fault_cycles": 300,
}

TRACE = (
    (("load", 1, (10,)), ("alu", 2, (1,)), ("store", None, (10, 2))),
    "TTNT",
    (("R", 0), ("W", 0), ("R", 8), ("R", 16)),
    ((1, 0), (2, 0), (1, 0), (2, 1)),
    frozenset(((1, 0), (2, 0))),
)

EXPECTED = {
    "branch_misses": 2, "read_bytes": 24, "write_bytes": 8, "walks": 2, "faults": 1,
    "pipeline_cycles": 8, "branch_cycles": 8, "cache_cycles": 76, "translation_cycles": 360,
    "total_cycles": 452, "elapsed_ps": 113000,
}


class BudgetTests(unittest.TestCase):
    def test_baseline_and_untouched_config(self):
        config = BASELINE.copy()
        self.assertEqual(candidate.evaluate(*TRACE, config), EXPECTED)
        self.assertEqual(config, BASELINE)

    def test_faster_clock_with_more_cycles(self):
        config = dict(BASELINE, clock_ps=200, branch_penalty=6, write_back=False,
                      write_allocate=False, tagged=False)
        self.assertEqual(candidate.evaluate(*TRACE, config), {
            **EXPECTED, "write_bytes": 1, "walks": 3,
            "branch_cycles": 12, "cache_cycles": 62, "translation_cycles": 390,
            "total_cycles": 472, "elapsed_ps": 94400,
        })

    def test_empty_trace(self):
        result = candidate.evaluate((), "", (), (), frozenset(), BASELINE)
        self.assertEqual(result, dict.fromkeys(EXPECTED, 0))

    def test_no_allocation_and_only_translation_fault(self):
        config = dict(BASELINE, write_back=False, write_allocate=False)
        result = candidate.evaluate((), "", (("W", 0),), ((1, 0),), set(), config)
        self.assertEqual(result, {
            **dict.fromkeys(EXPECTED, 0), "write_bytes": 1, "faults": 1,
            "cache_cycles": 2, "translation_cycles": 300,
            "total_cycles": 302, "elapsed_ps": 75500,
        })

    def test_generated_price_changes_hold_event_counts(self):
        for price in (0, 1, 13, 100):
            extra_cycles = (price - 20) * 3
            config = dict(BASELINE, fill_cycles=price, clock_ps=123)
            with self.subTest(price=price):
                self.assertEqual(candidate.evaluate(*TRACE, config), {
                    **EXPECTED, "cache_cycles": 76 + extra_cycles,
                    "total_cycles": 452 + extra_cycles, "elapsed_ps": (452 + extra_cycles) * 123,
                })


COMPLETION = "Verified architecture budget passed."


def run_candidate(path):
    global candidate
    sys.dont_write_bytecode = True
    labs = Path(__file__).resolve().parents[1] / "labs"
    for number in range(1, 4):
        sys.path.insert(0, str(labs / f"lab{number}" / "reference"))
    spec = importlib.util.spec_from_file_location("candidate", path)
    candidate = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(candidate)
    except SystemExit as error:
        raise SystemExit("Candidate exited before the checker could run") from error
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BudgetTests)
    expected_tests = suite.countTestCases()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.testsRun != expected_tests:
        return 1
    print(COMPLETION, flush=True)
    return 0


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--candidate":
        return run_candidate(Path(sys.argv[2]))
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python check_project.py PATH_TO_YOUR_COPY")
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--candidate", sys.argv[1]],
        stdout=subprocess.PIPE, text=True,
    )
    print(result.stdout, end="")
    if result.returncode != 0 or COMPLETION not in result.stdout.splitlines():
        raise SystemExit("Submission did not complete the budget checks successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
