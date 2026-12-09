import java.util.Random;

/** L04 demo: the Carter-Wegman family h(x) = ((a*x + b) mod p) mod m. Exhaustive check and the adversary game. */
public class UniversalDemo {
    static int h(long a, long b, long p, int m, long x) { return (int) (((a * x + b) % p) % m); }

    /** Total comparisons for inserting the keys (lookup first) into a chaining table with m buckets. */
    static long total(int[] keys, int m, long a, long b, long p, int[] longest) {
        int[] cnt = new int[m]; long cmp = 0; int mx = 0;
        for (int x : keys) { int c = cnt[h(a, b, p, m, x)]++; cmp += c; mx = Math.max(mx, c + 1); }
        longest[0] = mx;
        return cmp; // each new key is compared with every key already in its chain
    }

    public static void main(String[] args) {
        // 1. Exhaustive check of universality on a small universe
        System.out.println("1. exhaustive check: p = 101, universe {0..100}, all (a,b) with a in 1..100, b in 0..100");
        long p = 101;
        for (int m : new int[]{4, 10, 17, 50}) {
            double worst = 0; int wx = 0, wy = 0;
            for (int x = 0; x < p; x++) for (int y = x + 1; y < p; y++) {
                int coll = 0;
                for (int a = 1; a < p; a++) for (int b = 0; b < p; b++)
                    if (h(a, b, p, m, x) == h(a, b, p, m, y)) coll++;
                double pr = coll / (double) ((p - 1) * p);
                if (pr > worst) { worst = pr; wx = x; wy = y; }
            }
            System.out.printf("   m = %2d: worst pair (%d,%d) collides with probability %.5f   bound 1/m = %.5f   %s%n", m, wx, wy, worst, 1.0 / m, worst <= 1.0 / m + 1e-12 ? "OK" : "VIOLATED");
        }
        // 2. Adversary who does not know a,b
        System.out.println();
        int n = 2000, m = 1000; p = 2147483647L; // 2^31 - 1, a Mersenne prime
        int[] adv = new int[n];
        for (int i = 0; i < n; i++) adv[i] = i * m;   // the keys that kill h(x) = x mod m
        int[] lg = new int[1];
        Random r = new Random(11);
        long sum = 0, worstTotal = 0; int worstLong = 0;
        int trials = 2000;
        long[] totals = new long[trials];
        for (int t = 0; t < trials; t++) {
            long a = 1 + (long) (r.nextDouble() * (p - 1)), b = (long) (r.nextDouble() * p);
            long c = total(adv, m, a, b, p, lg); totals[t] = c;
            sum += c; worstTotal = Math.max(worstTotal, c); worstLong = Math.max(worstLong, lg[0]);
        }
        java.util.Arrays.sort(totals);
        int big = 0; for (long c : totals) if (c > 10 * 1999) big++;
        System.out.println("2. the keys i*1000 (n = 2000, m = 1000) that give x mod m one chain of 2000, against " + trials + " random (a,b), p = 2^31 - 1");
        System.out.printf("   median total comparisons %d   mean %.0f   worst draw %d   longest chain over all draws %d%n", totals[trials / 2], sum / (double) trials, worstTotal, worstLong);
        System.out.printf("   draws costing more than 10x the bound: %d of %d%n", big, trials);
        System.out.printf("   proved bound on the expected total: C(n,2)/m = %.0f   (x mod m would cost %,d)%n", n * (n - 1) / 2.0 / m, (long) n * (n - 1) / 2);

        // 3. Adversary who knows (a0, b0): finds keys that collide under that one function
        long a0 = 1234567, b0 = 7654321;
        int[] found = new int[n]; int cnt = 0;
        for (int x = 0; cnt < n; x++) if (h(a0, b0, p, m, x) == 0) found[cnt++] = x;
        long cKnown = total(found, m, a0, b0, p, lg);
        System.out.println();
        System.out.println("3. keys searched against ONE known (a0,b0): " + n + " keys with h(x) = 0");
        System.out.printf("   under (a0,b0): total comparisons %,d, longest chain %d%n", cKnown, lg[0]);
        sum = 0; worstTotal = 0;
        for (int t = 0; t < trials; t++) {
            long a = 1 + (long) (r.nextDouble() * (p - 1)), b = (long) (r.nextDouble() * p);
            long c = total(found, m, a, b, p, lg); sum += c; worstTotal = Math.max(worstTotal, c);
        }
        System.out.printf("   under %d fresh random (a,b): mean total comparisons %.0f, worst %d%n", trials, sum / (double) trials, worstTotal);
    }
}
