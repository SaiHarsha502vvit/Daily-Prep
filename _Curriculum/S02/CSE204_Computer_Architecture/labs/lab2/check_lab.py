"""Check branch predictions, LRU order, and cache traffic."""
from itertools import product
from pathlib import Path
from random import Random
import sys
import unittest


def expected_cache(trace, back, allocate, line_bytes=8, sets=2, ways=2):
    # An independent oracle. Last-use timestamps choose the oldest resident.
    lines = [{} for _ in range(sets)]
    dirty = set()
    hits = []
    reads = writes = 0
    for timestamp, (operation, address) in enumerate(trace):
        block = address // line_bytes
        current_set = lines[block % sets]
        present = block in current_set
        hits.append(present)
        if not present and operation == "W" and not allocate:
            writes += 1
            continue
        if not present:
            reads += line_bytes
            if len(current_set) == ways:
                victim = min(current_set, key=current_set.get)
                del current_set[victim]
                if victim in dirty:
                    dirty.remove(victim)
                    writes += line_bytes
        current_set[block] = timestamp
        if operation == "W":
            if back:
                dirty.add(block)
            else:
                writes += 1
    return tuple(hits), reads, writes


class PolicyTests(unittest.TestCase):
    def test_branch_chapter_trace(self):
        self.assertEqual(candidate.predict("TTNTTTNT", 1), (
            tuple("NTTTTTTT"), (2, 3, 2, 3, 3, 3, 2, 3), 3,
        ))

    def test_every_counter_transition(self):
        transitions = ((0, 1), (0, 2), (1, 3), (2, 3))
        for state, outcome in product(range(4), ("N", "T")):
            predicted = "NNTT"[state]
            self.assertEqual(candidate.predict(outcome, state), (
                (predicted,), (transitions[state][outcome == "T"],), int(predicted != outcome),
            ))
        self.assertEqual(candidate.predict("", 3), ((), (), 0))

    def test_dirty_eviction_after_second_conflict(self):
        trace = [('R', a) for a in [0, 8, 16, 0, 8, 24, 0]]
        trace += [('W', 8), ('R', 40), ('R', 72)]
        before = trace.copy()
        hits = (False, False, False, True, True, False, True, True, False, False)
        self.assertEqual(candidate.cache_trace(trace, 8, 4, 2, write_back=True,
                                               write_allocate=True), (hits, 48, 8))
        self.assertEqual(candidate.cache_trace(trace, 8, 4, 2, write_back=False,
                                               write_allocate=False), (hits, 48, 1))
        self.assertEqual(trace, before)

    def test_hit_updates_lru_and_read_preserves_dirty(self):
        trace = (('W', 0), ('R', 16), ('R', 7), ('R', 32), ('R', 0), ('R', 16), ('R', 32))
        self.assertEqual(candidate.cache_trace(trace, 8, 2, 2, write_back=True,
                                               write_allocate=True), (
            (False, False, True, False, True, False, False), 40, 8,
        ))

    def test_no_allocate_bypasses_and_no_end_flush(self):
        trace = (('W', 0), ('R', 0), ('W', 7))
        self.assertEqual(candidate.cache_trace(trace, 8, 1, 1, write_back=False,
                                               write_allocate=False), ((False, False, True), 8, 2))
        self.assertEqual(candidate.cache_trace(trace, 8, 1, 1, write_back=True,
                                               write_allocate=True), ((False, True, True), 8, 0))

    def test_generated_traces(self):
        alphabet = (('R', 0), ('R', 8), ('R', 16), ('W', 7), ('W', 32))
        for length in range(5):
            for trace in product(alphabet, repeat=length):
                for back, allocate in product((False, True), repeat=2):
                    self.assertEqual(candidate.cache_trace(
                        trace, 8, 2, 2, write_back=back, write_allocate=allocate
                    ), expected_cache(trace, back, allocate), (trace, back, allocate))

    def test_varied_cache_geometry(self):
        rng = Random(204)
        for case in range(400):
            line_bytes = rng.choice((4, 8, 16, 32))
            sets = rng.choice((1, 2, 4))
            ways = rng.randrange(1, 5)
            back, allocate = (rng.choice((True, False)) for _ in range(2))
            trace = [(rng.choice("RW"), rng.randrange(12 * line_bytes))
                     for _ in range(rng.randrange(10, 60))]
            with self.subTest(case=case, line_bytes=line_bytes, sets=sets, ways=ways):
                expected = expected_cache(trace, back, allocate, line_bytes, sets, ways)
                before = trace.copy()
                result = candidate.cache_trace(
                    trace, line_bytes, sets, ways, write_back=back, write_allocate=allocate
                )
                self.assertEqual(result, expected)
                self.assertTrue(all(type(hit) is bool for hit in result[0]))
                self.assertEqual(trace, before)


def setup(submission):
    global candidate
    candidate = submission


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[5] / "tools"))
    from check_python_submission import check

    raise SystemExit(check(__file__, PolicyTests, setup))
