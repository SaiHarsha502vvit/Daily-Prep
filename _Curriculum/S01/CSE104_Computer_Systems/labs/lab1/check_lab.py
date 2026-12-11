"""Compare a candidate word model to exact-integer arithmetic."""
import importlib.util
from pathlib import Path
import sys
import unittest


class WordTests(unittest.TestCase):
    def test_signed_patterns_exhaustive(self):
        for width in range(1, 9):
            midpoint = 1 << (width - 1)
            expected = [*range(midpoint), *range(-midpoint, 0)]
            actual = [candidate.decode_signed(word, width) for word in range(2 * midpoint)]
            self.assertEqual(actual, expected, f"width {width}")

    def test_eight_bit_flags(self):
        cases = [
            (0x7F, 0x01, (0x80, False, True)),
            (0xFF, 0x01, (0x00, True, False)),
            (0x80, 0xFF, (0x7F, True, True)),
            (0x40, 0x3F, (0x7F, False, False)),
        ]
        for left, right, expected in cases:
            with self.subTest(left=left, right=right):
                self.assertEqual(candidate.add_words(left, right, 8), expected)

    def test_addition_exhaustive(self):
        for width in range(1, 7):
            modulus = 1 << width
            midpoint = modulus // 2
            for left in range(modulus):
                for right in range(modulus):
                    unsigned = left + right
                    signed_left = (left + midpoint) % modulus - midpoint
                    signed_right = (right + midpoint) % modulus - midpoint
                    signed = signed_left + signed_right
                    expected = (unsigned % modulus, unsigned >= modulus, not -midpoint <= signed < midpoint)
                    actual = candidate.add_words(left, right, width)
                    self.assertEqual(actual, expected, (width, left, right))

    def test_machine_width_boundaries(self):
        self.assertEqual(candidate.decode_signed(0x80000000, 32), -2147483648)
        self.assertEqual(candidate.add_words(0x7FFFFFFF, 1, 32), (0x80000000, False, True))
        self.assertEqual(candidate.add_words(0xFFFFFFFF, 1, 32), (0, True, False))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    source = Path(sys.argv.pop(1))
    spec = importlib.util.spec_from_file_location("candidate", source)
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    unittest.main(verbosity=2)
