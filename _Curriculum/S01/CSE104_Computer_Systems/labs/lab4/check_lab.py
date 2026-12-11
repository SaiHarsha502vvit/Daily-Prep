"""Check a cache simulator with deterministic geometry and access order."""
import importlib.util
from pathlib import Path
import sys
import unittest


class CacheTests(unittest.TestCase):
    def test_offsets_and_conflict(self):
        self.assertEqual(
            candidate.classify([0, 4, 15, 16, 64, 1, 16], 16, 4),
            [False, True, True, False, False, False, True],
        )

    def test_traversal_with_room_for_all_rows(self):
        addresses = [16 * row + 4 * column for column in range(4) for row in range(4)]
        self.assertEqual(candidate.classify(addresses, 16, 4), [False] * 4 + [True] * 12)

    def test_traversal_when_rows_conflict(self):
        across = [16 * row + 4 * column for row in range(8) for column in range(4)]
        down = [16 * row + 4 * column for column in range(4) for row in range(8)]
        self.assertEqual(candidate.classify(across, 16, 4), [False, True, True, True] * 8)
        self.assertEqual(candidate.classify(down, 16, 4), [False] * 32)

    def test_alternative_configuration(self):
        self.assertEqual(candidate.classify([0, 7, 8, 9, 7, 8], 8, 1),
                         [False, True, False, True, False, False])
        self.assertEqual(candidate.classify([], 16, 4), [])


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    source = Path(sys.argv.pop(1))
    spec = importlib.util.spec_from_file_location("candidate", source)
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    unittest.main(verbosity=2)
