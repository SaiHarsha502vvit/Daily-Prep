from fractions import Fraction
from itertools import product
from pathlib import Path
import sys
import unittest


class LoadTests(unittest.TestCase):
    def test_small_systems(self):
        for requests in range(6):
            for servers in range(1, 5):
                assignments = list(product(range(servers), repeat=requests))
                for threshold in range(requests + 2):
                    with self.subTest(requests=requests, servers=servers, threshold=threshold):
                        expected_tail = Fraction(
                            sum(row.count(0) >= threshold for row in assignments),
                            len(assignments),
                        )
                        exact_fleet = Fraction(
                            sum(
                                any(row.count(server) >= threshold for server in range(servers))
                                for row in assignments
                            ),
                            len(assignments),
                        )
                        tail = self.server_tail(requests, servers, threshold)
                        bound = self.fleet_upper_bound(requests, servers, threshold)
                        self.assertIsInstance(tail, Fraction)
                        self.assertIsInstance(bound, Fraction)
                        self.assertEqual(tail, expected_tail)
                        self.assertEqual(bound, min(1, expected_tail * servers))
                        self.assertGreaterEqual(bound, exact_fleet)


    def test_distributions_beyond_exhaustive_range(self):
        for requests, servers, threshold in ((6, 2, 4), (9, 3, 5), (12, 5, 4),
                                             (30, 7, 8), (60, 11, 10)):
            with self.subTest(requests=requests, servers=servers, threshold=threshold):
                counts = [1]
                for _ in range(requests):
                    stays = [value * (servers - 1) for value in counts] + [0]
                    hits = [0] + counts
                    counts = [stay + hit for stay, hit in zip(stays, hits)]
                tail = Fraction(sum(counts[threshold:]), servers**requests)
                self.assertEqual(self.server_tail(requests, servers, threshold), tail)
                self.assertEqual(self.fleet_upper_bound(requests, servers, threshold),
                                 min(Fraction(1), servers * tail))

    def test_chapter_load_balancer(self):
        for threshold, expected in ((130, 0.2175091349), (150, 0.00016570602)):
            with self.subTest(threshold=threshold):
                observed = self.fleet_upper_bound(10000, 100, threshold)
                self.assertIsInstance(observed, Fraction)
                self.assertAlmostEqual(float(observed), expected, places=9)


def setup(submission):
    LoadTests.server_tail = staticmethod(submission.server_tail)
    LoadTests.fleet_upper_bound = staticmethod(submission.fleet_upper_bound)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
    from check_python_submission import check

    raise SystemExit(check(__file__, LoadTests, setup))
