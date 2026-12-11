"""Wrong solution a1_sort_slurps_in_python_lists: reads page after page into a Python list, sorts it all at once: never more than one frame, but not the algorithm."""
import heapq


def external_sort(eng, src, dst, col):
    """Sort file `src` by column `col` into file `dst`.  Pass 0 sorts runs of B pages in memory; every later pass merges
    B-1 runs.  Every pass reads and writes every page once: 2 * N * passes."""
    B, n = eng.memory, eng.num_pages(src)
    eng.files[dst] = []
    if n == 0:
        return
    allt = []
    for i in range(n):
        pg = eng.read(src, i)
        allt += pg
        eng.release(pg)
    allt.sort(key=lambda t: t[col])
    for i in range(0, len(allt), eng.page_size):
        p = eng.new_page()
        p += allt[i:i + eng.page_size]
        eng.write(dst, p)
    return
    runs = []
    for i in range(0, n, B):
        pages = [eng.read(src, j) for j in range(i, min(i + B, n))]
        eng.sort_pages(pages, col)
        name = dst if n <= B else eng.temp("run")
        for p in pages:
            eng.write(name, p)
        runs.append(name)
    while len(runs) > 1:
        new = []
        for g in range(0, len(runs), B - 1):
            out = dst if len(runs) <= B - 1 else eng.temp("run")
            merge_runs(eng, runs[g:g + B - 1], out, col)
            new.append(out)
        runs = new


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


def sort_merge_join(eng, r, s, rcol, scol):
    """Sort both inputs into temporary files, then merge them.  Two frames in the merge: one page of each file.
    For every R tuple, the S tuples with the same key are read again from the start of their group, so duplicates on both
    sides give every pair; a group that starts on an earlier page than the cursor is on costs a page read again."""
    rs, ss = eng.temp("sortedR"), eng.temp("sortedS")
    external_sort(eng, r, rs, rcol)
    external_sort(eng, s, ss, scol)
    rc, sc = Cursor(eng, rs), Cursor(eng, ss)
    sp, rp, prev_k, prev_end = 0, 0, None, 0
    try:
        while True:
            t = rc.get(rp)
            if t is None:
                return
            k = t[rcol]
            if prev_k is not None and k > prev_k:
                sp = max(sp, prev_end)               # everything before the end of the last group has a smaller key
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
        eng.delete(rs)
        eng.delete(ss)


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


def grace_hash_join(eng, r, s, rcol, scol, level=0):
    """R is the build side.  If it fits (N_R <= B-1 pages) build a hash table and probe with S.  Otherwise split both
    sides into B-1 partitions with the hash function of this level, write them, and join each pair of partitions in the same
    way with the next level's hash function.  A partition that did not get smaller (one key, or hopeless skew) is joined by
    block nested loop, which needs no hashing."""
    nr, B = eng.num_pages(r), eng.memory
    if nr == 0 or eng.num_pages(s) == 0:
        return
    if nr <= B - 1:
        yield from in_memory_hash_join(eng, r, s, rcol, scol)
        return
    rp = partition(eng, r, rcol, B - 1, level, "gR")
    sp = partition(eng, s, scol, B - 1, level, "gS")
    for a, b in zip(rp, sp):
        if a is not None and b is not None:
            if eng.num_pages(a) >= nr:
                yield from block_nested_loop_join(eng, a, b, rcol, scol)
            else:
                yield from grace_hash_join(eng, a, b, rcol, scol, level + 1)
        for x in (a, b):
            if x:
                eng.delete(x)
