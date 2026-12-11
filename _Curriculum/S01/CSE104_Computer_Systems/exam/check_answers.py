"""Recompute the arithmetic examples in the homework and final."""
from fractions import Fraction


def access_trace(addresses, sets=4, line_bytes=16):
    held = {}
    results = []
    for address in addresses:
        block = address // line_bytes
        index = block % sets
        results.append(held.get(index) == block)
        held[index] = block
    return results


def main():
    assert int.from_bytes(bytes.fromhex("01 81"), "little", signed=True) == -32511
    assert int.from_bytes(bytes.fromhex("01 81"), "big", signed=True) == 385
    assert (14 + 14) % 16 == 12
    assert (12 + 4) * 2 == 32 and Fraction(12 * 8, 32) == 3
    assert access_trace([0, 12, 32, 64, 12, 32]) == [False, True, False, False, False, True]
    assert [4 + Fraction(misses, 12) * 24 for misses in (2, 4)] == [8, 12]
    assert 5 * 1024 + 0xA52 % 1024 == 0x1652

    exam_word = bytes.fromhex("7f 80")
    assert int.from_bytes(exam_word, "big", signed=True) == 32640
    assert int.from_bytes(exam_word, "little", signed=True) == -32641
    assert 0x7F + 1 == 0x80
    assert 40 + 4 == 44 and 40 + 12 == 52
    assert (10 + 4 + 2) * Fraction(3, 2) == 24
    assert Fraction(40, 24) == Fraction(5, 3)
    trace = access_trace([0, 8, 64, 68, 16, 0, 20])
    assert trace == [False, True, False, True, False, False, True]
    assert 2 + Fraction(trace.count(False), len(trace)) * 14 == 10
    assert [frame * 4096 + 0x2345 % 4096 for frame in (9, 4)] == [0x9345, 0x4345]
    print("PASS: data representation, cycles, cache and address calculations")


if __name__ == "__main__":
    main()
