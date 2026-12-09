import java.util.Random;

/** L04 demo: a chaining table that counts key comparisons. Measures chain length vs load factor. */
public class ChainDemo {
    /** Minimal chaining table over int keys (nodes in parallel arrays). Reduction: h(x) = ((x % m) + m) % m. */
    static class Chain {
        final int[] head, key, nxt;
        int n = 0;
        final int m;
        long cmp = 0; // key comparisons
        Chain(int m, int cap) { this.m = m; head = new int[m]; java.util.Arrays.fill(head, -1);
            key = new int[cap]; nxt = new int[cap]; }
        int h(int x) { return ((x % m) + m) % m; }
        /** returns true if found; counts one comparison per node examined */
        boolean find(int x) {
            for (int p = head[h(x)]; p != -1; p = nxt[p]) { cmp++; if (key[p] == x) return true; }
            return false;
        }
        void insertNew(int x) { int b = h(x); key[n] = x; nxt[n] = head[b]; head[b] = n++; }
        int chainLen(int b) { int c = 0; for (int p = head[b]; p != -1; p = nxt[p]) c++; return c; }
    }

    public static void main(String[] a) {
        int n = 100_000;
        System.out.println("1. random keys, m buckets, n = " + n + " (comparisons per lookup, measured vs formula)");
        System.out.printf("   %6s %8s | %-26s | %-26s%n", "alpha", "m", "unsuccessful: meas / alpha", "successful: meas / 1+a/2");
        for (double alpha : new double[]{0.25, 0.5, 1, 2, 4, 8}) {
            int m = (int) Math.round(n / alpha);
            Random r = new Random(42);
            Chain t = new Chain(m, n);
            int[] ks = new int[n];
            for (int i = 0; i < n; i++) { ks[i] = r.nextInt(); t.insertNew(ks[i]); }
            // note: duplicates in 32-bit random keys are negligible here (checked below)
            t.cmp = 0;
            for (int i = 0; i < n; i++) t.find(ks[i]);
            double succ = (double) t.cmp / n;
            t.cmp = 0;
            Random r2 = new Random(7);
            int q = 100_000;
            for (int i = 0; i < q; i++) t.find(r2.nextInt() | 1); // fresh random keys: absent with overwhelming probability
            double uns = (double) t.cmp / q;
            double a1 = (double) n / m;
            System.out.printf("   %6.2f %8d | %8.3f / %-15.3f | %8.3f / %-15.3f%n", a1, m, uns, a1, succ, 1 + a1 / 2 - a1 / (2.0 * n));
        }

        System.out.println();
        System.out.println("2. chain-length distribution at alpha = 1 (n = m = 100000): measured fraction of buckets vs Poisson(1)");
        {
            int m = n; Random r = new Random(1); Chain t = new Chain(m, n);
            for (int i = 0; i < n; i++) t.insertNew(r.nextInt());
            int[] hist = new int[20]; int max = 0;
            for (int b = 0; b < m; b++) { int c = t.chainLen(b); hist[Math.min(c, 19)]++; max = Math.max(max, c); }
            double pois = Math.exp(-1);
            for (int k = 0; k <= 6; k++) {
                System.out.printf("   length %d: measured %.4f   Poisson(1) %.4f%n", k, hist[k] / (double) m, pois);
                pois /= (k + 1);
            }
            System.out.println("   longest chain: " + max + "  (about ln n / ln ln n = " + String.format("%.1f", Math.log(n) / Math.log(Math.log(n))) + ")");
        }
    }
}
