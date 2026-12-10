#!/usr/bin/env python3
"""Seeded generator of task files for the B2-ADS build-planner project.

  python gen_tasks.py KIND --n N [--seed S] [--deps D] [--window W] [--depth DEPTH] [--maxdur M]
                      [--cycles C --cycle-len L] [--no-shuffle] > tasks.txt

KIND  dag     random DAG: task i depends on up to D tasks chosen among the W tasks before it (default W = 50)
      layered DAG in --depth layers (default 10); a task depends on tasks of the previous layer
      chain   one chain of N tasks (depth N)
      wide    N independent tasks and one sink that depends on all of them (one line with N tokens)
      ring    one dependency cycle through all N tasks
      names   like dag, but all task names have the same Java String.hashCode() (stress for your hash function)
--cycles C --cycle-len L  injects C extra rings of L random tasks each (any kind except ring)
The output order of the lines is shuffled, so most dependencies point forward in the file (--no-shuffle keeps the
generation order, where every dependency comes first). The same arguments always give the same file.
"""
import argparse
import random
import sys


def _labels(n, rng, kind):
    if kind == "names":
        bits = max(1, (n - 1).bit_length())
        out = []
        for i in range(n):
            out.append("".join("BB" if (i >> j) & 1 else "Aa" for j in range(bits)))
        rng.shuffle(out)
        return out
    perm = list(range(n))
    rng.shuffle(perm)
    return ["t%d" % p for p in perm]


def make(kind, n, seed=1, deps=2, window=50, depth=10, maxdur=9, cycles=0, cycle_len=3):
    """Returns (names, durations, dependency index lists)."""
    rng = random.Random(seed)
    names = _labels(n, rng, kind)
    dur = [rng.randint(1, maxdur) for _ in range(n)]
    dep = [[] for _ in range(n)]
    if kind in ("dag", "names"):
        for i in range(1, n):
            lo = max(0, i - window)
            cnt = min(rng.randint(0, deps), i - lo)
            dep[i] = rng.sample(range(lo, i), cnt)
    elif kind == "layered":
        layer = [i * depth // n for i in range(n)]
        first = {}
        for i in range(n):
            first.setdefault(layer[i], i)
        for i in range(n):
            if layer[i] > 0:
                lo, hi = first[layer[i] - 1], first[layer[i]]
                dep[i] = [rng.randrange(lo, hi) for _ in range(rng.randint(1, deps))]
    elif kind == "chain":
        for i in range(1, n):
            dep[i] = [i - 1]
    elif kind == "wide":
        for i in range(n - 1):
            pass
        if n >= 2:
            dep[n - 1] = list(range(n - 1))
    elif kind == "ring":
        for i in range(n):
            dep[i] = [(i - 1) % n]
    else:
        raise SystemExit("unknown kind " + kind)
    for _ in range(cycles):
        if n < 1:
            break
        ring = rng.sample(range(n), min(cycle_len, n))
        for a, b in zip(ring, ring[1:] + ring[:1]):
            dep[b].append(a)           # b depends on a: the ring a -> b -> ... -> a
    return names, dur, dep


def render(names, dur, dep, shuffle=True, seed=1):
    """The task file as one string. With shuffle the lines come in random order (forward references)."""
    rng = random.Random(seed * 7919 + 13)
    order = list(range(len(names)))
    if shuffle:
        rng.shuffle(order)
    lines = []
    for i in order:
        parts = [names[i], str(dur[i])]
        parts.extend(names[d] for d in dep[i])
        lines.append(" ".join(parts))
    return "\n".join(lines) + ("\n" if lines else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["dag", "layered", "chain", "wide", "ring", "names"])
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--deps", type=int, default=2)
    ap.add_argument("--window", type=int, default=50)
    ap.add_argument("--depth", type=int, default=10)
    ap.add_argument("--maxdur", type=int, default=9)
    ap.add_argument("--cycles", type=int, default=0)
    ap.add_argument("--cycle-len", type=int, default=3)
    ap.add_argument("--no-shuffle", action="store_true")
    a = ap.parse_args()
    names, dur, dep = make(a.kind, a.n, a.seed, a.deps, a.window, a.depth, a.maxdur, a.cycles, a.cycle_len)
    sys.stdout.write(render(names, dur, dep, not a.no_shuffle, a.seed))


if __name__ == "__main__":
    main()
