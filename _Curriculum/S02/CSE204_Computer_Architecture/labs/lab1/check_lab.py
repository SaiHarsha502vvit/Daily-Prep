"""Check the starter contract against example traces and register readiness."""
import importlib.util
from itertools import product
from pathlib import Path
import sys
import unittest


def expected_schedule(instructions):
    ready = [0] * 32
    execute = []
    bubbles = []
    earliest = 3
    for kind, destination, sources in instructions:
        cycle = max((earliest, *(ready[source] for source in sources)))
        execute.append(cycle)
        bubbles.extend(range(earliest, cycle))
        if destination not in (0, None):
            ready[destination] = cycle + (2 if kind == "load" else 1)
        earliest = cycle + 1
    return (execute[-1] + 2 if execute else 0), tuple(execute), tuple(bubbles)


class PipelineTests(unittest.TestCase):
    def test_empty_and_one_instruction(self):
        self.assertEqual(candidate.schedule(()), (0, (), ()))
        self.assertEqual(candidate.schedule((("alu", 1, (2, 3)),)), (5, (3,), ()))

    def test_chapter_sequence(self):
        trace = [
            ("load", 9, (10,)), ("load", 18, (10,)), ("alu", 19, (9, 18)),
            ("store", None, (10, 19)), ("alu", 20, (9, 18)),
        ]
        before = trace.copy()
        self.assertEqual(candidate.schedule(trace), (10, (3, 4, 6, 7, 8), (5,)))
        self.assertEqual(trace, before)
        trace.insert(2, ("load", 21, (10,)))
        self.assertEqual(candidate.schedule(trace), (10, (3, 4, 5, 6, 7, 8), ()))

    def test_consecutive_load_dependencies(self):
        trace = (("load", 1, (3,)), ("load", 2, (1,)), ("store", None, (2, 1)))
        self.assertEqual(candidate.schedule(trace), (9, (3, 5, 7), (4, 6)))

    def test_zero_register_and_alu_forwarding(self):
        trace = (("load", 0, (7,)), ("alu", 2, (0, 7)), ("store", None, (7, 2)))
        self.assertEqual(candidate.schedule(trace), (7, (3, 4, 5), ()))

    def test_generated_traces(self):
        alphabet = (
            ("alu", 1, (1, 2)), ("load", 1, (0,)), ("load", 2, (1,)),
            ("load", 0, (2,)), ("store", None, (1, 2)), ("alu", 2, (0, 0)),
        )
        for length in range(5):
            for trace in product(alphabet, repeat=length):
                self.assertEqual(candidate.schedule(trace), expected_schedule(trace), trace)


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
