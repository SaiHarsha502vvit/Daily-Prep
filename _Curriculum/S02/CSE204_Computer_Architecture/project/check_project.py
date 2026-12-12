"""Check integration of the three existing lab models."""
import copy
from pathlib import Path
from random import Random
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


    def test_varied_workloads_and_inputs_preserved(self):
        rng = Random(405)
        for case in range(300):
            resident = {(context, page) for context in range(3) for page in range(4)
                        if rng.randrange(2)}
            trace = (
                [(kind, None if kind == "store" else rng.randrange(5),
                  tuple(rng.randrange(5) for _ in range(2)))
                 for kind in (rng.choice(("alu", "load", "store"))
                              for _ in range(rng.randrange(18)))],
                "".join(rng.choice("TN") for _ in range(rng.randrange(18))),
                [(rng.choice("RW"), rng.randrange(128)) for _ in range(rng.randrange(18))],
                [(rng.randrange(3), rng.randrange(4)) for _ in range(rng.randrange(18))],
                resident,
            )
            config = dict(
                BASELINE, clock_ps=rng.randrange(100, 400), branch_initial=rng.randrange(4),
                branch_penalty=rng.randrange(16), line_bytes=rng.choice((4, 8, 16, 32)),
                sets=rng.choice((1, 2, 4)), ways=rng.randrange(1, 5),
                write_back=rng.choice((True, False)), write_allocate=rng.choice((True, False)),
                fill_cycles=rng.randrange(40), write_byte_cycles=rng.randrange(5),
                tlb_entries=rng.randrange(1, 6), tagged=rng.choice((True, False)),
                walk_cycles=rng.randrange(80), fault_cycles=rng.randrange(200, 600),
            )
            before = copy.deepcopy((trace, config))
            with self.subTest(case=case):
                expected = reference.evaluate(*trace, config)
                actual = candidate.evaluate(*trace, config)
                self.assertEqual(actual, expected)
                self.assertTrue(all(type(value) is int for value in actual.values()))
                self.assertEqual((trace, config), before)


def setup(submission):
    global candidate, reference
    candidate = submission
    reference = load_module("reference_budget", Path(__file__).resolve().parent / "reference/budget.py")


if __name__ == "__main__":
    course = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(course.parents[2] / "tools"))
    for number in range(1, 4):
        sys.path.insert(0, str(course / "labs" / f"lab{number}" / "reference"))
    from check_python_submission import check, load_module

    raise SystemExit(check(__file__, BudgetTests, setup))
