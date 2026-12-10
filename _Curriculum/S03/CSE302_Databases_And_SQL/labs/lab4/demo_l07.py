#!/usr/bin/env python3
"""Demo for lecture L07 (storage: pages, rows and the buffer manager).

Usage:  python demo_l07.py <command>
Commands: slotted pagemap decode frames page align nulls toast hot dead layout sorted lru ring walrule all
Every number in the lecture comes from this script (the `lru` and `layout` simulations are marked as such).
Needs PostgreSQL 15+ and the extensions pageinspect, pg_buffercache, pgstattuple (all from the standard contrib package).
"""
import os
import sys
import random

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pgcourse as pg

DB = "l07"


def fresh():
    pg.ensure_started()
    pg.recreate_db(DB)
    for ext in ("pageinspect", "pg_buffercache", "pgstattuple"):
        pg.query("create extension " + ext, db=DB)


def q(sql, **kw):
    return pg.query(sql, db=DB, **kw)


def show(rows, head):
    """Print rows as an aligned text table."""
    rows = [[("" if c is None else str(c)) for c in r] for r in rows]
    if os.environ.get("DEMO_MD"):                      # Markdown tables for the lecture pages
        print("| " + " | ".join(head) + " |")
        print("| " + " | ".join("---" for _ in head) + " |")
        for r in rows:
            print("| " + " | ".join(c.replace("|", "\\|") for c in r) + " |")
        return
    w = [max(len(h), *(len(r[i]) for r in rows)) if rows else len(h) for i, h in enumerate(head)]
    print(" | ".join(h.rjust(w[i]) for i, h in enumerate(head)))
    print("-+-".join("-" * x for x in w))
    for r in rows:
        print(" | ".join(c.rjust(w[i]) for i, c in enumerate(r)))


def print_plan(sql):
    """EXPLAIN (ANALYZE, BUFFERS) of one statement, without the planning lines (which vary with the catalog cache)"""
    lines = [r[0] for r in q("explain (analyze, buffers, costs off, timing off, summary off) " + sql)]
    cut = [i for i, l in enumerate(lines) if l.startswith("Planning")]
    print("\n".join(lines[:cut[0]] if cut else lines))


def rel_pages(t):
    return int(pg.value("select pg_relation_size('%s') / 8192" % t, db=DB))


def rows_per_page(t):
    r = q("select (ctid::text::point)[0]::int p, count(*) from %s group by 1 order by 1" % t)
    counts = [int(c) for _, c in r]
    return len(counts), counts[0], min(counts[:-1]) if len(counts) > 1 else counts[0]


def cmd_page():
    fresh()
    q("create table t(id int, name text, n smallint)")
    q("insert into t select i, 'row'||i, i % 7 from generate_series(1,5) i")
    print("-- page header of block 0 (lower = end of the line-pointer array, upper = start of the row area)")
    show(q("select lower, upper, special, pagesize from page_header(get_raw_page('t', 0))"), ["lower", "upper", "special", "pagesize"])
    print("-- line pointers and tuple headers")
    show(q("select lp, lp_off, lp_len, t_ctid, t_hoff, t_data from heap_page_items(get_raw_page('t', 0))"),
         ["lp", "lp_off", "lp_len", "t_ctid", "t_hoff", "t_data"])
    print("-- the same row addressed by its physical address, one page read")
    print_plan("select * from t where ctid = '(0,3)'")


def cmd_align():
    fresh()
    q("create table a1(a bool, b bigint, c bool, d bigint, e bool, f bigint)")
    q("create table a2(b bigint, d bigint, f bigint, a bool, c bool, e bool)")
    q("insert into a1 select true, i, false, i, true, i from generate_series(1, 200000) i")
    q("insert into a2 select i, i, i, true, false, true from generate_series(1, 200000) i")
    out = []
    for t in ("a1", "a2"):
        lp_len, hoff = q("select lp_len, t_hoff from heap_page_items(get_raw_page('%s', 0)) limit 1" % t)[0]
        data = q("select pg_column_size(%s.*) from %s limit 1" % (t, t))[0][0]
        pages, first, _ = rows_per_page(t)
        out.append([t, data, lp_len, first, pages, int(pg.value("select pg_relation_size('%s')" % t, db=DB)) // 1024])
    show(out, ["table", "pg_column_size", "lp_len", "rows_on_page_0", "pages", "size_kB"])
    print("-- tuples of 6 columns, bool=1 byte (align 1), bigint=8 bytes (align 8); header 23 bytes padded to t_hoff 24")


def cmd_nulls():
    fresh()
    q("create table n(c1 int, c2 int, c3 int, c4 int, c5 int, c6 int, c7 int, c8 int, c9 int)")
    q("insert into n values (1,2,3,4,5,6,7,8,9)")
    q("insert into n values (1,null,3,null,5,null,7,null,9)")
    q("insert into n values (null,null,null,null,null,null,null,null,null)")
    q("insert into n values (1,2,3,4,5,6,7,8,null)")
    show(q("select lp, lp_len, t_hoff, t_bits, (t_infomask & 1) as has_null_bit from heap_page_items(get_raw_page('n', 0))"),
         ["lp", "lp_len", "t_hoff", "t_bits", "HASNULL"])


def cmd_toast():
    fresh()
    q("create table doc(id int, small text, big text)")
    q("insert into doc select i, 'x', repeat('abcdefgh', 1250) from generate_series(1, 1000) i")       # 10,000 chars, compressible
    q("create table doc2(id int, small text, big text)")
    q("insert into doc2 select i, 'x', (select string_agg(md5(i::text || j::text), '') from generate_series(1, 320) j) from generate_series(1, 1000) i")  # 10,240 hex chars
    rows = []
    for t in ("doc", "doc2"):
        ln, sz = q("select length(big), pg_column_size(big) from %s limit 1" % t)[0]
        main = int(pg.value("select pg_relation_size('%s')" % t, db=DB))
        toast = int(pg.value("select pg_relation_size(reltoastrelid) from pg_class where relname = '%s'" % t, db=DB))
        rows.append([t, ln, sz, main // 8192, toast // 8192])
    show(rows, ["table", "chars", "stored_bytes", "main_pages", "toast_pages"])
    q("vacuum analyze doc; vacuum analyze doc2")
    print("-- selecting the small column never reads the toast table:")
    print_plan("select sum(id) from doc2")
    print("-- selecting the big column reads the toast pages too:")
    print_plan("select sum(length(big)) from doc2")


def cmd_hot():
    fresh()
    for ff in (100, 70):
        q("create table h%d(id int primary key, a int, b int, pad text) with (fillfactor=%d)" % (ff, ff))
        q("create index h%d_b on h%d(b)" % (ff, ff))
        q("insert into h%d select i, i, i, repeat('p', 60) from generate_series(1, 10000) i" % ff)
    s = pg.Session(DB)
    out = []
    for ff in (100, 70):
        pages0 = rel_pages("h%d" % ff)
        s.run("update h%d set a = a + 1" % ff)                          # a is not indexed: HOT is possible
        s.run("select pg_stat_force_next_flush()")
        hot_a = int(s.run("select n_tup_hot_upd from pg_stat_user_tables where relname = 'h%d'" % ff)[0][0])
        pages1 = rel_pages("h%d" % ff)
        s.run("update h%d set b = b + 1" % ff)                          # b is indexed: never HOT
        s.run("select pg_stat_force_next_flush()")
        r = s.run("select n_tup_upd, n_tup_hot_upd from pg_stat_user_tables where relname = 'h%d'" % ff)[0]
        out.append(["fillfactor %d" % ff, pages0, pages1, hot_a, int(r[0]) - 10000, int(r[1]) - hot_a])
    s.close()
    show(out, ["table", "pages_after_load", "pages_after_update_of_a", "HOT_in_update_of_a", "updates_of_b", "HOT_in_update_of_b"])
    print("-- a page of the fillfactor-70 table after the update of a: redirect line pointers (lp_flags 2) and heap-only tuples")
    show(q("select count(*) filter (where lp_flags = 2) redirects, count(*) filter (where t_infomask2 & 32768 <> 0) heap_only, "
           "count(*) filter (where t_infomask2 & 16384 <> 0) hot_updated, count(*) filter (where lp_flags = 1) normal from heap_page_items(get_raw_page('h70', 0))"),
         ["redirects", "heap_only", "hot_updated", "normal"])


def cmd_dead():
    fresh()
    q("create table d(id int primary key, v int, pad text)")
    q("insert into d select i, i, repeat('x', 100) from generate_series(1, 2000) i")
    print("pages after load:", rel_pages("d"), " live rows:", pg.value("select count(*) from d", db=DB))
    q("delete from d where id % 2 = 0")
    print("-- line pointers on page 0 right after the DELETE (no query has read the page since): the deleted rows are still there, t_xmax set")
    show(q("select lp, lp_flags, lp_len, t_xmax::text::bigint <> 0 as xmax_set, t_ctid from heap_page_items(get_raw_page('d', 0)) where lp <= 4"), ["lp", "lp_flags", "lp_len", "xmax_set", "t_ctid"])
    print("after DELETE of every second row: pages", rel_pages("d"), " live", pg.value("select count(*) from d", db=DB))
    q("vacuum d")
    print("after VACUUM: pages", rel_pages("d"), " free space %.1f%%" % float(pg.value("select free_percent from pgstattuple('d')", db=DB)))
    show(q("select lp, lp_flags, lp_len from heap_page_items(get_raw_page('d', 0)) where lp <= 4"), ["lp", "lp_flags", "lp_len"])
    q("create extension pg_freespacemap")
    show(q("select count(*) filter (where avail > 0) pages_with_free_space, sum(avail) free_bytes_recorded, max(avail) largest from pg_freespace('d')"),
         ["pages_with_free_space", "free_bytes_recorded", "largest"])
    q("insert into d select i, i, repeat('y', 100) from generate_series(2001, 3000) i")
    print("after inserting 1000 new rows: pages", rel_pages("d"), "(the freed space was reused)")
    q("delete from d where id > 1000")
    q("vacuum d")
    print("after deleting every row with id > 1000 and VACUUM: pages", rel_pages("d"), "(empty pages at the END of the file are cut off)")
    q("vacuum full d")
    print("after VACUUM FULL: pages", rel_pages("d"))
    q("create table e(id int, pad text)")
    q("insert into e select i, repeat('x', 100) from generate_series(1, 2000) i")
    q("delete from e where id <= 1000")
    before = rel_pages("e")
    q("vacuum e")
    print("table e: delete the FIRST half, VACUUM: pages", before, "->", rel_pages("e"), "(live rows at the end keep the file long)")


def cmd_layout():
    random.seed(7)
    # Simulation (not a measurement of any database): a table of N rows, k int4 columns, 8 kB pages, 24-byte header, 4-byte line pointer
    n, k = 1_000_000, 8
    row = 24 + 4 * k                      # t_hoff 24 + data
    row_al = (row + 7) // 8 * 8
    per_page = (8192 - 24) // (row_al + 4)
    row_pages = -(-n // per_page)
    col_per_page = (8192 - 24) // 4
    col_pages = -(-n // col_per_page)
    print("SIMULATION: %d rows, %d int4 columns" % (n, k))
    print("row layout:    %d bytes per row stored, %d rows per page, %d pages for sum(c3)" % (row_al, per_page, row_pages))
    print("column layout: 4 bytes per value, %d values per page, %d pages for sum(c3)  (%.1fx fewer)" % (col_per_page, col_pages, row_pages / col_pages))
    print("whole-row read (select *) of one row: row layout 1 page, column layout %d pages" % k)
    fresh()
    q("create table wide(id int, c1 int, c2 int, c3 int, c4 int, c5 int, c6 int, c7 int)")
    q("insert into wide select i, i, i, i, i, i, i, i from generate_series(1, 200000) i")
    q("create table narrow as select c3 from wide")
    q("vacuum analyze wide; vacuum analyze narrow")
    print("SIMULATION for the 200,000-row case: one 4-byte column with no row header would need %d pages" % -(-200000 // col_per_page))
    print("MEASURED, 200,000 rows:")
    for t, sql in (("wide", "select sum(c3) from wide"), ("narrow", "select sum(c3) from narrow")):
        plan = pg.explain(sql, db=DB)
        n0 = plan["Plan"]
        while "Plans" in n0 and "Shared Hit Blocks" in n0 and n0["Node Type"] != "Seq Scan":
            n0 = n0["Plans"][0]
        print("  %-7s pages in the file %5d   pages read by the aggregate %5d" % (t, rel_pages(t), n0["Shared Hit Blocks"] + n0["Shared Read Blocks"]))


def cmd_sorted():
    fresh()
    q("create table ord(k int, pad text)")
    q("select setseed(0.3); insert into ord select (random() * 1000000)::int, repeat('x', 80) from generate_series(1, 200000)")
    q("create index ord_k on ord(k)")
    q("alter table ord alter column k set statistics 10000")      # the sample is the whole table: the correlation is the same on every run
    q("analyze ord")
    pages = rel_pages("ord")
    print("table pages:", pages, "; rows:", pg.value("select count(*) from ord", db=DB))
    def plan_pages(sql):
        p = pg.explain(sql, db=DB, settings={"enable_seqscan": "off", "enable_bitmapscan": "off"})
        return p["Plan"]["Shared Hit Blocks"] + p["Plan"]["Shared Read Blocks"], p["Plan"]["Actual Rows"]
    query = "select count(*), sum(length(pad)) from ord where k between 500000 and 501999"
    print("the query returns %s rows" % pg.value("select count(*) from ord where k between 500000 and 501999", db=DB))
    print("heap order (insertion order is random in k): pages touched via the index =", plan_pages(query)[0])
    print("seq scan of the heap: pages touched =", pages)
    q("cluster ord using ord_k")
    q("analyze ord")
    print("after CLUSTER (rows physically sorted by k): pages touched via the index =", plan_pages(query)[0])
    print("binary search over a sorted file of %d pages: ceil(log2(%d)) = %d page reads to find the first match (computed, not run)" % (pages, pages, (pages - 1).bit_length()))
    q("select setseed(0.4); insert into ord select (random() * 1000000)::int, repeat('x', 80) from generate_series(1, 100000)")
    q("analyze ord")
    print("after 100,000 more random inserts: correlation of k with physical order, rounded to one decimal =", pg.value("select round(correlation::numeric, 1) from pg_stats where tablename = 'ord' and attname = 'k'", db=DB))


def sim_hits(policy, trace, cap):
    """SIMULATION of a buffer pool of `cap` frames with replacement `policy`; returns hits."""
    hits = 0
    if policy == "lru":
        order = []                                    # least recently used first
        for p in trace:
            if p in order:
                hits += 1
                order.remove(p)
            elif len(order) == cap:
                order.pop(0)
            order.append(p)
    elif policy == "mru":
        order = []
        for p in trace:
            if p in order:
                hits += 1
                order.remove(p)
            elif len(order) == cap:
                order.pop()
            order.append(p)
    elif policy == "clock":
        frames, ref, hand = [None] * cap, [0] * cap, 0
        where = {}
        for p in trace:
            if p in where:
                hits += 1
                ref[where[p]] = 1
                continue
            while frames[hand] is not None and ref[hand]:
                ref[hand] = 0
                hand = (hand + 1) % cap
            if frames[hand] is not None:
                del where[frames[hand]]
            frames[hand], ref[hand], where[p] = p, 1, hand
            hand = (hand + 1) % cap
    return hits


def cmd_lru():
    random.seed(11)
    cap = 100
    print("SIMULATION (Python, seed 11): pool of %d frames; hits out of the trace length" % cap)
    hot = [random.randrange(80) for _ in range(5000)]
    scan = list(range(1000, 1000 + 300))
    traces = {
        "A: 80 hot pages, random, 5,000 accesses": hot,
        "B: loop over 101 pages, 20 rounds": list(range(101)) * 20,
        "C: loop over 100 pages, 20 rounds": list(range(100)) * 20,
        "D: hot set (80 pages) then a scan of 300 cold pages then the hot set again": hot[:2000] + scan + hot[2000:4000],
    }
    rows = []
    for name, tr in traces.items():
        rows.append([name, len(tr)] + [sim_hits(p, tr, cap) for p in ("lru", "clock", "mru")])
    show(rows, ["trace", "length", "LRU hits", "clock hits", "MRU hits"])
    tr = traces["D: hot set (80 pages) then a scan of 300 cold pages then the hot set again"]
    # hits in the third phase only
    ring, hits, pool = [], 0, []
    for i, p in enumerate(tr):
        if p >= 1000:                                    # scan pages go to a private ring of 8 frames
            if p in ring:
                ring.remove(p)
            elif len(ring) == 8:
                ring.pop(0)
            ring.append(p)
        else:
            if p in pool:
                hits += 1 if i >= 2300 else 0
                pool.remove(p)
            elif len(pool) == cap:
                pool.pop(0)
            pool.append(p)
    print("  LRU with a ring for the scan: hits on the hot set after the scan = %d of 2000" % hits)
    for p in ("lru", "clock"):
        before = sim_hits(p, tr[:2300], cap)
        print("  %s: hits on the hot set after the scan = %d of 2000" % (p, sim_hits(p, tr, cap) - before))


def cmd_ring():
    fresh()
    q("create table big(id int, pad text)")
    q("insert into big select i, repeat('x', 90) from generate_series(1, 700000) i")
    q("create table small(id int, pad text)")
    q("insert into small select i, repeat('x', 90) from generate_series(1, 50000) i")
    q("vacuum analyze big; vacuum analyze small")
    print("shared_buffers:", pg.value("show shared_buffers", db=DB), "= %s buffers; big: %d pages (%d MB); small: %d pages"
          % (pg.value("select count(*) from pg_buffercache", db=DB), rel_pages("big"), rel_pages("big") * 8 // 1024, rel_pages("small")))
    pg.stop()
    pg.start()
    def explain_line(sql):
        for r in q("explain (analyze, buffers, costs off, timing off, summary off) " + sql):
            if "Buffers" in r[0] and "Planning" not in r[0]:
                return r[0].strip()
    def cached(t):
        return pg.value("select count(*) from pg_buffercache b where b.reldatabase = (select oid from pg_database where datname = '%s') "
                        "and b.relfilenode = pg_relation_filenode('%s')" % (DB, t), db=DB)
    print("cold start, seq scan of small (fits in the pool):  ", explain_line("select count(*) from small"))
    print("   buffers of small in the pool afterwards:", cached("small"))
    print("   second scan:                                   ", explain_line("select count(*) from small"))
    print("seq scan of big (larger than a quarter of the pool):", explain_line("select count(*) from big"))
    print("   buffers of big in the pool afterwards:", cached("big"), "(a ring of 32 buffers = 256 kB)")
    print("   second scan:                                    ", explain_line("select count(*) from big"))
    print("small is still cached: ", explain_line("select count(*) from small"))
    print("-- a query that fetches heap pages through an index uses ordinary buffers, no ring:")
    q("create index big_id on big(id)")
    print("   ", explain_line("select sum(length(pad)) from big where id < 20000"))
    print("   buffers of big in the pool afterwards:", cached("big"), "(the 32 ring buffers plus the heap pages of the index query)")
    print("-- usage counts of the buffers that belong to small and to big (usagecount 0-5; the clock sweep lowers it)")
    show(q("select c.relname, b.usagecount, count(*) from pg_buffercache b join pg_class c on b.relfilenode = pg_relation_filenode(c.oid) "
           "where b.reldatabase = (select oid from pg_database where datname = '%s') and c.relname in ('small', 'big') group by 1, 2 order by 1, 2" % DB),
         ["table", "usagecount", "buffers"])


def cmd_walrule():
    fresh()
    q("create table w(id int primary key, v int)")
    q("insert into w values (1, 0)")
    q("checkpoint")
    def state():
        return q("select b.isdirty, (page_header(get_raw_page('w', 0))).lsn from pg_buffercache b "
                 "where b.relfilenode = pg_relation_filenode('w') and b.relblocknumber = 0 and b.reldatabase = (select oid from pg_database where datname = '%s')" % DB)[0]
    d0, lsn0 = state()
    print("after CHECKPOINT:         page dirty = %s" % d0)
    q("update w set v = 1")
    d1, lsn1 = state()
    print("after UPDATE (committed): page dirty = %s" % d1)
    print("   page lsn moved forward:                       ", pg.value("select '%s'::pg_lsn > '%s'::pg_lsn" % (lsn1, lsn0), db=DB))
    print("   page lsn <= WAL flushed up to (the write-ahead rule):", pg.value("select '%s'::pg_lsn <= pg_current_wal_flush_lsn()" % lsn1, db=DB))
    q("checkpoint")
    d2, lsn2 = state()
    print("after CHECKPOINT:         page dirty = %s, page lsn unchanged: %s" % (d2, lsn2 == lsn1))


def md(rows, head):
    """a Markdown table"""
    print("| " + " | ".join(head) + " |")
    print("| " + " | ".join("---" for _ in head) + " |")
    for r in rows:
        print("| " + " | ".join(str(c) for c in r) + " |")


class TinyPage:
    """SIMULATION: a slotted page of 64 bytes with the layout of Lab 4 (header 8 bytes, slot 4 bytes), to draw it as byte ranges."""
    SIZE = 64

    def __init__(self):
        self.recs, self.offs, self.n, self.free_end = {}, {}, 0, self.SIZE

    def total_free(self, extra=0):
        return self.SIZE - 8 - 4 * (self.n + extra) - sum(len(r) for r in self.recs.values())

    def compact(self):
        end = self.SIZE
        for i in sorted(self.recs):
            end -= len(self.recs[i])
            self.offs[i] = end
        self.free_end = end

    def insert(self, rec):
        free = next((i for i in range(self.n) if i not in self.recs), None)
        need = len(rec) + (4 if free is None else 0)
        if need > self.total_free():
            return None
        if need > self.free_end - 8 - 4 * self.n:
            self.compact()
        if free is None:
            free, self.n = self.n, self.n + 1
        self.free_end -= len(rec)
        self.offs[free], self.recs[free] = self.free_end, rec
        return free

    def delete(self, i):
        self.recs.pop(i)
        self.offs.pop(i)

    def update(self, i, rec):
        if len(rec) <= len(self.recs[i]):
            self.recs[i] = rec
            return True
        if len(rec) > self.total_free() + len(self.recs[i]):
            return False
        self.recs.pop(i)
        self.offs.pop(i)
        if len(rec) > self.free_end - 8 - 4 * self.n:
            self.compact()
        self.free_end -= len(rec)
        self.offs[i], self.recs[i] = self.free_end, rec
        return True

    def byte_map(self):
        rows = [("0-7", "header: slot_count = %d, free_end = %d" % (self.n, self.free_end))]
        for i in range(self.n):
            a = 8 + 4 * i
            rows.append(("%d-%d" % (a, a + 3), "slot %d: %s" % (i, "(offset %d, length %d)" % (self.offs[i], len(self.recs[i])) if i in self.recs else "free (0, 0)")))
        gap_start, gap_end = 8 + 4 * self.n, self.free_end
        if gap_end > gap_start:
            rows.append(("%d-%d" % (gap_start, gap_end - 1), "free gap (%d bytes)" % (gap_end - gap_start)))
        pos = self.free_end
        for o, i in sorted((o, i) for i, o in self.offs.items()):
            if o > pos:
                rows.append(("%d-%d" % (pos, o - 1), "dead bytes (%d)" % (o - pos)))
            rows.append(("%d-%d" % (o, o + len(self.recs[i]) - 1), "record in slot %d: %s" % (i, self.recs[i].decode())))
            pos = o + len(self.recs[i])
        if pos < self.SIZE:
            rows.append(("%d-%d" % (pos, self.SIZE - 1), "dead bytes (%d)" % (self.SIZE - pos)))
        return rows


def cmd_slotted():
    p = TinyPage()
    steps = [("start: an empty page", None),
             ("insert 10 bytes 'AAAAAAAAAA'", lambda: p.insert(b"A" * 10)),
             ("insert 6 bytes 'BBBBBB'", lambda: p.insert(b"B" * 6)),
             ("insert 12 bytes 'CCCCCCCCCCCC'", lambda: p.insert(b"C" * 12)),
             ("delete slot 1", lambda: p.delete(1)),
             ("insert 5 bytes 'DDDDD'", lambda: p.insert(b"D" * 5)),
             ("update slot 0 to 14 bytes 'EEEEEEEEEEEEEE'", lambda: p.update(0, b"E" * 14))]
    for label, op in steps:
        result = op() if op else None
        print("**%s**%s, free_space() = %d" % (label, "" if op is None else (" returns %s" % result if result is not None else ""), p.free_end - 8 - 4 * p.n))
        print()
        md(p.byte_map(), ["bytes", "what is there"])
        print()


def cmd_pagemap():
    fresh()
    q("create table t(id int, name text, n smallint)")
    q("insert into t select i, 'row'||i, i % 7 from generate_series(1,5) i")
    lower, upper = [int(x) for x in q("select lower, upper from page_header(get_raw_page('t', 0))")[0]]
    items = q("select lp, lp_off, lp_len, t_ctid from heap_page_items(get_raw_page('t', 0)) order by lp")
    rows = [("0-23", "page header (24 bytes): lower = %d, upper = %d" % (lower, upper))]
    for lp, off, ln, ctid in items:
        a = 24 + 4 * (int(lp) - 1)
        rows.append(("%d-%d" % (a, a + 3), "slot %s: row starts at %s, is %s bytes long (address %s)" % (lp, off, ln, ctid)))
    rows.append(("%d-%d" % (lower, upper - 1), "free space (%d bytes)" % (upper - lower)))
    for lp, off, ln, ctid in reversed(items):
        off, ln = int(off), int(ln)
        rows.append(("%d-%d" % (off, off + ln - 1), "row of slot %s (%d bytes)" % (lp, ln)))
        pad = (ln + 7) // 8 * 8 - ln
        if pad:
            rows.append(("%d-%d" % (off + ln, off + ln + pad - 1), "padding to a multiple of 8 (%d bytes)" % pad))
    md(rows, ["bytes", "what is there"])


def cmd_decode():
    fresh()
    q("create table t(id int, name text, n smallint)")
    q("insert into t select i, 'row'||i, i % 7 from generate_series(1,5) i")
    data = q("select t_data from heap_page_items(get_raw_page('t', 0)) where lp = 1")[0][0][2:]
    b = bytes.fromhex(data)
    md([("0-3", b[0:4].hex(" "), "id = %d (4 bytes, little endian)" % int.from_bytes(b[0:4], "little")),
        ("4", b[4:5].hex(), "text length byte: %d means a %d-byte value, counting this byte" % (b[4], b[4] >> 1)),
        ("5-8", b[5:9].hex(" "), "the characters %s" % b[5:9].decode()),
        ("9", b[9:10].hex(), "padding: the next column needs an even address"),
        ("10-11", b[10:12].hex(" "), "n = %d (2 bytes, little endian)" % int.from_bytes(b[10:12], "little"))],
       ["data bytes", "hex", "meaning"])


def cmd_frames():
    trace = [1, 2, 3, 1, 4, 1, 5, 2, 1, 3]
    print("**LRU**, pool of 3 frames, accesses %s" % " ".join(map(str, trace)))
    print()
    pool, rows = [], []
    for k, p in enumerate(trace, 1):
        ev = ""
        if p in pool:
            res = "hit"
            pool.remove(p)
        else:
            res = "miss"
            if len(pool) == 3:
                ev = str(pool.pop(0))
        pool.append(p)
        rows.append((k, p, res, ev or "-", "  ".join(map(str, pool))))
    md(rows, ["request", "page", "result", "evicted", "pages in the pool, least recently used first"])
    print()
    print("**Clock**, pool of 3 frames (frame 0, 1, 2), the same accesses; each frame shows page:reference bit")
    print()
    frames, ref, hand, where, rows = [None] * 3, [0] * 3, 0, {}, []
    for k, p in enumerate(trace, 1):
        ev = ""
        if p in where:
            res = "hit"
            ref[where[p]] = 1
        else:
            res = "miss"
            while frames[hand] is not None and ref[hand]:
                ref[hand] = 0
                hand = (hand + 1) % 3
            if frames[hand] is not None:
                ev = str(frames[hand])
                del where[frames[hand]]
            frames[hand], ref[hand], where[p] = p, 1, hand
            hand = (hand + 1) % 3
        rows.append((k, p, res, ev or "-", "  ".join("%s:%d" % (f if f is not None else "-", r) for f, r in zip(frames, ref)), hand))
    md(rows, ["request", "page", "result", "evicted", "frame 0, frame 1, frame 2", "hand points to frame"])



COMMANDS = {"slotted": cmd_slotted, "pagemap": cmd_pagemap, "decode": cmd_decode, "frames": cmd_frames, "page": cmd_page, "align": cmd_align, "nulls": cmd_nulls, "toast": cmd_toast, "hot": cmd_hot, "dead": cmd_dead,
            "layout": cmd_layout, "sorted": cmd_sorted, "lru": cmd_lru, "ring": cmd_ring, "walrule": cmd_walrule}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS and sys.argv[1] != "all":
        print(__doc__)
        sys.exit(2)
    for name in (COMMANDS if sys.argv[1] == "all" else [sys.argv[1]]):
        if sys.argv[1] == "all":
            print("=== %s ===" % name)
        COMMANDS[name]()
