"""Lab 3, Part A: reference solution."""
from itertools import combinations


def fd(lhs, rhs):
    return (frozenset(lhs), frozenset(rhs))


# L05 section 4: grow the result until no rule adds anything.
def closure(attrs, fds):
    result = set(attrs)
    changed = True
    while changed:
        changed = False
        for lhs, rhs in fds:
            if lhs <= result and not rhs <= result:
                result |= rhs
                changed = True
    return frozenset(result)


# X is a superkey when its closure covers the schema.
def is_superkey(attrs, schema, fds):
    return frozenset(schema) <= closure(attrs, fds)


# Sets by increasing size; a set containing a key already found cannot be minimal.
def candidate_keys(schema, fds):
    schema = frozenset(schema)
    keys = []
    for size in range(len(schema) + 1):
        for combo in combinations(sorted(schema), size):
            x = frozenset(combo)
            if any(k <= x for k in keys):
                continue
            if is_superkey(x, schema, fds):
                keys.append(x)
    return keys


# 1. split right sides  2. remove extraneous left attributes  3. remove redundant FDs (in this order).
def minimal_cover(fds):
    work = []
    for lhs, rhs in fds:
        for a in rhs - lhs:
            if (lhs, frozenset(a)) not in work:
                work.append((lhs, frozenset(a)))
    for i in range(len(work)):
        lhs, rhs = work[i]
        for a in sorted(lhs):
            smaller = lhs - {a}
            if rhs <= closure(smaller, work):
                lhs = smaller
        work[i] = (lhs, rhs)
    work = list(dict.fromkeys(work))
    i = 0
    while i < len(work):
        rest = work[:i] + work[i + 1:]
        if work[i][1] <= closure(work[i][0], rest):
            work = rest
        else:
            i += 1
    return work


# X violates BCNF when its closure inside the schema lies strictly between X and the whole schema.
def bcnf_violations(schema, fds):
    schema = frozenset(schema)
    out = []
    for size in range(1, len(schema)):
        for combo in combinations(sorted(schema), size):
            x = frozenset(combo)
            c = closure(x, fds) & schema
            if c > x and c != schema:
                out.append((x, c - x))
    return out


# Split on a violation X -> Y into X+Y and R-Y; the shared attributes X are a key of X+Y, so each split is lossless.
def bcnf_decompose(schema, fds):
    result, work = [], [frozenset(schema)]
    while work:
        r = work.pop()
        v = bcnf_violations(r, fds)
        if not v:
            result.append(r)
        else:
            x, y = v[0]
            work += [x | y, r - y]
    return result


# One table per left side of a minimal cover, a key table if none holds a key, drop contained tables.
def synthesize_3nf(schema, fds):
    schema = frozenset(schema)
    cover = minimal_cover(fds)
    groups = {}
    for lhs, rhs in cover:
        groups.setdefault(lhs, set()).update(rhs)
    frags = [frozenset(lhs | rhs) for lhs, rhs in groups.items()]
    keys = candidate_keys(schema, fds)
    if not any(k <= f for f in frags for k in keys):
        frags.append(keys[0])
    frags = [f for f in dict.fromkeys(frags) if not any(f < g for g in frags)]
    return frags


# The chase: one row per fragment, known symbols ('a', attribute), unknown ones ('b', row, attribute); apply the FDs.
def is_lossless(schema, fragments, fds):
    if len(fragments) >= 2:
        a, b = fragments[0], fragments[1]
        i = a & b
        return a | b == frozenset(schema) and (a <= closure(i, fds) or b <= closure(i, fds))
    schema = sorted(schema)
    rows = [{a: ("a", a) if a in f else ("b", i, a) for a in schema} for i, f in enumerate(fragments)]
    changed = True
    while changed:
        changed = False
        for lhs, rhs in fds:
            for r in rows:
                for s in rows:
                    if all(r[a] == s[a] for a in lhs):
                        for a in rhs:
                            if r[a] != s[a]:
                                keep = r[a] if r[a][0] == "a" else s[a]
                                drop = s[a] if keep is r[a] else r[a]
                                for t in rows:
                                    if t[a] == drop:
                                        t[a] = keep
                                changed = True
    return any(all(r[a][0] == "a" for a in schema) for r in rows)


# Grow Z from the left side of each FD, one fragment at a time, using only what is visible inside that fragment.
def preserves_dependencies(schema, fragments, fds):
    for lhs, rhs in fds:
        z = set(lhs)
        changed = True
        while changed:
            changed = False
            for f in fragments:
                add = closure(z & f, fds) & f
                if not add <= z:
                    z |= add
                    changed = True
        if not rhs <= z:
            return False
    return True
