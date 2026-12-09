"""Lecture L02, Challenge 5: copies per operation of the worst repeating cycle when the array shrinks to
half its capacity as soon as size <= t * capacity.  The cycle: from capacity C (size just above t*C) remove
until the shrink, then append until the array is full and grows back to C, and repeat.
Usage: python shrink_threshold.py"""
import math


def cycle_cost(t, C=4096, rounds=20):
    """simulate the counting model; return copies per operation over `rounds` cycles"""
    cap, size, copies, ops = C, int(t * C) + 1, 0, 0
    for _ in range(rounds):
        while True:                      # remove until the array shrinks
            size -= 1; ops += 1
            if cap > 4 and size <= t * cap:
                copies += size; cap //= 2
                break
        while cap < C:                   # append until it has grown back to C
            if size == cap:
                copies += size; cap *= 2
            size += 1; ops += 1
    return copies / ops


if __name__ == "__main__":
    print("threshold t   copies per operation (simulated)   predicted (t+1/2)/(2(1/2-t))")
    for t in (0.125, 0.25, 0.40, 0.45, 0.49):
        print("%11.3f   %33.2f   %28.2f" % (t, cycle_cost(t), (t + 0.5) / (2 * (0.5 - t))))
