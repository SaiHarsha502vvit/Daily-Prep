import java.lang.reflect.Field;
import java.util.*;

/**
 * Every number in lecture L10 comes from this file.
 * Usage:  java -Xss1m -Xmx2g DemoL10 <trace|bounds|alternate|io|rb|treemap>
 * Java 8 syntax.  Counts operations, never wall-clock time.
 *
 * An (a,b)-tree here holds keys in every node (the B-tree layout): every node except the root has between
 * a and b children (a-1 .. b-1 keys), the root has at least 2 children (at least 1 key) unless the tree is a
 * single leaf, and all leaves lie at the same depth. Requires a >= 2 and b >= 2a-1.
 * "Visits" count nodes read on the way down: one node = one block transfer in the external-memory model.
 */
public class DemoL10 {

    // ================================================================= (a,b)-tree
    static final class T {
        int n; int[] k; T[] c;
        T(int b, boolean leaf) { k = new int[b]; c = leaf ? null : new T[b + 1]; }
    }

    static final class AB {
        final int a, b; T root; long visits, splits, borrows, merges;
        AB(int a, int b) { if (a < 2 || b < 2 * a - 1) throw new IllegalArgumentException("need a >= 2 and b >= 2a-1"); this.a = a; this.b = b; }

        static int lower(T x, int key) { int i = 0; while (i < x.n && x.k[i] < key) i++; return i; }

        boolean contains(int key) {
            T x = root;
            while (x != null) {
                visits++;
                int i = lower(x, key);
                if (i < x.n && x.k[i] == key) return true;
                if (x.c == null) return false;
                x = x.c[i];
            }
            return false;
        }

        // ---- insertion: split on the way back up
        int sMid; T sRight; boolean dup;

        void insert(int key) {
            if (root == null) { root = new T(b, true); }
            dup = false;
            if (ins(root, key)) {
                T r = new T(b, false);
                r.k[0] = sMid; r.c[0] = root; r.c[1] = sRight; r.n = 1;
                root = r;
            }
        }

        private boolean ins(T x, int key) {
            visits++;
            int i = lower(x, key);
            if (i < x.n && x.k[i] == key) { dup = true; return false; }
            if (x.c == null) insertAt(x, i, key, null);
            else {
                if (!ins(x.c[i], key)) return false;
                insertAt(x, i, sMid, sRight);
            }
            if (x.n < b) return false;                       // at most b-1 keys: fine
            int m = (b - 1) / 2;                              // x has b keys: key m goes up, the rest is split
            T right = new T(b, x.c == null);
            right.n = b - 1 - m;
            System.arraycopy(x.k, m + 1, right.k, 0, right.n);
            if (x.c != null) System.arraycopy(x.c, m + 1, right.c, 0, right.n + 1);
            sMid = x.k[m]; sRight = right; x.n = m;
            if (x.c != null) for (int j = m + 1; j <= b; j++) x.c[j] = null;
            splits++;
            return true;
        }

        private void insertAt(T x, int i, int key, T rightChild) {
            System.arraycopy(x.k, i, x.k, i + 1, x.n - i);
            x.k[i] = key;
            if (x.c != null) { System.arraycopy(x.c, i + 1, x.c, i + 2, x.n - i); x.c[i + 1] = rightChild; }
            x.n++;
        }

        // ---- deletion: borrow from a sibling or merge with it
        boolean delete(int key) {
            if (root == null) return false;
            boolean f = del(root, key);
            if (root.n == 0 && root.c != null) root = root.c[0];
            return f;
        }

        private boolean del(T x, int key) {
            visits++;
            int i = lower(x, key);
            boolean here = i < x.n && x.k[i] == key;
            if (x.c == null) { if (!here) return false; removeAt(x, i); return true; }
            boolean f; int j;
            if (here) {                                       // replace by the successor, delete that from the right subtree
                T m = x.c[i + 1]; while (m.c != null) m = m.c[0];
                int s = m.k[0]; x.k[i] = s;
                f = del(x.c[i + 1], s); j = i + 1;
            } else { f = del(x.c[i], key); j = i; }
            if (x.c[j].n < a - 1) fix(x, j);
            return f;
        }

        private void removeAt(T x, int i) { System.arraycopy(x.k, i + 1, x.k, i, x.n - i - 1); x.n--; }

        private void fix(T x, int j) {
            T ch = x.c[j];
            if (j > 0 && x.c[j - 1].n > a - 1) {              // borrow from the left sibling through the parent
                T s = x.c[j - 1];
                System.arraycopy(ch.k, 0, ch.k, 1, ch.n);
                if (ch.c != null) System.arraycopy(ch.c, 0, ch.c, 1, ch.n + 1);
                ch.k[0] = x.k[j - 1];
                if (ch.c != null) { ch.c[0] = s.c[s.n]; s.c[s.n] = null; }
                x.k[j - 1] = s.k[s.n - 1];
                s.n--; ch.n++; borrows++;
            } else if (j < x.n && x.c[j + 1].n > a - 1) {     // borrow from the right sibling
                T s = x.c[j + 1];
                ch.k[ch.n] = x.k[j];
                if (ch.c != null) ch.c[ch.n + 1] = s.c[0];
                x.k[j] = s.k[0];
                System.arraycopy(s.k, 1, s.k, 0, s.n - 1);
                if (s.c != null) { System.arraycopy(s.c, 1, s.c, 0, s.n); s.c[s.n] = null; }
                s.n--; ch.n++; borrows++;
            } else {                                          // merge with a sibling and the separator key
                int l = j > 0 ? j - 1 : j;
                T left = x.c[l], right = x.c[l + 1];
                left.k[left.n] = x.k[l];
                System.arraycopy(right.k, 0, left.k, left.n + 1, right.n);
                if (left.c != null) System.arraycopy(right.c, 0, left.c, left.n + 1, right.n + 1);
                left.n += right.n + 1;
                System.arraycopy(x.k, l + 1, x.k, l, x.n - l - 1);
                System.arraycopy(x.c, l + 2, x.c, l + 1, x.n - l - 1);
                x.c[x.n] = null;
                x.n--; merges++;
            }
        }

        // ---- inspection
        int height() { int h = -1; for (T x = root; x != null; x = x.c == null ? null : x.c[0]) h++; return h; }

        /** Number of keys; throws if an (a,b) invariant is violated. */
        int check() { if (root == null) return 0; if (root.c != null && root.n < 1) throw new IllegalStateException("root"); return chk(root, true, 0, new int[]{-1}); }
        private int chk(T x, boolean isRoot, int depth, int[] leafDepth) {
            if (x.n > b - 1) throw new IllegalStateException("overfull node");
            if (!isRoot && x.n < a - 1) throw new IllegalStateException("underfull node");
            for (int i = 1; i < x.n; i++) if (x.k[i - 1] >= x.k[i]) throw new IllegalStateException("unsorted node");
            if (x.c == null) { if (leafDepth[0] == -1) leafDepth[0] = depth; else if (leafDepth[0] != depth) throw new IllegalStateException("leaves at different depths"); return x.n; }
            int s = x.n;
            for (int i = 0; i <= x.n; i++) s += chk(x.c[i], false, depth + 1, leafDepth);
            return s;
        }

        long[] nodeStats() {                                  // nodes, keys
            long nodes = 0, keys = 0;
            ArrayDeque<T> st = new ArrayDeque<>(); if (root != null) st.push(root);
            while (!st.isEmpty()) { T x = st.pop(); nodes++; keys += x.n; if (x.c != null) for (int i = 0; i <= x.n; i++) st.push(x.c[i]); }
            return new long[]{nodes, keys};
        }

        String show() { return root == null ? "empty" : show(root); }
        private String show(T x) {
            StringBuilder sb = new StringBuilder("[");
            for (int i = 0; i <= x.n; i++) {
                if (x.c != null) { if (i > 0) sb.append(' '); sb.append(show(x.c[i])); }
                if (i < x.n) { if (i > 0 || x.c != null) sb.append(' '); sb.append(x.k[i]); }
            }
            return sb.append("]").toString();
        }
    }

    /** A perfect tree of the given height in which every node is full (b-1 keys); keys are 0, 2, 4, ... */
    static int bulkKey;
    static T bulk(int b, int h) {
        T x = new T(b, h == 0);
        x.n = b - 1;
        for (int i = 0; i < b - 1; i++) {
            if (h > 0) x.c[i] = bulk(b, h - 1);
            x.k[i] = 2 * bulkKey++;
        }
        if (h > 0) x.c[b - 1] = bulk(b, h - 1);
        return x;
    }

    static int[] shuffled(int n, long seed) {
        int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = i;
        Random rnd = new Random(seed);
        for (int i = n - 1; i > 0; i--) { int j = rnd.nextInt(i + 1); int t = a[i]; a[i] = a[j]; a[j] = t; }
        return a;
    }
    static double lg(double x) { return Math.log(x) / Math.log(2); }

    // ================================================================= red-black tree (insertion only, CLRS)
    static final class R { int key; boolean red; R l, r, p; R(int k) { key = k; red = true; } }
    static final class RB {
        R root; long rots, flips;
        void rotL(R x) { R y = x.r; x.r = y.l; if (y.l != null) y.l.p = x; y.p = x.p; if (x.p == null) root = y; else if (x == x.p.l) x.p.l = y; else x.p.r = y; y.l = x; x.p = y; rots++; }
        void rotR(R y) { R x = y.l; y.l = x.r; if (x.r != null) x.r.p = y; x.p = y.p; if (y.p == null) root = x; else if (y == y.p.l) y.p.l = x; else y.p.r = x; x.r = y; y.p = x; rots++; }
        void insert(int key) {
            R z = new R(key), y = null, x = root;
            while (x != null) { y = x; if (key < x.key) x = x.l; else if (key > x.key) x = x.r; else return; }
            z.p = y;
            if (y == null) root = z; else if (key < y.key) y.l = z; else y.r = z;
            while (z.p != null && z.p.red) {
                R g = z.p.p;
                if (z.p == g.l) {
                    R u = g.r;
                    if (u != null && u.red) { z.p.red = false; u.red = false; g.red = true; z = g; flips++; }
                    else { if (z == z.p.r) { z = z.p; rotL(z); } z.p.red = false; z.p.p.red = true; rotR(z.p.p); }
                } else {
                    R u = g.l;
                    if (u != null && u.red) { z.p.red = false; u.red = false; g.red = true; z = g; flips++; }
                    else { if (z == z.p.l) { z = z.p; rotR(z); } z.p.red = false; z.p.p.red = true; rotL(z.p.p); }
                }
            }
            root.red = false;
        }
        int height() { return h(root); }
        static int h(R x) { if (x == null) return -1; int best = 0; ArrayDeque<R> sn = new ArrayDeque<>(); ArrayDeque<Integer> sd = new ArrayDeque<>(); sn.push(x); sd.push(0); while (!sn.isEmpty()) { R y = sn.pop(); int d = sd.pop(); best = Math.max(best, d); if (y.l != null) { sn.push(y.l); sd.push(d + 1); } if (y.r != null) { sn.push(y.r); sd.push(d + 1); } } return best; }
        /** Number of nodes; -1 if a colour rule is broken. Also sets bh to the black height. */
        int bh;
        int checkColours() {
            if (root == null) return 0;
            if (root.red) return -1;
            int[] res = new int[2]; // nodes, black height of the first leaf path
            bh = -1;
            return cc(root, 0, res) ? res[0] : -1;
        }
        private boolean cc(R x, int blacks, int[] res) {
            if (x == null) { if (bh == -1) bh = blacks; return bh == blacks; }
            res[0]++;
            if (x.red && ((x.l != null && x.l.red) || (x.r != null && x.r.red))) return false;
            int nb = blacks + (x.red ? 0 : 1);
            return cc(x.l, nb, res) && cc(x.r, nb, res);
        }
        String show() { return sh(root); }
        static String sh(R x) { return x == null ? "." : (x.l == null && x.r == null) ? x.key + (x.red ? "r" : "b") : "(" + sh(x.l) + " " + x.key + (x.red ? "r" : "b") + " " + sh(x.r) + ")"; }
    }

    /** Merge every red node into its black parent. Returns the 2-3-4 tree as text; sets h234 (levels) and counts node kinds. */
    static int[] kinds = new int[5];     // kinds[k] = number of 2-3-4 nodes with k keys
    static int level234;                 // height in levels of the last collapsed subtree, -2 if the leaves are uneven
    static String collapse(R x) {
        if (x == null) { level234 = 0; return null; }
        if (x.red) throw new IllegalStateException("a red node outside its black parent");
        List<R> keys = new ArrayList<>(); List<R> ext = new ArrayList<>();
        if (x.l != null && x.l.red) { ext.add(x.l.l); keys.add(x.l); ext.add(x.l.r); } else ext.add(x.l);
        keys.add(x);
        if (x.r != null && x.r.red) { ext.add(x.r.l); keys.add(x.r); ext.add(x.r.r); } else ext.add(x.r);
        kinds[keys.size()]++;
        StringBuilder sb = new StringBuilder("[");
        int lv = -1; boolean leaf = true;
        for (int i = 0; i < ext.size(); i++) {
            String s = collapse(ext.get(i));
            if (lv == -1) lv = level234; else if (lv != level234) lv = -2;
            if (s != null) leaf = false;
            if (i > 0) sb.append(' ').append(keys.get(i - 1).key).append(' ');
            sb.append(s == null ? "" : s);
        }
        level234 = lv < 0 ? -2 : lv + 1;
        String out = sb.append("]").toString();
        return leaf ? out.replace("  ", " ").replace("[ ", "[").replace(" ]", "]") : out;
    }

    // ================================================================= commands
    public static void main(String[] args) throws Exception {
        String cmd = args.length > 0 ? args[0] : "";
        switch (cmd) {
            case "trace": trace(); break;
            case "bounds": bounds(); break;
            case "alternate": alternate(); break;
            case "io": io(); break;
            case "rb": rb(); break;
            case "treemap": treemap(); break;
            default: System.out.println("usage: java DemoL10 <trace|bounds|alternate|io|rb|treemap>");
        }
    }

    static void trace() {
        AB t = new AB(2, 4);
        System.out.println("(2,4)-tree: every node has 1..3 keys (2..4 children), the root 1..3 keys");
        int[] ins = {10, 20, 30, 40, 50, 60, 70, 80, 90, 25, 35, 45, 5, 15};
        for (int k : ins) {
            long s0 = t.splits; t.insert(k);
            System.out.println("insert " + k + (t.splits > s0 ? " (" + (t.splits - s0) + " split" + (t.splits - s0 > 1 ? "s" : "") + ")" : "") + ": " + t.show());
        }
        System.out.println("keys " + t.check() + ", height " + t.height() + ", splits " + t.splits);
        int[] del = {10, 25, 5, 15, 20, 30};
        for (int k : del) {
            long b0 = t.borrows, m0 = t.merges; t.delete(k);
            String what = t.borrows > b0 ? " (borrow)" : t.merges > m0 ? " (" + (t.merges - m0) + " merge" + (t.merges - m0 > 1 ? "s" : "") + ")" : "";
            System.out.println("delete " + k + what + ": " + t.show());
            t.check();
        }
        System.out.println("borrows " + t.borrows + ", merges " + t.merges + ", keys " + t.check());
    }

    static void bounds() {
        System.out.println("--- height bounds: h <= log_a((n+1)/2) and h >= log_b(n+1) - 1  (h = edges from root to a leaf) ---");
        System.out.println("   a    b         n   smallest h  largest h   measured h (random)  measured h (ascending)");
        int[][] ab = {{2, 3}, {2, 4}, {4, 8}, {16, 32}};
        for (int[] p : ab) {
            for (int n : new int[]{1000, 1000000}) {
                int a = p[0], b = p[1];
                int hmax = (int) Math.floor(Math.log((n + 1) / 2.0) / Math.log(a) + 1e-12);
                int hmin = (int) Math.ceil(Math.log(n + 1.0) / Math.log(b) - 1 - 1e-12);
                AB r = new AB(a, b), s = new AB(a, b);
                for (int k : shuffled(n, 1)) r.insert(k);
                for (int k = 0; k < n; k++) s.insert(k);
                if (r.check() != n || s.check() != n) System.out.println("INVALID");
                System.out.printf("%4d %4d %9d %11d %10d %20d %22d%n", a, b, n, hmin, hmax, r.height(), s.height());
            }
        }
        System.out.println("--- insertion only: splits against the bound n/(a-1) (each split creates one node; every node but the root holds >= a-1 keys) ---");
        System.out.println("   a    b         n      order        splits   n/(a-1)   keys per node   fill of a node (keys / (b-1))");
        for (int[] p : new int[][]{{2, 3}, {2, 4}, {4, 8}, {16, 32}}) {
            int n = 100000;
            for (int ord = 0; ord < 2; ord++) {
                AB t = new AB(p[0], p[1]);
                if (ord == 0) for (int k : shuffled(n, 2)) t.insert(k); else for (int k = 0; k < n; k++) t.insert(k);
                long[] st = t.nodeStats();
                System.out.printf("%4d %4d %9d %10s %12d %9d %14.2f %14.1f%%%n", p[0], p[1], n, ord == 0 ? "random" : "ascending", t.splits, n / (p[0] - 1), (double) st[1] / st[0], 100.0 * st[1] / st[0] / (p[1] - 1));
            }
        }
        System.out.println("--- n = 100,000 random insertions, then all keys deleted in random order ---");
        for (int[] p : new int[][]{{2, 3}, {2, 4}, {4, 8}}) {
            int n = 100000; AB t = new AB(p[0], p[1]);
            for (int k : shuffled(n, 2)) t.insert(k);
            long s0 = t.splits; t.borrows = 0; t.merges = 0;
            for (int k : shuffled(n, 3)) { t.delete(k); }
            System.out.printf("(%d,%d): insertions %d splits; deletions %d borrows and %d merges, i.e. %.3f restructurings per deletion; tree empty: %b%n",
                    p[0], p[1], s0, t.borrows, t.merges, (double) (t.borrows + t.merges) / n, t.root == null || t.root.n == 0);
        }
    }

    static void alternate() {
        System.out.println("--- a full tree (every node has b-1 keys), then 1,000 times: insert a new key into a leaf, delete it again ---");
        System.out.println("   a    b  height h   keys   restructurings in the first insert (splits)   per operation over 2,000 operations: splits  merges  borrows");
        int[][] ab = {{2, 3}, {2, 4}, {2, 5}, {3, 5}, {3, 6}, {4, 8}};
        for (int[] p : ab) {
            for (int h : new int[]{3, 6}) {
                int a = p[0], b = p[1];
                if (Math.pow(b, h + 1) > 3e6) continue;
                AB t = new AB(a, b);
                bulkKey = 0; t.root = bulk(b, h);
                int keys = t.check();
                t.insert(1);
                long first = t.splits;
                t.delete(1);
                t.splits = 0; t.merges = 0; t.borrows = 0;
                for (int i = 0; i < 1000; i++) { t.insert(1); t.delete(1); }
                if (t.check() != keys) System.out.println("INVALID");
                System.out.printf("%4d %4d %9d %6d %40d %30.2f %7.2f %7.2f%n", a, b, h, keys, first, t.splits / 2000.0, t.merges / 2000.0, t.borrows / 2000.0);
            }
        }
    }

    // the binary-tree baseline: TreeMap's own nodes, read through reflection (JDK 8)
    static double[] treeMapDepth(TreeMap<Integer, Integer> m) throws Exception {
        Field rf = TreeMap.class.getDeclaredField("root"); rf.setAccessible(true);
        Object root = rf.get(m);
        Class<?> ec = Class.forName("java.util.TreeMap$Entry");
        Field lf = ec.getDeclaredField("left"), rg = ec.getDeclaredField("right"), cf = ec.getDeclaredField("color");
        lf.setAccessible(true); rg.setAccessible(true); cf.setAccessible(true);
        ArrayDeque<Object> sn = new ArrayDeque<>(); ArrayDeque<Integer> sd = new ArrayDeque<>();
        sn.push(root); sd.push(0);
        long sum = 0, nodes = 0, reds = 0, redred = 0; int h = 0;
        while (!sn.isEmpty()) {
            Object x = sn.pop(); int d = sd.pop();
            nodes++; sum += d; h = Math.max(h, d);
            boolean black = (Boolean) cf.get(x);
            if (!black) reds++;
            Object l = lf.get(x), r = rg.get(x);
            for (Object ch : new Object[]{l, r}) if (ch != null) {
                if (!black && !((Boolean) cf.get(ch))) redred++;
                sn.push(ch); sd.push(d + 1);
            }
        }
        return new double[]{h, (double) sum / nodes, nodes, reds, redred, (Boolean) cf.get(root) ? 1 : 0};
    }

    static void io() throws Exception {
        int n = 1000000;
        System.out.println("--- node visits per successful search, n = 1,000,000 keys inserted in random order (average over 200,000 random keys) ---");
        TreeMap<Integer, Integer> tm = new TreeMap<>();
        for (int k : shuffled(n, 1)) tm.put(k, k);
        double[] st = treeMapDepth(tm);
        System.out.printf("java.util.TreeMap (red-black tree): height %d, %.2f nodes per search (average depth %.2f + 1)%n", (int) st[0], st[1] + 1, st[1]);
        System.out.println("   a     b   height   nodes per search   nodes in the tree   keys per node   comment");
        Random rnd = new Random(9);
        int[] probes = new int[200000]; for (int i = 0; i < probes.length; i++) probes[i] = rnd.nextInt(n);
        for (int b : new int[]{4, 16, 64, 256, 512}) {
            AB t = new AB(b / 2, b);
            for (int k : shuffled(n, 1)) t.insert(k);
            t.visits = 0; for (int k : probes) t.contains(k);
            long[] ns = t.nodeStats();
            String c = b == 512 ? "b = 512: 511 keys + 512 child numbers of 4 bytes = 4,092 bytes, one 4 KiB block" : "";
            System.out.printf("%4d %5d %7d %18.2f %19d %15.1f   %s%n", b / 2, b, t.height(), (double) t.visits / probes.length, ns[0], (double) ns[1] / ns[0], c);
        }
        AB t = new AB(256, 512);
        for (int k : shuffled(n, 1)) t.insert(k);
        System.out.println("--- a range query of k keys on the (256,512)-tree: nodes visited by an in-order walk of the range ---");
        for (int k : new int[]{10, 1000, 100000}) {
            visitedRange = 0; keysRange = 0; rangeAB(t.root, 400000, 400000 + k - 1);
            System.out.println("range of " + k + " keys: " + keysRange + " reported, " + visitedRange + " nodes visited");
        }
    }
    static long visitedRange, keysRange;
    static void rangeAB(T x, int lo, int hi) {
        visitedRange++;
        for (int i = 0; i <= x.n; i++) {
            if (x.c != null && (i == 0 || x.k[i - 1] < hi) && (i == x.n || x.k[i] > lo)) rangeAB(x.c[i], lo, hi);
            if (i < x.n && x.k[i] >= lo && x.k[i] <= hi) keysRange++;
        }
    }

    static void rb() {
        System.out.println("--- insert 1..7 in ascending order into a red-black tree: shape (b = black, r = red) and the 2-3-4 tree it encodes ---");
        RB t = new RB();
        for (int k = 1; k <= 7; k++) { long r0 = t.rots, f0 = t.flips; t.insert(k); System.out.println("insert " + k + ": " + t.show() + "   rotations " + (t.rots - r0) + ", recolourings " + (t.flips - f0)); }
        Arrays.fill(kinds, 0);
        System.out.println("2-3-4 tree: " + collapse(t.root));
        System.out.println("--- insert 1..15 ascending, then the shape ---");
        t = new RB(); for (int k = 1; k <= 15; k++) t.insert(k);
        System.out.println(t.show());
        Arrays.fill(kinds, 0); System.out.println("2-3-4 tree: " + collapse(t.root));
        System.out.println("--- n keys, three insertion orders: height, black height, 2-3-4 tree height, rotations and recolourings per insertion ---");
        System.out.println("      n   order        height  2lg(n+1)  black h.  2-3-4 levels  nodes with 1/2/3 keys     rotations  recolourings  max rot. in one insertion  colour rules ok");
        for (int n : new int[]{1000, 100000, 1000000}) {
            for (int ord = 0; ord < 3; ord++) {
                RB r = new RB(); long maxRot = 0;
                int[] keys = ord == 0 ? shuffled(n, 1) : ord == 1 ? asc(n) : alt(n);
                for (int k : keys) { long r0 = r.rots; r.insert(k); maxRot = Math.max(maxRot, r.rots - r0); }
                int nodes = r.checkColours();
                Arrays.fill(kinds, 0); collapse(r.root);
                System.out.printf("%7d   %-11s %6d %9.2f %9d %13d  %9d/%d/%d %14d %13d %20d %20s%n", n, ord == 0 ? "random" : ord == 1 ? "ascending" : "alternating", r.height(), 2 * lg(n + 1), r.bh,
                        level234, kinds[1], kinds[2], kinds[3], r.rots, r.flips, maxRot, nodes == n ? "yes" : "NO");
            }
        }
    }
    static int[] asc(int n) { int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = i; return a; }
    static int[] alt(int n) { int[] a = new int[n]; int lo = 0, hi = n - 1; for (int i = 0; i < n; i++) a[i] = (i % 2 == 0) ? lo++ : hi--; return a; }

    static void treemap() throws Exception {
        System.out.println("--- java.util.TreeMap read through reflection (JDK 8 field names root/left/right/color) ---");
        System.out.println("      n   order        height  2lg(n+1)  average depth  red nodes  red-red edges  root black");
        for (int n : new int[]{1000, 100000, 1000000}) {
            for (int ord = 0; ord < 2; ord++) {
                TreeMap<Integer, Integer> m = new TreeMap<>();
                for (int k : (ord == 0 ? shuffled(n, 1) : asc(n))) m.put(k, k);
                double[] st = treeMapDepth(m);
                System.out.printf("%7d   %-11s %6d %9.2f %14.2f %10d %14d %11s%n", n, ord == 0 ? "random" : "ascending", (int) st[0], 2 * lg(n + 1), st[1], (long) st[3], (long) st[4], st[5] == 1 ? "yes" : "no");
            }
        }
    }
}
