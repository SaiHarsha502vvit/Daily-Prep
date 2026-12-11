"""Check a link-budget implementation against hand-derived cases."""

import argparse
import importlib.util
import math
from pathlib import Path
import sys
import unittest


class LinkBudgetTests(unittest.TestCase):
    def test_worked_frame(self):
        self.assertEqual(implementation.ethernet_sizes(400), (458, 466, 478))

    def test_padding_boundary(self):
        self.assertEqual(implementation.ethernet_sizes(0), (64, 72, 84))
        self.assertEqual(implementation.ethernet_sizes(6), (64, 72, 84))
        self.assertEqual(implementation.ethernet_sizes(7), (65, 73, 85))

    def test_maximum_segment_and_invalid_lengths(self):
        self.assertEqual(implementation.ethernet_sizes(1460), (1518, 1526, 1538))
        for size in (-1, 1461, 6.5, True):
            with self.subTest(size=size), self.assertRaises(ValueError):
                implementation.ethernet_sizes(size)

    def test_delay_components(self):
        serialization, propagation = implementation.link_delay_us(466, 1_000_000_000, 400, 200_000_000)
        self.assertTrue(math.isclose(serialization, 3.728))
        self.assertTrue(math.isclose(propagation, 2.0))

    def test_rate_does_not_change_propagation(self):
        old = implementation.link_delay_us(466, 1_000_000_000, 400, 200_000_000)
        new = implementation.link_delay_us(466, 100_000_000, 400, 200_000_000)
        self.assertAlmostEqual(new[0], 10 * old[0])
        self.assertEqual(new[1], old[1])
        with self.assertRaises(ValueError):
            implementation.link_delay_us(466, 0, 400, 200_000_000)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    candidate = parser.parse_args().candidate
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("implementation", candidate)
    implementation = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(implementation)
    suite = unittest.TestLoader().loadTestsFromTestCase(LinkBudgetTests)
    passed = unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
    sys.exit(0 if passed else 1)
