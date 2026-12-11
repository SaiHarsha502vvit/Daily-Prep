#!/usr/bin/env python3
"""Grader for Lab 3.  Usage: python check_lab3.py lab3_student.py [lab3_schema.sql]

Part A checks the functions of lab3_student.py against independent brute force and against certificates (properties only a
correct answer has).  Part B builds your lab3_schema.sql in a private database and attacks it with inserts, updates and
deletes, and with two concurrent sessions.  One line per check, then RESULT."""
import importlib.util
import os
import random
import subprocess
import sys
from itertools import combinations

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
TIMEOUT = 120


class Fail(Exception):
    pass


# ---------------------------------------------------------------- independent reference semantics (no algorithm of Part A)
class Sem:
    """Closed sets: an attribute set S is closed when no FD has its left side inside S and its right side not.  The closure of
    X is the intersection of all closed sets that contain X (the two-row relations that agree exactly on S are the models)."""
    def __init__(self, attrs, fds):
        self.attrs = sorted(attrs)
        self.bit = {a: 1 << i for i, a in enumerate(self.attrs)}
        self.full = (1 << len(self.attrs)) - 1
        fm = [(self.mask(l), self.mask(r)) for l, r in fds]
        self.closed = [s for s in range(self.full + 1) if all((l & s) != l or (r & s) == r for l, r in fm)]

    def mask(self, xs):
        m = 0
        for a in xs:
            m |= self.bit[a]
        return m

    def unmask(self, m):
        return frozenset(a for a in self.attrs if m & self.bit[a])

    def clo(self, xs):
        x = self.mask(xs)
        out = self.full
        for s in self.closed:
            if s & x == x:
                out &= s
        return self.unmask(out)

    def subsets(self, schema):
        s = sorted(schema)
        for k in range(len(s) + 1):
            for c in combinations(s, k):
                yield frozenset(c)

    def superkey(self, x, schema):
        return frozenset(schema) <= self.clo(x)

    def keys(self, schema):
        keys = []
        for x in self.subsets(schema):
            if not any(k <= x for k in keys) and self.superkey(x, schema):
                keys.append(x)
        return keys

    def bcnf(self, schema):
        schema = frozenset(schema)
        for x in self.subsets(schema):
            c = self.clo(x) & schema
            if c > x and not schema <= c:
                return False
        return True

    def nf3(self, schema):
        schema = frozenset(schema)
        prime = frozenset().union(*self.keys(schema)) if schema else frozenset()
        for x in self.subsets(schema):
            c = self.clo(x) & schema
            if c > x and not schema <= c and not (c - x) <= prime:
                return False
        return True

    def projected(self, fragment):
        return [(x, (self.clo(x) & fragment) - x) for x in self.subsets(fragment) if (self.clo(x) & fragment) - x]

    def preserves(self, fragments, fds):
        g = [d for f in fragments for d in self.projected(frozenset(f))]
        for lhs, rhs in fds:
            z = set(lhs)
            changed = True
            while changed:
                changed = False
                for l, r in g:
                    if l <= z and not r <= z:
                        z |= r
                        changed = True
            if not frozenset(rhs) <= z:
                return False
        return True


def chase_lossless(schema, fragments, fds):
    """Tableau with one row per fragment; cell value 0 is the distinguished symbol, other values are row-specific."""
    attrs = sorted(schema)
    col = {a: i for i, a in enumerate(attrs)}
    t = [[0 if a in f else 1 + r * len(attrs) + col[a] for a in attrs] for r, f in enumerate(fragments)]
    while True:
        changed = False
        for lhs, rhs in fds:
            groups = {}
            for row in t:
                groups.setdefault(tuple(row[col[a]] for a in lhs), []).append(row)
            for rows in groups.values():
                for a in rhs:
                    vals = {row[col[a]] for row in rows}
                    if len(vals) > 1:
                        keep = min(vals)
                        for row in t:
                            if row[col[a]] in vals:
                                row[col[a]] = keep
                        changed = True
        if not changed:
            return any(all(v == 0 for v in row) for row in t)


def random_case(rnd):
    n = rnd.randint(3, 7)
    attrs = "ABCDEFGH"[:n]
    fds = []
    for _ in range(rnd.randint(1, 6)):
        lhs = frozenset(rnd.sample(attrs, rnd.randint(1, min(3, n - 1))))
        rhs = frozenset(rnd.sample(attrs, rnd.randint(1, 2)))
        fds.append((lhs, rhs))
    return frozenset(attrs), fds


def cases(seed, count):
    rnd = random.Random(seed)
    return [random_case(rnd) for _ in range(count)]


def fs(x):
    return frozenset(x)


def show(x):
    return "".join(sorted(x)) or "{}"


def show_fds(fds):
    return "{" + ", ".join("%s->%s" % (show(l), show(r)) for l, r in fds) + "}"


def copy_fds(fds):
    return [(frozenset(l), frozenset(r)) for l, r in fds]


def call(mod, name, *args):
    """Call a student function; fail with a message if it raises or changes its arguments."""
    f = getattr(mod, name, None)
    if f is None:
        raise Fail("%s does not exist in the file" % name)
    saved = [list(a) if isinstance(a, list) else a for a in args]
    try:
        res = f(*args)
    except NotImplementedError as e:
        raise Fail(str(e) or "%s is not written yet" % name)
    except Exception as e:  # noqa: BLE001  every failure of the student's code becomes a FAIL line
        raise Fail("%s raised %s: %s" % (name, type(e).__name__, e))
    for a, s in zip(args, saved):
        if a != s:
            raise Fail("%s changed one of its arguments (copy before you modify)" % name)
    return res


def as_set(v, what):
    try:
        return frozenset(v)
    except TypeError:
        raise Fail("%s must return a set of attributes, got %r" % (what, v))


def as_sets(v, what):
    try:
        return [frozenset(x) for x in v]
    except TypeError:
        raise Fail("%s must return a list of attribute sets, got %r" % (what, v))


# ---------------------------------------------------------------- Part A checks: each returns a message or raises Fail
def fdt(l, r):
    return (fs(l), fs(r))


def chk_closure_hand(m):
    chain = [fdt("A", "B"), fdt("B", "C"), fdt("C", "D")]
    tests = [
        (chain, "A", "ABCD"), (chain, "C", "CD"), (chain, "", ""),
        ([fdt("AB", "C"), fdt("C", "A")], "A", "A"), ([fdt("AB", "C"), fdt("C", "A")], "BC", "ABC"),
        ([fdt("A", "B"), fdt("B", "A")], "B", "AB"), ([], "XY", "XY"),
        ([fdt("A", "BC"), fdt("CD", "E"), fdt("B", "D")], "A", "ABCDE"),
    ]
    for fds, x, want in tests:
        got = as_set(call(m, "closure", fs(x), copy_fds(fds)), "closure")
        if got != fs(want):
            raise Fail("closure of %s under %s: got %s, expected %s" % (show(x), show_fds(fds), show(got), show(want)))
    return "8 hand-made cases (chains, cycles, empty set, empty FD list, a 3-step chain)"


def chk_closure_random(m):
    rnd = random.Random(11)
    for attrs, fds in cases(1001, 300):
        sem = Sem(attrs, fds)
        for x in [frozenset(), attrs] + [fs(rnd.sample(sorted(attrs), rnd.randint(1, len(attrs) - 1))) for _ in range(5)]:
            got = as_set(call(m, "closure", x, copy_fds(fds)), "closure")
            if got != sem.clo(x):
                raise Fail("closure of %s under %s: got %s, expected %s" % (show(x), show_fds(fds), show(got), show(sem.clo(x))))
    return "300 random dependency sets, 7 start sets each, equal to the closed-set definition"


def chk_keys_hand(m):
    tests = [
        ("ABC", [fdt("AB", "C"), fdt("C", "A")], ["AB", "BC"]),
        ("ABCD", [fdt("A", "B"), fdt("B", "C")], ["AD"]),
        ("ABC", [fdt("A", "B"), fdt("B", "C"), fdt("C", "A")], ["A", "B", "C"]),
        ("ABC", [], ["ABC"]),
        ("ABCDE", [fdt("A", "B"), fdt("B", "A"), fdt("C", "D"), fdt("DE", "C")], ["ACE", "BCE", "ADE", "BDE"]),
    ]
    for schema, fds, want in tests:
        got = as_sets(call(m, "candidate_keys", fs(schema), copy_fds(fds)), "candidate_keys")
        if sorted(map(show, got)) != sorted(want) or len(got) != len(set(got)):
            raise Fail("keys of %s under %s: got %s, expected %s" % (schema, show_fds(fds), sorted(map(show, got)), sorted(want)))
    return "5 hand-made schemas (two keys, a key with an untouched attribute, three one-attribute keys, no FDs, four keys)"


def chk_keys_random(m):
    rnd = random.Random(12)
    for attrs, fds in cases(1002, 300):
        sem = Sem(attrs, fds)
        got = as_sets(call(m, "candidate_keys", attrs, copy_fds(fds)), "candidate_keys")
        want = sem.keys(attrs)
        if len(got) != len(set(got)) or set(got) != set(want):
            raise Fail("keys of %s under %s: got %s, expected %s" % (show(attrs), show_fds(fds), sorted(map(show, got)), sorted(map(show, want))))
        for _ in range(6):
            x = fs(rnd.sample(sorted(attrs), rnd.randint(0, len(attrs))))
            if bool(call(m, "is_superkey", x, attrs, copy_fds(fds))) != sem.superkey(x, attrs):
                raise Fail("is_superkey(%s) under %s on %s: expected %s" % (show(x), show_fds(fds), show(attrs), sem.superkey(x, attrs)))
    return "300 random schemas: the key list equals the set of minimal superkeys, and 1,800 is_superkey answers"


def cover_certificate(m, attrs, fds, sem):
    cover = call(m, "minimal_cover", copy_fds(fds))
    try:
        cover = [(frozenset(l), frozenset(r)) for l, r in cover]
    except (TypeError, ValueError):
        raise Fail("minimal_cover must return a list of (lhs, rhs) pairs of attribute sets")
    for l, r in cover:
        if len(r) != 1:
            raise Fail("a cover FD has a right side with %d attributes: %s->%s" % (len(r), show(l), show(r)))
        if r <= l:
            raise Fail("the cover contains the trivial FD %s->%s" % (show(l), show(r)))
    sc = Sem(attrs, cover)
    for l, r in fds:
        if not r <= sc.clo(l):
            raise Fail("the cover %s does not imply %s->%s of the input %s" % (show_fds(cover), show(l), show(r), show_fds(fds)))
    for l, r in cover:
        if not r <= sem.clo(l):
            raise Fail("the cover FD %s->%s is not implied by the input %s" % (show(l), show(r), show_fds(fds)))
    for i, (l, r) in enumerate(cover):
        rest = cover[:i] + cover[i + 1:]
        if r <= Sem(attrs, rest).clo(l):
            raise Fail("the cover %s still has a redundant FD: %s->%s follows from the others" % (show_fds(cover), show(l), show(r)))
        for a in l:
            if r <= sc.clo(l - {a}):
                raise Fail("the cover %s has an extraneous attribute %s in %s->%s" % (show_fds(cover), a, show(l), show(r)))


def chk_cover_hand(m):
    for attrs, fds in [("ABCD", [fdt("A", "BC"), fdt("B", "C"), fdt("AB", "C"), fdt("A", "B"), fdt("AC", "D")]),
                       ("ABC", [fdt("A", "A"), fdt("AB", "B")]), ("ABC", [])]:
        cover_certificate(m, fs(attrs), copy_fds(fds), Sem(attrs, fds))
    return "3 hand-made sets (split right sides, an extraneous attribute, trivial FDs, no FDs)"


def chk_cover_random(m):
    for attrs, fds in cases(1003, 300):
        cover_certificate(m, attrs, fds, Sem(attrs, fds))
    return "300 random sets: equivalent to the input, nothing can be removed or shortened"


def chk_violations(m):
    rnd = random.Random(13)
    n_bad = 0
    for attrs, fds in cases(1004, 300):
        sem = Sem(attrs, fds)
        schema = attrs if rnd.random() < 0.5 else fs(rnd.sample(sorted(attrs), rnd.randint(2, len(attrs))))
        got = call(m, "bcnf_violations", schema, copy_fds(fds))
        want_ok = sem.bcnf(schema)
        if want_ok and got:
            raise Fail("%s under %s is in BCNF but you reported %s" % (show(schema), show_fds(fds), show_fds(got)))
        if not want_ok and not got:
            raise Fail("%s under %s violates BCNF but you reported no violation" % (show(schema), show_fds(fds)))
        n_bad += not want_ok
        for l, r in got:
            l, r = frozenset(l), frozenset(r)
            if not (l <= schema and r <= schema and r and not r <= l):
                raise Fail("reported %s->%s is trivial or leaves the schema %s" % (show(l), show(r), show(schema)))
            if not r <= sem.clo(l):
                raise Fail("reported %s->%s does not hold under %s" % (show(l), show(r), show_fds(fds)))
            if schema <= sem.clo(l):
                raise Fail("reported %s->%s has a left side that is a superkey of %s" % (show(l), show(r), show(schema)))
    return "300 random schemas and fragments (%d violate BCNF): empty exactly when in BCNF, every reported FD genuine" % n_bad


def chk_bcnf(m):
    hand = [("CSZ", [fdt("CS", "Z"), fdt("Z", "C")]), ("ABCD", [fdt("A", "B"), fdt("B", "C")]), ("ABC", [fdt("A", "B"), fdt("B", "C"), fdt("C", "A")])]
    nsplit = 0
    for item in hand + cases(1005, 300):
        attrs, fds = fs(item[0]), copy_fds(item[1])
        sem = Sem(attrs, fds)
        frags = as_sets(call(m, "bcnf_decompose", attrs, copy_fds(fds)), "bcnf_decompose")
        if sem.bcnf(attrs):
            if frags != [attrs]:
                raise Fail("%s under %s is already in BCNF; expected the single fragment, got %s" % (show(attrs), show_fds(fds), [show(f) for f in frags]))
            continue
        nsplit += 1
        if not frags or frozenset().union(*frags) != attrs or any(not f for f in frags):
            raise Fail("fragments %s do not cover exactly the attributes %s" % ([show(f) for f in frags], show(attrs)))
        for f in frags:
            if not sem.bcnf(f):
                raise Fail("fragment %s of %s under %s is not in BCNF" % (show(f), show(attrs), show_fds(fds)))
        if not chase_lossless(attrs, frags, fds):
            raise Fail("decomposition %s of %s under %s is not lossless" % ([show(f) for f in frags], show(attrs), show_fds(fds)))
    return "3 hand-made and 300 random schemas (%d need splitting): every fragment in BCNF, covering, lossless; BCNF input left whole" % nsplit


def chk_3nf(m):
    hand = [("CSZ", [fdt("CS", "Z"), fdt("Z", "C")]), ("ABCD", [fdt("A", "B"), fdt("B", "C")]), ("ABCDE", [fdt("AB", "C"), fdt("C", "D"), fdt("D", "B")])]
    for item in hand + cases(1006, 300):
        attrs, fds = fs(item[0]), copy_fds(item[1])
        sem = Sem(attrs, fds)
        frags = as_sets(call(m, "synthesize_3nf", attrs, copy_fds(fds)), "synthesize_3nf")
        if not frags or frozenset().union(*frags) != attrs or any(not f for f in frags):
            raise Fail("fragments %s do not cover exactly the attributes %s" % ([show(f) for f in frags], show(attrs)))
        for f in frags:
            if not sem.nf3(f):
                raise Fail("fragment %s of %s under %s is not in 3NF" % (show(f), show(attrs), show_fds(fds)))
        if not chase_lossless(attrs, frags, fds):
            raise Fail("synthesis %s of %s under %s is not lossless (no fragment holds a key?)" % ([show(f) for f in frags], show(attrs), show_fds(fds)))
        if not sem.preserves(frags, fds):
            raise Fail("synthesis %s of %s under %s loses a dependency" % ([show(f) for f in frags], show(attrs), show_fds(fds)))
    return "3 hand-made and 300 random schemas: every fragment in 3NF, lossless and dependency preserving"


def random_fragments(rnd, attrs):
    k = rnd.randint(2, 3)
    frags = [fs(rnd.sample(sorted(attrs), rnd.randint(2, max(2, len(attrs) - 1)))) for _ in range(k)]
    missing = attrs - frozenset().union(*frags)
    if missing:
        i = rnd.randrange(k)
        frags[i] = frags[i] | missing
    return frags


def chk_lossless_hand(m):
    tests = [("ABC", ["AB", "AC"], [fdt("A", "B")], True), ("ABC", ["AB", "BC"], [fdt("A", "B")], False),
             ("ABCD", ["AB", "BC", "CD"], [fdt("A", "B"), fdt("B", "C"), fdt("C", "D")], True),
             ("ABCD", ["AB", "BC", "CD"], [fdt("A", "B")], False),
             ("ABC", ["AB", "BC"], [fdt("B", "C")], True), ("ABC", ["ABC"], [], True), ("ABC", ["AB", "C"], [], False)]
    for schema, frags, fds, want in tests:
        got = bool(call(m, "is_lossless", fs(schema), [fs(f) for f in frags], copy_fds(fds)))
        if got != want:
            raise Fail("lossless? %s of %s under %s: got %s, expected %s" % (frags, schema, show_fds(fds), got, want))
    return "7 hand-made cases (binary test both ways, a 3-way chase both ways, a single fragment, no FDs)"


def chk_lossless_random(m):
    rnd = random.Random(14)
    yes = no = 0
    for attrs, fds in cases(1007, 400):
        frags = random_fragments(rnd, attrs)
        want = chase_lossless(attrs, frags, fds)
        got = bool(call(m, "is_lossless", attrs, list(frags), copy_fds(fds)))
        if got != want:
            raise Fail("lossless? %s of %s under %s: got %s, expected %s" % ([show(f) for f in frags], show(attrs), show_fds(fds), got, want))
        yes += want
        no += not want
    return "400 random decompositions into 2 or 3 fragments (%d lossless, %d lossy)" % (yes, no)


def chk_preserves_hand(m):
    tests = [("CSZ", ["CZ", "SZ"], [fdt("CS", "Z"), fdt("Z", "C")], False), ("CSZ", ["CSZ"], [fdt("CS", "Z"), fdt("Z", "C")], True),
             ("ABC", ["AB", "BC"], [fdt("A", "B"), fdt("B", "C")], True), ("ABC", ["AB", "AC"], [fdt("A", "B"), fdt("B", "C")], False),
             ("ABC", ["AB", "BC", "AC"], [fdt("A", "B"), fdt("B", "C"), fdt("C", "A")], True),
             ("ABCD", ["AB", "BC", "CD"], [fdt("A", "B"), fdt("B", "C"), fdt("C", "D"), fdt("D", "A")], True)]
    for schema, frags, fds, want in tests:
        got = bool(call(m, "preserves_dependencies", fs(schema), [fs(f) for f in frags], copy_fds(fds)))
        if got != want:
            raise Fail("preserved? %s of %s under %s: got %s, expected %s" % (frags, schema, show_fds(fds), got, want))
    return "6 hand-made cases (the postcode example, a dependency kept only through a chain of fragments)"


def chk_preserves_random(m):
    rnd = random.Random(15)
    yes = no = 0
    for attrs, fds in cases(1008, 400):
        frags = random_fragments(rnd, attrs)
        want = Sem(attrs, fds).preserves(frags, fds)
        got = bool(call(m, "preserves_dependencies", attrs, list(frags), copy_fds(fds)))
        if got != want:
            raise Fail("preserved? %s of %s under %s: got %s, expected %s" % ([show(f) for f in frags], show(attrs), show_fds(fds), got, want))
        yes += want
        no += not want
    return "400 random decompositions (%d preserving, %d not), against the closure of the projected dependencies" % (yes, no)


PART_A = [
    ("A1 closure: hand-made cases", chk_closure_hand), ("A1 closure: random dependency sets", chk_closure_random),
    ("A2 candidate_keys: hand-made schemas", chk_keys_hand), ("A2 candidate_keys and is_superkey: random schemas", chk_keys_random),
    ("A3 minimal_cover: hand-made sets", chk_cover_hand), ("A3 minimal_cover: random sets, certificate", chk_cover_random),
    ("A4 bcnf_violations: random schemas and fragments", chk_violations),
    ("A5 bcnf_decompose: BCNF, covering, lossless", chk_bcnf),
    ("A6 synthesize_3nf: 3NF, lossless, preserving", chk_3nf),
    ("A7 is_lossless: hand-made cases", chk_lossless_hand), ("A7 is_lossless: random decompositions", chk_lossless_random),
    ("A8 preserves_dependencies: hand-made cases", chk_preserves_hand), ("A8 preserves_dependencies: random decompositions", chk_preserves_random),
]


def worker(student, index):
    spec = importlib.util.spec_from_file_location("lab3_student_under_test", student)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
        print("OK " + PART_A[index][1](mod))
    except Fail as e:
        print("FAIL " + str(e))
    except Exception as e:  # noqa: BLE001
        print("FAIL the file could not be used: %s: %s" % (type(e).__name__, e))


def run_part_a(student):
    ok = True
    for i, (title, _) in enumerate(PART_A):
        try:
            r = subprocess.run([sys.executable, "-I", "-B", os.path.abspath(__file__), "--worker", os.path.abspath(student), str(i)],
                               capture_output=True, timeout=TIMEOUT, text=True, errors="replace")
            lines = [l for l in r.stdout.splitlines() if l.startswith(("OK ", "FAIL "))]
            res = lines[-1] if lines else "FAIL the check stopped without a result: " + (r.stderr.strip().splitlines() or ["no output"])[-1]
        except subprocess.TimeoutExpired:
            res = "FAIL no answer after %d s (an endless loop, or an exponential search over all subsets?)" % TIMEOUT
        passed = res.startswith("OK ")
        ok &= passed
        print("[%s] %s: %s" % ("PASS" if passed else "FAIL", title, res.split(" ", 1)[1]))
    return ok


# ---------------------------------------------------------------- Part B: attack the student's schema
FIXTURE = """
insert into station (station_id, name, capacity) values (1, 'Quay', 4), (2, 'Market', 3), (3, 'Depot', 2);
insert into dock (station_id, dock_no) values (1, 1), (1, 2), (1, 3), (2, 1), (2, 2), (3, 1);
insert into bike (bike_id, model) values (1, 'City'), (2, 'City'), (3, 'Cargo'), (4, 'Cargo'), (5, 'City');
update bike set station_id = 1, dock_no = 1 where bike_id = 1;
update bike set station_id = 1, dock_no = 2 where bike_id = 2;
insert into member (member_id, email) values (1, 'ann@example.org'), (2, 'bob@example.org'), (3, 'cy@example.org');
"""

R = "tstzrange('%s', '%s')"


def rental(rid, member, bike, a, b, fare=None):
    return ("insert into rental (rental_id, member_id, bike_id, during%s) values (%d, %d, %d, %s%s)"
            % (", fare_cents" if fare else "", rid, member, bike, R % (a, b), (", " + fare) if fare else ""))


# (id, title, statements that must succeed first, statement under test, expected 'ok' or 'reject')
TESTS = [
    ("B1", "a station with capacity 0", [], "insert into station (station_id, name, capacity) values (4, 'Zero', 0)", "reject"),
    ("B2", "two stations with the same name", [], "insert into station (station_id, name, capacity) values (5, 'Quay', 4)", "reject"),
    ("B3", "a dock of a station that does not exist", [], "insert into dock (station_id, dock_no) values (9, 1)", "reject"),
    ("B4", "dock number 0", [], "insert into dock (station_id, dock_no) values (2, 0)", "reject"),
    ("B5", "a bike parked in a dock that does not exist", [], "update bike set station_id = 2, dock_no = 9 where bike_id = 3", "reject"),
    ("B6", "two bikes in one dock", [], "update bike set station_id = 1, dock_no = 1 where bike_id = 3", "reject"),
    ("B7", "a bike with a station but no dock number", [], "update bike set station_id = 2 where bike_id = 3", "reject"),
    ("B8", "a bike parked in a free dock", [], "update bike set station_id = 2, dock_no = 1 where bike_id = 3", "ok"),
    ("B9", "an e-mail that differs only in capital letters", [], "insert into member (member_id, email) values (4, 'ANN@Example.org')", "reject"),
    ("B10", "a member without e-mail", [], "insert into member (member_id) values (5)", "reject"),
    ("B11", "two members without a phone number", [], "insert into member (member_id, email) values (6, 'dee@example.org'), (7, 'eve@example.org')", "ok"),
    ("B12", "two members with the same phone number", ["insert into member (member_id, email, phone) values (8, 'f@example.org', '555-0100')"],
     "insert into member (member_id, email, phone) values (9, 'g@example.org', '555-0100')", "reject"),
    ("B13", "a second active subscription for one member", ["insert into subscription (sub_id, member_id, plan, active) values (1, 1, 'month', true)"],
     "insert into subscription (sub_id, member_id, plan, active) values (2, 1, 'year', true)", "reject"),
    ("B14", "an inactive subscription next to an active one", [], "insert into subscription (sub_id, member_id, plan, active) values (3, 1, 'day', false)", "ok"),
    ("B15", "an active subscription of another member", [], "insert into subscription (sub_id, member_id, plan, active) values (4, 2, 'month', true)", "ok"),
    ("B16", "a subscription plan that does not exist", [], "insert into subscription (sub_id, member_id, plan, active) values (5, 3, 'weekly', true)", "reject"),
    ("B17", "overlapping rentals of the same bike", [rental(1, 1, 1, "2027-05-01 09:00+00", "2027-05-01 10:00+00")],
     rental(2, 2, 1, "2027-05-01 09:30+00", "2027-05-01 10:30+00"), "reject"),
    ("B18", "overlapping rentals of one member on two bikes", [], rental(3, 1, 2, "2027-05-01 09:59+00", "2027-05-01 11:00+00"), "reject"),
    ("B19", "a rental that starts when the previous one of the bike ends", [], rental(4, 2, 1, "2027-05-01 10:00+00", "2027-05-01 11:00+00"), "ok"),
    ("B20", "a rental without an end", [], "insert into rental (rental_id, member_id, bike_id, during) values (5, 3, 4, tstzrange('2027-05-02 09:00+00', null))", "reject"),
    ("B21", "a negative fare", [], rental(6, 3, 4, "2027-05-02 09:00+00", "2027-05-02 10:00+00", "-5"), "reject"),
    ("B22", "a rental of a bike that does not exist", [], rental(7, 3, 99, "2027-05-02 09:00+00", "2027-05-02 10:00+00"), "reject"),
    ("B23", "a repair closed before it was opened", [], "insert into repair (repair_id, bike_id, opened, closed) values (1, 4, '2027-03-02', '2027-03-01')", "reject"),
    ("B24", "deleting a bike that has a repair", ["insert into repair (repair_id, bike_id, opened, closed) values (2, 4, '2027-03-01', null)"],
     "delete from bike where bike_id = 4", "reject"),
    ("B25", "deleting a bike that has rentals", [], "delete from bike where bike_id = 1", "reject"),
    ("B26", "deleting a bike with no history", [], "delete from bike where bike_id = 5", "ok"),
    ("B27", "deleting a station that still has a parked bike", [], "delete from station where station_id = 1", "reject"),
    ("B28", "deleting an empty station removes its docks", [], "delete from station where station_id = 3", "ok"),
]


def attempt(db, sql):
    """('ok', None) when accepted, ('reject', sqlstate) when the server refused it."""
    import pgcourse as pg
    try:
        pg.query(sql, db)
        return "ok", None
    except pg.PgError as e:
        return "reject", e.sqlstate or "?"
    except Exception as e:  # noqa: BLE001
        return "error", str(e)


def concurrent(pg, db, label, first, second, check_sql, expect_count):
    a, b = pg.Session(db, "A"), pg.Session(db, "B")
    try:
        a.run("begin")
        a.run(first)
        p = b.start(second)
        try:
            waited = p.blocked(wait=5.0)
        except TimeoutError:
            waited = False
        a.run("commit")
        try:
            p.result()
            err = None
        except pg.PgError as e:
            err = e
        n = int(pg.value(check_sql, db))
    finally:
        a.close()
        b.close()
    if not waited:
        raise Fail("the second session was not made to wait for the first (it checked, found nothing, and went on): %d rows afterwards, expected %d" % (n, expect_count))
    if err is None or not (err.sqlstate or "").startswith("23"):
        raise Fail("the second insert was accepted after the first committed: %d rows, expected %d" % (n, expect_count))
    if n != expect_count:
        raise Fail("%d rows afterwards, expected %d" % (n, expect_count))
    return "second session waited for the first, then was refused with %s" % err.sqlstate


def run_part_b(path):
    import pgcourse as pg
    db = "lab3_grade"
    results = []                                    # (id, title, passed, message)
    pg.ensure_started()
    pg.recreate_db(db)
    problem = None
    try:
        pg.run_file(path, db)
    except pg.PgError as e:
        problem = "lab3_schema.sql did not load: " + str(e).splitlines()[0]
    except Exception as e:  # noqa: BLE001
        problem = "lab3_schema.sql could not be run: %s" % e
    if problem is None:
        state, info = attempt(db, FIXTURE)
        if state != "ok":
            problem = "the ordinary test data was refused (%s): check the table and column names in the task" % info
    names = [(t[0], t[1]) for t in TESTS] + [("B29", "concurrent double booking of one bike"), ("B30", "concurrent double active subscription")]
    if problem:
        for i, t in names:
            results.append((i, t, False, "skipped: " + problem))
    else:
        for i, title, before, stmt, want in TESTS:
            for s in before:
                st, info = attempt(db, s)
                if st != "ok":
                    results.append((i, title, False, "a statement this test needs first was refused (%s): %s" % (info, s[:70])))
                    break
            else:
                st, info = attempt(db, stmt)
                if want == "ok":
                    if st != "ok":
                        results.append((i, title, False, "should be accepted but was refused (%s)" % info))
                    elif i == "B28" and pg.value("select count(*) from dock where station_id = 3", db) != "0":
                        results.append((i, title, False, "the station is gone but its docks remain"))
                    else:
                        results.append((i, title, True, "accepted"))
                else:
                    if st == "reject" and str(info).startswith("23"):
                        results.append((i, title, True, "rejected (%s)" % info))
                    elif st == "reject":
                        results.append((i, title, False, "refused for the wrong reason (SQLSTATE %s is not an integrity violation: a missing column or a syntax slip?)" % info))
                    else:
                        results.append((i, title, False, "should be rejected but was accepted"))
        for i, title, args in [("B29", "concurrent double booking of one bike",
                                (rental(10, 1, 3, "2027-06-01 09:00+00", "2027-06-01 10:00+00"),
                                 rental(11, 2, 3, "2027-06-01 09:30+00", "2027-06-01 10:30+00"),
                                 "select count(*) from rental where bike_id = 3", 1)),
                               ("B30", "concurrent double active subscription",
                                ("insert into subscription (sub_id, member_id, plan, active) values (20, 3, 'month', true)",
                                 "insert into subscription (sub_id, member_id, plan, active) values (21, 3, 'year', true)",
                                 "select count(*) from subscription where member_id = 3 and active", 1))]:
            try:
                results.append((i, title, True, concurrent(pg, db, title, args[0], args[1], args[2], args[3])))
            except Fail as e:
                results.append((i, title, False, str(e)))
            except Exception as e:  # noqa: BLE001
                results.append((i, title, False, "%s: %s" % (type(e).__name__, e)))
    ok = True
    for i, title, passed, msg in results:
        ok &= passed
        print("[%s] %s %s: %s" % ("PASS" if passed else "FAIL", i, title, msg))
    return ok


def main(argv):
    if len(argv) >= 4 and argv[1] == "--worker":
        worker(argv[2], int(argv[3]))
        return 0
    if len(argv) < 2:
        print(__doc__)
        return 2
    ok = True
    if argv[1] != "-":
        if not os.path.exists(argv[1]):
            print("[FAIL] A0 file: %s not found" % argv[1])
            ok = False
        else:
            ok &= run_part_a(argv[1])
    if len(argv) > 2:
        if not os.path.exists(argv[2]):
            print("[FAIL] B0 file: %s not found" % argv[2])
            ok = False
        else:
            ok &= run_part_b(argv[2])
    print("RESULT: ALL PASS" if ok else "RESULT: SOME FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
