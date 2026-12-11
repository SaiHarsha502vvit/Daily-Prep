"""Run integration cases with the checked lab CPU and cache models."""
import importlib.util
from pathlib import Path
import sys
import unittest


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


COUNTDOWN = {0: 0x00300093, 4: 0xFFF08093, 8: 0x00008463, 12: 0xFE000CE3}


class TraceTests(unittest.TestCase):
    def test_loop_selects_current_pc(self):
        actual = candidate.run(COUNTDOWN, 20, cpu.step, cache.classify)
        self.assertEqual(actual, {
            "pc": 16,
            "registers": [0] * 32,
            "visited": [0, 4, 8, 12, 4, 8, 12, 4, 8],
            "cache_hits": [False, True, False, True, True, True, True, True, True],
            "reason": "no_instruction",
        })

    def test_step_limit_and_registers(self):
        actual = candidate.run(COUNTDOWN, 2, cpu.step, cache.classify)
        self.assertEqual((actual["pc"], actual["reason"], actual["registers"][1]), (8, "step_limit", 2))
        self.assertEqual(actual["visited"], [0, 4])
        self.assertEqual(actual["cache_hits"], [False, True])

    def test_empty_input_and_exact_limit(self):
        self.assertEqual(candidate.run({}, 0, cpu.step, cache.classify), {
            "pc": 0, "registers": [0] * 32, "visited": [], "cache_hits": [], "reason": "no_instruction",
        })
        actual = candidate.run({0: 0x00300093}, 1, cpu.step, cache.classify)
        self.assertEqual((actual["pc"], actual["reason"], actual["registers"][1]), (4, "no_instruction", 3))

    def test_taken_branches_conflict(self):
        program = {0: 0x00000863, 16: 0xFE0008E3}
        actual = candidate.run(program, 4, cpu.step, cache.classify)
        self.assertEqual(actual["visited"], [0, 16, 0, 16])
        self.assertEqual(actual["cache_hits"], [False] * 4)
        self.assertEqual((actual["pc"], actual["reason"]), (0, "step_limit"))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    course = Path(__file__).resolve().parents[1]
    candidate = load("trace_runner", Path(sys.argv.pop(1)))
    cpu = load("cpu", course / "labs/lab3/reference/cpu.py")
    cache = load("cache_trace", course / "labs/lab4/reference/cache_trace.py")
    unittest.main(verbosity=2)
