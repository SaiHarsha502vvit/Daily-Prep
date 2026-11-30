"""A flash translation layer in 70 lines: erase-before-write, garbage collection, write amplification, wear.
Flash rules modelled: a PAGE is programmed once; a BLOCK of pages must be erased as a whole before its pages can be programmed again.
Run: python3 ssd_model.py"""
import random


class SSD:
    def __init__(self, nblocks=64, ppb=64, overprovision=0.07, wear_level_every=0, separate=False):
        self.nb, self.ppb = nblocks, ppb
        self.logical = int(nblocks * ppb * (1 - overprovision))
        self.owner = [[None] * ppb for _ in range(nblocks)]    # which logical page lives in each flash page
        self.live = [0] * nblocks                              # valid pages per block
        self.where = {}                                        # logical page -> (block, page)
        self.erases = [0] * nblocks
        self.free = list(range(nblocks))
        self.open = {"host": self.free.pop(0), "gc": None}
        self.wp = {"host": 0, "gc": 0}
        self.host = self.flash = self.gcs = 0
        self.wl_every, self.separate = wear_level_every, separate

    def _program(self, lpn, stream):
        if stream == "gc" and not self.separate:
            stream = "host"
        if self.open[stream] is None or self.wp[stream] == self.ppb:     # open block missing or full: take a free one
            self.open[stream], self.wp[stream] = self.free.pop(0), 0
        b, p = self.open[stream], self.wp[stream]
        self.owner[b][p] = lpn
        self.where[lpn] = (b, p)
        self.live[b] += 1
        self.wp[stream] += 1
        self.flash += 1

    def _gc(self):
        opened = set(b for b in self.open.values() if b is not None)
        full = [b for b in range(self.nb) if b not in opened and b not in self.free]
        self.gcs += 1
        if self.wl_every and self.gcs % self.wl_every == 0:
            victim = min(full, key=lambda b: self.erases[b])    # static wear levelling: recycle the least-worn (coldest) block
        else:
            victim = min(full, key=lambda b: self.live[b])      # greedy: the block with the fewest live pages
        for lpn in [x for x in self.owner[victim] if x is not None]:
            self._program(lpn, "gc")                            # copy the live pages out
        self.owner[victim] = [None] * self.ppb
        self.live[victim] = 0
        self.erases[victim] += 1
        self.free.append(victim)

    def write(self, lpn):
        self.host += 1
        if lpn in self.where:
            b, p = self.where.pop(lpn)
            self.owner[b][p] = None
            self.live[b] -= 1                                   # the old copy becomes garbage
        while len(self.free) < 3 and self.wp["host"] == self.ppb:
            self._gc()
        self._program(lpn, "host")


def run(op, pattern, wl=0, separate=False, writes_per_page=30, seed=1):
    ssd = SSD(overprovision=op, wear_level_every=wl, separate=separate)
    rnd = random.Random(seed)
    for lpn in range(ssd.logical):
        ssd.write(lpn)                                          # fill the drive once, sequentially
    ssd.host = ssd.flash = 0
    hot = max(1, ssd.logical // 10)
    for i in range(ssd.logical * writes_per_page):
        if pattern == "sequential":
            lpn = i % ssd.logical
        elif pattern == "random":
            lpn = rnd.randrange(ssd.logical)
        elif pattern == "hotcold":                              # 90% of writes hit 10% of the data
            lpn = rnd.randrange(hot) if rnd.random() < 0.9 else rnd.randrange(ssd.logical)
        else:                                                   # "veryhot": 99% of writes hit 2% of the data
            lpn = rnd.randrange(ssd.logical // 50) if rnd.random() < 0.99 else rnd.randrange(ssd.logical)
        ssd.write(lpn)
    return ssd


if __name__ == "__main__":
    print("write amplification = flash pages programmed / pages the host wrote   (64 blocks x 64 pages, 30 passes of writes)")
    print(f"{'spare capacity':>15} {'sequential':>11} {'random':>8} {'hot/cold 90/10':>15} {'hot/cold, streams separated':>28}")
    for op in (0.07, 0.15, 0.30, 0.50):
        row = [run(op, p) for p in ("sequential", "random", "hotcold")] + [run(op, "hotcold", separate=True)]
        print(f"{op * 100:14.0f}% " + " ".join(f"{s.flash / s.host:{w}.2f}" for s, w in zip(row, (11, 8, 15, 28))))
    print("hot/cold is WORSE than uniform here because relocated (cold) pages share blocks with fresh (hot) ones; keeping them in separate blocks recovers most of the loss.")
    print("no flash translation layer at all (rewrite the whole 64-page block for one 4 KiB write): write amplification 64.00")

    print()
    print("wear: erase count per block when 99% of writes hit 2% of the data (7% spare)")
    for label, wl in (("greedy GC only", 0), ("with static wear levelling", 20)):
        s = run(0.07, "veryhot", wl)
        mean = sum(s.erases) / s.nb
        print(f"  {label:28} min {min(s.erases):4}  max {max(s.erases):4}  mean {mean:7.1f}  max/mean {max(s.erases) / mean:4.2f}  write amplification {s.flash / s.host:.2f}")
