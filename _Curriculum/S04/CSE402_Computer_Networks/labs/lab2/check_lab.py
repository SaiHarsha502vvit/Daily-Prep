"""Check four forwarding cases using reserved documentation addresses."""

import argparse
import importlib.util
from pathlib import Path
import sys

TABLE = [
    ("0.0.0.0/0", "192.0.2.1"),
    ("192.0.2.0/24", "on-link"),
    ("198.51.100.0/24", "192.0.2.2"),
    ("198.51.100.64/26", "192.0.2.3"),
    ("2001:db8:2::/48", "2001:db8:1::2"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    source = parser.parse_args().candidate
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("candidate", source)
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)

    cases = [
        ("198.51.100.70", TABLE, "192.0.2.3"),
        ("198.51.100.128", TABLE, "192.0.2.2"),
        ("192.0.2.77", TABLE, "on-link"),
        ("203.0.113.20", TABLE, "192.0.2.1"),
        ("2001:db8:2::14", TABLE, "2001:db8:1::2"),
        ("2001:db8:3::14", TABLE, None),
        ("198.51.100.70", TABLE[::-1], "192.0.2.3"),
    ]
    passed = True
    for destination, routes, expected in cases:
        try:
            result = candidate.next_hop(destination, routes)
        except NotImplementedError:
            print("Implement next_hop before running the checker")
            return 1
        correct = result == expected
        print(f"[{'PASS' if correct else 'FAIL'}] {destination}: {result!r} (expected {expected!r})")
        passed = passed and correct
    print("RESULT: ALL PASS" if passed else "RESULT: SOME FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
