"""Lecture L02: what growth rule does CPython's list use?  Reads the real capacity from sys.getsizeof.
Usage: python l02_cpython_growth.py"""
import sys


def capacity_after(n):
    """capacity of a list built by n appends: (size in bytes - size of an empty list) / 8 bytes per slot"""
    a = []
    for i in range(n):
        a.append(i)
    return (sys.getsizeof(a) - sys.getsizeof([])) // 8


if __name__ == "__main__":
    a = []
    last = 0
    changes = []
    for i in range(1, 3001):
        a.append(i)
        cap = (sys.getsizeof(a) - sys.getsizeof([])) // 8
        if cap != last:
            changes.append((i, cap))
            last = cap
    print("| append number | new capacity | new capacity / previous capacity |")
    print("| --- | --- | --- |")
    prev = None
    for i, cap in changes:
        if i >= 500 or i <= 20:
            print("| %d | %d | %s |" % (i, cap, "-" if not prev else "%.3f" % (cap / prev)))
        prev = cap
    print()
    print("capacity of a list that holds 1000 elements: %d, 3000 elements: %d" % (capacity_after(1000), capacity_after(3000)))
