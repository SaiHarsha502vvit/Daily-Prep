"""Verify translation traces against distinct resident-page reuse distance."""
import importlib.util
from itertools import product
from pathlib import Path
import sys
import unittest


RESIDENT = frozenset(((1, 0), (1, 1), (1, 2), (2, 0)))


def expected_trace(accesses, entries, tagged):
    outcomes = []
    active_history = []
    previous_context = None
    for context, page in accesses:
        if not tagged and context != previous_context:
            active_history = []
        previous_context = context
        key = context, page
        if key not in RESIDENT:
            outcomes.append("fault")
            continue
        recent_distinct = tuple(dict.fromkeys(reversed(active_history)))
        outcomes.append("hit" if key in recent_distinct[:entries] else "walk")
        active_history.append(key)
    return tuple(outcomes)


class TranslationTests(unittest.TestCase):
    def test_context_identity_and_flush(self):
        addresses = [(1, 0), (2, 0), (1, 0), (2, 0)]
        before = addresses.copy()
        self.assertEqual(candidate.trace_translations(addresses, RESIDENT, 2, tagged=True),
                         ("walk", "walk", "hit", "hit"))
        self.assertEqual(candidate.trace_translations(addresses, RESIDENT, 2, tagged=False),
                         ("walk", "walk", "walk", "walk"))
        self.assertEqual(addresses, before)

    def test_fault_does_not_allocate_but_context_switch_still_flushes(self):
        self.assertEqual(candidate.trace_translations(
            [(1, 0), (1, 3), (1, 3), (1, 0), (2, 3), (1, 0)], RESIDENT, 1, tagged=False
        ), ("walk", "fault", "fault", "hit", "fault", "walk"))

    def test_hit_refreshes_lru(self):
        self.assertEqual(candidate.trace_translations(
            [(1, 0), (1, 1), (1, 0), (1, 2), (1, 0), (1, 1)], RESIDENT, 2, tagged=True
        ), ("walk", "walk", "hit", "walk", "hit", "walk"))

    def test_cycle_over_two_hundred_fifty_six_pages(self):
        one_round = [(1, page) for page in range(256)]
        resident = set(one_round)
        outcomes = candidate.trace_translations(one_round * 100, resident, 64, tagged=True)
        self.assertIsInstance(outcomes, tuple)
        self.assertEqual(len(outcomes), 25600)
        self.assertEqual(outcomes.count("walk"), 25600)
        hit_round = candidate.trace_translations(one_round * 2, resident, 256, tagged=True)
        self.assertEqual(hit_round, ("walk",) * 256 + ("hit",) * 256)

    def test_generated_traces(self):
        alphabet = ((1, 0), (1, 1), (2, 0), (2, 3))
        for size in range(6):
            for accesses in product(alphabet, repeat=size):
                for entries, tagged in product((1, 2, 3), (False, True)):
                    self.assertEqual(candidate.trace_translations(
                        accesses, RESIDENT, entries, tagged=tagged
                    ), expected_trace(accesses, entries, tagged), (accesses, entries, tagged))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    path = Path(sys.argv.pop(1))
    spec = importlib.util.spec_from_file_location("candidate", path)
    candidate = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(candidate)
    except SystemExit as error:
        raise SystemExit("Candidate exited before the checker could run") from error
    unittest.main(verbosity=2)
