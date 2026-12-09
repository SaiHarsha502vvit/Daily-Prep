import java.util.*;

/**
 * Every number in lecture L09 comes from this file.
 * Usage:  java -Xss1m -Xmx2g DemoL09 <bst|order|heights|rotcases|avlbound|rotations|mixed>
 * Java 8 syntax.  Counts operations, never wall-clock time.
 * Height convention: the height of a tree is the number of EDGES on its longest downward path;
 * the empty tree has height -1 and a single node has height 0.
 * A "comparison" is one three-way comparison of the search key with a node's key.
 */
public class DemoL09 {
    static long cmps;   // three-way key comparisons
    static long rots;   // single rotations (a double rotation counts as two)
    static long steps;  // rebalancing steps (a single OR a double rotation counts as one)

    // ================================================================= plain binary search tree
    static final class B { int key; B l, r; B(int k) { key = k; } }

    static B bInsert(B root, int k) {                       // iterative: sorted input makes the tree n deep
        if (root == null) return new B(k);
        B x = root;
        while (true) {
            cmps++;
            if (k < x.key) { if (x.l == null) { x.l = new B(k); break; } x = x.l; }
            else if (k > x.key) { if (x.r == null) { x.r = new B(k); break; } x = x.r; }
            else break;
        }
        return root;
    }

    static boolean bSearch(B x, int k) {
        while (x != null) { cmps++; if (k < x.key) x = x.l; else if (k > x.key) x = x.r; else return true; }
        return false;
    }

    /** Delete with the three cases of the lecture (small trees only: recursive). */
    static B bDelete(B x, int k, String[] how) {
        if (x == null) return null;
        cmps++;
        if (k < x.key) x.l = bDelete(x.l, k, how);
        else if (k > x.key) x.r = bDelete(x.r, k, how);
        else {
            if (x.l == null && x.r == null) { how[0] = "leaf: unlink it"; return null; }
            if (x.l == null) { how[0] = "one child: the child takes its place"; return x.r; }
            if (x.r == null) { how[0] = "one child: the child takes its place"; return x.l; }
            B m = x.r; while (m.l != null) m = m.l;
            how[0] = "two children: copy the successor " + m.key + " here, then delete it from the right subtree";
            x.key = m.key;
            x.r = bDelete(x.r, m.key, new String[1]);
        }
        return x;
    }

    static String shape(B x) { return x == null ? "." : (x.l == null && x.r == null) ? "" + x.key : "(" + shape(x.l) + " " + x.key + " " + shape(x.r) + ")"; }

    static void inorder(B x, List<Integer> out) { if (x == null) return; inorder(x.l, out); out.add(x.key); inorder(x.r, out); }

    /** Height in edges and sum of node depths, without recursion. */
    static long[] bStats(B root) {
        if (root == null) return new long[]{-1, 0, 0};
        ArrayDeque<B> sn = new ArrayDeque<>(); ArrayDeque<Integer> sd = new ArrayDeque<>();
        sn.push(root); sd.push(0);
        long h = 0, sum = 0, n = 0;
        while (!sn.isEmpty()) {
            B x = sn.pop(); int d = sd.pop();
            n++; sum += d; if (d > h) h = d;
            if (x.l != null) { sn.push(x.l); sd.push(d + 1); }
            if (x.r != null) { sn.push(x.r); sd.push(d + 1); }
        }
        return new long[]{h, sum, n};
    }

    static B build(int[] keys) { B r = null; for (int k : keys) r = bInsert(r, k); return r; }

    static int[] shuffled(int n, long seed) {
        int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = i;
        Random rnd = new Random(seed);
        for (int i = n - 1; i > 0; i--) { int j = rnd.nextInt(i + 1); int t = a[i]; a[i] = a[j]; a[j] = t; }
        return a;
    }
    static int[] sortedKeys(int n) { int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = i; return a; }
    static int[] reverseKeys(int n) { int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = n - 1 - i; return a; }
    static int[] alternating(int n) { int[] a = new int[n]; int lo = 0, hi = n - 1; for (int i = 0; i < n; i++) a[i] = (i % 2 == 0) ? lo++ : hi--; return a; }

    // ================================================================= AVL tree
    static final class A { int key, h; A l, r; A(int k) { key = k; } }

    static int hh(A x) { return x == null ? -1 : x.h; }
    static void upd(A x) { x.h = 1 + Math.max(hh(x.l), hh(x.r)); }
    static A rotR(A y) { A x = y.l; y.l = x.r; x.r = y; upd(y); upd(x); rots++; return x; }
    static A rotL(A x) { A y = x.r; x.r = y.l; y.l = x; upd(x); upd(y); rots++; return y; }

    /** Restore the AVL invariant at x, assuming both subtrees are AVL trees and differ in height by at most 2. */
    static A reb(A x) {
        upd(x);
        int b = hh(x.l) - hh(x.r);
        if (b > 1) {
            if (hh(x.l.l) < hh(x.l.r)) x.l = rotL(x.l);   // left-right case: first straighten the left child
            steps++;
            return rotR(x);
        }
        if (b < -1) {
            if (hh(x.r.r) < hh(x.r.l)) x.r = rotR(x.r);   // right-left case
            steps++;
            return rotL(x);
        }
        return x;
    }

    static A aIns(A x, int k) {
        if (x == null) return new A(k);
        cmps++;
        if (k < x.key) x.l = aIns(x.l, k); else if (k > x.key) x.r = aIns(x.r, k); else return x;
        return reb(x);
    }
    static A aDelMin(A x) { if (x.l == null) return x.r; x.l = aDelMin(x.l); return reb(x); }
    static A aDel(A x, int k) {
        if (x == null) return null;
        cmps++;
        if (k < x.key) x.l = aDel(x.l, k);
        else if (k > x.key) x.r = aDel(x.r, k);
        else {
            if (x.l == null) return x.r;
            if (x.r == null) return x.l;
            A m = x.r; while (m.l != null) m = m.l;
            x.key = m.key; x.r = aDelMin(x.r);
        }
        return reb(x);
    }
    static boolean aSearch(A x, int k) { while (x != null) { cmps++; if (k < x.key) x = x.l; else if (k > x.key) x = x.r; else return true; } return false; }

    /** Returns the size of the subtree, or -1 on violation of order, stored height or balance. */
    static int aCheck(A x, long lo, long hi) {
        if (x == null) return 0;
        if (x.key <= lo || x.key >= hi) return -1;
        int a = aCheck(x.l, lo, x.key), b = aCheck(x.r, x.key, hi);
        if (a < 0 || b < 0) return -1;
        if (x.h != 1 + Math.max(hh(x.l), hh(x.r))) return -1;
        if (Math.abs(hh(x.l) - hh(x.r)) > 1) return -1;
        return a + b + 1;
    }
    static String ashape(A x) { return x == null ? "." : (x.l == null && x.r == null) ? "" + x.key : "(" + ashape(x.l) + " " + x.key + " " + ashape(x.r) + ")"; }

    /** The smallest AVL tree of height h (a Fibonacci tree); keys are handed out in order. */
    static int nextKey;
    static A fib(int h) {
        if (h < 0) return null;
        A x = new A(0);
        x.l = fib(h - 1);
        x.key = nextKey++;
        x.r = fib(h - 2);
        upd(x);
        return x;
    }

    static double bound(long n) { return 1.4405 * Math.log(n + 2) / Math.log(2) - 1.3277; }
    static double lg(double x) { return Math.log(x) / Math.log(2); }

    // ================================================================= commands
    public static void main(String[] args) {
        String cmd = args.length > 0 ? args[0] : "";
        switch (cmd) {
            case "bst": bst(); break;
            case "order": order(); break;
            case "heights": heights(); break;
            case "rotcases": rotcases(); break;
            case "avlbound": avlbound(); break;
            case "rotations": rotations(); break;
            case "mixed": mixed(); break;
            default: System.out.println("usage: java DemoL09 <bst|order|heights|rotcases|avlbound|rotations|mixed>");
        }
    }

    static void bst() {
        B r = build(new int[]{50, 30, 70, 20, 40, 60, 80, 35, 45, 65});
        System.out.println("BST after inserting 50 30 70 20 40 60 80 35 45 65: " + shape(r));
        List<Integer> in = new ArrayList<>(); inorder(r, in);
        System.out.println("in-order: " + in);
        cmps = 0; boolean f = bSearch(r, 45);
        System.out.println("search 45: " + f + ", " + cmps + " comparisons (path 50, 30, 40, 45)");
        cmps = 0; f = bSearch(r, 66);
        System.out.println("search 66: " + f + ", " + cmps + " comparisons (path 50, 70, 60, 65, then null)");
        for (int k : new int[]{20, 60, 50}) {
            String[] how = new String[1]; cmps = 0;
            r = bDelete(r, k, how);
            in.clear(); inorder(r, in);
            System.out.println("delete " + k + " (" + how[0] + "): " + cmps + " comparisons, in-order " + in);
            System.out.println("   shape " + shape(r));
        }
    }

    static void order() {
        int n = 100000;
        int[] keys = shuffled(n, 1);
        B root = build(keys);
        // hash table: a successor query has to look at every key, because hashing scatters the order
        HashSet<Integer> hs = new HashSet<>(); for (int k : keys) hs.add(k);
        int q = 50000; long scanned = 0; int best = Integer.MAX_VALUE;
        for (int k : hs) { scanned++; if (k > q && k < best) best = k; }
        System.out.println("n=" + n + " random keys. successor of " + q + " in a HashSet: scanned " + scanned + " keys, answer " + best);
        // BST: successor by walking down
        cmps = 0; B x = root; int succ = -1;
        while (x != null) { cmps++; if (x.key > q) { succ = x.key; x = x.l; } else x = x.r; }
        System.out.println("successor of " + q + " in the BST: " + cmps + " comparisons, answer " + succ);
        // min
        int d = 0; x = root; while (x.l != null) { x = x.l; d++; }
        System.out.println("minimum in the BST: " + (d + 1) + " nodes visited, answer " + x.key + "; in a HashSet: " + n + " keys scanned");
        // range query
        long[] st = bStats(root);
        System.out.println("height of this BST: " + st[0]);
        for (int k : new int[]{10, 100, 1000, 10000}) {
            visited = 0; found = 0; range(root, 40000, 40000 + k - 1);
            System.out.println("range of " + k + " keys [40000, " + (40000 + k - 1) + "]: reported " + found + ", visited " + visited + " nodes (k + 2*(h+1) = " + (k + 2 * (st[0] + 1)) + ")");
        }
    }
    static long visited, found;
    static void range(B x, int lo, int hi) {
        if (x == null) return;
        visited++;
        if (lo < x.key) range(x.l, lo, hi);
        if (lo <= x.key && x.key <= hi) found++;
        if (x.key < hi) range(x.r, lo, hi);
    }

    static void heights() {
        System.out.println("--- insertion order decides the shape (n = 2,000) ---");
        int n = 2000;
        String[] names = {"sorted", "reverse sorted", "alternating low/high", "random (seed 1)"};
        int[][] orders = {sortedKeys(n), reverseKeys(n), alternating(n), shuffled(n, 1)};
        for (int i = 0; i < 4; i++) {
            cmps = 0; B r = build(orders[i]); long[] st = bStats(r);
            System.out.printf("%-22s height %5d, average depth %8.2f, %9d comparisons for the %d insertions%n", names[i], st[0], (double) st[1] / st[2], cmps, n);
        }
        System.out.println("n(n-1)/2 for n = 2,000: " + (long) n * (n - 1) / 2);
        System.out.println("--- sorted insertion: total comparisons against n(n-1)/2 ---");
        for (int m : new int[]{1000, 5000, 20000}) {
            cmps = 0; B r = build(sortedKeys(m)); long[] st = bStats(r);
            System.out.println("n=" + m + ": height " + st[0] + ", comparisons " + cmps + ", n(n-1)/2 = " + (long) m * (m - 1) / 2);
        }
        System.out.println("--- random insertion order: 20 trees per size (seeds 1..20) ---");
        System.out.println("      n   mean height  min..max   mean depth   2 ln n   2 ln n+2g-4   exact formula   log2 n");
        for (int m : new int[]{1000, 10000, 100000, 1000000}) {
            double hs = 0, ds = 0; long hmin = Long.MAX_VALUE, hmax = 0;
            for (int s = 1; s <= 20; s++) {
                B r = build(shuffled(m, s)); long[] st = bStats(r);
                hs += st[0]; ds += (double) st[1] / st[2]; hmin = Math.min(hmin, st[0]); hmax = Math.max(hmax, st[0]);
            }
            double hn = 0; for (int k = 1; k <= m; k++) hn += 1.0 / k;
            double exact = (2.0 * (m + 1) * hn - 4.0 * m) / m;   // average depth of a node, exact for random permutations
            System.out.printf("%8d   %9.2f   %3d..%3d    %9.3f   %6.3f   %11.3f   %13.3f   %6.2f%n", m, hs / 20, hmin, hmax, ds / 20, 2 * Math.log(m), 2 * Math.log(m) + 2 * 0.5772156649 - 4, exact, lg(m));
        }
    }

    static void rotcases() {
        int[][] cases = {{3, 2, 1}, {1, 2, 3}, {3, 1, 2}, {1, 3, 2}, {50, 30, 70, 20, 40, 10}, {50, 30, 70, 20, 40, 45}};
        String[] names = {"left-left", "right-right", "left-right", "right-left", "left-left deeper", "left-right deeper"};
        for (int c = 0; c < cases.length; c++) {
            A r = null; rots = 0; steps = 0;
            StringBuilder sb = new StringBuilder();
            for (int k : cases[c]) {
                long before = rots;
                A plain = r;
                r = aIns(r, k);
                if (rots > before) sb.append("   after inserting ").append(k).append(": ").append(rots - before).append(" rotation(s), tree ").append(ashape(r)).append("\n");
            }
            System.out.println(names[c] + ": insert " + Arrays.toString(cases[c]) + " -> " + ashape(r) + ", " + rots + " single rotation(s), " + steps + " rebalancing step(s)");
            System.out.print(sb);
        }
    }

    static long fibNum(int k) { long a = 0, b = 1; for (int i = 0; i < k; i++) { long t = a + b; a = b; b = t; } return a; }

    static void avlbound() {
        System.out.println("--- N(h) = fewest nodes in an AVL tree of height h:  N(h) = N(h-1) + N(h-2) + 1,  N(-1) = 0, N(0) = 1 ---");
        long[] N = new long[61]; N[0] = 1;
        long prev = 0; // N(-1)
        long a = prev, b = N[0];
        for (int h = 1; h <= 60; h++) { N[h] = N[h - 1] + (h >= 2 ? N[h - 2] : 0) + 1; }
        boolean allEq = true;
        for (int h = 0; h <= 60; h++) if (N[h] != fibNum(h + 3) - 1) allEq = false;
        System.out.println("N(h) == F(h+3) - 1 for every h in 0..60: " + allEq + "   (F(1) = F(2) = 1)");
        System.out.println("  h   N(h)   perfect tree 2^(h+1)-1   built Fibonacci tree: nodes, height, AVL-valid");
        for (int h = 0; h <= 12; h++) {
            nextKey = 0; A t = fib(h); int sz = aCheck(t, -1, Long.MAX_VALUE);
            System.out.printf("%3d %6d %12d %22d %7d %9s%n", h, N[h], (1L << (h + 1)) - 1, sz, t.h, sz == N[h] ? "yes" : "NO");
        }
        System.out.println("--- height of real AVL trees against the bound  h <= 1.4405 lg(n+2) - 1.3277 ---");
        System.out.println("      n     lg(n+1)-1   sorted   reverse  alternating  random  bound   largest h any AVL tree with n nodes can have");
        for (int n : new int[]{1000, 10000, 100000, 1000000}) {
            int worst = 0; while (N[worst + 1] <= n) worst++;
            int[] hsel = new int[4];
            int[][] ords = {sortedKeys(n), reverseKeys(n), alternating(n), shuffled(n, 1)};
            for (int i = 0; i < 4; i++) { A r = null; for (int k : ords[i]) r = aIns(r, k); hsel[i] = r.h; if (aCheck(r, -1, Long.MAX_VALUE) != n) System.out.println("INVALID TREE"); }
            System.out.printf("%8d   %8.2f   %7d %8d %10d %9d  %6.2f   %d%n", n, lg(n + 1) - 1, hsel[0], hsel[1], hsel[2], hsel[3], bound(n), worst);
        }
        // the bound holds for every n up to 200,000 on sorted insertion (heights recorded after every insertion)
        double maxSlack = 1e9; int tight = 0; boolean ok = true; A r = null;
        for (int n = 1; n <= 200000; n++) { r = aIns(r, n); double s = bound(n) - r.h; if (s < 0) ok = false; if (s < maxSlack) { maxSlack = s; tight = n; } }
        System.out.printf("sorted insertion, every n = 1..200000: bound respected = %b, smallest slack %.4f at n = %d%n", ok, maxSlack, tight);
        // the bound against the Fibonacci trees themselves (the worst case)
        double minSlack = 1e9; int hh0 = -1;
        for (int h = 0; h <= 40; h++) { double s = bound(N[h]) - h; if (s < minSlack) { minSlack = s; hh0 = h; } }
        System.out.printf("Fibonacci trees h = 0..40: smallest slack of the bound %.4f at h = %d (n = %d)%n", minSlack, hh0, N[hh0]);
        double phi = (1 + Math.sqrt(5)) / 2;
        System.out.printf("1 / lg(phi) = %.4f, log_phi(sqrt 5) = %.4f%n", 1 / lg(phi), Math.log(Math.sqrt(5)) / Math.log(phi));
        System.out.println("elementary bound h <= log_phi(n+1) - 1 = 1.4404 lg(n+1) - 1 checked on Fibonacci trees h = 0..40: "
                + chkElementary(N));
    }
    static boolean chkElementary(long[] N) {
        double phi = (1 + Math.sqrt(5)) / 2;
        for (int h = 0; h <= 40; h++) if (h > Math.log(N[h] + 1) / Math.log(phi) - 1 + 1e-9) return false;
        return true;
    }

    static void rotations() {
        System.out.println("--- insertions: rebalancing steps and single rotations (n = 100,000) ---");
        String[] names = {"sorted", "reverse sorted", "alternating", "random"};
        int n = 100000;
        int[][] ords = {sortedKeys(n), reverseKeys(n), alternating(n), shuffled(n, 1)};
        for (int i = 0; i < 4; i++) {
            A r = null; rots = 0; steps = 0; long maxSteps = 0, maxRots = 0;
            for (int k : ords[i]) { long s0 = steps, r0 = rots; r = aIns(r, k); maxSteps = Math.max(maxSteps, steps - s0); maxRots = Math.max(maxRots, rots - r0); }
            System.out.printf("%-15s %7d steps (%.3f per insertion), %7d single rotations, most steps in one insertion %d, most single rotations %d%n",
                    names[i], steps, (double) steps / n, rots, maxSteps, maxRots);
        }
        System.out.println("--- deletions of all keys in random order from the random-order tree (n = 100,000) ---");
        A r = null; for (int k : shuffled(n, 1)) r = aIns(r, k);
        rots = 0; steps = 0; long maxSteps = 0;
        for (int k : shuffled(n, 2)) { long s0 = steps; r = aDel(r, k); maxSteps = Math.max(maxSteps, steps - s0); }
        System.out.printf("%d steps (%.3f per deletion), %d single rotations, most steps in one deletion %d, tree empty: %b%n", steps, (double) steps / n, rots, maxSteps, r == null);
        System.out.println("--- worst single deletion from the smallest AVL tree of height h (Fibonacci tree): try every key ---");
        System.out.println("  h   nodes   most steps   most single rotations   the key that causes it (in-order rank, 0-based)");
        for (int h = 2; h <= 17; h++) {
            nextKey = 0; A t0 = fib(h); int n0 = aCheck(t0, -1, Long.MAX_VALUE);
            long best = -1, bestRots = 0; int bestKey = -1;
            for (int k = 0; k < n0; k++) {
                nextKey = 0; A t = fib(h); steps = 0; rots = 0;
                A t2 = aDel(t, k);
                if (aCheck(t2, -1, Long.MAX_VALUE) != n0 - 1) System.out.println("INVALID after delete");
                if (steps > best || (steps == best && rots > bestRots)) { best = steps; bestRots = rots; bestKey = k; }
            }
            System.out.printf("%3d %7d %10d %22d %24d%n", h, n0, best, bestRots, bestKey);
        }
    }

    static void mixed() {
        System.out.println("--- search cost: average comparisons for a successful search, n = 100,000 ---");
        int n = 100000;
        for (int variant = 0; variant < 3; variant++) {
            int[] ins = variant == 0 ? shuffled(n, 1) : variant == 1 ? sortedKeys(n) : alternating(n);
            String name = variant == 0 ? "random order" : variant == 1 ? "sorted order" : "alternating order";
            A a = null; for (int k : ins) a = aIns(a, k);
            cmps = 0; for (int k = 0; k < n; k++) aSearch(a, k);
            System.out.printf("AVL tree built from %-18s: %.3f comparisons per search, height %d%n", name, (double) cmps / n, a.h);
        }
        B b = build(shuffled(n, 1)); cmps = 0; for (int k = 0; k < n; k++) bSearch(b, k);
        long[] st = bStats(b);
        System.out.printf("plain BST built from random order    : %.3f comparisons per search, height %d%n", (double) cmps / n, st[0]);
        System.out.printf("binary search in a sorted array of %d (ceil lg(n+1)) : %d comparisons at most%n", n, (int) Math.ceil(lg(n + 1)));
    }
}
