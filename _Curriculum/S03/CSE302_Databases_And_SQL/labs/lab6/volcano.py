"""L09's little query engine: iterator-model operators, and the sort, join and aggregation algorithms of the lecture, all on the
page-counting `engine.Engine`.  Used by demo_l09.py and by the sheet checker; the algorithms here are also what the reference
solution of Lab 6 is made from.

Every join yields the concatenation  left_tuple + right_tuple.  Output is handed over tuple by tuple and costs no page.
"""
import heapq
import math
from bisect import bisect_left

from engine import Engine


# ============================================================================== the iterator (Volcano) model
class Op:
    """An operator: open(), then next() until it returns None, then close().  `produced` counts the tuples it handed upwards."""
    label = "op"

    def __init__(self, *children):
        self.children = list(children)
        self.produced = 0

    def open(self):
        for c in self.children:
            c.open()

    def next(self):
        t = self._next()
        if t is not None:
            self.produced += 1
        return t

    def close(self):
        for c in self.children:
            c.close()

    def tree(self, depth=0):
        out = ["%s%s -> %d tuples" % ("  " * depth, self.label, self.produced)]
        for c in self.children:
            out += c.tree(depth + 1)
        return out


class Scan(Op):
    """Reads a file page by page; holds one frame."""

    def __init__(self, eng, name):
        super().__init__()
        self.eng, self.name = eng, name
        self.label = "Scan %s" % name

    def open(self):
        self.page_no, self.page, self.pos = 0, None, 0

    def _next(self):
        while True:
            if self.page is None:
                if self.page_no >= self.eng.num_pages(self.name):
                    return None
                self.page, self.pos = self.eng.read(self.name, self.page_no), 0
                self.page_no += 1
            if self.pos < len(self.page):
                self.pos += 1
                return self.page[self.pos - 1]
            self.eng.release(self.page)
            self.page = None

    def close(self):
        if self.page is not None:
            self.eng.release(self.page)
            self.page = None


class Filter(Op):
    def __init__(self, child, pred, text):
        super().__init__(child)
        self.pred = pred
        self.label = "Filter %s" % text

    def _next(self):
        while True:
            t = self.children[0].next()
            if t is None or self.pred(t):
                return t


class Project(Op):
    def __init__(self, child, cols):
        super().__init__(child)
        self.cols = cols
        self.label = "Project %s" % (list(cols),)

    def _next(self):
        t = self.children[0].next()
        return None if t is None else tuple(t[c] for c in self.cols)


class Limit(Op):
    def __init__(self, child, n):
        super().__init__(child)
        self.n = n
        self.label = "Limit %d" % n

    def _next(self):
        if self.produced >= self.n:
            return None                      # does NOT ask the child: this is why a pipeline can stop early
        return self.children[0].next()


class SortOp(Op):
    """Blocking: the first next() must drain the whole child before it can hand over one tuple.  (Sorted in memory here:
    the point is the order of events, not the page cost; the page cost is `ext_sort` below.)"""

    def __init__(self, child, col):
        super().__init__(child)
        self.col = col
        self.label = "Sort by column %d" % col
        self.buf = None

    def _next(self):
        if self.buf is None:
            rows = []
            while True:
                t = self.children[0].next()
                if t is None:
                    break
                rows.append(t)
            rows.sort(key=lambda t: t[self.col])
            self.buf = iter(rows)
        return next(self.buf, None)


def run(root):
    root.open()
    out = []
    while True:
        t = root.next()
        if t is None:
            break
        out.append(t)
    root.close()
    return out


# ============================================================================== external merge sort
def passes(n_pages, memory):
    """Number of passes of the external merge sort: pass 0 makes runs of `memory` pages, every later pass merges memory-1 runs."""
    if n_pages == 0:
        return 0
    runs, p = -(-n_pages // memory), 1
    while runs > 1:
        runs, p = -(-runs // (memory - 1)), p + 1
    return p


def sort_cost(n_pages, memory):
    """2 * N * passes: every pass reads and writes every page once (the last pass writes the sorted file)."""
    return 2 * n_pages * passes(n_pages, memory)


def merge_runs(eng, runs, out, col):
    cur, heap = [], []
    for i, r in enumerate(runs):
        pg = eng.read(r, 0)
        cur.append([pg, 0, 0, r])
        heapq.heappush(heap, (pg[0][col], i))
    outp = None
    while heap:
        _, i = heapq.heappop(heap)
        c = cur[i]
        if outp is None:
            outp = eng.new_page()
        outp.append(c[0][c[1]])
        if len(outp) >= eng.page_size:
            eng.write(out, outp)
            outp = None
        c[1] += 1
        if c[1] >= len(c[0]):
            eng.release(c[0])
            c[2] += 1
            if c[2] < eng.num_pages(c[3]):
                c[0], c[1] = eng.read(c[3], c[2]), 0
            else:
                continue
        heapq.heappush(heap, (c[0][c[1]][col], i))
    if outp is not None:
        eng.write(out, outp)
    for r in runs:
        eng.delete(r)


def ext_sort(eng, src, dst, col, log=None):
    """Sort file `src` by column `col` into file `dst`.  Cost: 2 * N * passes.  `log`, if given, receives after every pass the
    list of runs (each a list of tuples) so that a demo can show them."""
    B, n = eng.memory, eng.num_pages(src)
    eng.files[dst] = []
    if n == 0:
        return
    runs = []
    for i in range(0, n, B):
        pages = [eng.read(src, j) for j in range(i, min(i + B, n))]
        eng.sort_pages(pages, col)
        name = dst if n <= B else eng.temp("run")
        for p in pages:
            eng.write(name, p)
        runs.append(name)
    if log is not None:
        log.append([eng.tuples(r) for r in runs])
    while len(runs) > 1:
        new = []
        for g in range(0, len(runs), B - 1):
            out = dst if len(runs) <= B - 1 else eng.temp("run")
            merge_runs(eng, runs[g:g + B - 1], out, col)
            new.append(out)
        runs = new
        if log is not None:
            log.append([eng.tuples(r) for r in runs])


# ============================================================================== join algorithms (inner)
def nested_loop_join(eng, r, s, rcol, scol):
    """Tuple nested loop: for every tuple of R, scan all of S.  2 frames.  Cost N_R + t_R * N_S."""
    for i in range(eng.num_pages(r)):
        pr = eng.read(r, i)
        for t in pr:
            for j in range(eng.num_pages(s)):
                ps = eng.read(s, j)
                for u in ps:
                    if t[rcol] == u[scol]:
                        yield t + u
                eng.release(ps)
        eng.release(pr)


def block_nested_loop_join(eng, r, s, rcol, scol):
    """Hold a block of memory-1 pages of R, scan S once per block.  Cost N_R + ceil(N_R / (B-1)) * N_S."""
    nr, B = eng.num_pages(r), eng.memory
    for i in range(0, nr, B - 1):
        block = [eng.read(r, j) for j in range(i, min(i + B - 1, nr))]
        table = {}
        for p in block:
            for t in p:
                table.setdefault(t[rcol], []).append(t)
        for j in range(eng.num_pages(s)):
            ps = eng.read(s, j)
            for u in ps:
                for t in table.get(u[scol], ()):
                    yield t + u
            eng.release(ps)
        for p in block:
            eng.release(p)


class Index:
    """A static B+-tree-like index on column `col` of a file: leaf pages of (key, heap page number) sorted by key, and inner
    levels of (first key, child page).  Built for free (it 'already exists'); lookups cost real page reads."""

    def __init__(self, eng, heap, col):
        self.eng, self.heap, self.col, self.name = eng, heap, col, heap + ".idx"
        entries = sorted((t[col], pn) for pn, page in enumerate(eng.files[heap]) for t in page)
        self.entries = entries
        P, level, items, self.levels = eng.page_size, 0, entries, []
        while True:
            pages = [items[i:i + P] for i in range(0, len(items), P)] or [[]]
            eng.files["%s.%d" % (self.name, level)] = pages
            self.levels.append("%s.%d" % (self.name, level))
            if len(pages) == 1:
                break
            items = [(pg[0][0], k) for k, pg in enumerate(pages)]
            level += 1
        self.levels.reverse()                        # root first, leaves last
        self.height = len(self.levels)

    def lookup(self, key):
        """Yield the heap tuples with this key.  Reads: one page per level, further leaves if the key's entries continue,
        and every distinct heap page that holds a match."""
        eng, node = self.eng, 0
        for lv in self.levels[:-1]:
            pg = eng.read(lv, node)
            firsts = [e[0] for e in pg]
            node = pg[max(0, bisect_left(firsts, key) - 1)][1]
            eng.release(pg)
        leaf, pages = self.levels[-1], []
        while leaf is not None and node < eng.num_pages(leaf):
            pg = eng.read(leaf, node)
            for k, pn in pg:
                if k == key and pn not in pages:
                    pages.append(pn)
            more = bool(pg) and pg[-1][0] <= key
            eng.release(pg)
            node += 1
            if not more:
                break
        for pn in pages:
            hp = eng.read(self.heap, pn)
            for t in hp:
                if t[self.col] == key:
                    yield t
            eng.release(hp)

    def lookup_cost(self, key):
        """The same cost computed from the data alone (no engine), to check the counted reads against."""
        P = self.eng.page_size
        leaves = [self.entries[i:i + P] for i in range(0, len(self.entries), P)] or [[]]
        firsts = [lf[0][0] for lf in leaves if lf]
        node, n, pages = max(0, bisect_left(firsts, key) - 1), self.height - 1, set()
        while node < len(leaves):
            n += 1
            lf = leaves[node]
            pages |= {pn for k, pn in lf if k == key}
            node += 1
            if not (lf and lf[-1][0] <= key):
                break
        return n + len(pages)


def index_nested_loop_join(eng, r, s, rcol, scol, index):
    """For every tuple of R, look up its key in the index on S.  Cost N_R + sum over R of (height + more leaves + heap pages)."""
    for i in range(eng.num_pages(r)):
        pr = eng.read(r, i)
        for t in pr:
            for u in index.lookup(t[rcol]):
                yield t + u
        eng.release(pr)


class Cursor:
    """Reads a file tuple by tuple by position, holding one frame; moving back to an earlier page reads it again."""

    def __init__(self, eng, name):
        self.eng, self.name, self.no, self.page = eng, name, None, None

    def get(self, pos):
        P = self.eng.page_size
        pn = pos // P
        if pn >= self.eng.num_pages(self.name):
            return None
        if pn != self.no:
            if self.page is not None:
                self.eng.release(self.page)
            self.page, self.no = self.eng.read(self.name, pn), pn
        return self.page[pos % P] if pos % P < len(self.page) else None

    def close(self):
        if self.page is not None:
            self.eng.release(self.page)
            self.page = None


def merge_join(eng, rs, ss, rcol, scol):
    """Merge two files that are already sorted on their join columns.  Duplicates on both sides: for every R tuple the S group of
    equal keys is read again from its start.  2 frames.  Cost N_R + N_S plus the pages re-read when a group starts on an
    earlier page than the cursor is on."""
    rc, sc = Cursor(eng, rs), Cursor(eng, ss)
    sp, rp, prev_k, prev_end = 0, 0, None, 0
    try:
        while True:
            t = rc.get(rp)
            if t is None:
                return
            k = t[rcol]
            if prev_k is not None and k > prev_k:
                sp = max(sp, prev_end)               # everything up to the end of the last group has a smaller key
            while True:
                u = sc.get(sp)
                if u is None or u[scol] >= k:
                    break
                sp += 1
            q = sp
            while True:
                u = sc.get(q)
                if u is None or u[scol] != k:
                    break
                yield t + u
                q += 1
            prev_k, prev_end = k, q
            rp += 1
    finally:
        rc.close()
        sc.close()


def sort_merge_join(eng, r, s, rcol, scol):
    """Sort both inputs into temporary files, then merge.  Cost sort(R) + sort(S) + N_R + N_S (+ re-reads)."""
    rs, ss = eng.temp("sortedR"), eng.temp("sortedS")
    ext_sort(eng, r, rs, rcol)
    ext_sort(eng, s, ss, scol)
    yield from merge_join(eng, rs, ss, rcol, scol)
    eng.delete(rs)
    eng.delete(ss)


def in_memory_hash_join(eng, r, s, rcol, scol):
    """Build a hash table on R (all its pages stay in frames), probe with S.  Needs N_R <= B-1.  Cost N_R + N_S."""
    pages = [eng.read(r, i) for i in range(eng.num_pages(r))]
    table = {}
    for p in pages:
        for t in p:
            table.setdefault(t[rcol], []).append(t)
    for j in range(eng.num_pages(s)):
        ps = eng.read(s, j)
        for u in ps:
            for t in table.get(u[scol], ()):
                yield t + u
        eng.release(ps)
    for p in pages:
        eng.release(p)


def partition(eng, name, col, k, level, prefix):
    """Split a file into k files by hash of column `col`.  k output frames and 1 input frame.  Returns the names (None if empty)."""
    outs, names = [None] * k, [None] * k
    for i in range(eng.num_pages(name)):
        pg = eng.read(name, i)
        for t in pg:
            b = eng.h(t[col], level) % k
            if outs[b] is None:
                outs[b] = eng.new_page()
                names[b] = names[b] or eng.temp(prefix)
            outs[b].append(t)
            if len(outs[b]) >= eng.page_size:
                eng.write(names[b], outs[b])
                outs[b] = None
        eng.release(pg)
    for b in range(k):
        if outs[b] is not None:
            eng.write(names[b], outs[b])
    return names


def grace_hash_join(eng, r, s, rcol, scol, level=0, trace=None):
    """R is the build side.  If it fits (N_R <= B-1) join in memory; otherwise split both sides into B-1 partitions with the
    same hash function, write them, and join every pair of partitions the same way with the next level's hash function.
    A partition that did not get smaller (one key, or hopelessly skewed) falls back to block nested loop."""
    nr, B = eng.num_pages(r), eng.memory
    if nr == 0 or eng.num_pages(s) == 0:
        return
    if nr <= B - 1:
        yield from in_memory_hash_join(eng, r, s, rcol, scol)
        return
    rp = partition(eng, r, rcol, B - 1, level, "gR")
    sp = partition(eng, s, scol, B - 1, level, "gS")
    if trace is not None:
        trace.append((level, [eng.num_pages(x) if x else 0 for x in rp], [eng.num_pages(x) if x else 0 for x in sp]))
    for a, b in zip(rp, sp):
        if a is not None and b is not None:
            if eng.num_pages(a) >= nr:
                yield from block_nested_loop_join(eng, a, b, rcol, scol)
            else:
                yield from grace_hash_join(eng, a, b, rcol, scol, level + 1, trace)
        for x in (a, b):
            if x:
                eng.delete(x)


def hybrid_hash_join(eng, r, s, rcol, scol, share=0.9):
    """Like grace, but one partition of R stays in memory as a hash table and S tuples that belong to it are joined at once,
    without ever being written.  k spill partitions, m resident frames, 1 input frame: m + k + 1 = B.  `share` makes the
    resident part a little smaller than its frames, because hashing is not perfectly even."""
    nr, B, P = eng.num_pages(r), eng.memory, eng.page_size
    if nr <= B - 1:
        yield from in_memory_hash_join(eng, r, s, rcol, scol)
        return
    k = next((k for k in range(1, B - 1)
              if 1.25 * nr * (1 - share * (B - 1 - k) / nr) / k <= B - 1), None)   # spilled parts must fit, with 25 % to spare
    if k is None:
        yield from grace_hash_join(eng, r, s, rcol, scol)
        return
    m = B - 1 - k
    f = share * m / nr                                    # resident fraction of the hash range

    def where(t, col):
        u = (eng.h(t[col], 0) % 100003) / 100003.0
        return -1 if u < f else min(k - 1, int((u - f) / (1 - f) * k))
    frames = [eng.new_page() for _ in range(m)]          # the resident table's frames
    table, outs, rn, sn = {}, [None] * k, [None] * k, [None] * k
    for i in range(nr):
        pg = eng.read(r, i)
        for t in pg:
            b = where(t, rcol)
            if b < 0:
                table.setdefault(t[rcol], []).append(t)
            else:
                if outs[b] is None:
                    outs[b], rn[b] = eng.new_page(), rn[b] or eng.temp("hR")
                outs[b].append(t)
                if len(outs[b]) >= P:
                    eng.write(rn[b], outs[b])
                    outs[b] = None
        eng.release(pg)
    for b in range(k):
        if outs[b] is not None:
            eng.write(rn[b], outs[b])
            outs[b] = None
    souts = [None] * k
    for j in range(eng.num_pages(s)):
        pg = eng.read(s, j)
        for u in pg:
            b = where(u, scol)
            if b < 0:
                for t in table.get(u[scol], ()):
                    yield t + u
            else:
                if souts[b] is None:
                    souts[b], sn[b] = eng.new_page(), sn[b] or eng.temp("hS")
                souts[b].append(u)
                if len(souts[b]) >= P:
                    eng.write(sn[b], souts[b])
                    souts[b] = None
        eng.release(pg)
    for b in range(k):
        if souts[b] is not None:
            eng.write(sn[b], souts[b])
    for f_ in frames:
        eng.release(f_)
    for a, b in zip(rn, sn):
        if a is not None and b is not None:
            yield from grace_hash_join(eng, a, b, rcol, scol, 1)
        for x in (a, b):
            if x:
                eng.delete(x)


# ============================================================================== semi, anti and outer joins
def hash_join_variant(eng, left, right, lcol, rcol, kind, rwidth=1, null_aware=False):
    """Build a table on `right` (must fit), probe with `left`.  kind: inner, left (outer), semi, anti.
    null_aware=True gives NOT IN's meaning for anti: if the right side holds a NULL key nothing qualifies, and a NULL left key
    never qualifies against a non-empty right side."""
    pages = [eng.read(right, i) for i in range(eng.num_pages(right))]
    table, has_null, n_right = {}, False, 0
    for p in pages:
        for t in p:
            n_right += 1
            if t[rcol] is None:
                has_null = True
            else:
                table.setdefault(t[rcol], []).append(t)
    for j in range(eng.num_pages(left)):
        pl = eng.read(left, j)
        for t in pl:
            ms = table.get(t[lcol], []) if t[lcol] is not None else []
            if kind == "inner":
                for m in ms:
                    yield t + m
            elif kind == "left":
                if ms:
                    for m in ms:
                        yield t + m
                else:
                    yield t + (None,) * rwidth
            elif kind == "semi":
                if ms:
                    yield t
            elif kind == "anti":
                if null_aware:
                    if n_right == 0 or (not ms and not has_null and t[lcol] is not None):
                        yield t
                elif not ms:
                    yield t
        eng.release(pl)
    for p in pages:
        eng.release(p)


# ============================================================================== aggregation
def sort_aggregate(eng, src, gcol, vcol):
    """GROUP BY gcol: count(*) and sum(vcol), by sorting first.  Cost sort(N) + N."""
    tmp = eng.temp("agg")
    ext_sort(eng, src, tmp, gcol)
    cur, key, cnt, tot = Cursor(eng, tmp), None, 0, 0
    pos = 0
    while True:
        t = cur.get(pos)
        if t is None:
            break
        pos += 1
        if cnt and t[gcol] != key:
            yield (key, cnt, tot)
            cnt, tot = 0, 0
        key, cnt, tot = t[gcol], cnt + 1, tot + t[vcol]
    if cnt:
        yield (key, cnt, tot)
    cur.close()
    eng.delete(tmp)


def hash_aggregate(eng, src, gcol, vcol, level=0):
    """GROUP BY gcol with a hash table of group entries.  One frame holds page_size entries, so the table may hold
    (B-1) * page_size groups.  If the input has more groups than that, split it by hash first and aggregate every part.
    (The group count is a parameter of the real system's estimate; here we find it by looking at the data, which is free.)"""
    B, P = eng.memory, eng.page_size
    groups = len({t[gcol] for t in eng.tuples(src)})
    if groups > (B - 1) * P and level < 6:
        for part in partition(eng, src, gcol, B - 1, level, "aggp"):
            if part:
                yield from hash_aggregate(eng, part, gcol, vcol, level + 1)
                eng.delete(part)
        return
    frames = [eng.new_page() for _ in range(-(-groups // P))]
    table = {}
    for i in range(eng.num_pages(src)):
        pg = eng.read(src, i)
        for t in pg:
            c, s_ = table.get(t[gcol], (0, 0))
            table[t[gcol]] = (c + 1, s_ + t[vcol])
        eng.release(pg)
    for f in frames:
        eng.release(f)
    for g in sorted(table):
        yield (g, table[g][0], table[g][1])


# ============================================================================== the formulas of the lecture
def ceil_div(a, b):
    return -(-a // b)


def cost_nested_loop(n_r, t_r, n_s):
    return n_r + t_r * n_s


def cost_block_nested_loop(n_r, n_s, memory):
    return n_r + ceil_div(n_r, memory - 1) * n_s


def cost_sort_merge(n_r, n_s, memory):
    return sort_cost(n_r, memory) + sort_cost(n_s, memory) + n_r + n_s


def cost_hash_in_memory(n_r, n_s):
    return n_r + n_s


def cost_grace_ideal(n_r, n_s):
    """read both, write both partitioned, read both again"""
    return 3 * (n_r + n_s)


def partition_pages(eng, tuples, col, k, level):
    """The pages every partition occupies, computed from the data and the hash only (independent of the engine run)."""
    cnt = [0] * k
    for t in tuples:
        cnt[Engine.h(t[col], level) % k] += 1
    return [ceil_div(c, eng_page(eng)) for c in cnt]


def eng_page(eng):
    return eng.page_size


def cost_grace_exact(eng, r_tuples, s_tuples, rcol, scol):
    """One level of partitioning (no recursion needed): N_R + N_S reads, write and read back every partition's pages."""
    P, B = eng.page_size, eng.memory
    n_r, n_s = ceil_div(len(r_tuples), P), ceil_div(len(s_tuples), P)
    rp = partition_pages(eng, r_tuples, rcol, B - 1, 0)
    sp = partition_pages(eng, s_tuples, scol, B - 1, 0)
    return n_r + n_s + 2 * (sum(rp) + sum(sp)), rp, sp
