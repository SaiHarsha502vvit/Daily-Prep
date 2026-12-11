"""Check single-step values, branch alignment and PC-relative control."""
import importlib.util
from pathlib import Path
import sys
import unittest


class StepTests(unittest.TestCase):
    def setUp(self):
        self.registers = [0] * 32

    def test_negative_immediate_and_wrap(self):
        self.assertEqual(candidate.step(0, self.registers, 0xFFF00293), 4)
        self.assertEqual(self.registers[5], 0xFFFFFFFF)
        self.assertEqual(candidate.step(4, self.registers, 0x00228313), 8)
        self.assertEqual(self.registers[6], 1)
        self.assertEqual(candidate.step(8, self.registers, 0x006283B3), 12)
        self.assertEqual(self.registers[7], 0)

    def test_zero_register(self):
        self.assertEqual(candidate.step(0, self.registers, 0x00100013), 4)
        self.assertEqual(self.registers, [0] * 32)

    def test_branch_skips_and_falls_through(self):
        self.assertEqual(candidate.step(12, self.registers, 0x00038463), 20)
        self.registers[7] = 1
        self.assertEqual(candidate.step(12, self.registers, 0x00038463), 16)

    def test_negative_displacement(self):
        self.assertEqual(candidate.step(20, self.registers, 0xFE108EE3), 16)
        self.assertEqual(self.registers, [0] * 32)

    def test_misalignment_applies_only_to_taken_branch(self):
        with self.assertRaises(ValueError):
            candidate.step(0, self.registers, 0x00000163)
        self.registers[7] = 1
        self.assertEqual(candidate.step(0, self.registers, 0x00038163), 4)

    def test_reject_unsupported_instruction_without_write(self):
        with self.assertRaises(ValueError):
            candidate.step(0, self.registers, 0x406283B3)  # SUB in RV32I
        self.assertEqual(self.registers, [0] * 32)
        self.assertEqual(candidate.step(0xFFFFFFFC, self.registers, 0x00000013), 0)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    source = Path(sys.argv.pop(1))
    spec = importlib.util.spec_from_file_location("candidate", source)
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    unittest.main(verbosity=2)
