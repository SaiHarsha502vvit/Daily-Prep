#!/usr/bin/env python3
"""Demo for lecture L08 (indexes: B+ trees, hash indexes and when they are used).

Usage:  python demo_l08.py <command>
Commands: btree fanout splits dedup uses multicol covering crossover partial cannot kinds writecost uuid
Every number in the lecture comes from this script. Needs PostgreSQL 15+ with the contrib extensions
pageinspect, pgstattuple, pg_visibility and btree_gin.
"""
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pgcourse as pg

DB = "l08"


def fresh():
    pg.ensure_started()
    pg.recreate_db(DB)
    for ext in ("pageinspect", "pgstattuple", "pg_visibility", "btree_gin"):
        pg.query("create extension " + ext, db=DB)


def q(sql, **kw):
    return pg.query(sql, db=DB, **kw)


def val(sql):
    return pg.value(sql, db=DB)


def show(rows, head):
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


def pages(rel):
    return int(val("select pg_relation_size('%s') / 8192" % rel))


def plan(sql, settings=None, lines=None):
    """Print the plan. Buffers are shown as pages = shared hit + shared read: how many page accesses the node made."""
    import re
    pre = "".join("set %s = %s;\n" % kv for kv in (settings or {}).items())
    rows = pg.query(pre + "explain (analyze, buffers, costs off, timing off, summary off) " + sql, db=DB)
    out = [r[0] for r in rows]
    cut = [i for i, l in enumerate(out) if l.startswith("Planning")]
    out = out[:cut[0]] if cut else out

    def pages(m):
        n = sum(int(x) for x in re.findall(r"(?:hit|read)=(\d+)", m.group(0)))
        return "Buffers: pages=%d" % n
    out = [re.sub(r"Buffers: shared [^\n]*", pages, l) for l in out]
    print("\n".join(out[:lines] if lines else out))


def cost(sql, settings=None):
    """(node type, index name, pages touched = shared hit + read of the whole plan, rows)"""
    p = pg.explain(sql, db=DB, settings=settings)["Plan"]
    nodes = []
    stack = [p]
    while stack:
        n = stack.pop()
        nodes.append(n)
        stack.extend(n.get("Plans", []))
    leaf = [n for n in nodes if "Scan" in n["Node Type"]][0]
    idx = [n["Index Name"] for n in nodes if "Index Name" in n]
    return (leaf["Node Type"], idx[0] if idx else "", p["Shared Hit Blocks"] + p["Shared Read Blocks"], p["Actual Rows"],
            leaf.get("Heap Fetches"))


def cmd_fanout():
    fresh()
    q("create table f(id int, pad text)")
    q("insert into f select i, 'x' from generate_series(1, 1000000) i")
    q("create index f_id on f(id)")
    q("vacuum analyze f")
    print("-- one index entry of an int4 key: 8-byte header + 4-byte key, padded to 16, + 4-byte line pointer")
    leaf = int(val("select leaf_pages from pgstatindex('f_id')"))
    m = q("select version, level, root, fastroot from bt_metap('f_id')")[0]
    print("bt_metap: version %s, level %s, root block %s" % (m[0], m[1], m[2]))
    child = q("select (ctid::text::point)[0]::int from bt_page_items('f_id', %s) where itemoffset = 1" % m[2])[0][0]
    show([[lbl] + list(q("select live_items, avg_item_size, free_size, type from bt_page_stats('f_id', %s)" % blk)[0])
          for lbl, blk in (("root", m[2]), ("first child of the root", child), ("a leaf (block 1)", 1))],
         ["page", "live_items", "avg_item_size", "free_size", "type"])
    s = q("select tree_level, index_size, root_block_no, internal_pages, leaf_pages, avg_leaf_density from pgstatindex('f_id')")[0]
    print("pgstatindex: tree_level %s, internal_pages %s, leaf_pages %s, avg_leaf_density %s%%" % (s[0], s[3], s[4], s[5]))
    usable = 8192 - 24 - 16
    per_leaf = int(usable * 0.9) // 20
    per_inner = int(usable * 0.7) // 20
    n_leaf = -(-1_000_000 // per_leaf)
    n_l1 = -(-n_leaf // per_inner)
    print("computed: usable bytes per page %d; an entry takes 16 + 4 = 20 bytes" % usable)
    print("computed: leaves are filled to 90%%: %d entries; internal pages to 70%%: %d entries (fan-out)" % (per_leaf, per_inner))
    print("computed: 1,000,000 / %d = %d leaves (measured %d); %d / %d = %d pages above them; then the root: %d levels" %
          (per_leaf, n_leaf, leaf, n_leaf, per_inner, n_l1, 3 if n_l1 > 1 else 2))
    print("computed: levels for N rows = 1 + ceil(log_%d(N / %d)): N = 1e9 gives %d levels" % (per_inner, per_leaf, 1 + math.ceil(math.log(1e9 / per_leaf) / math.log(per_inner))))
    print("-- a point lookup reads one page per level plus the heap page:")
    plan("select * from f where id = 777777")


def cmd_splits():
    fresh()
    rows = []
    for name, expr in (("ascending", "i"), ("random", "('x' || substr(md5(i::text), 1, 8))::bit(32)::int"), ("built after load", None)):
        q("create table s_%s(k int)" % name.split()[0])
        t = "s_%s" % name.split()[0]
        if name != "built after load":
            q("create index %s_k on %s(k)" % (t, t))
            q("insert into %s select %s from generate_series(1, 200000) i" % (t, expr))
        else:
            q("insert into %s select ('x' || substr(md5(i::text), 1, 8))::bit(32)::int from generate_series(1, 200000) i" % t)
            q("create index %s_k on %s(k)" % (t, t))
        s = q("select leaf_pages, avg_leaf_density, leaf_fragmentation from pgstatindex('%s_k')" % t)[0]
        rows.append([name, pages(t + "_k"), s[0], s[1], s[2]])
    show(rows, ["insertion order", "index_pages", "leaf_pages", "avg_leaf_density_%", "leaf_fragmentation_%"])


def cmd_dedup():
    fresh()
    q("create table d(k int, pad int)")
    q("insert into d select i % 1000, i from generate_series(1, 500000) i")
    q("create index d_on on d(k) with (deduplicate_items = on)")
    q("create index d_off on d(k) with (deduplicate_items = off)")
    q("create index d_unique_like on d(pad)")
    show([["500,000 entries, 1,000 distinct keys, dedup on", pages("d_on")], ["same, dedup off", pages("d_off")],
          ["500,000 distinct keys (for comparison)", pages("d_unique_like")]], ["index", "pages"])
    print("-- inside one leaf page of d_on: items are posting lists (several heap addresses under one key)")
    show(q("select itemoffset, ctid, itemlen, nulls, vars, dead, htid, tids is not null as posting_list, "
           "coalesce(array_length(tids, 1), 1) as heap_pointers from bt_page_items('d_on', 2) where itemoffset between 2 and 4"),
         ["itemoffset", "ctid", "itemlen", "nulls", "vars", "dead", "htid", "posting_list", "heap_pointers"])


def cmd_uses():
    fresh()
    q("create table u(id int primary key, name text, pad text)")
    q("insert into u select i, 'name' || lpad(i::text, 6, '0'), repeat('x', 60) from generate_series(1, 200000) i")
    q("create index u_name on u(name)")
    q("vacuum analyze u")
    print("table pages:", pages("u"), " primary key index pages:", pages("u_pkey"), " name index pages:", pages("u_name"))
    for title, sql in (("point:", "select * from u where id = 4242"),
                       ("range:", "select * from u where id between 4242 and 4341"),
                       ("prefix (the database is in the C locale):", "select * from u where name like 'name0042%'"),
                       ("ORDER BY ... LIMIT without any sort:", "select * from u order by id desc limit 5"),
                       ("ORDER BY on a column without an index:", "select * from u order by pad, id limit 5")):
        print("--", title, sql)
        plan(sql)


def cmd_multicol():
    fresh()
    q("create table m(a int, b int, pad text)")
    q("select setseed(0.4); insert into m select (random() * 99)::int, (random() * 999)::int, repeat('x', 40) from generate_series(1, 500000)")
    q("analyze m")
    queries = [("a = 5 and b = 7", "select * from m where a = 5 and b = 7"),
               ("a = 5", "select * from m where a = 5"),
               ("b = 7", "select * from m where b = 7"),
               ("a = 5 and b between 100 and 110", "select * from m where a = 5 and b between 100 and 110"),
               ("a between 5 and 7 and b = 7", "select * from m where a between 5 and 7 and b = 7"),
               ("a = 5 order by b limit 3", "select * from m where a = 5 order by b limit 3")]
    out = []
    print("table pages:", pages("m"))
    res = {}
    for ix in ("(a, b)", "(b, a)"):
        q("drop index if exists m_ix")
        q("create index m_ix on m%s" % ix)
        q("analyze m")
        res[ix] = [cost(sql) for _, sql in queries]
        print("index %s: %d pages" % (ix, pages("m_ix")))
    for i, (label, sql) in enumerate(queries):
        out.append([label] + ["%s, %d pages, %d rows" % (res[ix][i][0], res[ix][i][2], res[ix][i][3]) for ix in ("(a, b)", "(b, a)")])
    show(out, ["query", "index (a, b)", "index (b, a)"])


def cmd_covering():
    fresh()
    q("create table c(id int primary key, k int, v int, pad text)")
    q("insert into c select i, i % 10000, i, repeat('x', 80) from generate_series(1, 300000) i")
    q("create index c_k on c(k)")
    q("create index c_k_v on c(k) include (v)")
    q("analyze c")
    sql = "select k, v from c where k between 100 and 119"
    print("heap pages:", pages("c"), " index c_k:", pages("c_k"), " index c_k_v (with INCLUDE v):", pages("c_k_v"))
    q("drop index c_k_v")
    print("-- index c_k only: the heap must be visited for v")
    plan(sql)
    q("create index c_k_v on c(k) include (v)")
    q("drop index c_k")
    print("-- index c_k_v (k, include v), before VACUUM: the planner prefers a bitmap scan; forced to an index-only scan:")
    plan(sql)
    plan(sql, {"enable_bitmapscan": "off"})
    print("pages marked all-visible:", val("select all_visible from pg_visibility_map_summary('c')"))
    q("vacuum c")
    print("-- after VACUUM")
    plan(sql)
    print("pages marked all-visible:", val("select all_visible from pg_visibility_map_summary('c')"), "of", pages("c"))
    q("update c set v = v + 1 where k between 100 and 119")
    print("-- after an UPDATE of those 600 rows, before the next VACUUM")
    plan(sql)


def cmd_crossover():
    fresh()
    q("create table x(id int, k int, pad text)")
    q("select setseed(0.2); insert into x select i, (random() * 999999)::int, repeat('x', 100) from generate_series(1, 300000) i")
    q("create index x_k on x(k)")
    q("analyze x")
    tp = pages("x")
    print("heap pages:", tp, " index pages:", pages("x_k"), " rows: 300000, k uniform in 0..999999, not correlated with position")
    rows = []
    for frac in (0.00001, 0.0001, 0.0005, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 0.6, 0.9):
        hi = int(1000000 * frac)
        sql = "select sum(length(pad)) from x where k < %d" % hi
        d = cost(sql)
        i = cost(sql, {"enable_seqscan": "off", "enable_bitmapscan": "off"})
        b = cost(sql, {"enable_seqscan": "off", "enable_indexscan": "off"})
        s = cost(sql, {"enable_indexscan": "off", "enable_bitmapscan": "off"})
        rows.append(["%.3f%%" % (frac * 100), val("select count(*) from x where k < %d" % hi),
                     d[0], i[2], b[2], s[2]])
    show(rows, ["selectivity", "rows", "planner picks", "index scan pages", "bitmap scan pages", "seq scan pages"])


def cmd_partial():
    fresh()
    q("create table o(id int primary key, status text, email text, created int)")
    q("insert into o select i, case when i % 100 = 0 then 'open' else 'done' end, 'User' || i || '@Example.com', i from generate_series(1, 300000) i")
    q("create index o_status on o(status, id)")
    q("create index o_open on o(id) where status = 'open'")
    q("vacuum analyze o")
    show([["o_status (status, id), all 300,000 rows", pages("o_status")], ["o_open (id) where status = 'open'", pages("o_open")]], ["index", "pages"])
    print("-- the query that matches the predicate of the partial index:")
    plan("select id from o where status = 'open' and id > 290000")
    print("-- no expression index yet:")
    plan("select id from o where lower(email) = 'user4242@example.com'")
    q("create index o_lower on o(lower(email))")
    q("analyze o")
    print("-- with the expression index:")
    plan("select id from o where lower(email) = 'user4242@example.com'")
    print("-- the original expression does not match:")
    plan("select id from o where email = 'User4242@Example.com'")


def cmd_cannot():
    fresh()
    q("create table z(id int primary key, k int, name text, d date)")
    q("insert into z select i, i, 'name' || lpad(i::text, 6, '0'), date '2020-01-01' + (i % 1000) from generate_series(1, 200000) i")
    q("create index z_k on z(k)")
    q("create index z_name on z(name)")
    q("create index z_d on z(d)")
    q("analyze z")
    cases = [("k = 4242", "select * from z where k = 4242"),
             ("k + 0 = 4242 (function of the column)", "select * from z where k + 0 = 4242"),
             ("k = 4242.0 (numeric constant against an int column)", "select * from z where k = 4242.0"),
             ("k::text = '4242'", "select * from z where k::text = '4242'"),
             ("name like 'name0042%'", "select * from z where name like 'name0042%'"),
             ("name like '%0042'", "select * from z where name like '%0042'"),
             ("d = '2021-01-01'", "select * from z where d = date '2021-01-01'"),
             ("extract(year from d) = 2021", "select * from z where extract(year from d) = 2021"),
             ("d >= '2021-01-01' and d < '2022-01-01'", "select * from z where d >= date '2021-01-01' and d < date '2022-01-01'"),
             ("k <> 4242", "select * from z where k <> 4242")]
    out = []
    for label, sql in cases:
        c = cost(sql)
        out.append([label, c[0], c[1], c[2]])
    show(out, ["predicate", "scan node", "index used", "pages"])


def cmd_kinds():
    fresh()
    q("create table h(id int, token text, tags int[], ts int, pad text)")
    q("insert into h select i, md5(i::text), array[i % 1000, (i * 7) % 1000, (i * 13) % 1000], i, repeat('x', 80) from generate_series(1, 300000) i")
    q("create index h_bt on h(token)")
    q("create index h_hash on h using hash(token)")
    q("create index h_gin on h using gin(tags)")
    q("analyze h")
    print("heap pages", pages("h"), "; btree on a 32-char key:", pages("h_bt"), "pages; hash:", pages("h_hash"), "pages; GIN on int[]:", pages("h_gin"), "pages")
    print("-- equality through the hash index:")
    plan("select id from h where token = md5('4242')")
    print("-- array containment through GIN:")
    plan("select count(*) from h where tags @> array[7]")
    print("-- BRIN: correlated column (ts = insertion order) versus a shuffled copy")
    q("create table b_sorted as select id, ts, pad from h")
    q("create table b_shuffled as select id, ts, pad from h order by md5(id::text)")
    q("create index bs_brin on b_sorted using brin(ts) with (pages_per_range = 16)")
    q("create index bh_brin on b_shuffled using brin(ts) with (pages_per_range = 16)")
    q("create index bs_bt on b_sorted(ts)")
    q("analyze b_sorted; analyze b_shuffled")
    print("sizes: heap %d pages; BRIN %d pages; btree on the same column %d pages" % (pages("b_sorted"), pages("bs_brin"), pages("bs_bt")))
    rows = []
    for t, ix in (("b_sorted", "bs_brin"), ("b_shuffled", "bh_brin")):
        sql = "select count(*), sum(length(pad)) from %s where ts between 100000 and 100999" % t
        c = cost(sql, {"enable_seqscan": "off", "enable_indexscan": "off"})
        rows.append([t, c[0], c[2], c[3]])
    show(rows, ["table", "scan node", "pages read", "rows"])
    print("pages of a full scan of either table:", pages("b_sorted"))


def insert_cost(table, n_start, n_rows, expr_cols):
    """EXPLAIN (ANALYZE, BUFFERS, WAL) of an INSERT of n_rows rows; returns (WAL bytes, pages dirtied)."""
    import json
    q("checkpoint")
    sql = "explain (analyze, buffers, wal, timing off, format json) insert into %s select %s from generate_series(%d, %d) i" % (
        table, expr_cols, n_start, n_start + n_rows - 1)
    p = json.loads("\n".join(r[0] for r in q(sql)))[0]["Plan"]
    return int(p["WAL Bytes"]), int(p["Shared Dirtied Blocks"]), int(p["WAL FPI"])


def cmd_writecost():
    fresh()
    rows = []
    for n_idx in range(0, 5):
        t = "w%d" % n_idx
        q("create table %s(id int, a int, b int, c int, d int, pad text)" % t)
        q("insert into %s select i, (((i::bigint * 7919) %% 100003)::int)::int, ((i::bigint * 104729) %% 100019)::int, ((i::bigint * 15485863) %% 100043)::int, ((i::bigint * 32452843) %% 100057)::int, 'x' from generate_series(1, 200000) i" % t)
        for j, col in enumerate("abcd"[:n_idx]):
            q("create index %s_%s on %s(%s)" % (t, col, t, col))
        q("analyze %s" % t)
        wal, dirt, fpi = insert_cost(t, 200001, 1000, "i, ((i::bigint * 7919) % 100003)::int, ((i::bigint * 104729) % 100019)::int, ((i::bigint * 15485863) % 100043)::int, ((i::bigint * 32452843) % 100057)::int, 'x'")
        rows.append([n_idx, dirt, fpi, wal, round(wal / 1000)])
    show(rows, ["random-key indexes", "pages dirtied", "full-page images", "WAL bytes", "WAL bytes per row"])


def cmd_uuid():
    fresh()
    rows = []
    kinds = (("bigint, ascending", "bigint", "i::bigint"),
             ("uuid, sequential", "uuid", "lpad(to_hex(i), 32, '0')::uuid"),
             ("uuid, random", "uuid", "md5(i::text)::uuid"))
    for label, typ, expr in kinds:
        t = "k_" + typ + ("_r" if "random" in label else "")
        q("create table %s(id %s primary key, pad text)" % (t, typ))
        q("insert into %s select %s, 'x' from generate_series(1, 300000) i" % (t, expr))
        before = pages(t + "_pkey")
        s = q("select avg_leaf_density from pgstatindex('%s_pkey')" % t)[0][0]
        wal, dirt, fpi = insert_cost(t, 300001, 2000, "%s, 'x'" % expr)
        rows.append([label, before, s, dirt, fpi, wal, round(wal / 2000)])
    show(rows, ["key", "index pages", "leaf density %", "pages dirtied by 2000 inserts", "full-page images", "WAL bytes", "WAL per row"])




def cmd_btree():
    """SIMULATION of a B+ tree with at most 3 keys per node (the structure is the one of Lab 5), drawn after every insert"""
    from sheet3_check import Tree

    def lines(t):
        out, level = [], [t.root]
        while level:
            out.append(" ".join(str(n.keys).replace(",", "") for n in level))
            level = [c for n in level if not n.leaf for c in n.kids]
        return out
    t = Tree(3)
    rows = []
    for k in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100):
        before = len(t.splits)
        t.insert(k)
        new = t.splits[before:]
        rows.append((k, "<br>".join("`%s`" % l for l in lines(t)), "; ".join(x.replace("|", "and") for x in new) if new else "no split"))
    print("| insert | tree afterwards (root first) | what split |")
    print("| --- | --- | --- |")
    for r in rows:
        print("| %s | %s | %s |" % r)



COMMANDS = {n[4:]: f for n, f in list(globals().items()) if n.startswith("cmd_")}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS and sys.argv[1] != "all":
        print(__doc__)
        sys.exit(2)
    for name in (COMMANDS if sys.argv[1] == "all" else [sys.argv[1]]):
        if sys.argv[1] == "all":
            print("=== %s ===" % name)
        COMMANDS[name]()
