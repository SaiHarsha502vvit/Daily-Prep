import java.util.Arrays;
import java.util.Map;
import java.util.Random;
import java.util.TreeMap;

/**
 * Provided class: the test harness behind check_lab5.py. Usage: java -Xss1m Lab5Check <test-name>
 * Prints exactly one line, "OK <detail>" or "FAIL <detail>". Do not edit.
 *
 * Answers are compared with java.util.TreeMap; the tree itself is inspected through Node: after every
 * operation (small trees) or every batch (large trees) the harness checks the search order, every stored
 * height against the true height, the AVL balance condition, the node count, and the height bound
 * h <= 1.4405 lg(n+2) - 1.3277. Rotations are counted through Rot.count.
 */
public class Lab5Check {

    static final class Failure extends RuntimeException {
        Failure(String m) { super(m); }
    }

    static void need(boolean ok, String msg) { if (!ok) throw new Failure(msg); }

    // ------------------------------------------------------------------ structural inspection

    static int trueHeight;          // set by check(): true height of the subtree just inspected

    static int check(Node x, long lo, long hi, int depth) {
        if (x == null) { trueHeight = -1; return 0; }
        need(depth <= 64, "the tree is more than 64 levels deep: it cannot be balanced");
        need(x.key > lo && x.key < hi, "node " + x.key + " violates the search order (it must lie strictly between " + lo + " and " + hi + ")");
        int a = check(x.left, lo, x.key, depth + 1);
        int hl = trueHeight;
        int b = check(x.right, x.key, hi, depth + 1);
        int hr = trueHeight;
        int h = 1 + Math.max(hl, hr);
        need(x.height == h, "node " + x.key + " stores height " + x.height + " but its subtrees give " + h);
        need(Math.abs(hl - hr) <= 1, "node " + x.key + " is out of balance: left height " + hl + ", right height " + hr);
        trueHeight = h;
        return a + b + 1;
    }

    static double bound(int n) { return 1.4405 * Math.log(n + 2) / Math.log(2) - 1.3277; }

    static void structure(AvlMap m, int expectedSize, String where) {
        Node r = m.root();
        long lo = Long.MIN_VALUE, hi = Long.MAX_VALUE;
        int nodes;
        try { nodes = check(r, lo, hi, 0); }
        catch (Failure f) { throw new Failure(where + ": " + f.getMessage()); }
        need(nodes == expectedSize, where + ": the tree holds " + nodes + " nodes but " + expectedSize + " keys were stored");
        need(m.size() == expectedSize, where + ": size() = " + m.size() + ", expected " + expectedSize);
        if (r != null)
            need(r.height <= bound(nodes) + 1e-9, where + ": height " + r.height + " exceeds the AVL bound " + String.format("%.2f", bound(nodes)));
    }

    // ------------------------------------------------------------------ one map checked against TreeMap

    static final class Pair {
        final AvlMap s = new Lab5Student();
        final TreeMap<Integer, Integer> t = new TreeMap<Integer, Integer>();
        long maxPutRot = 0, maxRemoveRot = 0, totalRot = 0;

        void put(int k, int v) {
            boolean had = t.containsKey(k);
            long r0 = Rot.count;
            s.put(k, v);
            long d = Rot.count - r0;
            t.put(k, v);
            maxPutRot = Math.max(maxPutRot, d);
            totalRot += d;
            need(had ? d == 0 : d <= 2, had ? "put of the existing key " + k + " used " + d + " rotations (must be 0)"
                    : "inserting the new key " + k + " used " + d + " single rotations (at most 2: one single or one double rotation)");
        }

        void remove(int k) {
            boolean had = t.containsKey(k);
            long r0 = Rot.count;
            boolean got = s.remove(k);
            maxRemoveRot = Math.max(maxRemoveRot, Rot.count - r0);
            t.remove(k);
            need(got == had, "remove(" + k + ") returned " + got + ", expected " + had);
        }

        void compareQueries(int probe) {
            Integer a = s.get(probe), b = t.get(probe);
            need(b == null ? a == null : (a != null && a.equals(b)), "get(" + probe + ") = " + a + ", expected " + b);
            Integer c = s.ceiling(probe), d = t.ceilingKey(probe);
            need(d == null ? c == null : (c != null && c.equals(d)), "ceiling(" + probe + ") = " + c + ", expected " + d);
            Integer m = s.min(), e = t.isEmpty() ? null : t.firstKey();
            need(e == null ? m == null : (m != null && m.equals(e)), "min() = " + m + ", expected " + e);
        }

        void fullCompare(String where) {
            int[] ks = s.keys();
            need(ks != null && ks.length == t.size(), where + ": keys() has " + (ks == null ? "null" : "" + ks.length) + " entries, expected " + t.size());
            int i = 0;
            for (Map.Entry<Integer, Integer> e : t.entrySet()) {
                need(ks[i] == e.getKey(), where + ": keys()[" + i + "] = " + ks[i] + ", expected " + e.getKey());
                Integer v = s.get(e.getKey());
                need(v != null && v.equals(e.getValue()), where + ": get(" + e.getKey() + ") = " + v + ", expected " + e.getValue());
                i++;
            }
        }
    }

    // ------------------------------------------------------------------ key sequences

    static int[] ascending(int n) { int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = i; return a; }
    static int[] descending(int n) { int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = n - 1 - i; return a; }
    static int[] alternating(int n) { int[] a = new int[n]; int lo = 0, hi = n - 1; for (int i = 0; i < n; i++) a[i] = (i % 2 == 0) ? lo++ : hi--; return a; }
    /** Evens ascending, then odds descending: every second insertion lands in a gap of the existing tree. */
    static int[] pipe(int n) {
        int[] a = new int[n]; int k = 0;
        for (int i = 0; i < n; i += 2) a[k++] = i;
        int top = (n - 1) % 2 == 1 ? n - 1 : n - 2;
        for (int i = top; i >= 1; i -= 2) a[k++] = i;
        return a;
    }
    static int[] permutation(int n, long seed) {
        int[] a = ascending(n); Random r = new Random(seed);
        for (int i = n - 1; i > 0; i--) { int j = r.nextInt(i + 1); int t = a[i]; a[i] = a[j]; a[j] = t; }
        return a;
    }

    // ------------------------------------------------------------------ tests

    static String shapes() {
        int[][] orders = {{3, 2, 1}, {1, 2, 3}, {3, 1, 2}, {1, 3, 2}};
        String[] names = {"left-left", "right-right", "left-right", "right-left"};
        long[] rotsExpected = {1, 1, 2, 2};
        for (int c = 0; c < 4; c++) {
            Pair p = new Pair();
            long r0 = Rot.count;
            for (int k : orders[c]) p.put(k, k * 10);
            Node r = p.s.root();
            need(r != null && r.key == 2 && r.left != null && r.left.key == 1 && r.right != null && r.right.key == 3,
                    names[c] + " case " + Arrays.toString(orders[c]) + ": expected 2 at the root with children 1 and 3");
            need(r.height == 1 && r.left.height == 0 && r.right.height == 0, names[c] + " case: stored heights must be 1, 0, 0");
            need(Rot.count - r0 == rotsExpected[c], names[c] + " case: expected " + rotsExpected[c] + " single rotation(s), got " + (Rot.count - r0));
            structure(p.s, 3, names[c] + " case");
        }
        Pair p = new Pair();
        need(p.s.size() == 0 && p.s.min() == null && p.s.get(5) == null && p.s.ceiling(5) == null && p.s.root() == null && p.s.keys().length == 0,
                "empty map: size 0, min/get/ceiling null, empty keys()");
        need(!p.s.remove(7), "remove from an empty map must return false");
        for (int k : new int[]{50, 30, 70, 20, 40, 60, 80}) p.put(k, k);
        p.put(40, 41);
        need(p.s.get(40) == 41 && p.s.size() == 7, "put of an existing key must replace the value and keep size 7");
        p.compareQueries(45); p.compareQueries(81); p.compareQueries(-5);
        p.remove(50);   // two children
        p.remove(20);   // leaf
        p.remove(999);  // absent
        structure(p.s, 5, "after removals");
        p.fullCompare("small map");
        return "the four rotation cases give the expected roots, heights and rotation counts; empty map, replace, three kinds of removal";
    }

    static String randomSmall() {
        long maxPut = 0;
        for (int seq = 0; seq < 300; seq++) {
            Random r = new Random(1000 + seq);
            Pair p = new Pair();
            int range = 8 + r.nextInt(60);
            String where = "random sequence #" + seq;
            for (int step = 0; step < 150; step++) {
                int k = r.nextInt(range), op = r.nextInt(10);
                if (op < 5) p.put(k, r.nextInt(1000)); else if (op < 8) p.remove(k);
                p.compareQueries(r.nextInt(range + 4) - 2);
                structure(p.s, p.t.size(), where + ", step " + step);
            }
            p.fullCompare(where);
            maxPut = Math.max(maxPut, p.maxPutRot);
        }
        return "300 random sequences of 150 operations (put, remove, get, min, ceiling) checked against TreeMap and structurally after every operation; most rotations in one insertion " + maxPut;
    }

    static String adversarial() {
        String[] names = {"ascending", "descending", "alternating low/high", "organ pipe"};
        int n = 50000;
        int[][] ord = {ascending(n), descending(n), alternating(n), pipe(n)};
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < 4; i++) {
            Pair p = new Pair();
            int[] a = ord[i];
            for (int j = 0; j < a.length; j++) {
                p.put(a[j], a[j] * 2);
                if ((j + 1) % 1000 == 0) structure(p.s, p.t.size(), names[i] + " insertion, after " + (j + 1) + " keys");
            }
            structure(p.s, n, names[i] + " insertion");
            p.fullCompare(names[i] + " insertion");
            sb.append(names[i]).append(": height ").append(p.s.root().height).append(", ").append(p.totalRot).append(" rotations; ");
            // remove everything in the same order, then in the reverse order of a second tree
            for (int j = 0; j < a.length; j++) {
                p.remove(a[j]);
                if ((j + 1) % 1000 == 0) { structure(p.s, p.t.size(), names[i] + " removal, after " + (j + 1) + " keys"); }
            }
            need(p.s.size() == 0 && p.s.root() == null, names[i] + " removal: the map must be empty at the end");
        }
        return "four adversarial orders of 50,000 keys inserted and then removed in the same order, structure checked every 1,000 operations; " + sb.substring(0, sb.length() - 2);
    }

    static String removals() {
        Random r = new Random(7);
        Pair p = new Pair();
        int n = 3000;
        for (int k : permutation(n, 3)) p.put(k, k + 1);
        structure(p.s, n, "after building");
        int[] order = permutation(n, 4);
        for (int i = 0; i < n; i++) {
            p.remove(order[i]);
            if (r.nextInt(3) == 0) p.remove(r.nextInt(n));   // some repeated or absent keys
            p.compareQueries(r.nextInt(n));
            structure(p.s, p.t.size(), "removal #" + i);
        }
        p.fullCompare("after removals");
        // interleaved: grow and shrink around a window
        Pair q = new Pair();
        for (int i = 0; i < 4000; i++) {
            q.put(i, i);
            if (i >= 50) q.remove(i - 50);
            if (i % 40 == 0) structure(q.s, q.t.size(), "sliding window, step " + i);
        }
        structure(q.s, q.t.size(), "sliding window");
        q.fullCompare("sliding window");
        return "3,000 keys removed one by one in random order with the full structure check after each removal (most single rotations in one removal " + p.maxRemoveRot + "), then a sliding window of 50 keys over 4,000 insertions";
    }

    static String perfect() {
        StringBuilder sb = new StringBuilder();
        for (int k = 1; k <= 16; k++) {
            int n = (1 << k) - 1;
            AvlMap m = new Lab5Student();
            long r0 = Rot.count;
            for (int i = 0; i < n; i++) m.put(i, i);
            need(m.root().height == k - 1, "ascending keys 0.." + (n - 1) + ": the tree must be perfect with height " + (k - 1) + ", got height " + m.root().height);
            if (k == 16) sb.append("n = 65,535 ascending keys gave a perfect tree of height 15 with ").append(Rot.count - r0).append(" single rotations");
            structure(m, n, "ascending " + n + " keys");
        }
        Pair p = new Pair();
        for (int i = 0; i < 20000; i++) p.put(i % 1000, i);     // 19,000 replacements: no rotations, no growth
        need(p.t.size() == 1000 && p.s.size() == 1000, "replacing values must not change size");
        return "ascending insertion of 2^k - 1 keys (k = 1..16) gives the perfect tree; " + sb + "; 19,000 replacements without rotation";
    }

    static String large() {
        int n = 1000000;
        AvlMap m = new Lab5Student();
        int[] perm = permutation(n, 11);
        for (int i = 0; i < n; i++) m.put(perm[i], perm[i] * 3);
        structure(m, n, "after 1,000,000 random-order insertions");
        int h = m.root().height;
        int[] ks = m.keys();
        need(ks.length == n, "keys() has " + ks.length + " entries, expected " + n);
        for (int i = 0; i < n; i++) need(ks[i] == i, "keys()[" + i + "] = " + ks[i] + ", expected " + i);
        Random r = new Random(5);
        for (int i = 0; i < 100000; i++) { int k = r.nextInt(n + 10) - 5; Integer v = m.get(k); need(k >= 0 && k < n ? (v != null && v == k * 3) : v == null, "get(" + k + ") = " + v); }
        for (int i = 0; i < n; i += 2) need(m.remove(perm[i]), "remove(" + perm[i] + ") returned false for a stored key");
        structure(m, n / 2, "after removing 500,000 keys");
        int[] ks2 = m.keys();
        need(ks2.length == n / 2, "keys() has " + ks2.length + " entries after removals, expected " + (n / 2));
        for (int i = 1; i < ks2.length; i++) need(ks2[i - 1] < ks2[i], "keys() is not increasing after removals");
        TreeMap<Integer, Integer> t = new TreeMap<Integer, Integer>();
        for (int i = 1; i < n; i += 2) t.put(perm[i], 0);
        for (int i = 0; i < 20000; i++) {
            int k = r.nextInt(n + 4) - 2; Integer c = m.ceiling(k), d = t.ceilingKey(k);
            need(d == null ? c == null : (c != null && c.equals(d)), "ceiling(" + k + ") = " + c + ", expected " + d);
        }
        // ascending 1,000,000 keys: a degenerate tree would be 1,000,000 deep
        AvlMap a = new Lab5Student();
        for (int i = 0; i < n; i++) a.put(i, i);
        structure(a, n, "after 1,000,000 ascending insertions");
        int[] ka = a.keys();
        need(ka.length == n && ka[0] == 0 && ka[n - 1] == n - 1, "keys() of the ascending tree is wrong");
        return "n = 1,000,000: random order height " + h + ", ascending order height " + a.root().height + " (bound " + String.format("%.2f", bound(n)) + "); keys(), get, remove half, ceiling checked";
    }

    static final String[] NAMES = {"shapes", "random_small", "adversarial", "removals", "perfect", "large"};

    public static void main(String[] args) {
        String name = args.length > 0 ? args[0] : "";
        try {
            String detail;
            switch (name) {
                case "shapes": detail = shapes(); break;
                case "random_small": detail = randomSmall(); break;
                case "adversarial": detail = adversarial(); break;
                case "removals": detail = removals(); break;
                case "perfect": detail = perfect(); break;
                case "large": detail = large(); break;
                default: System.out.println("FAIL unknown test " + name); return;
            }
            System.out.println("OK " + detail);
        } catch (Failure f) {
            System.out.println("FAIL " + f.getMessage());
        } catch (UnsupportedOperationException e) {
            System.out.println("FAIL " + e.getMessage());
        } catch (StackOverflowError e) {
            System.out.println("FAIL StackOverflowError: the code recurses too deeply (is the tree balanced?)");
        } catch (OutOfMemoryError e) {
            System.out.println("FAIL OutOfMemoryError");
        } catch (RuntimeException e) {
            StackTraceElement[] st = e.getStackTrace();
            System.out.println("FAIL " + e.getClass().getSimpleName() + ": " + e.getMessage() + (st.length > 0 ? " at " + st[0] : ""));
        }
    }
}
