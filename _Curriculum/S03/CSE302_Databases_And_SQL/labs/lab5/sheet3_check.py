#!/usr/bin/env python3
"""Reproduces every computed answer of exercise sheet 3 (L07-L08).   python sheet3_check.py [N ...]

Run it AFTER you have solved the exercises by hand. With no argument it prints all ten answers; with numbers, only those.
Exercises 1, 8, 9 and 10 also measure on the course's private PostgreSQL server (it is started if needed).
"""
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

PAGE, PAGE_HDR, USABLE_IDX = 8192, 24, 8192 - 24 - 16


def maxalign(n):
    return (n + 7) // 8 * 8


def layout(cols):
    """data length of a row for columns given as (size, alignment) in order; returns (data_bytes, lp_len)"""
    off = 0
    for size, align in cols:
        off = (off + align - 1) // align * align + size
    return off, 24 + off


def rows_per_page(lp_len):
    return (PAGE - PAGE_HDR) // (maxalign(lp_len) + 4)


# ---------------------------------------------------------------- exercise 1
def ex1():
    T = {"smallint": (2, 2), "bigint": (8, 8), "boolean": (1, 1), "integer": (4, 4)}
    given = ["smallint", "bigint", "boolean", "integer", "bigint", "boolean"]
    better = ["bigint", "bigint", "integer", "smallint", "boolean", "boolean"]
    print("Exercise 1: t(a smallint, b bigint, c boolean, d integer, e bigint, f boolean)")
    for name, order in (("given order", given), ("widest first", better)):
        data, lp = layout([T[t] for t in order])
        rpp = rows_per_page(lp)
        print("  %-12s data %2d bytes, row (lp_len) %2d, takes %2d + 4 = %2d, %3d rows per page, 1,000,000 rows = %d pages (%.1f MB)" % (
            name, data, lp, maxalign(lp), maxalign(lp) + 4, rpp, -(-1_000_000 // rpp), -(-1_000_000 // rpp) * 8 / 1024))
    import pgcourse as pg
    pg.ensure_started()
    pg.recreate_db("sheet3")
    for name, order in (("t_given", given), ("t_better", better)):
        cols = ", ".join("%s %s" % ("abcdef"[i], t) for i, t in enumerate(order))
        pg.query("create table %s(%s)" % (name, cols), db="sheet3")
        pg.query("insert into %s select 1,1,1,1,1,1 from generate_series(1, 20000)" % name, db="sheet3") if False else None
    pg.query("create table m_given(a smallint, b bigint, c boolean, d integer, e bigint, f boolean)", db="sheet3")
    pg.query("create table m_better(b bigint, e bigint, d integer, a smallint, c boolean, f boolean)", db="sheet3")
    pg.query("insert into m_given select 1, i, true, 1, i, false from generate_series(1, 20000) i", db="sheet3")
    pg.query("insert into m_better select i, i, 1, 1, true, false from generate_series(1, 20000) i", db="sheet3")
    for t in ("m_given", "m_better"):
        r = pg.query("select max(lp_len) from heap_page_items(get_raw_page('%s', 0))" % t, db="sheet3") if False else None
    pg.query("create extension if not exists pageinspect", db="sheet3")
    for t in ("m_given", "m_better"):
        lp = pg.value("select lp_len from heap_page_items(get_raw_page('%s', 0)) limit 1" % t, db="sheet3")
        n = pg.value("select count(*) from heap_page_items(get_raw_page('%s', 0))" % t, db="sheet3")
        print("  measured %-9s lp_len %s, rows on page 0: %s" % (t, lp, n))


# ---------------------------------------------------------------- exercise 2
def ex2():
    print("Exercise 2: slotted page of 64 bytes, header 8, slot 4")
    size = 64
    recs, count, free_end = {}, 0, size

    def total_free(extra=0):
        return size - 8 - 4 * (count + extra) - sum(len(r) for r in recs.values())

    def compact():
        nonlocal free_end
        end = size
        offs = {}
        for i in sorted(recs):
            end -= len(recs[i])
            offs[i] = end
        free_end = end
        return offs
    offs = {}

    def state(label, result):
        print("  %-26s -> %-5s free_end %2d  slots %s  free_space %d" % (label, result, free_end, [(offs.get(i, 0), len(recs[i])) if i in recs else (0, 0) for i in range(count)], free_end - 8 - 4 * count))

    def insert(tag, n):
        nonlocal count, free_end
        rec = tag * n
        free = next((i for i in range(count) if i not in recs), None)
        need = n + (4 if free is None else 0)
        if need > total_free():
            state("insert %d bytes %s" % (n, tag), None)
            return
        if need > free_end - 8 - 4 * count:
            new = compact()
            offs.update(new)
        if free is None:
            free = count
            count += 1
        free_end -= n
        offs[free] = free_end
        recs[free] = rec
        state("insert %d bytes %s" % (n, tag), free)

    def delete(i):
        recs.pop(i)
        offs.pop(i)
        state("delete slot %d" % i, True)

    def update(i, tag, n):
        nonlocal free_end
        rec = tag * n
        if n <= len(recs[i]):
            recs[i] = rec
            state("update slot %d to %d bytes" % (i, n), True)
            return
        if n > total_free() + len(recs[i]):
            state("update slot %d to %d bytes" % (i, n), False)
            return
        old = recs.pop(i)
        offs.pop(i, None)
        if n > free_end - 8 - 4 * count:
            offs.update(compact())
        free_end -= n
        offs[i] = free_end
        recs[i] = rec
        state("update slot %d to %d bytes" % (i, n), True)
    insert("A", 8); insert("B", 20); insert("C", 8); delete(0); insert("D", 12)
    update(1, "E", 26)
    update(2, "F", 3)
    update(1, "G", 24)
    insert("H", 1)
    insert("I", 2)


# ---------------------------------------------------------------- exercises 3 and 4
def sim(policy, trace, cap, verbose=False):
    """hits and the list of misses for a pool of `cap` frames"""
    hits, misses = 0, []
    if policy in ("lru", "mru", "fifo"):
        order = []
        for p in trace:
            if p in order:
                hits += 1
                if policy != "fifo":
                    order.remove(p)
                    order.append(p)
            else:
                misses.append(p)
                if len(order) == cap:
                    order.pop(-1 if policy == "mru" else 0)
                order.append(p)
    else:
        frames, ref, hand, where = [None] * cap, [0] * cap, 0, {}
        for p in trace:
            if p in where:
                hits += 1
                ref[where[p]] = 1
                continue
            misses.append(p)
            while frames[hand] is not None and ref[hand]:
                ref[hand] = 0
                hand = (hand + 1) % cap
            if frames[hand] is not None:
                del where[frames[hand]]
            frames[hand], ref[hand], where[p] = p, 1, hand
            hand = (hand + 1) % cap
    return hits, misses


def opt_hits(trace, cap):
    """hits of the optimal policy (evict the page whose next use is furthest away)"""
    pool, hits = [], 0
    for i, p in enumerate(trace):
        if p in pool:
            hits += 1
            continue
        if len(pool) == cap:
            def nxt(q):
                return trace.index(q, i + 1) if q in trace[i + 1:] else 10 ** 9
            pool.remove(max(pool, key=nxt))
        pool.append(p)
    return hits


def ex3():
    print("Exercise 3: pool of 3 frames, accesses 1 2 3 4 1 2 5 1 2 3 4 5")
    tr = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    print("  optimal policy (evict the page used furthest in the future): hits %d" % opt_hits(tr, 3))
    for pol in ("lru", "clock", "fifo"):
        h, m = sim(pol, tr, 3)
        print("  %-5s hits %d, misses %d" % (pol, h, len(m)))
    for pol in ("lru", "clock"):
        order, ms = [], []
        frames, ref, hand, where = [None] * 3, [0] * 3, 0, {}
        out = []
        if pol == "lru":
            pool = []
            for i, p in enumerate(tr, 1):
                if p in pool:
                    pool.remove(p); pool.append(p); out.append("%d:hit %s" % (i, pool))
                else:
                    ev = pool.pop(0) if len(pool) == 3 else None
                    pool.append(p); out.append("%d:miss(evict %s) %s" % (i, ev, pool))
        else:
            for i, p in enumerate(tr, 1):
                if p in where:
                    ref[where[p]] = 1; out.append("%d:hit %s" % (i, frames)); continue
                while frames[hand] is not None and ref[hand]:
                    ref[hand] = 0; hand = (hand + 1) % 3
                ev = frames[hand]
                if ev is not None:
                    del where[ev]
                frames[hand], ref[hand], where[p] = p, 1, hand
                hand = (hand + 1) % 3
                out.append("%d:miss(evict %s) %s ref %s hand %d" % (i, ev, frames, ref, hand))
        print("  trace of %s:" % pol)
        for o in out:
            print("    " + o)


def ex4():
    print("Exercise 4: pool of 4 frames, 20 rounds of the loop 1 2 3 4 5 (100 accesses)")
    tr = [1, 2, 3, 4, 5] * 20
    for pol in ("lru", "clock", "mru"):
        h, m = sim(pol, tr, 4)
        print("  %-5s hits %d misses %d" % (pol, h, len(m)))
    # a loop of 5 pages inside a pool of 4 plus the cure: scan pages use a ring of 1 frame, the other 3 frames serve a hot set
    hot = [10, 11, 12] * 10
    scan = list(range(100, 160))
    tr2 = hot + scan + hot
    h, m = sim("lru", tr2, 4)
    print("  hot set of 3 pages x10, scan of 60 pages, hot set again, LRU on 4 frames: hits %d of %d, misses in the last 30 accesses: %d" % (
        h, len(tr2), len([x for x in m[3 + 60:]])))
    pool, ring_misses, last = [], 0, 0
    for i, p in enumerate(tr2):                      # hot pages: LRU on 3 frames; scan pages (>= 100): a private ring of 1 frame
        if p >= 100:
            continue
        if p in pool:
            pool.remove(p)
        else:
            if i >= len(tr2) - 30:
                last += 1
            if len(pool) == 3:
                pool.pop(0)
        pool.append(p)
    print("  the same with the scan confined to a ring of 1 frame and the hot set on 3 frames: misses in the last 30 accesses: %d" % last)


# ---------------------------------------------------------------- exercise 5
def entry_bytes(key_bytes):
    return maxalign(8 + key_bytes) + 4


def levels(n, entry):
    leaf, inner = int(USABLE_IDX * 0.9) // entry, int(USABLE_IDX * 0.7) // entry
    pages, lv = -(-n // leaf), 1
    sizes = [pages]
    while pages > 1:
        pages = -(-pages // inner)
        sizes.append(pages)
        lv += 1
    return leaf, inner, lv, sizes


def ex5():
    print("Exercise 5: index on 10,000,000 rows")
    for name, kb in (("bigint", 8), ("text of 24 characters (1 length byte + 24)", 25)):
        e = entry_bytes(kb)
        leaf, inner, lv, sizes = levels(10_000_000, e)
        print("  %-44s entry %2d bytes, leaf %3d, internal %3d, pages per level (leaf first) %s, %d levels, %.0f MB" % (
            name, e, leaf, inner, sizes, lv, sum(sizes) * 8 / 1024))
    print("  point lookup = levels + 1 heap page: bigint %d, text %d" % (levels(10_000_000, 20)[2] + 1, levels(10_000_000, entry_bytes(25))[2] + 1))


# ---------------------------------------------------------------- exercises 6 and 7: a B+ tree of nested lists
class Node:
    def __init__(self, leaf):
        self.leaf, self.keys, self.kids = leaf, [], []


class Tree:
    def __init__(self, cap):
        self.cap, self.min, self.root, self.splits = cap, cap // 2, Node(True), []

    def insert(self, k):
        path, n = [], self.root
        while not n.leaf:
            i = sum(1 for s in n.keys if s <= k)
            path.append((n, i))
            n = n.kids[i]
        if k in n.keys:
            return
        n.keys.append(k)
        n.keys.sort()
        if len(n.keys) <= self.cap:
            return
        mid = (len(n.keys) + 1) // 2
        r = Node(True)
        r.keys, n.keys = n.keys[mid:], n.keys[:mid]
        self.splits.append("leaf %s | %s" % (n.keys, r.keys))
        sep, child = r.keys[0], r
        while path:
            p, i = path.pop()
            p.keys.insert(i, sep)
            p.kids.insert(i + 1, child)
            if len(p.keys) <= self.cap:
                return
            m = len(p.keys) // 2
            up = p.keys[m]
            r = Node(False)
            r.keys, r.kids = p.keys[m + 1:], p.kids[m + 1:]
            p.keys, p.kids = p.keys[:m], p.kids[:m + 1]
            self.splits.append("internal %s | %s, key %d moves up" % (p.keys, r.keys, up))
            sep, child = up, r
        root = Node(False)
        root.keys, root.kids = [sep], [self.root, child]
        self.root = root

    def delete(self, k):
        events = []
        path, n = [], self.root
        while not n.leaf:
            i = sum(1 for s in n.keys if s <= k)
            path.append((n, i))
            n = n.kids[i]
        if k not in n.keys:
            return ["key %d not found" % k]
        n.keys.remove(k)
        events.append("remove %d from its leaf, which now holds %s" % (k, n.keys))
        while path and len(n.keys) < self.min:
            p, i = path.pop()
            left = p.kids[i - 1] if i > 0 else None
            right = p.kids[i + 1] if i + 1 < len(p.kids) else None
            if left and len(left.keys) > self.min:
                if n.leaf:
                    n.keys.insert(0, left.keys.pop()); p.keys[i - 1] = n.keys[0]
                else:
                    n.keys.insert(0, p.keys[i - 1]); n.kids.insert(0, left.kids.pop()); p.keys[i - 1] = left.keys.pop()
                events.append("borrow from the left sibling: parent separator becomes %d" % p.keys[i - 1])
                return events
            if right and len(right.keys) > self.min:
                if n.leaf:
                    n.keys.append(right.keys.pop(0)); p.keys[i] = right.keys[0]
                else:
                    n.keys.append(p.keys[i]); n.kids.append(right.kids.pop(0)); p.keys[i] = right.keys.pop(0)
                events.append("borrow from the right sibling: parent separator becomes %d" % p.keys[i])
                return events
            a, b, s = (left, n, i - 1) if left else (n, right, i)
            if a.leaf:
                a.keys += b.keys
            else:
                a.keys += [p.keys[s]] + b.keys
                a.kids += b.kids
            del p.keys[s]
            del p.kids[s + 1]
            events.append("merge into %s (%s)" % (a.keys, "the separator is dropped from the parent" if a.leaf else "the separator is pulled down into the merged node"))
            n = p
        if not self.root.leaf and not self.root.keys:
            self.root = self.root.kids[0]
            events.append("the root had no key left: the tree shrinks by one level")
        return events

    def show(self):
        lines, level = [], [self.root]
        while level:
            lines.append("   ".join(str(n.keys) for n in level))
            level = [c for n in level if not n.leaf for c in n.kids]
        return lines


def ex6():
    print("Exercise 6: capacity 3, insert 5 15 25 35 45 20 30 40 10 50")
    t = Tree(3)
    for k in (5, 15, 25, 35, 45, 20, 30, 40, 10, 50):
        before = len(t.splits)
        t.insert(k)
        new = t.splits[before:]
        print("  insert %2d: %s" % (k, "; ".join(new) if new else "no split"))
        for l in t.show():
            print("      " + l)
    print("  splits in total: %d (%d leaf, %d internal)" % (len(t.splits), sum(s.startswith("leaf") for s in t.splits), sum(s.startswith("internal") for s in t.splits)))


def ex7():
    print("Exercise 7: capacity 4 (minimum 2 keys), insert 10 20 ... 120, then delete 20, 30, 40, 10, 50, 60, 70, 80, 90")
    t = Tree(4)
    for k in range(10, 130, 10):
        t.insert(k)
    print("  start:")
    for l in t.show():
        print("      " + l)
    for k in (20, 30, 40, 10, 50, 60, 70, 80, 90):
        ev = t.delete(k)
        print("  delete %d: %s" % (k, "; ".join(ev)))
        for l in t.show():
            print("      " + l)


# ---------------------------------------------------------------- exercises 8, 9, 10 (measured)
def pages(pg, db, sql, settings=None):
    p = pg.explain(sql, db=db, settings=settings)["Plan"]
    nodes, stack = [], [p]
    while stack:
        n = stack.pop(); nodes.append(n); stack.extend(n.get("Plans", []))
    idx = [n["Index Name"] for n in nodes if "Index Name" in n]
    scan = [n["Node Type"] for n in nodes if "Scan" in n["Node Type"]][0]
    return p["Shared Hit Blocks"] + p["Shared Read Blocks"], scan, idx[0] if idx else "-", p["Actual Rows"]


def ex8():
    import pgcourse as pg
    print("Exercise 8: events(tenant 0-49, kind 0-9, ts, pad), 400,000 rows, three candidate indexes")
    pg.ensure_started()
    pg.recreate_db("sheet3")
    db = "sheet3"
    pg.query("create table ev(tenant int, kind int, ts int, pad text)", db=db)
    pg.query("insert into ev select (abs(('x' || substr(md5(i::text || 'a'), 1, 8))::bit(32)::int)) % 50, (abs(('x' || substr(md5(i::text || 'b'), 1, 8))::bit(32)::int)) % 10, i, repeat('x', 40) from generate_series(1, 400000) i", db=db)
    queries = [("(i)   tenant = 7 and ts > 399000", "select * from ev where tenant = 7 and ts > 399000"),
               ("(ii)  tenant = 7 and kind = 3 order by ts desc limit 20", "select * from ev where tenant = 7 and kind = 3 order by ts desc limit 20"),
               ("(iii) kind = 3 and ts > 399000", "select * from ev where kind = 3 and ts > 399000")]
    print("  heap pages:", pg.value("select pg_relation_size('ev') / 8192", db=db))
    for cols in ("(tenant, kind, ts)", "(kind, tenant, ts)", "(tenant, ts, kind)"):
        pg.query("drop index if exists ev_ix", db=db)
        pg.query("create index ev_ix on ev %s" % cols, db=db)
        pg.query("analyze ev", db=db)
        res = [pages(pg, db, sql) for _, sql in queries]
        print("  index %-20s %s pages; " % (cols, pg.value("select pg_relation_size('ev_ix') / 8192", db=db)) + "; ".join("%s: %d pages (%s, %s rows)" % (q[0].split(")")[0] + ")", r[0], r[1], r[3]) for q, r in zip(queries, res)))


def ex9():
    import pgcourse as pg
    print("Exercise 9: sales(id, amount 0-9999, pad), 300,000 rows, index on amount")
    pg.ensure_started()
    pg.recreate_db("sheet3")
    db = "sheet3"
    pg.query("create table sales(id int, amount int, pad text)", db=db)
    pg.query("insert into sales select i, abs(('x' || substr(md5(i::text), 1, 8))::bit(32)::int) % 10000, repeat('x', 100) from generate_series(1, 300000) i", db=db)
    pg.query("create index sales_amount on sales(amount)", db=db)
    pg.query("analyze sales", db=db)
    print("  heap pages:", pg.value("select pg_relation_size('sales') / 8192", db=db), " index pages:", pg.value("select pg_relation_size('sales_amount') / 8192", db=db))
    for label, where in (("amount >= 9900", "amount >= 9900"), ("amount >= 5000", "amount >= 5000"), ("amount >= 100", "amount >= 100")):
        sql = "select sum(length(pad)) from sales where %s" % where
        auto = pages(pg, db, sql)
        idx = pages(pg, db, sql, {"enable_seqscan": "off", "enable_bitmapscan": "off"})
        bit = pages(pg, db, sql, {"enable_seqscan": "off", "enable_indexscan": "off"})
        print("  %-16s rows %6s: planner picks %-16s %5d pages;  forced index scan %6d;  bitmap %5d" % (label, auto[3] if False else pg.value("select count(*) from sales where %s" % where, db=db), auto[1], auto[0], idx[0], bit[0]))
    plan = "\n".join(r[0] for r in pg.query("explain (analyze, buffers, costs off, timing off, summary off) select sum(length(pad)) from sales where amount >= 100", db=db))
    print("  plan of the 99% query (amount >= 100):\n    " + plan.split("Planning")[0].replace("\n", "\n    ").rstrip())
    print("  a function on the column:", pages(pg, db, "select sum(length(pad)) from sales where amount::text = '9990'"), "pages")
    print("  the same, rewritten:", pages(pg, db, "select sum(length(pad)) from sales where amount = 9990"), "pages")


def ex10():
    import json
    import pgcourse as pg
    print("Exercise 10: pages dirtied by n inserts into an index of P leaf pages")
    pg.ensure_started()
    pg.recreate_db("sheet3")
    db = "sheet3"
    pg.query("create extension pgstattuple", db=db)
    pg.query("create table r(k int)", db=db)
    pg.query("insert into r select abs(('x' || substr(md5(i::text), 1, 8))::bit(32)::int) from generate_series(1, 200000) i", db=db)
    pg.query("create index r_k on r(k)", db=db)
    P = int(pg.value("select leaf_pages from pgstatindex('r_k')", db=db))
    print("  index r_k: %d leaf pages" % P)
    for n in (100, 1000, 5000):
        pg.query("checkpoint", db=db)
        sql = "explain (analyze, buffers, timing off, format json) insert into r select abs(('x' || substr(md5(i::text || 'n%d'), 1, 8))::bit(32)::int) from generate_series(1, %d) i" % (n, n)
        plan = json.loads("\n".join(x[0] for x in pg.query(sql, db=db)))[0]["Plan"]
        expected = P * (1 - (1 - 1 / P) ** n)
        print("  n = %5d random keys: expected distinct leaf pages %.0f; measured pages dirtied (index + heap) %d" % (n, expected, plan["Shared Dirtied Blocks"]))
    pg.query("create table s(k int)", db=db)
    pg.query("insert into s select i from generate_series(1, 200000) i", db=db)
    pg.query("create index s_k on s(k)", db=db)
    pg.query("checkpoint", db=db)
    sql = "explain (analyze, buffers, timing off, format json) insert into s select i from generate_series(200001, 201000) i"
    plan = json.loads("\n".join(x[0] for x in pg.query(sql, db=db)))[0]["Plan"]
    print("  1,000 ascending keys: pages dirtied %d (heap rows are 4 bytes + 24 header: about %d heap pages)" % (plan["Shared Dirtied Blocks"], -(-1000 // ((8192 - 24) // 36))))


EXERCISES = {1: ex1, 2: ex2, 3: ex3, 4: ex4, 5: ex5, 6: ex6, 7: ex7, 8: ex8, 9: ex9, 10: ex10}

if __name__ == "__main__":
    want = [int(a) for a in sys.argv[1:]] or sorted(EXERCISES)
    for n in want:
        EXERCISES[n]()
        print()
