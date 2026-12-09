import java.util.*;

/**
 * Reproduces every computed answer of Exercise Sheet 4 Part B (L09) and Exercise Sheet 5 Part A (L10), B2-ADS.
 * Usage:  javac DemoL09.java DemoL10.java Sheet45Check.java && java Sheet45Check
 */
public class Sheet45Check {
    static int[][] perms(int n) {
        List<int[]> out = new ArrayList<>();
        permute(new int[n], new boolean[n], 0, out);
        return out.toArray(new int[0][]);
    }
    static void permute(int[] cur, boolean[] used, int d, List<int[]> out) {
        if (d == cur.length) { out.add(cur.clone()); return; }
        for (int i = 0; i < cur.length; i++) if (!used[i]) { used[i] = true; cur[d] = i + 1; permute(cur, used, d + 1, out); used[i] = false; }
    }

    public static void main(String[] args) {
        System.out.println("=== Sheet 4, B1: BST by hand");
        int[] seq = {41, 20, 65, 11, 29, 50, 91, 32, 72, 99};
        DemoL09.B r = DemoL09.build(seq);
        System.out.println("shape " + DemoL09.shape(r) + ", height " + DemoL09.bStats(r)[0]);
        DemoL09.cmps = 0; DemoL09.bSearch(r, 72); System.out.println("search 72: " + DemoL09.cmps + " comparisons");
        DemoL09.cmps = 0; DemoL09.bSearch(r, 33); System.out.println("search 33: " + DemoL09.cmps + " comparisons");
        for (int k : new int[]{20, 41}) {
            String[] how = new String[1]; DemoL09.cmps = 0;
            r = DemoL09.bDelete(r, k, how);
            System.out.println("delete " + k + ": " + how[0] + "; " + DemoL09.cmps + " comparisons; " + DemoL09.shape(r) + ", height " + DemoL09.bStats(r)[0]);
        }

        System.out.println("=== Sheet 4, B2: all 24 insertion orders of 1..4");
        Map<String, Integer> shapes = new TreeMap<>(); int[] hc = new int[5]; double hsum = 0;
        for (int[] p : perms(4)) { DemoL09.B t = DemoL09.build(p); long h = DemoL09.bStats(t)[0]; hc[(int) h]++; hsum += h; shapes.merge(DemoL09.shape(t), 1, Integer::sum); }
        System.out.println("orders by height: h=2: " + hc[2] + ", h=3: " + hc[3] + "; mean height " + hsum / 24 + "; distinct shapes " + shapes.size());
        for (Map.Entry<String, Integer> e : shapes.entrySet()) System.out.println("   " + e.getValue() + " x " + e.getKey());

        for (int m = 3; m <= 5; m++) {
            long tot = 0, cnt = 0; for (int[] p : perms(m)) { tot += DemoL09.bStats(DemoL09.build(p))[1]; cnt++; }
            double hm = 0; for (int k = 1; k <= m; k++) hm += 1.0 / k;
            System.out.printf("n=%d: mean total depth over all %d orders %.4f, formula 2(n+1)H_n - 4n = %.4f%n", m, cnt, (double) tot / cnt, 2.0 * (m + 1) * hm - 4.0 * m);
        }
        System.out.println("=== Sheet 4, B3: AVL insertion trace");
        int[] aseq = {10, 20, 30, 40, 50, 25, 5, 4, 3};
        DemoL09.A a = null; DemoL09.rots = 0; DemoL09.steps = 0;
        for (int k : aseq) {
            long r0 = DemoL09.rots, s0 = DemoL09.steps; a = DemoL09.aIns(a, k);
            System.out.println("insert " + k + ": " + (DemoL09.steps - s0) + " step(s), " + (DemoL09.rots - r0) + " single rotation(s): " + DemoL09.ashape(a));
        }
        System.out.println("total steps " + DemoL09.steps + ", single rotations " + DemoL09.rots + ", height " + a.h);

        System.out.println("=== Sheet 4, B4: deletion from the Fibonacci tree of height 4");
        DemoL09.nextKey = 0; DemoL09.A f = DemoL09.fib(4);
        System.out.println("T(4): " + DemoL09.ashape(f) + ", height " + f.h);
        DemoL09.steps = 0; DemoL09.rots = 0;
        f = DemoL09.aDel(f, 10);
        System.out.println("delete 10: " + DemoL09.steps + " step(s), " + DemoL09.rots + " rotation(s): " + DemoL09.ashape(f) + ", height " + f.h);
        DemoL09.nextKey = 0; DemoL09.A g = DemoL09.fib(4); DemoL09.steps = 0;
        int most = 0; for (int k = 0; k < 12; k++) { DemoL09.nextKey = 0; DemoL09.A t = DemoL09.fib(4); DemoL09.steps = 0; DemoL09.aDel(t, k); most = Math.max(most, (int) DemoL09.steps); }
        System.out.println("most steps for any single deletion from T(4): " + most);

        System.out.println("=== Sheet 4, B5: numbers");
        double phi = (1 + Math.sqrt(5)) / 2; long[] N = new long[41]; N[0] = 1; N[1] = 2; boolean ok = true;
        for (int h = 2; h <= 40; h++) N[h] = N[h - 1] + N[h - 2] + 1;
        for (int h = 0; h <= 40; h++) if (N[h] < Math.pow(phi, h + 1) - 1 - 1e-6) ok = false;
        System.out.println("N(h) >= phi^(h+1) - 1 for h = 0..40: " + ok + "; N(0)=" + N[0] + ", N(1)=" + N[1] + ", phi-1=" + (phi - 1) + ", phi^2-1=" + (phi * phi - 1));
        for (int n : new int[]{1000, 1000000}) {
            int hm = 0; while (N[hm + 1] <= n) hm++;
            System.out.printf("n=%d: log_phi(n+1) - 1 = %.3f, largest possible height %d, perfect-tree lower bound lg(n+1)-1 = %.3f%n", n, Math.log(n + 1.0) / Math.log(phi) - 1, hm, DemoL09.lg(n + 1.0) - 1);
        }
        int worstSteps = 0; boolean allValid = true; long count = 0;
        for (int[] p : perms(8)) {
            DemoL09.A t = null;
            for (int k : p) { long s0 = DemoL09.steps; t = DemoL09.aIns(t, k); worstSteps = Math.max(worstSteps, (int) (DemoL09.steps - s0)); }
            if (DemoL09.aCheck(t, -1, Long.MAX_VALUE) != 8) allValid = false;
            count++;
        }
        System.out.println("all " + count + " insertion orders of 1..8: most steps in one insertion " + worstSteps + ", every tree a valid AVL tree: " + allValid);

        System.out.println("=== Sheet 5, A1: height ranges");
        int[][] cases = {{2, 4, 1000}, {256, 512, 1000000000}, {2, 3, 26}};
        for (int[] c : cases) {
            int hmax = (int) Math.floor(Math.log((c[2] + 1) / 2.0) / Math.log(c[0]) + 1e-12);
            int hmin = (int) Math.ceil(Math.log(c[2] + 1.0) / Math.log(c[1]) - 1 - 1e-12);
            System.out.println("(" + c[0] + "," + c[1] + ") n=" + c[2] + ": h between " + hmin + " and " + hmax);
        }
        System.out.println("4 KiB block: keys " + 511 + " * 4 + children " + 512 + " * 4 = " + (511 * 4 + 512 * 4) + " bytes");

        System.out.println("=== Sheet 5, A2: (2,4)-tree trace");
        DemoL10.AB t = new DemoL10.AB(2, 4);
        for (int k : new int[]{5, 3, 8, 1, 4, 7, 9, 2, 6, 10}) { long s0 = t.splits; t.insert(k); System.out.println("insert " + k + (t.splits > s0 ? " (split)" : "") + ": " + t.show()); }
        for (int k : new int[]{8, 1, 3, 2}) { long b0 = t.borrows, m0 = t.merges; t.delete(k); System.out.println("delete " + k + (t.borrows > b0 ? " (borrow)" : t.merges > m0 ? " (merge)" : "") + ": " + t.show()); t.check(); }

        System.out.println("=== Sheet 5, A3: red-black <-> 2-3-4");
        DemoL10.RB rb = new DemoL10.RB(); for (int k = 1; k <= 10; k++) rb.insert(k);
        System.out.println("insert 1..10: " + rb.show());
        Arrays.fill(DemoL10.kinds, 0); System.out.println("2-3-4: " + DemoL10.collapse(rb.root) + ", levels " + DemoL10.level234 + ", rotations " + rb.rots + ", recolourings " + rb.flips);
        // the 2-3-4 tree [[10] 20 [30 40] 50 [60 70 80]] has two encodings, one for each way to encode the 3-node [30 40]
        String[] encs = {"((10b 20b ((30b 40r .) 50b (60r 70b 80r))))", ""};
        DemoL10.R n20 = node(20, false), n10 = node(10, false), n50 = node(50, false), n60 = node(60, true), n70 = node(70, false), n80 = node(80, true);
        n70.l = n60; n70.r = n80; n50.r = n70; n20.l = n10; n20.r = n50;
        for (int variant = 0; variant < 2; variant++) {
            DemoL10.R k30 = node(30, false), k40 = node(40, true);
            DemoL10.R top;
            if (variant == 0) { k30.r = k40; top = k30; } else { DemoL10.R t40 = node(40, false), t30 = node(30, true); t40.l = t30; top = t40; }
            n50.l = top;
            Arrays.fill(DemoL10.kinds, 0);
            System.out.println("encoding " + variant + ": " + DemoL10.RB.sh(n20) + " -> " + DemoL10.collapse(n20));
        }

        System.out.println("=== Sheet 5, A4: full tree, insert 1, delete 1");
        for (int[] ab : new int[][]{{2, 3}, {2, 4}}) {
            DemoL10.AB x = new DemoL10.AB(ab[0], ab[1]); DemoL10.bulkKey = 0; x.root = DemoL10.bulk(ab[1], 3);
            int keys = x.check(); x.insert(1);
            long s1 = x.splits; int hAfterInsert = x.height(); x.merges = 0; x.borrows = 0; x.delete(1);
            System.out.println("(" + ab[0] + "," + ab[1] + ") height 3, " + keys + " keys: insert 1 -> " + s1 + " splits, height " + hAfterInsert + " afterwards; delete 1 -> " + x.merges + " merges, " + x.borrows + " borrows, height " + x.height());
            x.splits = 0; x.merges = 0; x.borrows = 0;
            for (int i = 0; i < 10; i++) { x.insert(1); x.delete(1); }
            System.out.println("   then 10 more insert/delete pairs: " + x.splits + " splits, " + x.merges + " merges, " + x.borrows + " borrows");
        }

        System.out.println("=== Sheet 5, A5: red-black height against black height");
        int worstRatio = 0; boolean fine = true; double maxQ = 0;
        for (int n = 1; n <= 2000; n++) {
            DemoL10.RB q = new DemoL10.RB(); for (int k = 0; k < n; k++) q.insert(k);
            int nodes = q.checkColours();
            if (nodes != n) fine = false;
            if (n < (1L << q.bh) - 1) fine = false;           // n >= 2^bh - 1
            if (q.height() + 1 > 2 * q.bh) fine = false;      // levels <= 2 bh
            maxQ = Math.max(maxQ, (q.height() + 1) / DemoL10.lg(n + 1));
        }
        System.out.println("ascending insertion, n = 1..2000: n >= 2^bh - 1 and levels <= 2 bh always: " + fine + "; largest (levels / lg(n+1)) = " + maxQ);
        System.out.printf("n = 10^6: 2 lg(n+1) = %.2f%n", 2 * DemoL10.lg(1000001));
    }
    static DemoL10.R node(int k, boolean red) { DemoL10.R x = new DemoL10.R(k); x.red = red; return x; }
}
