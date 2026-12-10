#!/usr/bin/env python3
"""Grader for Lab 5: python check_lab5.py lab5_student.py lab5_indexes.sql

Part A grades the B+ tree (the grader reads the stored pages itself); Part B grades the indexes in the SQL file against
page budgets on two generated datasets. Each check runs in its own process with a time limit. One [PASS]/[FAIL] line per
check, then RESULT: ALL PASS or RESULT: SOME FAILED (exit code 0 or 1).
"""
import importlib.util
import os
import random
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, ".."))
TIMEOUT_A, TIMEOUT_B = 90, 600


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def load(path):
    path = os.path.abspath(path)
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location("student_module", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- Part A: reading the tree from the stored pages

def inspect(store, model, where):
    """Validate every rule of the tree from the raw pages (no counted reads). Returns (height, leaves)."""
    cap = store.capacity
    pages = store._pages
    root = store.get_root()
    need(root is not None and pages.get(root) is not None, "%s: the root page is not set or was never written" % where)
    reachable, leaves, depths = [], [], set()

    def walk(pid, lo, hi, depth):
        need(pid in pages and pages[pid] is not None, "%s: page %r is referenced but not allocated or never written" % (where, pid))
        need(pid not in reachable, "%s: page %d is reachable twice" % (where, pid))
        reachable.append(pid)
        node = pages[pid]
        keys = node["keys"]
        need(keys == sorted(set(keys)), "%s: keys of page %d are not strictly increasing: %s" % (where, pid, keys))
        need(len(keys) <= cap, "%s: page %d holds %d keys, capacity %d" % (where, pid, len(keys), cap))
        for k in keys:
            need((lo is None or k >= lo) and (hi is None or k < hi), "%s: key %r on page %d lies outside the range [%r, %r) its parent allows" % (where, k, pid, lo, hi))
        if pid != root:
            need(len(keys) >= cap // 2, "%s: page %d holds %d keys, fewer than the minimum %d" % (where, pid, len(keys), cap // 2))
        if node["leaf"]:
            depths.add(depth)
            leaves.append(pid)
            return
        need(len(node["children"]) == len(keys) + 1, "%s: internal page %d has %d keys and %d children" % (where, pid, len(keys), len(node["children"])))
        if pid == root:
            need(len(keys) >= 1, "%s: the root is an internal node with no key (the tree should have shrunk)" % where)
        for i, c in enumerate(node["children"]):
            walk(c, keys[i - 1] if i > 0 else lo, keys[i] if i < len(keys) else hi, depth + 1)

    walk(root, None, None, 1)
    need(len(depths) == 1, "%s: leaves are at different depths %s" % (where, sorted(depths)))
    live = [p for p, n in pages.items()]
    need(sorted(live) == sorted(reachable), "%s: pages %s are allocated but not part of the tree (a leaked page: call store.free)" % (where, sorted(set(live) - set(reachable))[:5]))
    # the leaf chain
    chain, pid = [], leaves[0]
    seen = set()
    while pid is not None:
        need(pid not in seen, "%s: the leaf chain has a cycle" % where)
        seen.add(pid)
        chain.append(pid)
        pid = pages[pid]["next"]
    need(chain == leaves, "%s: the leaf chain %s does not visit the leaves left to right %s" % (where, chain[:6], leaves[:6]))
    keys = [k for p in chain for k in pages[p]["keys"]]
    need(keys == sorted(model), "%s: the keys in the leaves are %d, expected %d (first difference near %s)" % (
        where, len(keys), len(model), next((k for k in sorted(set(keys) ^ set(model))), None)))
    for p in chain:
        node = pages[p]
        for k, v in zip(node["keys"], node["vals"]):
            need(model[k] == v, "%s: key %r holds value %r, expected %r" % (where, k, v, model[k]))
    return next(iter(depths)), len(leaves)


def make(m, cap):
    import lab5_support
    store = lab5_support.PageStore(cap)
    return store, m.BPlusTree(store)


def counted(store, fn, *args):
    r0 = store.reads
    out = fn(*args)
    return out, store.reads - r0


def a_empty(m):
    store, t = make(m, 4)
    need(store.get_root() is not None, "the constructor did not set a root page")
    need(t.search(5) is None, "search in an empty tree did not return None")
    need(t.range(0, 100) == [], "range of an empty tree is not []")
    need(t.delete(5) is False, "delete from an empty tree did not return False")
    inspect(store, {}, "empty tree")
    need(t.insert(5, "five") is True, "insert of a new key did not return True")
    need(t.insert(5, "FIVE") is False, "insert of an existing key did not return False")
    need(t.search(5) == "FIVE", "the value of an existing key was not replaced")
    inspect(store, {5: "FIVE"}, "one key")
    t2 = m.BPlusTree(store)
    need(t2.search(5) == "FIVE", "a second BPlusTree on the same store did not find the tree (constructor must reuse an existing root)")
    return "empty tree, one key, duplicate insert replaces, constructor reuses the root"


def a_insert_orders(m):
    n = 0
    for cap in (3, 4, 5, 6, 7):
        for name, keys in (("ascending", list(range(1, 61))), ("descending", list(range(60, 0, -1))),
                           ("shuffled", random.Random(cap).sample(range(1, 200), 60))):
            store, t = make(m, cap)
            model = {}
            for k in keys:
                got = t.insert(k, "v%d" % k)
                model[k] = "v%d" % k
                need(got is True, "capacity %d, %s: insert(%d) returned %r, expected True" % (cap, name, k, got))
                inspect(store, model, "capacity %d, %s, after inserting %d" % (cap, name, k))
                n += 1
            for k in model:
                need(t.search(k) == model[k], "capacity %d, %s: search(%d) returned %r" % (cap, name, k, t.search(k)))
            need(t.search(1000) is None and t.search(0) is None, "search of a missing key did not return None")
    return "5 capacities x 3 orders, 60 keys each; the stored pages validated after each of %d inserts" % n


def height_of(store):
    h, pid = 1, store.get_root()
    while not store._pages[pid]["leaf"]:
        pid = store._pages[pid]["children"][0]
        h += 1
    return h


def a_reads(m):
    rnd = random.Random(9)
    store, t = make(m, 8)
    model = {}
    worst_i = 0
    for k in rnd.sample(range(100000), 3000):
        h = height_of(store)
        _, r = counted(store, t.insert, k, k * 2)
        model[k] = k * 2
        worst_i = max(worst_i, r)
        need(r <= h, "insert(%d) read %d pages in a tree of height %d (limit: the height; splits need no extra reads)" % (k, r, h))
    inspect(store, model, "3000 inserts")
    h = height_of(store)
    worst_s = 0
    for k in list(model)[:300] + [rnd.randrange(100000, 200000) for _ in range(100)]:
        got, r = counted(store, t.search, k)
        need(got == model.get(k), "search(%d) returned %r" % (k, got))
        worst_s = max(worst_s, r)
        need(r <= h, "search(%d) read %d pages, the height is %d (a search follows one path from the root to a leaf)" % (k, r, h))
    return "3000 keys, capacity 8, height %d: search reads <= %d pages (worst %d), insert worst %d" % (h, h, worst_s, worst_i)


def a_range(m):
    rnd = random.Random(31)
    store, t = make(m, 6)
    model = {}
    for k in rnd.sample(range(0, 5000, 3), 1200):
        t.insert(k, str(k))
        model[k] = str(k)
    inspect(store, model, "range test build")
    keys = sorted(model)
    h = height_of(store)
    worst = 0
    cases = [(0, 10**9), (-5, -1), (10**9, 10**9 + 5), (keys[10], keys[10]), (keys[10] + 1, keys[10] + 2), (50, 40)]
    cases += [(a, a + rnd.choice([0, 1, 3, 10, 100, 700, 5000])) for a in (rnd.randrange(-20, 5100) for _ in range(300))]
    for lo, hi in cases:
        exp = [(k, model[k]) for k in keys if lo <= k <= hi]
        got, r = counted(store, t.range, lo, hi)
        need(got == exp, "range(%d, %d) returned %d pairs, expected %d%s" % (lo, hi, len(got), len(exp), "" if len(got) == len(exp) else ""))
        # leaves a correct scan must touch: the leaf holding the first key >= lo up to the leaf holding the last key <= hi
        leaves_needed = 1
        if exp:
            first_leaf = last_leaf = None
            pid = store.get_root()
            order = []
            node = store._pages[pid]
            while not node["leaf"]:
                node = store._pages[node["children"][0]]
            ch = node
            while True:
                order.append(ch)
                if ch["next"] is None:
                    break
                ch = store._pages[ch["next"]]
            inside = [i for i, l in enumerate(order) if any(lo <= k <= hi for k in l["keys"])]
            leaves_needed = inside[-1] - inside[0] + 1
        limit = h + leaves_needed + 1
        need(r <= limit, "range(%d, %d) read %d pages; the tree has height %d and the answer spans %d leaves, so at most %d reads are needed" % (lo, hi, r, h, leaves_needed, limit))
        worst = max(worst, r)
    return "%d ranges (empty, inverted, single key, whole tree, random) correct; page reads <= height + leaves + 1 (worst %d)" % (len(cases), worst)


def a_delete_orders(m):
    n = 0
    for cap in (3, 4, 5, 6, 7):
        for name in ("ascending", "descending", "shuffled", "alternating"):
            store, t = make(m, cap)
            keys = list(range(1, 81))
            model = {}
            for k in random.Random(cap).sample(keys, len(keys)):
                t.insert(k, k)
                model[k] = k
            order = {"ascending": keys, "descending": keys[::-1], "shuffled": random.Random(cap + 1).sample(keys, len(keys)),
                     "alternating": keys[::2] + keys[1::2]}[name]
            for k in order:
                got = t.delete(k)
                need(got is True, "capacity %d, %s: delete(%d) of an existing key returned %r" % (cap, name, k, got))
                del model[k]
                inspect(store, model, "capacity %d, %s, after deleting %d" % (cap, name, k))
                need(t.search(k) is None, "search(%d) still finds a deleted key" % k)
                n += 1
            need(t.delete(1) is False, "delete of a missing key did not return False")
            need(len(store._pages) == 1 and height_of(store) == 1, "after deleting every key the tree should be one empty leaf, found %d pages" % len(store._pages))
    return "5 capacities x 4 orders, 80 keys deleted one by one; the stored pages validated after each of %d deletes" % n


def a_delete_reads(m):
    rnd = random.Random(4)
    store, t = make(m, 6)
    model = {}
    for k in rnd.sample(range(100000), 2500):
        t.insert(k, k)
        model[k] = k
    worst = 0
    for k in rnd.sample(list(model), 1500):
        h = height_of(store)
        got, r = counted(store, t.delete, k)
        del model[k]
        need(r <= 3 * h, "delete(%d) read %d pages in a tree of height %d (limit 3 * height = %d: the path plus siblings)" % (k, r, h, 3 * h))
        worst = max(worst, r)
    inspect(store, model, "after 1500 deletes")
    return "1500 deletes from 2500 keys: every delete read <= 3 * height pages (worst %d)" % worst


def a_random(m):
    steps = 0
    for seed in range(40):
        rnd = random.Random(seed)
        cap = rnd.choice([3, 4, 5, 6, 8])
        store, t = make(m, cap)
        model = {}
        space = rnd.choice([30, 100, 400])
        for step in range(400):
            where = "seed %d capacity %d step %d" % (seed, cap, step)
            op = rnd.random()
            k = rnd.randrange(space)
            if op < 0.45:
                got = t.insert(k, step)
                need(got == (k not in model), "%s: insert(%d) returned %r" % (where, k, got))
                model[k] = step
            elif op < 0.80:
                got = t.delete(k)
                need(got == (k in model), "%s: delete(%d) returned %r" % (where, k, got))
                model.pop(k, None)
            elif op < 0.92:
                need(t.search(k) == model.get(k), "%s: search(%d) returned %r, expected %r" % (where, k, t.search(k), model.get(k)))
            else:
                hi = k + rnd.randrange(40)
                exp = [(x, model[x]) for x in sorted(model) if k <= x <= hi]
                need(t.range(k, hi) == exp, "%s: range(%d, %d) differs from the model" % (where, k, hi))
            inspect(store, model, where)
            steps += 1
    return "40 random sequences of 400 inserts, deletes, searches and ranges against a dict (%d steps), stored pages validated after each" % steps


def a_large(m):
    store, t = make(m, 64)
    n = 30000
    model = {}
    rnd = random.Random(77)
    keys = rnd.sample(range(10**7), n)
    for k in keys:
        t.insert(k, k)
        model[k] = k
    h, leaves = inspect(store, model, "30,000 random keys")
    for k in keys[: n // 2]:
        t.delete(k)
        del model[k]
    h2, leaves2 = inspect(store, model, "after deleting half")
    for k in range(1, 20001):
        t.insert(-k, k)
        model[-k] = k
    h3, _ = inspect(store, model, "after 20,000 ascending-negative inserts")
    return "30,000 random inserts (capacity 64): height %d, %d leaves; after 15,000 deletes %d leaves; 20,000 more inserts: all rules hold" % (h, leaves, leaves2)


# ---------------------------------------------------------------- Part B: indexes

QUERY_LABELS = ("Q1 customer's orders", "Q2 newest 3 of a customer", "Q3 newest 20 open orders", "Q4 lookup by e-mail",
                "Q5 open orders, last 3 days", "Q6 revenue per region")


def b_dataset(path, seed):
    """Build one dataset, apply the student's file, and return one (name, ok, detail) result per query and one for the inserts."""
    import lab5_data as data
    import pgcourse as pg
    names = ["B%d dataset %d: %s within its page budget" % (q + 1, seed, QUERY_LABELS[q]) for q in range(6)]
    names.append("B7 dataset %d: 1,000 inserts stay within the write budget" % seed)
    db = "lab5_grade%d" % seed
    data.load(db, seed)
    try:
        n = data.apply_indexes(db, path)
        need(n <= data.MAX_INDEXES, "%d indexes were created on orders, at most %d are allowed" % (n, data.MAX_INDEXES))
    except ValueError as e:
        return [(nm, False, str(e)) for nm in names]
    except pg.PgError as e:
        return [(nm, False, "your SQL file failed: %s" % e) for nm in names]
    except Fail as e:
        return [(nm, False, str(e)) for nm in names]
    out = []
    for q, (name, sql, budget) in enumerate(data.queries(db)):
        try:
            pages, plan = data.pages_of(db, sql)
            expected = pg.explain(sql, db=db, settings={"enable_indexscan": "off", "enable_bitmapscan": "off", "enable_indexonlyscan": "off"})["Plan"]["Actual Rows"]
            need(plan["Actual Rows"] == expected, "%s returned %s rows, a plan without indexes returns %s" % (name, plan["Actual Rows"], expected))
            need(pages <= budget, "%s read %d pages, the budget is %d%s" % (name, pages, budget, " (that is a full scan of the table)" if pages >= 5000 else ""))
            out.append((names[q], True, "%d pages (budget %d)" % (pages, budget)))
        except Fail as e:
            out.append((names[q], False, str(e)))
    dirt, wal = data.insert_cost(db, seed)
    if dirt > data.DIRTY_BUDGET:
        out.append((names[6], False, "inserting 1,000 rows dirtied %d pages, the budget is %d: your indexes cost too much to maintain" % (dirt, data.DIRTY_BUDGET)))
    elif wal > data.WAL_BUDGET:
        out.append((names[6], False, "inserting 1,000 rows wrote %d bytes of WAL, the budget is %d" % (wal, data.WAL_BUDGET)))
    else:
        out.append((names[6], True, "1,000 inserts dirtied %d pages (budget %d) and wrote %d WAL bytes (budget %d)" % (dirt, data.DIRTY_BUDGET, wal, data.WAL_BUDGET)))
    return out


CHECKS = [
    ("A1 empty tree, duplicates, constructor on an existing store", "A", a_empty),
    ("A2 inserts with splits (ascending, descending, shuffled; capacities 3-7): every rule checked on the stored pages", "A", a_insert_orders),
    ("A3 page reads of search and insert are bounded by the height", "A", a_reads),
    ("A4 range scans follow the leaf chain", "A", a_range),
    ("A5 deletes with borrowing and merging (four orders, capacities 3-7)", "A", a_delete_orders),
    ("A6 page reads of delete are bounded by 3 x height", "A", a_delete_reads),
    ("A7 random mixed operations against a dict", "A", a_random),
    ("A8 30,000 keys, capacity 64", "A", a_large),
    ("B dataset 1", "B", lambda path: b_dataset(path, 1)),
    ("B dataset 2", "B", lambda path: b_dataset(path, 2)),
]


def worker(index, py, sql):
    name, part, fn = CHECKS[index]
    try:
        if part == "A":
            print("OK\t" + name + "\t" + str(fn(load(py))))
        else:
            for nm, ok, detail in fn(sql):
                print("%s\t%s\t%s" % ("OK" if ok else "FAIL", nm, detail.replace("\n", " ")))
    except Fail as e:
        print("FAIL\t%s\t%s" % (name, e))
    except NotImplementedError as e:
        print("FAIL\t%s\t%s" % (name, str(e) or "not written yet"))
    except BaseException as e:
        print("FAIL\t%s\t%s: %s" % (name, type(e).__name__, str(e)[:200]))


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "--one":
        worker(int(sys.argv[2]), sys.argv[3], sys.argv[4])
        return 0
    only = None
    if len(sys.argv) == 5 and sys.argv[3] == "--only" and sys.argv[4] in ("A", "B"):
        only = sys.argv[4]
        del sys.argv[3:]
    if len(sys.argv) != 3 or not all(os.path.isfile(p) for p in sys.argv[1:]):
        print("usage: python check_lab5.py lab5_student.py lab5_indexes.sql [--only A|B]")
        return 2
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    failed = 0
    for i, (name, part, _) in enumerate(CHECKS):
        if only and part != only:
            continue
        try:
            r = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", str(i), sys.argv[1], sys.argv[2]], capture_output=True, text=True,
                               timeout=TIMEOUT_A if part == "A" else TIMEOUT_B, env=env, cwd=HERE)
            rows = [l.split("\t", 2) for l in r.stdout.splitlines() if l.startswith(("OK\t", "FAIL\t"))]
            if not rows:
                rows = [["FAIL", name, "no result (the program ended with: %s)" % (r.stderr.strip().splitlines() or ["no output"])[-1][:200]]]
        except subprocess.TimeoutExpired:
            rows = [["FAIL", name, "no answer in time: an endless loop?"]]
        for status, nm, detail in rows:
            ok = status == "OK"
            failed += not ok
            print("[%s] %s: %s" % ("PASS" if ok else "FAIL", nm, detail.encode("ascii", "replace").decode()))
    print("RESULT: ALL PASS" if not failed else "RESULT: SOME FAILED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
