"""Reproduces every computed answer in Part A of Exercise Sheet 4 (exercises/SHEET4_Priority_Queues_And_Search_Trees.md).

Run:  python sheet4a_check.py      (Python 3.10+, nothing to install)
Prints the numbers used in the worked solutions and ends with 'all sheet 4 part A answers reproduced' (exit 0),
or stops at a failed assert.
"""
cnt = 0


def lt(a, b):
    """a < b, counting the comparison."""
    global cnt
    cnt += 1
    return a < b


# ---------------------------------------------------------------- binary heap on a plain list (min-heap)
def sift_up(a, i, trace=None):
    while i > 0:
        p = (i - 1) // 2
        if lt(a[i], a[p]):
            a[i], a[p] = a[p], a[i]
            if trace is not None:
                trace.append((i, p))
            i = p
        else:
            break
    return i


def sift_down(a, i, n, trace=None):
    while True:
        c = 2 * i + 1
        if c >= n:
            break
        if c + 1 < n and lt(a[c + 1], a[c]):
            c += 1
        if lt(a[c], a[i]):
            a[i], a[c] = a[c], a[i]
            if trace is not None:
                trace.append((i, c))
            i = c
        else:
            break


def is_heap(a):
    return all(a[(i - 1) // 2] <= a[i] for i in range(1, len(a)))


def insert(a, x):
    a.append(x)
    return sift_up(a, len(a) - 1)


def extract(a):
    top = a[0]
    a[0] = a[-1]
    a.pop()
    sift_down(a, 0, len(a))
    return top


def heapify(a):
    for i in range(len(a) // 2 - 1, -1, -1):
        sift_down(a, i, len(a))


# ================================================================ Exercise A1
print("A1")
h = [4, 9, 6, 15, 11, 8, 7, 20, 18, 12]
assert is_heap(h)
a = h[:]
cnt = 0
insert(a, 5)
print("  insert 5:", a, "comparisons", cnt)
assert a == [4, 5, 6, 15, 9, 8, 7, 20, 18, 12, 11] and cnt == 3
b = h[:]
cnt = 0
m = extract(b)
print("  extract-min:", m, b, "comparisons", cnt)
assert m == 4 and b == [6, 9, 7, 15, 11, 8, 12, 20, 18] and cnt == 4
n = len(h)
print("  n =", n, "leaves are positions", list(range(n // 2, n)), "; parent of 6 =", (6 - 1) // 2, "; children of 3 =", [7, 8])
assert n // 2 == 5

# ================================================================ Exercise A2
print("A2")
arr = [12, 5, 9, 14, 3, 7, 1, 8, 6, 2]
a = arr[:]
cnt = 0
heapify(a)
bottom_up = (a[:], cnt)
print("  bottom-up heapify:", a, "comparisons", cnt)
a = []
cnt = 0
for x in arr:
    insert(a, x)
print("  n inserts:", a, "comparisons", cnt)
top_down = (a[:], cnt)
assert is_heap(bottom_up[0]) and is_heap(top_down[0])
# step-by-step trace of bottom-up heapify for the worked solution
t = arr[:]
steps = []
for i in range(len(t) // 2 - 1, -1, -1):
    c0 = cnt
    sift_down(t, i, len(t))
    steps.append((i, t[:], cnt - c0))
print("  heapify steps (position, array, comparisons):")
for st in steps:
    print("   ", st)
assert [c for _, _, c in steps] == [1, 2, 2, 3, 4]
assert steps[-1][1] == [1, 2, 7, 6, 3, 12, 9, 8, 14, 5]
ins = []
t = []
for x in arr:
    c0 = cnt
    insert(t, x)
    ins.append(cnt - c0)
print("  comparisons per insert:", ins)
assert ins == [0, 1, 1, 1, 2, 2, 2, 2, 2, 3] and sum(ins) == 16
desc15 = list(range(15, 0, -1))
cnt = 0
heapify(desc15)
print("  heapify of 15, 14, ..., 1: comparisons", cnt, " 2n - 2k =", 2 * 15 - 2 * 4)
assert cnt == 22
for k in range(2, 12):
    n = 2 ** k - 1
    d = list(range(n, 0, -1))
    cnt = 0
    heapify(d)
    assert cnt == 2 * n - 2 * k, (k, cnt)
print("  verified comparisons = 2n - 2k for descending arrays with n = 2^k - 1, k = 2..11")
# sum used in the proof: sum_{h=0}^{k-1} h * 2^(k-1-h) = 2^k - k - 1
for k in range(1, 20):
    assert sum(h * 2 ** (k - 1 - h) for h in range(k)) == 2 ** k - k - 1
print("  verified sum_{h=0}^{k-1} h*2^(k-1-h) = 2^k - k - 1 for k = 1..19")

# ================================================================ Exercise A3 (indexed heap)
print("A3")
PR = {0: 15, 1: 10, 2: 25, 3: 20, 4: 30, 5: 40, 6: 18}
HEAP = [1, 3, 0, 5, 4, 2, 6]


def make(update_pos=True):
    heap = HEAP[:]
    pos = {k: i for i, k in enumerate(heap)}
    pr = dict(PR)
    return heap, pos, pr


def idx_swap(heap, pos, i, j, update_pos):
    heap[i], heap[j] = heap[j], heap[i]
    if update_pos:
        pos[heap[i]] = i
        pos[heap[j]] = j


def idx_decrease(heap, pos, pr, key, p, update_pos=True):
    pr[key] = p
    i = pos[key]
    while i > 0:
        par = (i - 1) // 2
        if lt(pr[heap[i]], pr[heap[par]]):
            idx_swap(heap, pos, i, par, update_pos)
            i = par
        else:
            break


heap, pos, pr = make()
assert all(pr[heap[(i - 1) // 2]] <= pr[heap[i]] for i in range(1, 7))
print("  start: heap", heap, "priorities", [pr[k] for k in heap], "pos", [pos[k] for k in range(7)])
cnt = 0
idx_decrease(heap, pos, pr, 5, 12)
print("  decreaseKey(5, 12): heap", heap, "priorities", [pr[k] for k in heap], "pos", [pos[k] for k in range(7)], "comparisons", cnt)
assert heap == [1, 5, 0, 3, 4, 2, 6] and cnt == 2
cnt = 0
idx_decrease(heap, pos, pr, 3, 5)
print("  decreaseKey(3, 5): heap", heap, "priorities", [pr[k] for k in heap], "pos", [pos[k] for k in range(7)], "comparisons", cnt)
assert heap == [3, 1, 0, 5, 4, 2, 6] and cnt == 2
# the same two operations when swap forgets pos[]
heap, pos, pr = make()
idx_decrease(heap, pos, pr, 5, 12, update_pos=False)
print("  swap without pos update, after decreaseKey(5, 12): pos[3] =", pos[3], ", pos[5] =", pos[5], ", heap", heap)
assert pos[3] == 1 and pos[5] == 3 and heap == [1, 5, 0, 3, 4, 2, 6]
cnt = 0
idx_decrease(heap, pos, pr, 3, 5, update_pos=False)
print("  then decreaseKey(3, 5) starts at position", 1, "holding key", heap[1], "; heap", heap, "priorities", [pr[k] for k in heap],
      "heap order ok:", all(pr[heap[(i - 1) // 2]] <= pr[heap[i]] for i in range(1, 7)))
assert not all(pr[heap[(i - 1) // 2]] <= pr[heap[i]] for i in range(1, 7))
print("  lazy deletion: 7 entries + 2 pushes =", 7 + 2, "entries, of which 2 are stale")

# ================================================================ Exercise A4 (d-ary)
print("A4")


def depth(n, d):
    """depth of the last position n-1 in a d-ary heap = number of levels below the root"""
    i, dep = n - 1, 0
    while i > 0:
        i = (i - 1) // d
        dep += 1
    return dep


n = 10 ** 6
print("  depth of a 10^6-key heap:", {d: depth(n, d) for d in (2, 3, 4, 5, 8, 16, 32, 64)})
assert depth(n, 2) == 19 and depth(n, 4) == 10
for m in (10 ** 6, 10 ** 7, 10 ** 8):
    bounds = {d: (n * d + m) * depth(n, d) for d in range(2, 65)}
    best = min(bounds, key=lambda d: (bounds[d], d))
    print("  m = %.0e decrease-keys: best d = %d with bound %s; d=2 gives %s; d=4 gives %s" % (m, best, format(bounds[best], ","), format(bounds[2], ","), format(bounds[4], ",")))
    assert best == {10 ** 6: 4, 10 ** 7: 10, 10 ** 8: 32}[m]
# the measured workload of L08 section 7 (n = 200,000 keys, m = 1,000,000 decreases)
n2, m2 = 200000, 1000000
b2 = {d: (n2 * d + m2) * depth(n2, d) for d in range(2, 65)}
best2 = min(b2, key=lambda d: (b2[d], d))
print("  n = 200,000, m = 1,000,000: depths", {d: depth(n2, d) for d in (2, 3, 4, 8, 16, 32)}, "best d by the bound:", best2, format(b2[best2], ","))
# which d minimises d*log_d n alone (real-valued): d / ln d is smallest at d = e
import math
print("  d/ln(d) for d = 2,3,4:", [round(d / math.log(d), 4) for d in (2, 3, 4)])
assert abs(2 / math.log(2) - 4 / math.log(4)) < 1e-12 and 3 / math.log(3) < 2 / math.log(2)

# ================================================================ Exercise A5 (binomial)
print("A5")


class Node:
    def __init__(self, p):
        self.p, self.kids = p, []


class BH:
    def __init__(self):
        self.slot = {}
        self.links = 0

    def link(self, a, b):
        self.links += 1
        if b.p < a.p:
            a, b = b, a
        a.kids.append(b)
        return a

    def meld(self, other, trace=None):
        carry = None
        top = max(list(self.slot) + list(other.slot) + [0]) + 2
        for r in range(top + 1):
            ins = [x for x in (self.slot.get(r), other.slot.get(r), carry) if x is not None]
            carry = None
            self.slot.pop(r, None)
            if len(ins) in (1, 3):
                self.slot[r] = ins[0]
                ins = ins[1:]
            if len(ins) == 2:
                carry = self.link(ins[0], ins[1])
            if trace is not None and (len(ins) or carry):
                trace.append((r, "carry out" if carry else "-"))
        other.slot = {}

    def insert(self, p):
        t = BH()
        t.slot[0] = Node(p)
        self.meld(t)

    def shape(self):
        return sorted(self.slot, reverse=True)


def build(n, seed=0):
    import random
    rnd = random.Random(seed)
    h = BH()
    for _ in range(n):
        h.insert(rnd.random())
    return h


x, y = build(27, 1), build(13, 2)
assert x.shape() == [4, 3, 1, 0] and y.shape() == [3, 2, 0]
x.links = y.links = 0
x.meld(y)
print("  27 + 13: trees", x.shape(), "links", x.links)
assert x.shape() == [5, 3] and x.links == 5 == bin(27).count("1") + bin(13).count("1") - bin(40).count("1")
h = BH()
per = []
for i in range(22):
    l0 = h.links
    h.insert(i)
    per.append(h.links - l0)
print("  links per insert for 22 inserts:", per, "total", sum(per), "= 22 - popcount(22) =", 22 - bin(22).count("1"))
assert sum(per) == 22 - 3 and h.shape() == [4, 2, 1]
assert max(per) == 4 and per[15] == 4
for n in range(1, 300):
    h = BH()
    for i in range(n):
        h.insert(i)
    assert h.links == n - bin(n).count("1")
print("  verified links = n - popcount(n) for n = 1..299")
# amortised cost with potential = number of trees: links + 1 + (1 - links) = 2 for every insert
h = BH()
for i in range(200):
    t0, l0 = len(h.slot), h.links
    h.insert(i)
    actual = (h.links - l0) + 1
    assert actual + (len(h.slot) - t0) == 2
print("  verified: actual cost (links + 1) + change in number of trees = 2 for each of 200 inserts")
print("all sheet 4 part A answers reproduced")
