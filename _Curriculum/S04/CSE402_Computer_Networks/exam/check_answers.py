"""Recompute the quantitative results in the two sheets and the exam."""
from decimal import Decimal
from ipaddress import ip_address, ip_network
from itertools import permutations


def frame_times(payload, rate_mbit):
    frame = max(64, 14 + 20 + 20 + payload + 4)
    serialized = frame + 8
    duration = Decimal(8 * serialized) / rate_mbit
    spacing = Decimal(8 * (serialized + 12)) / rate_mbit
    return frame, duration, spacing


def shortest_route():
    costs = {("A", "B"): 5, ("A", "C"): 1, ("C", "B"): 1, ("B", "D"): 2, ("C", "D"): 6}
    candidates = []
    for count in range(3):
        for middle in permutations("BC", count):
            path = ("A", *middle, "D")
            links = list(zip(path, path[1:]))
            if all(link in costs for link in links):
                candidates.append((sum(costs[link] for link in links), path))
    return min(candidates)


def main():
    frame, delay, spacing = frame_times(100, 100)
    assert (frame, delay, 2 * (delay + 3) + 4) == (158, Decimal("13.28"), Decimal("36.56"))
    prefix = ip_network("203.0.113.128/26")
    assert [ip_address(f"203.0.113.{end}") in prefix for end in (127, 128, 191, 192)] == [False, True, True, False]
    assert (90 + 1, 90 + 1 + 4 + 3) == (91, 98)
    assert 10 + 45 == 55 and (8 - 3, 8 - 3 - 2) == (5, 3)
    frame, delay, spacing = frame_times(200, 100)
    assert (frame, delay + 5, spacing) == (258, Decimal("26.28"), Decimal("22.24"))
    assert shortest_route() == (4, ("A", "C", "B", "D"))
    prefix = ip_network("192.0.2.192/27")
    assert ip_address("192.0.2.207") in prefix and ip_address("192.0.2.224") not in prefix
    assert (251 + 3, 251 + 3 + 4, 12000 / Decimal(".030")) == (254, 258, 400000)
    assert (6 - 2, 6 - 2 - 1) == (4, 3)
    print("PASS: frame, path, prefix, routing, timing, ACK and booking calculations")


if __name__ == "__main__":
    main()
