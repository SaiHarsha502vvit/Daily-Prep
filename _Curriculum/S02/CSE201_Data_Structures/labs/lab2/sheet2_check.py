"""Recomputes the numeric answers of Exercise Sheet 2 (B2-ADS). Usage: python sheet2_check.py
Exercise 9 needs a JDK: javac Sheet2Ex9.java && java Sheet2Ex9"""
import math

print("Ex1: m = 500, n = 1250")
n, m = 1250, 500
a = n / m
print("  alpha %.2f  unsuccessful %.3f  successful %.4f  empty buckets %.4f" % (a, a, 1 + a / 2 - a / (2 * n), math.exp(-a)))

print("Ex2: keys x with (31x + 17) mod 1000 == 0")
print("  ", [x for x in range(5000) if (31 * x + 17) % 1000 == 0], " inverse of 31 mod 1000 =", pow(31, -1, 1000))

print("Ex3: table starts with 4 buckets; before inserting the (c+1)-th key, resize if (c+1)/m > 0.75")
def sim(n, grow):
    m, c, moves, steps = 4, 0, 0, []
    for _ in range(n):
        if (c + 1) / m > 0.75:
            moves += c; m = grow(m); steps.append((c, m))
        c += 1
    return moves, steps, m
mv, steps, m = sim(100, lambda m: 2 * m)
print("  doubling: moves", mv, "resizes", steps, "final m", m)
mv, steps, m = sim(100, lambda m: m + 4)
print("  +4 buckets: moves", mv, "resizes", len(steps), "final m", m)

print("Ex4: family ((a x + b) mod 7) mod 3, a in 1..6, b in 0..6")
p, mm = 7, 3
fs = [(a, b) for a in range(1, p) for b in range(p)]
for x, y in [(0, 3), (1, 5), (2, 6)]:
    c = sum(((a * x + b) % p) % mm == ((a * y + b) % p) % mm for a, b in fs)
    print("  pair (%d,%d): %d of %d functions collide = %.4f   (bound 1/m = %.4f)" % (x, y, c, len(fs), c / len(fs), 1 / mm))
worst = max(sum(((a * x + b) % p) % mm == ((a * y + b) % p) % mm for a, b in fs) for x in range(p) for y in range(x + 1, p))
print("  worst pair over all 21 pairs:", worst, "of", len(fs))
fs0 = [(a, b) for a in range(0, p) for b in range(p)]
c0 = sum(((a * 0 + b) % p) % mm == ((a * 3 + b) % p) % mm for a, b in fs0)
print("  with a = 0 allowed (49 functions): pair (0,3) collides for %d of %d = %.4f" % (c0, len(fs0), c0 / len(fs0)))

print("Ex5: m = 8, h(k) = k mod 8, linear probing with tombstones")
M = 8
st = ['.'] * M
def get(k):
    i, n = k % M, 0
    while True:
        n += 1
        if st[i] == '.': return None, n
        if st[i] == k: return i, n
        i = (i + 1) % M
def put(k, careful=True):
    i, n, ft = k % M, 0, None
    while True:
        n += 1
        if st[i] == '.': break
        if st[i] == 'x':
            if ft is None:
                ft = i
                if not careful: break
        elif st[i] == k: return ('updated', i), n
        i = (i + 1) % M
    t = ft if ft is not None else i
    st[t] = k
    return ('stored', t), n
for k in [5, 13, 21, 6, 14]: put(k)
print("  after puts      ", st)
i, n = get(13); st[i] = 'x'
print("  after remove 13 ", st)
print("  get 21:", get(21), " get 14:", get(14), " get 22:", get(22))
snap = list(st)
print("  put 29 (careful):", put(29), st)
st[:] = snap
print("  put 21 (careful):", put(21), st)
st[:] = snap
print("  put 21 (stops at first tombstone):", put(21, careful=False), st)

print("Ex6: m = 16, h1(k) = k mod 16")
def seq(k, h2): return [(k % 16 + i * h2) % 16 for i in range(16)]
s = seq(37, 1 + 2 * (37 % 7)); print("  key 37, step 1 + 2*(k mod 7) = %d:" % (1 + 2 * (37 % 7)), s, "distinct", len(set(s)))
s = seq(36, 36 % 8); print("  key 36, step k mod 8 = %d:" % (36 % 8), s, "distinct", len(set(s)))
for al in (0.5, 0.75, 0.9):
    print("  alpha %.2f: double hashing %.2f  linear probing %.2f" % (al, 1 / (1 - al), 0.5 * (1 + 1 / (1 - al) ** 2)))

print("Ex7: m = 1024, 256 live keys, idealised double hashing")
for t in (0, 256, 512):
    print("  tombstones %3d: (l+t)/m = %.2f  unsuccessful probes %.2f  linear probing %.2f" % (t, (256 + t) / 1024, 1 / (1 - (256 + t) / 1024), 0.5 * (1 + 1 / (1 - (256 + t) / 1024) ** 2)))

print("Ex8: keys A, B, C all with (h1, h2) = (1, 2); two tables of 4 slots")
T1, T2 = [None] * 4, [None] * 4
H = {'A': (1, 2), 'B': (1, 2), 'C': (1, 2)}
def ins(x, maxloop=8):
    for step in range(maxloop):
        y, T1[H[x][0]] = T1[H[x][0]], x
        if y is None: return "placed after %d evictions" % (2 * step)
        x = y
        y, T2[H[x][1]] = T2[H[x][1]], x
        if y is None: return "placed after %d evictions" % (2 * step + 1)
        x = y
    return "gave up after %d evictions; %s is homeless; T1=%s T2=%s" % (2 * maxloop, x, T1, T2)
print("  A:", ins('A')); print("  B:", ins('B')); print("  C:", ins('C'))
beta = 1 - 1 / math.sqrt(7)
print("Ex7(d): linear probing, 4 probes needs beta <= %.4f: live + tombstones <= %d, tombstones <= %d" % (beta, int(beta * 1024), int(beta * 1024) - 256))
