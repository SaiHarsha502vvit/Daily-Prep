"""Check address translation, address space isolation and permissions."""
import importlib.util
from pathlib import Path
import sys
import unittest


class TranslationTests(unittest.TestCase):
    def test_offsets(self):
        table = {5: (14, True)}
        for offset in (0, 122, 255):
            self.assertEqual(candidate.translate(0x500 + offset, 256, table),
                             ("ok", 0xE00 + offset))

    def test_permission_and_missing_page(self):
        table = {6: (4, False)}
        self.assertEqual(candidate.translate(0x604, 256, table), ("ok", 0x404))
        self.assertEqual(candidate.translate(0x604, 256, table, write=True), ("protection", None))
        self.assertEqual(candidate.translate(0x700, 256, table, write=True), ("absent", None))

    def test_address_space_is_part_of_lookup(self):
        first = {5: (14, True)}
        second = {5: (2, True)}
        self.assertEqual(candidate.translate(0x57A, 256, first), ("ok", 0xE7A))
        self.assertEqual(candidate.translate(0x57A, 256, second), ("ok", 0x27A))

    def test_page_size_changes_split(self):
        self.assertEqual(candidate.translate(0x15A0, 1024, {5: (3, True)}, write=True),
                         ("ok", 0xDA0))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    source = Path(sys.argv.pop(1))
    spec = importlib.util.spec_from_file_location("candidate", source)
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    unittest.main(verbosity=2)
