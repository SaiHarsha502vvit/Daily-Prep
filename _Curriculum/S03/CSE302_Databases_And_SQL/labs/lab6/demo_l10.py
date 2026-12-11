#!/usr/bin/env python3
"""Demo for lecture L10 (query optimisation).  Usage: python demo_l10.py COMMAND

Search (no database needed):
    orders      how many join orders exist
    dp3         the dynamic-programming table for three relations, row by row
    dp4         the same for four relations
    greedy      a greedy heuristic that picks a worse plan than the dynamic program
    dpcount     cost evaluations of dynamic programming and of brute force
PostgreSQL (uses the course server; database l10):
    load        build the tables
    costseq     the cost of a sequential scan, by hand and from EXPLAIN
    costindex   the cost of an index scan, by hand and from EXPLAIN
    histogram   a small histogram as a table, and a range estimate by hand
    estimates   equality, range and AND estimates from pg_stats, by hand and from EXPLAIN, with the true counts
    correlated  two columns that are not independent; extended statistics before and after
    function    a function around a column, and an expression index
    stale       rows loaded after ANALYZE: a nested loop where a hash join belongs, before and after
    skew        a join where one key holds half of the rows
    levels      estimate against actual for every node of a plan
    limit       ORDER BY ... LIMIT with the wrong index, and the fix
    rewrites    five rewrites, measured in pages
    notin       NOT IN against NOT EXISTS
    prepared    custom and generic plans of a prepared statement
"""
import itertools
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, ".."))
from optimiser import Model, count_bushy, count_left_deep, dp_bushy, dp_left_deep, dp_table, exhaustive_left_deep, greedy_left_deep, plan_cost  # noqa: E402

DB = "l10"


def table_(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join("---" for _ in headers) + " |")
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")


def fr(x):
    return str(int(x)) if x == int(x) else str(float(x))


# ------------------------------------------------------------------------------------------------ search
def cmd_orders():
    rows = [(n, "{:,}".format(count_left_deep(n)), "{:,}".format(count_bushy(n))) for n in range(2, 13)]
    table_(["relations n", "left-deep orders n!", "all join trees (2n-2)!/(n-1)!"], rows)


def small_model3():
    # A = 1000 rows, B = 100 rows, C = 10 rows.  A-B: 100 distinct values on each side.  B-C: 10 distinct values on each side.
    return Model([1000, 100, 10], [(0, 1, 100, 100), (1, 2, 10, 10)])


def cmd_dp3():
    m = small_model3()
    names = "ABC"
    print("A = 1000 rows, B = 100, C = 10; A-B joins on columns with 100 distinct values each, B-C on columns with 10 distinct values each")
    sizes = [(" ".join(names[i] for i in sorted(s)), fr(m.size(s))) for k in (2, 3) for s in map(frozenset, itertools.combinations(range(3), k))]
    table_(["set", "rows in its join"], sizes)
    print()
    best = {frozenset([i]): (0, [i]) for i in range(3)}
    rows = []
    for k in (2, 3):
        for s in map(frozenset, itertools.combinations(range(3), k)):
            opts = []
            for r in sorted(s):
                rest = s - {r}
                opts.append((best[rest][0] + m.size(s), "".join(names[i] for i in best[rest][1]) + names[r], best[rest][0], rest, r))
            o = min(opts, key=lambda x: x[0])
            best[s] = (o[0], best[s - {o[4]}][1] + [o[4]])
            rows.append(("".join(names[i] for i in sorted(s)),
                         "; ".join("%s: %s + %s = %s" % (x[1], fr(x[2]), fr(m.size(s)), fr(x[0])) for x in opts),
                         "".join(names[i] for i in best[s][1]), fr(best[s][0])))
    table_(["set S", "last relation added: best(S - last) + size(S) = cost", "best order", "best cost"], rows)
    c, order = dp_left_deep(m)
    print("\nanswer: %s with cost %s; brute force over all 6 orders: %s" % ("".join(names[i] for i in order), fr(c), fr(exhaustive_left_deep(m)[0])))
    print("all six orders:")
    table_(["order", "cost = size(first two) + size(all three)"], [("".join(names[i] for i in p), fr(plan_cost(m, p))) for p in itertools.permutations(range(3))])


def cmd_dp4():
    m = Model([100, 10, 1000, 10], [(0, 1, 50, 50), (1, 2, 10, 100), (2, 3, 1000, 50)])
    names = "ABCD"
    print("A = 100, B = 10, C = 1000, D = 10 rows; A-B: 50/50 distinct, B-C: 10/100, C-D: 1000/50")
    best = {frozenset([i]): (0, [i]) for i in range(4)}
    for k in (2, 3, 4):
        rows = []
        for s in map(frozenset, itertools.combinations(range(4), k)):
            opts = []
            for r in sorted(s):
                rest = s - {r}
                opts.append((best[rest][0] + m.size(s), "".join(names[i] for i in best[rest][1]) + names[r], best[rest][0], rest, r))
            o = min(opts, key=lambda x: x[0])
            best[s] = (o[0], best[s - {o[4]}][1] + [o[4]])
            rows.append(("".join(names[i] for i in sorted(s)), fr(m.size(s)),
                         "; ".join("%s=%s" % (x[1], fr(x[0])) for x in opts), "".join(names[i] for i in best[s][1]), fr(best[s][0])))
        print("\nsets of %d relations:" % k)
        table_(["set S", "size(S)", "cost of each choice of last relation", "best order", "best cost"], rows)
    c, order = dp_left_deep(m)
    print("\nanswer: %s, cost %s; brute force over 24 orders: %s" % ("".join(names[i] for i in order), fr(c), fr(exhaustive_left_deep(m)[0])))


def cmd_greedy():
    m = Model([100, 10, 1000, 10], [(0, 1, 50, 50), (1, 2, 10, 100), (2, 3, 1000, 50)])
    names = "ABCD"
    gc, go = greedy_left_deep(m)
    oc, oo = exhaustive_left_deep(m)
    print("greedy: start with the smallest relation, then always add the one that makes the smallest next result")
    steps = []
    left = set(range(4))
    cur = [min(left, key=lambda i: (m.cards[i], i))]
    left.remove(cur[0])
    steps.append(("start", "".join(names[i] for i in cur), "-"))
    while left:
        cand = {r: m.size(cur + [r]) for r in sorted(left)}
        r = min(cand, key=lambda i: (cand[i], i))
        steps.append(("add one of " + ", ".join("%s (result %s)" % (names[x], fr(cand[x])) for x in cand), "".join(names[i] for i in cur) + names[r], fr(cand[r])))
        cur.append(r)
        left.remove(r)
    table_(["step", "chosen order so far", "rows produced"], steps)
    print("\ngreedy: %s cost %s;  best: %s cost %s" % ("".join(names[i] for i in go), fr(gc), "".join(names[i] for i in oo), fr(oc)))


def cmd_dpcount():
    rows = []
    for n in (4, 6, 8, 10, 12):
        m = Model([10 * (i + 2) for i in range(n)], [(i, i + 1, 10, 10) for i in range(n - 1)])
        dp_left_deep(m)
        m2 = Model([10 * (i + 2) for i in range(n)], [(i, i + 1, 10, 10) for i in range(n - 1)])
        dp_bushy(m2)
        rows.append((n, m.calls, "{:,}".format(count_left_deep(n)), m2.calls))
    table_(["n", "cost evaluations of left-deep DP", "orders brute force must cost (n!)", "cost evaluations of bushy DP"], rows)


# ------------------------------------------------------------------------------------------------ PostgreSQL
def pg():
    import pgcourse
    pgcourse.ensure_started()
    return pgcourse


def h(i, k):
    return "abs(('x' || substr(md5(%s::text || ':%d'), 1, 8))::bit(32)::int)" % (i, k)


def q(sql, settings=None):
    return pg().query(sql, db=DB, settings=settings)


def ex(sql, settings=None, warm=True):
    """EXPLAIN (ANALYZE, BUFFERS) as text lines, after one warm-up run so that every page is a `shared hit`; Planning lines left out."""
    if warm:
        q(sql, settings)
    lines = [r[0] for r in q("explain (analyze, buffers, timing off, summary off) " + sql, settings)]
    return lines[:lines.index("Planning:")] if "Planning:" in lines else lines


def pages(sql, settings=None):
    """Shared plus temp blocks the statement touches, from EXPLAIN (ANALYZE, BUFFERS)."""
    p = pg().explain(sql, db=DB, settings=settings)["Plan"]
    return p["Shared Hit Blocks"] + p["Shared Read Blocks"] + p["Temp Read Blocks"] + p["Temp Written Blocks"]


def cmd_load():
    p = pg()
    p.recreate_db(DB)
    q("""create table item (id int primary key, cat int not null, city int not null, country int not null, status text not null,
         x int not null, ts timestamp not null, name text not null, pad text not null)""")
    q("""insert into item select i, 1 + %s %% 100, c, (c - 1) / 10 + 1,
         case when %s %% 100 < 90 then 'done' when %s %% 100 < 96 then 'open' when %s %% 100 < 99 then 'late' else 'lost' end,
         %s %% 10000, timestamp '2026-01-01' + i * interval '1 minute', 'name' || (%s %% 1000), repeat('p', 40)
         from (select i, 1 + %s %% 200 as c from generate_series(1, 30000) i) q""" % (h("i", 1), h("i", 3), h("i", 3), h("i", 3), h("i", 4), h("i", 5), h("i", 2)))
    q("create table log (id int primary key, kind text not null, pad text not null)")
    q("insert into log select i, case when i > 29700 then 'rare' else 'common' end, repeat('l', 40) from generate_series(1, 30000) i")
    q("create index log_kind_id on log (kind, id)")
    q("create table dim (id int primary key, label text not null, pad text not null)")
    q("insert into dim select i, 'dim' || i, repeat('d', 60) from generate_series(1, 100000) i")
    q("create table line (id int primary key, item_id int not null, dim_id int not null)")
    q("insert into line select i, 1 + %s %% 30000, 1 + %s %% 100000 from generate_series(1, 30000) i" % (h("i", 7), h("i", 8)))
    q("create index line_item on line (item_id)")
    q("create extension pageinspect")
    q("analyze")
    print(q("select relname, relpages, reltuples::int from pg_class where relname in ('item','item_pkey','log','dim','line') order by 1"))


# ---- cost by hand
def params():
    return {k: float(q("show " + k)[0][0]) for k in ("seq_page_cost", "random_page_cost", "cpu_tuple_cost", "cpu_index_tuple_cost", "cpu_operator_cost")}


def cmd_costseq():
    P = params()
    pgs, tup = [float(x) for x in q("select relpages, reltuples from pg_class where relname = 'item'")[0]]
    print("published parameters:", {k: P[k] for k in ("seq_page_cost", "cpu_tuple_cost", "cpu_operator_cost")})
    print("item: relpages = %d, reltuples = %d" % (pgs, tup))
    rows = []
    for sql, nq in (("select * from item", 0), ("select * from item where x < 2500", 1), ("select * from item where x < 2500 and cat = 7", 2)):
        by_hand = pgs * P["seq_page_cost"] + tup * P["cpu_tuple_cost"] + tup * nq * P["cpu_operator_cost"]
        line = ex(sql, warm=False)[0]
        rows.append((sql, "%d x 1 + %d x 0.01 + %d x %d x 0.0025 = %.2f" % (pgs, tup, tup, nq, by_hand), line.split("cost=")[1].split(" ")[0].split("..")[1]))
    table_(["query", "pages x seq_page_cost + rows x cpu_tuple_cost + rows x (quals) x cpu_operator_cost", "EXPLAIN total cost"], rows)


def cmd_costindex():
    P = params()
    sql = "select * from item where id < 1000"
    T, N = [float(x) for x in q("select relpages, reltuples from pg_class where relname = 'item'")[0]]
    ip, it = [float(x) for x in q("select relpages, reltuples from pg_class where relname = 'item_pkey'")[0]]
    level = int(q("select level from bt_metap('item_pkey')")[0][0])
    corr = float(q("select correlation from pg_stats where tablename = 'item' and attname = 'id'")[0][0])
    rows_est = 999
    sel = rows_est / N
    steps = []
    nip = math.ceil(sel * it * ip / it)
    steps.append(("index tuples read", "selectivity x index tuples = %.5f x %d" % (sel, it), "%d" % round(sel * it)))
    steps.append(("index pages read", "ceil(index tuples x index pages / all index tuples) = ceil(%d x %d / %d)" % (round(sel * it), ip, it), "%d" % nip))
    c_pages = nip * P["random_page_cost"]
    steps.append(("index page cost", "%d x random_page_cost" % nip, "%.4f" % c_pages))
    c_idx_cpu = rows_est * (P["cpu_index_tuple_cost"] + P["cpu_operator_cost"])
    steps.append(("index tuple cost", "%d x (cpu_index_tuple_cost + cpu_operator_cost)" % rows_est, "%.4f" % c_idx_cpu))
    descent = math.ceil(math.log2(it)) * P["cpu_operator_cost"] + (level + 1) * 50 * P["cpu_operator_cost"]
    steps.append(("descent", "ceil(log2(%d)) x cpu_operator_cost + (height %d + 1) x 50 x cpu_operator_cost" % (it, level), "%.4f" % descent))
    idx_total = c_pages + c_idx_cpu + descent
    pf = math.ceil(sel * T)
    min_io = P["random_page_cost"] + (pf - 1) * P["seq_page_cost"]
    nsn = rows_est
    maxpf = 2 * T * nsn / (2 * T + nsn)
    maxpf = T if maxpf >= T else math.ceil(maxpf)
    max_io = maxpf * P["random_page_cost"]
    io = max_io + corr ** 2 * (min_io - max_io)
    steps.append(("heap pages if rows lie in key order", "random + (ceil(%.5f x %d) - 1) x seq = 4 + %d x 1" % (sel, T, pf - 1), "%.4f" % min_io))
    steps.append(("heap pages if rows lie anywhere", "%d x random_page_cost (every page of the table)" % maxpf, "%.4f" % max_io))
    steps.append(("heap I/O, mixed by correlation^2 (= %.4f)" % corr ** 2, "max + corr^2 x (min - max)", "%.4f" % io))
    cpu = rows_est * P["cpu_tuple_cost"]
    steps.append(("heap tuple cost", "%d x cpu_tuple_cost" % rows_est, "%.4f" % cpu))
    total = idx_total + io + cpu
    steps.append(("total", "index + heap I/O + heap tuples", "%.2f" % total))
    print(sql)
    table_(["part", "how it is computed", "value"], steps)
    print("\nEXPLAIN says: " + ex(sql, warm=False)[0])


# ---- statistics
def stat_row(rel, col):
    r = q("select n_distinct, null_frac, most_common_vals::text, most_common_freqs::text, histogram_bounds::text, correlation "
          "from pg_stats where tablename = '%s' and attname = '%s'" % (rel, col))[0]
    return r


def parse_arr(s):
    return [x.strip('"') for x in s.strip("{}").split(",")] if s else []


def est_rows(sql):
    line = ex(sql, warm=False)[0]
    return int(line.split("rows=")[1].split(" ")[0])


def act_rows(sql):
    return int(q("select count(*) from (%s) s" % sql)[0][0])


def hist_example(table, create_sql, v, label):
    q("drop table if exists %s" % table)
    q("create table %s (x int not null)" % table)
    q(create_sql)
    q("alter table %s alter column x set statistics 10" % table)
    q("analyze %s" % table)
    b = [int(x) for x in parse_arr(stat_row(table, "x")[4])]
    n = int(q("select count(*) from %s" % table)[0][0])
    print("%s: %d different values of x between %d and %d; ANALYZE with statistics target 10 (it looked at all %d rows)" % (table, n, b[0], b[-1], n))
    rows = []
    for i in range(10):
        c = int(q("select count(*) from %s where x >= %d and x %s %d" % (table, b[i], "<=" if i == 9 else "<", b[i + 1]))[0][0])
        rows.append((i + 1, "%d .. %d" % (b[i], b[i + 1]), "10.0%% (%d rows)" % (n // 10), c))
    table_(["bin", "values from .. to", "the planner believes", "rows really in it"], rows)
    i = max(j for j in range(10) if b[j] <= v)
    frac = (v - b[i]) / (b[i + 1] - b[i])
    sel = (i + frac) / 10
    one = 1 / n
    print("\nquery: select * from %s where x < %d" % (table, v))
    print("value %d lies in bin %d (%d .. %d), %.4f of the way through it" % (v, i + 1, b[i], b[i + 1], frac))
    print("position in the histogram = (%d full bins + %.4f of a bin) / 10 bins = %.4f" % (i, frac, sel))
    print("minus one value's share for '<' (1 / %d distinct values = %.4f): %.4f; times %d rows = %.1f -> %d" % (n, one, sel - one, n, (sel - one) * n, round((sel - one) * n)))
    print("EXPLAIN estimates: %d rows;  really: %d rows" % (est_rows("select * from %s where x < %d" % (table, v)), act_rows("select * from %s where x < %d" % (table, v))))
    if i < 9:
        inside = int(q("select count(*) from %s where x >= %d and x < %d" % (table, b[i], v))[0][0])
        print("inside bin %d the planner assumes %.0f of its %d rows are below %d; really %d" % (i + 1, frac * (n // 10), n // 10, v, inside))


def cmd_histogram():
    hist_example("small", "insert into small select (i * 7919) % 2003 from generate_series(1, 2000) i", 500, "even")
    print()
    hist_example("curve", "insert into curve select (i::bigint * i * i / 4)::int from generate_series(1, 2000) i", 500000000, "skewed")


def cmd_estimates():
    rows = []
    n = 30000
    nd, nf, mcv, mcf, hist, corr = stat_row("item", "status")
    vals, freqs = parse_arr(mcv), [float(x) for x in parse_arr(mcf)]
    print("pg_stats for item.status: n_distinct = %s, null_frac = %s, most_common_vals = %s, most_common_freqs = %s" % (nd, nf, vals, freqs))
    for value in ("open", "lost"):
        f = freqs[vals.index(value)]
        sql = "select * from item where status = '%s'" % value
        rows.append(("status = '%s'" % value, "in the most-common list: %.7f x 30000 = %.1f" % (f, f * n), round(f * n), est_rows(sql), act_rows(sql)))
    nd, nf, mcv, mcf, hist, corr = stat_row("item", "x")
    nd = float(nd)
    d = -nd * n if nd < 0 else nd
    xv, xf = [int(x) for x in parse_arr(mcv)], [float(x) for x in parse_arr(mcf)]
    print("pg_stats for item.x: n_distinct = %s (that is %.0f values), %d most common values with total frequency %.4f, %d histogram bounds" % (
        nd, d, len(xv), sum(xf), len(parse_arr(hist))))
    sql = "select * from item where x = 1234"
    sel_eq = (1 - sum(xf)) / (d - len(xv))
    rows.append(("x = 1234", "not in the list: (1 - %.4f) / (%.0f - %d) = %.6f, x 30000 = %.2f" % (sum(xf), d, len(xv), sel_eq, sel_eq * n), round(sel_eq * n), est_rows(sql), act_rows(sql)))
    b = [int(x) for x in parse_arr(hist)]
    m = len(b) - 1
    v = 2500
    i = max(j for j in range(m) if b[j] <= v)
    frac = (v - b[i]) / (b[i + 1] - b[i])
    hist_frac = (i + frac) / m
    mcv_below = sum(f for val, f in zip(xv, xf) if val < v)
    one = 1 / (d - len(xv))
    sel_x = (hist_frac - one) * (1 - sum(xf)) + mcv_below
    sql = "select * from item where x < 2500"
    rows.append(("x < 2500", "histogram, %d bins: (%d full bins + %.3f of bin %d) / %d = %.4f; minus one value's share %.6f; times the non-listed share %.4f; plus %.4f from the list = %.4f, x 30000 = %.1f" % (
        m, i, frac, i + 1, m, hist_frac, one, 1 - sum(xf), mcv_below, sel_x, sel_x * n), round(sel_x * n), est_rows(sql), act_rows(sql)))
    nd, nf, mcv, mcf, hist, corr = stat_row("item", "status")
    f_open = freqs[vals.index("open")]
    sql = "select * from item where status = 'open' and x < 2500"
    rows.append(("status = 'open' and x < 2500", "AND: multiply: %.5f x %.4f x 30000 = %.1f" % (f_open, sel_x, f_open * sel_x * n), round(f_open * sel_x * n), est_rows(sql), act_rows(sql)))
    table_(["condition", "the planner's arithmetic", "by hand", "EXPLAIN estimate", "true count"], rows)


def cmd_correlated():
    q("drop statistics if exists item_cc")
    q("analyze item")
    sql = "select * from item where city = 7 and country = 1"
    nd_city, nd_country = float(stat_row("item", "city")[0]), float(stat_row("item", "country")[0])
    print("city has %.0f distinct values, country %.0f; every city belongs to exactly one country (city 7 is in country 1)" % (nd_city, nd_country))
    f_city = 1 / nd_city
    f_country = 1 / nd_country
    print("by hand, independent: 1/%.0f x 1/%.0f x 30000 = %.1f rows" % (nd_city, nd_country, f_city * f_country * 30000))
    print("without extended statistics: estimate %d, true %d" % (est_rows(sql), act_rows(sql)))
    print("\n$ psql: create statistics item_cc (dependencies, mcv) on city, country from item; analyze item;")
    q("create statistics item_cc (dependencies, mcv) on city, country from item")
    q("analyze item")
    print("with extended statistics:  estimate %d, true %d" % (est_rows(sql), act_rows(sql)))
    print(q("select dependencies from pg_stats_ext where statistics_name = 'item_cc'")[0][0][:120])
    q("drop statistics item_cc")
    q("analyze item")


def cmd_function():
    sql = "select * from item where lower(name) = 'name7'"
    q("drop index if exists item_lname")
    q("analyze item")
    print("no index: estimate %d, true %d" % (est_rows(sql), act_rows(sql)))
    print("\n".join(ex(sql)))
    q("create index item_lname on item (lower(name))")
    q("analyze item")
    print("\nafter create index item_lname on item (lower(name)); analyze item:  estimate %d, true %d" % (est_rows(sql), act_rows(sql)))
    print("\n".join(ex(sql)))
    q("drop index item_lname")
    q("analyze item")


def make_ev(stale):
    q("drop table if exists ev")
    q("create table ev (id int primary key, ts timestamp not null, k int not null, pad text not null)")
    q("insert into ev select i, timestamp '2026-01-01' + i * interval '1 minute', 1 + (i * 7919) % 100000, repeat('e', 40) from generate_series(1, 10000) i")
    q("create index ev_ts on ev (ts)")
    q("analyze ev")
    q("insert into ev select i, timestamp '2026-01-01' + i * interval '1 minute', 1 + (i * 7919) % 100000, repeat('e', 40) from generate_series(10001, 20000) i")
    if not stale:
        q("analyze ev")


STALE_SQL = "select count(dim.label) from ev join dim on dim.id = ev.k where ev.ts >= timestamp '2026-01-08'"


def cmd_stale():
    make_ev(True)
    print("ev had 10,000 rows when it was analysed; 10,000 more were added afterwards. query:\n" + STALE_SQL)
    print("\n-- statistics from before the second load")
    print("\n".join(ex(STALE_SQL)))
    print("\n-- after: analyze ev")
    q("analyze ev")
    print("\n".join(ex(STALE_SQL)))


def walk(plan, depth, out):
    name = plan["Node Type"] + (" on " + plan["Relation Name"] if "Relation Name" in plan else "")
    loops = plan.get("Actual Loops", 1)
    out.append(("&nbsp;&nbsp;" * depth + name, plan["Plan Rows"], plan["Actual Rows"] * loops if loops else 0, loops))
    for c in plan.get("Plans", []):
        walk(c, depth + 1, out)
    return out


def est_actual_table_(sql, settings=None):
    q(sql, settings)
    plan = pg().explain(sql, db=DB, settings=settings)["Plan"]
    rows = []
    for name, est, act, loops in walk(plan, 0, []):
        ratio = "%.1f" % (act / est) if est else "-"
        rows.append((name.replace("&nbsp;", " "), est, act, loops, ratio))
    table_(["node", "estimated rows (per loop)", "actual rows (all loops)", "loops", "actual / estimate"], rows)


def cmd_skew():
    q("drop table if exists evt, cust")
    q("create table cust (id int primary key, name text not null)")
    q("insert into cust select i, case when i = 1 then 'big' else 'c' || i end from generate_series(1, 1000) i")
    q("create table evt (id int primary key, cust int not null, pad text not null)")
    q("insert into evt select i, case when i % 2 = 0 then 1 else 2 + (i * 7919) % 999 end, repeat('e', 40) from generate_series(1, 30000) i")
    q("create index evt_cust on evt (cust)")
    q("analyze cust")
    q("analyze evt")
    nd, nf, mcv, mcf, hist, corr = stat_row("evt", "cust")
    print("pg_stats for evt.cust: n_distinct = %s, most common value %s with frequency %s" % (nd, parse_arr(mcv)[0], parse_arr(mcf)[0]))
    sql = "select count(*) from evt e join cust c on c.id = e.cust where c.name = 'big'"
    print("\nquery A: the customer is found by name, so the planner only knows 'one customer'")
    est_actual_table_(sql)
    sql2 = "select count(*) from evt e where e.cust = 1"
    print("\nquery B: the same rows, with the key written into the query")
    est_actual_table_(sql2)


def cmd_levels():
    make_ev(True)
    print("the stale-statistics plan, node by node:")
    est_actual_table_(STALE_SQL)
    print("\nthe same after analyze:")
    q("analyze ev")
    est_actual_table_(STALE_SQL)
    print("\nan error that grows at a join: both inputs of a self-join are filtered by the correlated pair (city, country)")
    sql = "select count(*) from item a join item b on b.id = a.id where a.city = 7 and a.country = 1 and b.city = 7 and b.country = 1"
    est_actual_table_(sql)


def cmd_limit():
    sql = "select * from log where kind = 'rare' order by id limit 10"
    q("drop index if exists log_kind_id")
    q("analyze log")
    print("\n".join(ex(sql)))
    print("\n$ psql: create index log_kind_id on log (kind, id);")
    q("create index log_kind_id on log (kind, id)")
    print("\n".join(ex(sql)))


def cmd_rewrites():
    make_ev(False)
    rows = []

    def pair(name, a, b, st=None):
        rows.append((name, pages(a, st), pages(b, st)))
    pair("function hides the column", "select count(*) from ev where date_trunc('day', ts) = timestamp '2026-01-05'",
         "select count(*) from ev where ts >= timestamp '2026-01-05' and ts < timestamp '2026-01-06'")
    pair("OFFSET 15000", "select id, ts from ev order by ts offset 15000 limit 10",
         "select id, ts from ev where ts > (select ts from ev where id = 15000) order by ts limit 10")
    pair("DISTINCT on a unique column, work_mem 64kB", "select distinct e.id, e.ts from ev e join dim d on d.id = e.k",
         "select e.id, e.ts from ev e join dim d on d.id = e.k", {"work_mem": "64kB", "hash_mem_multiplier": "1"})
    pair("CTE that is a fence (MATERIALIZED)", "with c as materialized (select * from ev) select * from c where id = 5",
         "with c as not materialized (select * from ev) select * from c where id = 5")
    table_(["rewrite", "pages before", "pages after"], rows)


def cmd_notin():
    make_ev(False)
    a = "select count(*) from dim where id not in (select k from ev)"
    b = "select count(*) from dim d where not exists (select 1 from ev e where e.k = d.id)"
    print("ev.k has no NULL:  NOT IN gives %s, NOT EXISTS gives %s;  pages %d and %d" % (q(a)[0][0], q(b)[0][0], pages(a), pages(b)))
    print("\n".join(ex(a)))
    q("alter table ev alter column k drop not null")
    q("insert into ev values (99999, now(), null, 'x')")
    print("\nafter inserting one row with k = NULL:  NOT IN gives %s, NOT EXISTS gives %s" % (q(a)[0][0], q(b)[0][0]))
    q("delete from ev where id = 99999")
    q("alter table ev alter column k set not null")
    small = "select count(*) from (select * from dim limit 200) d where id not in (select k from ev)"
    st = {"work_mem": "64kB", "hash_mem_multiplier": "1"}
    print("\n200 outer rows, work_mem 64kB (the hash of the subquery does not fit): pages %d" % pages(small, st))
    print("\n".join(ex(small, st)))
    small2 = "select count(*) from (select * from dim limit 200) d where not exists (select 1 from ev e where e.k = d.id)"
    print("\nsame with NOT EXISTS: pages %d" % pages(small2, st))


def cmd_prepared():
    p = pg()
    q("create index if not exists log_kind_id on log (kind, id)")
    q("analyze log")
    s = p.Session(DB)
    s.run("set max_parallel_workers_per_gather = 0")
    s.run("prepare q(text) as select count(*) from log where kind = $1")

    def run_plan(v):
        lines = [r[0] for r in s.run("explain (analyze, buffers, timing off, summary off) execute q('%s')" % v)]
        return lines[:lines.index("Planning:")] if "Planning:" in lines else lines
    rows = []
    for i in range(1, 8):
        pl = run_plan("common")
        node = [l.strip() for l in pl if "Scan" in l][0].split("  (")[0]
        pl0 = pl[0].split("cost=")[1].split(" ")[0]
        rows.append((i, "common", node, pl0, [l for l in pl if "Buffers" in l][0].strip()))
    table_(["execution", "parameter", "scan", "top cost", "pages"], rows)
    print("\nexecution 8, parameter 'rare':")
    print("\n".join(run_plan("rare")))
    s.run("set plan_cache_mode = force_custom_plan")
    print("\nwith plan_cache_mode = force_custom_plan, parameter 'rare':")
    run_plan("rare")
    print("\n".join(run_plan("rare")))
    s.close()


def main():
    cmds = {k[4:]: f for k, f in globals().items() if k.startswith("cmd_")}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        print(__doc__)
        return 2
    cmds[sys.argv[1]]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
