"""Check message reconstruction with deterministic reads and one real socket pair."""

import argparse
import importlib.util
import io
from pathlib import Path
import socket
import sys
import unittest


def limited_reader(data, limit):
    buffer = io.BytesIO(data)
    return lambda size: buffer.read(min(size, limit))


class StreamTests(unittest.TestCase):
    def test_split_header_and_payload(self):
        self.assertEqual(candidate.read_message(limited_reader(b"\x00\x05HELLO", 1)), b"HELLO")

    def test_concatenated_empty_and_nonempty_messages(self):
        read = limited_reader(b"\x00\x00\x00\x02HI", 12)
        self.assertEqual(candidate.read_message(read), b"")
        self.assertEqual(candidate.read_message(read), b"HI")

    def test_truncation(self):
        for partial in (b"", b"\x00", b"\x00\x03HI"):
            with self.subTest(partial=partial), self.assertRaises(EOFError):
                candidate.read_message(limited_reader(partial, 10))

    def test_oversize_header(self):
        with self.assertRaises(ValueError):
            candidate.read_message(limited_reader(b"\x04\x01", 10))

    def test_connected_stream(self):
        sender, receiver = socket.socketpair()
        with sender, receiver:
            receiver.settimeout(2)
            sender.sendall(b"\x00\x02HI\x00\x03BYE")
            sender.shutdown(socket.SHUT_WR)
            self.assertEqual(candidate.read_message(receiver.recv), b"HI")
            self.assertEqual(candidate.read_message(receiver.recv), b"BYE")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    source = parser.parse_args().candidate
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("candidate", source)
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    suite = unittest.TestLoader().loadTestsFromTestCase(StreamTests)
    passed = unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
    sys.exit(0 if passed else 1)
