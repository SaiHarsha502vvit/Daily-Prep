"""Check gate outputs and the counter transition at all input combinations."""
import importlib.util
from itertools import product
from pathlib import Path
import sys
import unittest


class CircuitTests(unittest.TestCase):
    def test_adder_truth_table(self):
        for inputs in product((0, 1), repeat=3):
            total = sum(inputs)
            with self.subTest(inputs=inputs):
                self.assertEqual(candidate.full_adder(*inputs), (total % 2, total // 2))

    def test_counter_truth_table(self):
        for state, enabled, reset in product(range(16), (False, True), (False, True)):
            total = 0 if reset else state + int(enabled)
            with self.subTest(state=state, enabled=enabled, reset=reset):
                self.assertEqual(candidate.clock_edge(state, enabled, reset), (total % 16, total // 16))

    def test_startup_and_hold(self):
        state = 14
        observed = []
        for enabled, reset in ((True, False), (False, False), (True, False), (True, True), (True, False)):
            state, carry = candidate.clock_edge(state, enabled, reset)
            observed.append((state, carry))
        self.assertEqual(observed, [(15, 0), (15, 0), (0, 1), (0, 0), (1, 0)])


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    source = Path(sys.argv.pop(1))
    spec = importlib.util.spec_from_file_location("candidate", source)
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    unittest.main(verbosity=2)
