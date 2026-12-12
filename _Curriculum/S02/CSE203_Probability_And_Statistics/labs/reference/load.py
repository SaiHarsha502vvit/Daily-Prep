from fractions import Fraction
from math import comb


def server_tail(requests, servers, threshold):
    total = servers**requests
    if requests - threshold + 1 > threshold:
        below = sum(
            comb(requests, hits) * (servers - 1) ** (requests - hits)
            for hits in range(threshold)
        )
        return Fraction(total - below, total)

    matching = sum(
        comb(requests, hits) * (servers - 1) ** (requests - hits)
        for hits in range(threshold, requests + 1)
    )
    return Fraction(matching, total)


def fleet_upper_bound(requests, servers, threshold):
    return min(Fraction(1), servers * server_tail(requests, servers, threshold))
