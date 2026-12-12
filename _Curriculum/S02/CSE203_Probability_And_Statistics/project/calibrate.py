from math import comb, fsum
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "labs" / "reference"))
from proportions import summarize


def exact_rates(size, rate_a, rate_b):
    def eligible_counts(rate):
        return [(count, comb(size, count) * rate**count * (1 - rate)**(size - count))
                for count in range(10, size - 9)]

    eligible = []
    rejection = []
    coverage = []
    lift = rate_b - rate_a
    for successes_a, mass_a in eligible_counts(rate_a):
        for successes_b, mass_b in eligible_counts(rate_b):
            outcome = mass_a * mass_b
            _, _, p_value, low, high = summarize(successes_a, size, successes_b, size)
            eligible.append(outcome)
            if p_value <= 0.05:
                rejection.append(outcome)
            if low <= lift <= high:
                coverage.append(outcome)
    return tuple(fsum(values) for values in (eligible, rejection, coverage))


def simulate_rates(size, rate_a, rate_b, trials, seed):
    rng = Random(seed)
    eligible = rejection = coverage = 0
    lift = rate_b - rate_a
    for _ in range(trials):
        successes_a = sum(rng.random() < rate_a for _ in range(size))
        successes_b = sum(rng.random() < rate_b for _ in range(size))
        if min(successes_a, size - successes_a, successes_b, size - successes_b) < 10:
            continue
        _, _, p_value, low, high = summarize(successes_a, size, successes_b, size)
        eligible += 1
        rejection += p_value <= 0.05
        coverage += low <= lift <= high
    return eligible / trials, rejection / trials, coverage / trials


if __name__ == "__main__":
    print("size p_A p_B | eligible reject_and_eligible cover_and_eligible")
    for size, rate_a, rate_b in ((80, 0.3, 0.3), (80, 0.3, 0.4), (80, 0.1, 0.1)):
        print(f"{size} {rate_a} {rate_b}")
        for label, values in (
            ("exact", exact_rates(size, rate_a, rate_b)),
            ("simulation", simulate_rates(size, rate_a, rate_b, 10000, 203)),
        ):
            print(label, *(f"{value:.5f}" for value in values))
