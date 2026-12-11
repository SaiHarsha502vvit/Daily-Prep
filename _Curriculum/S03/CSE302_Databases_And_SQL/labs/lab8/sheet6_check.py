#!/usr/bin/env python3
"""Reproduces every computed answer of Exercise Sheet 6 (B3-DB, lectures L13 and L14).  Usage: python sheet6_check.py
Everything here is computation on the numbers of the exercises; nothing needs the server."""
import bisect
import hashlib
import itertools
import math
import random

# ---------------------------------------------------------------------------------------------- Exercise 1

def ex1():
    print("Ex1: which recovery steps does each engine need?")
    engines = [("A: pages written at commit, pool never writes unfinished pages", True, False),
               ("B: no write at commit, pool may write any page", False, True),
               ("C: pages written at commit, pool may write any page", True, True),
               ("D: no write at commit, pool never writes unfinished pages", False, False)]
    for name, force, steal in engines:
        need = ("redo" if not force else "") + (" and " if (not force and steal) else "") + ("undo" if steal else "")
        print("  %s -> %s" % (name, need or "nothing"))


# ---------------------------------------------------------------------------------------------- Exercise 2

def ex2():
    pages, rate, interval = 20000, 200, 300
    for iv in (300, 150, 60):
        k = rate * iv
        touched = pages * (1 - (1 - 1 / pages) ** k)
        first, other = 3725 + 34, 71 + 34
        wal = touched * first + (k - touched) * other
        plain = k * other
        print("Ex2: interval %3d s: %6d updates, %7.0f distinct pages first touched, WAL %6.2f MB (without images %5.2f MB), factor %.2f" %
              (iv, k, touched, wal / 1e6, plain / 1e6, wal / plain))


# ---------------------------------------------------------------------------------------------- Exercise 3 and 4: ARIES

LOG = [  # lsn, type, txn, prev, page, change
    (100, "update", "X", 0, "Q1", +4), (110, "update", "Y", 0, "Q2", -3), (120, "begin_checkpoint", None, None, None, None),
    (130, "update", "X", 100, "Q3", +1), (140, "end_checkpoint", None, None, None, None),
    (150, "update", "Z", 0, "Q1", +2), (160, "commit", "Y", 110, None, None), (170, "update", "X", 130, "Q2", -6),
    (180, "end", "Y", 160, None, None), (190, "update", "W", 0, "Q4", +5), (200, "commit", "Z", 150, None, None),
    (210, "update", "X", 170, "Q1", +7),
]
CKPT_ATT, CKPT_DPT, MASTER = {"X": 130, "Y": 110}, {"Q1": 100, "Q2": 110, "Q3": 130}, 120
START = {"Q1": 50, "Q2": 50, "Q3": 50, "Q4": 50}
DISK = {"Q1": (100, 54), "Q2": (110, 47), "Q3": (0, 50), "Q4": (190, 55)}


def aries(log, disk, stop_after_clrs=None):
    log = [r + (None,) * (7 - len(r)) for r in log]
    pages = {p: list(v) for p, v in disk.items()}
    att, dpt, fin = {}, {}, set()
    for lsn, typ, t, prev, page, ch, un in log:
        if lsn < MASTER:
            continue
        if typ in ("update", "clr"):
            att[t] = lsn
            dpt.setdefault(page, lsn)
        elif typ == "commit":
            att[t] = lsn; fin.add(t)
        elif typ == "end":
            att.pop(t, None); fin.add(t)
        elif typ == "end_checkpoint":
            for x, l in CKPT_ATT.items():
                if x not in fin:
                    att.setdefault(x, l)
            for p, l in CKPT_DPT.items():
                dpt[p] = min(dpt.get(p, l), l)
    committed = {t for lsn, typ, t, *_ in log if typ == "commit"}
    losers = {t: l for t, l in att.items() if t not in committed}
    redo_from = min(dpt.values())
    decisions = []
    for lsn, typ, t, prev, page, ch, un in log:
        if lsn < redo_from or typ not in ("update", "clr"):
            continue
        if page not in dpt or dpt[page] > lsn:
            decisions.append((lsn, "skip: page not dirty yet"))
        elif pages[page][0] >= lsn:
            decisions.append((lsn, "skip: page LSN %d >= %d" % (pages[page][0], lsn)))
        else:
            pages[page][0] = lsn; pages[page][1] += ch
            decisions.append((lsn, "apply -> %d" % pages[page][1]))
    new = max(r[0] for r in log) + 10
    ends = []
    for t in sorted(att):
        if t in committed:
            log.append((new, "end", t, att[t], None, None, None)); ends.append((new, t)); new += 10
    todo = dict(losers)
    last = dict(att)
    undone, clrs = [], 0
    while todo:
        t = max(todo, key=todo.get)
        lsn = todo[t]
        rec = next(r for r in log if r[0] == lsn)
        if rec[1] == "update":
            log.append((new, "clr", t, last[t], rec[4], -rec[5], rec[3]))
            pages[rec[4]][0] = new; pages[rec[4]][1] -= rec[5]
            undone.append((lsn, t, "CLR %d: %s %+d, undoNext %d" % (new, rec[4], -rec[5], rec[3])))
            last[t] = new; new += 10; clrs += 1
            if stop_after_clrs is not None and clrs >= stop_after_clrs:
                return dict(att=att, dpt=dpt, losers=losers, redo_from=redo_from, decisions=decisions, undone=undone, log=log, pages=None, ends=ends)
            nxt = rec[3]
        elif rec[1] == "clr":
            nxt = rec[6]
            undone.append((lsn, t, "CLR: continue at %d" % nxt))
        else:
            nxt = rec[3]
        if nxt:
            todo[t] = nxt
        else:
            log.append((new, "end", t, last[t], None, None, None)); undone.append(("", t, "end %d" % new)); new += 10
            del todo[t]
        if stop_after_clrs is not None and clrs >= stop_after_clrs:
            return dict(att=att, dpt=dpt, losers=losers, redo_from=redo_from, decisions=decisions, undone=undone, log=log, pages=None, ends=ends)
    return dict(att=att, dpt=dpt, losers=losers, redo_from=redo_from, decisions=decisions, undone=undone, log=log,
                pages={p: v[1] for p, v in pages.items()}, ends=ends)


def ex3():
    r = aries(LOG, DISK)
    print("Ex3: analysis: transaction table %s, dirty page table %s" % (r["att"], r["dpt"]))
    print("     losers %s; redo starts at %d" % (r["losers"], r["redo_from"]))
    print("     redo decisions: %s" % r["decisions"])
    print("     undo: %s" % r["undone"])
    print("     end records for winners: %s" % r["ends"])
    want = dict(START)
    for lsn, typ, t, prev, page, ch, *_ in [x + (None,) * (7 - len(x)) for x in LOG]:
        if typ == "update" and t in ("Y", "Z"):
            want[page] += ch
    print("     final values %s ; only winners Y and Z applied to the start values: %s ; equal: %s" % (r["pages"], want, r["pages"] == want))


def ex4():
    r1 = aries(LOG, DISK, stop_after_clrs=2)
    kept = [x for x in r1["log"] if x[0] > 210]
    print("Ex4: after 2 compensation records the power fails; log written by recovery 1: %s" % [(x[0], x[1], x[2]) + ((x[4], x[5], x[6]) if x[1] == "clr" else ()) for x in kept])
    r2 = aries([x[:6] if x[1] != "clr" else x for x in r1["log"]], DISK)
    print("     recovery 2: losers %s, redo from %d" % (r2["losers"], r2["redo_from"]))
    print("     redo: %s" % r2["decisions"])
    print("     undo: %s" % r2["undone"])
    print("     final values %s" % r2["pages"])
    clrs = sum(1 for x in r2["log"] if x[1] == "clr")
    print("     compensation records in all: %d (updates of losers X and W: %d)" % (clrs, sum(1 for x in LOG if x[1] == "update" and x[2] in ("X", "W"))))


# ---------------------------------------------------------------------------------------------- Exercise 5

def ex5():
    print("Ex5: RPO and RTO (restore speed 200 GB/hour; log replay 20 minutes per hour of work; log archived every 5 minutes)")
    size_gb, speed = 600, 200
    restore_h = size_gb / speed
    print("   restore of the base backup: %.1f hours" % restore_h)
    plans = [("A: full copy at 02:00 every night, no archive", 24, 0), ("B: full copy every Sunday 02:00 + log archive every 5 min", 7 * 24, 5),
             ("C: full copy every night + log archive every 5 min", 24, 5)]
    for name, period, arch in plans:
        if arch == 0:
            print("   %s: worst RPO %d h, RTO %.1f h" % (name, period, restore_h))
        else:
            replay = period * 20 / 60
            print("   %s: worst RPO %d min, worst RTO %.1f h restore + %.1f h replay = %.1f h" % (name, arch, restore_h, replay, restore_h + replay))


# ---------------------------------------------------------------------------------------------- Exercise 6

def ex6():
    print("Ex6: participant B fails (restarts) at each point of 2PC")
    rows = [("before it received PREPARE", "B has nothing durable: it is not prepared; on PREPARE it may still answer, or the coordinator times out and aborts both",
             "abort"),
            ("after answering yes (prepared), before the decision", "B restarts still prepared (the promise is in its log) and asks the coordinator: no decision yet, so B waits; A waits too",
             "decided later by the coordinator"),
            ("after the coordinator wrote COMMIT, before B got it", "B restarts prepared, asks, learns COMMIT, commits", "commit"),
            ("after B committed, before the coordinator learnt it", "nothing is left to do for B; the coordinator repeats COMMIT PREPARED, B answers 'already done'", "commit")]
    for r in rows:
        print("   %s -> %s [%s]" % r)


# ---------------------------------------------------------------------------------------------- Exercise 7

def ex7():
    print("Ex7: quorums")
    for n in (7, 8, 9):
        maj = n // 2 + 1
        print("   N=%d: majority %d, tolerates %d failures; a 3+4 style cut: groups of %s" % (n, maj, n - maj, "3 and 4" if n == 7 else "4 and 4" if n == 8 else "4 and 5"))
    print("   (W, R) for N = 5 so that reads and writes both still work with 1 box failed (W <= 4, R <= 4) and W + R > 5:")
    pairs = [(w, r) for w in range(1, 6) for r in range(1, 6) if w + r > 5 and w <= 4 and r <= 4]
    print("   %s" % pairs)
    print("   with 2 boxes failed (W <= 3, R <= 3): %s" % [(w, r) for w in range(1, 6) for r in range(1, 6) if w + r > 5 and w <= 3 and r <= 3])


# ---------------------------------------------------------------------------------------------- Exercise 8

def ex8():
    rnd = random.Random(2026)
    shops = [int(rnd.paretovariate(1.1)) % 400 for _ in range(60000)]       # which shop an order belongs to (skewed)
    days = [rnd.randrange(365) for _ in range(60000)]
    n = 4
    h = lambda x: int(hashlib.md5(str(x).encode()).hexdigest(), 16)
    cand = {
        "hash(shop)": [h(s) % n for s in shops],
        "hash(order id)": [h(i) % n for i in range(60000)],
        "range(day)": [d * n // 365 for d in days],
        "hash(shop, day)": [h((s, d)) % n for s, d in zip(shops, days)],
    }
    print("Ex8: rows per shard (60000 orders, 4 shards)")
    for name, assign in cand.items():
        counts = [assign.count(i) for i in range(n)]
        print("   %-18s %s  largest shard %.1f%%" % (name, counts, 100 * max(counts) / 60000))
    top = max(set(shops), key=shops.count)
    print("   the biggest shop has %.1f%% of the orders" % (100 * shops.count(top) / 60000))
    last_week = [i for i, d in enumerate(days) if d >= 358]
    print("   orders of the last week (days 358-364) on shards, by range(day): %s" % sorted({cand['range(day)'][i] for i in last_week}))
    shards_for_shop = {}
    for s, d in zip(shops, days):
        shards_for_shop.setdefault(s, set()).add(h((s, d)) % n)
    print("   under hash(shop, day) the orders of shop %d are spread over %d shards" % (top, len(shards_for_shop[top])))


# ---------------------------------------------------------------------------------------------- Exercise 9

def ring(nodes, vn=64):
    return sorted((int(hashlib.md5(("%s#%d" % (nd, v)).encode()).hexdigest(), 16), nd) for nd in nodes for v in range(vn))


def owner(pts, key):
    i = bisect.bisect(pts, (int(hashlib.md5(str(key).encode()).hexdigest(), 16), "~"))
    return pts[i % len(pts)][1]


def ex9():
    keys = range(60000)
    hk = lambda k: int(hashlib.md5(str(k).encode()).hexdigest(), 16)
    moved_mod = sum(1 for k in keys if hk(k) % 6 != hk(k) % 8)
    a, b = ring(["n%d" % i for i in range(6)]), ring(["n%d" % i for i in range(8)])
    moved_ring = sum(1 for k in keys if owner(a, k) != owner(b, k))
    buckets = 24
    old = {bk: bk % 6 for bk in range(buckets)}               # 24 buckets on 6 machines: 4 each
    # a planned move: take 1 bucket from each old machine to feed machines 6 and 7: 6 buckets move (3 each)
    new = dict(old)
    moves = 0
    for m, target in zip(range(6), [6, 6, 6, 7, 7, 7]):
        bk = [x for x in range(buckets) if old[x] == m][0]
        new[bk] = target; moves += 1
    print("Ex9: 6 -> 8 machines, 60000 keys: mod N moves %d (%.1f%%); a ring with 64 points per machine moves %d (%.1f%%); fair share 25.0%%" %
          (moved_mod, 100 * moved_mod / 60000, moved_ring, 100 * moved_ring / 60000))
    print("     24 buckets (4 per machine), 6 buckets handed over: %d of 24 buckets move = %.1f%% of the data" % (moves, 100 * moves / 24))
    # exact fraction for mod: keys with k mod 6 == k mod 8 over period lcm(6, 8) = 24
    stay = sum(1 for k in range(24) if k % 6 == k % 8)
    print("     exact for mod: of every 24 consecutive keys %d keep their machine, so %.1f%% move" % (stay, 100 * (24 - stay) / 24))


def lecture_checks():
    stay = sum(1 for k in range(30) if k % 5 == k % 6)
    print("L14 challenge 2: 5 -> 6 shards with mod: %d of 30 keys stay, so %.1f%% move; a ring would move about %.1f%%" % (stay, 100 * (30 - stay) / 30, 100 / 6))


def main():
    lecture_checks()
    for f in (ex1, ex2, ex3, ex4, ex5, ex6, ex7, ex8, ex9):
        f()


if __name__ == "__main__":
    main()
