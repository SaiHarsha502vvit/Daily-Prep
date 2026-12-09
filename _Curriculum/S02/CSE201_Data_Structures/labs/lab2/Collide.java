import java.util.Random;

/** L04 demo: a fixed hash function has inputs that all collide, and an adversary can construct them. */
public class Collide {
    interface Hash { int of(int x); }

    /** Insert keys one by one with "lookup first, then insert at head" and return total key comparisons. */
    static long totalComparisons(int[] keys, int m, Hash h) {
        int[] head = new int[m]; java.util.Arrays.fill(head, -1);
        int[] key = new int[keys.length], nxt = new int[keys.length];
        long cmp = 0; int n = 0;
        for (int x : keys) {
            int b = h.of(x);
            boolean found = false;
            for (int p = head[b]; p != -1; p = nxt[p]) { cmp++; if (key[p] == x) { found = true; break; } }
            if (!found) { key[n] = x; nxt[n] = head[b]; head[b] = n++; }
        }
        return cmp;
    }
    static int longestChain(int[] keys, int m, Hash h) {
        int[] cnt = new int[m]; int mx = 0;
        for (int x : keys) mx = Math.max(mx, ++cnt[h.of(x)]);
        return mx;
    }

    public static void main(String[] args) {
        int n = 2000;
        Random r = new Random(5);
        int[] random = new int[n];
        for (int i = 0; i < n; i++) random[i] = r.nextInt(1_000_000_000);

        System.out.println("1. fixed hash h(x) = x mod m, m = 1000, n = " + n + " keys");
        Hash mod1000 = x -> x % 1000;
        int[] adv1 = new int[n];
        for (int i = 0; i < n; i++) adv1[i] = i * 1000;            // every key is a multiple of m
        System.out.printf("   random keys     : longest chain %4d, total comparisons %,10d%n", longestChain(random, 1000, mod1000), totalComparisons(random, 1000, mod1000));
        System.out.printf("   multiples of 1000: longest chain %4d, total comparisons %,10d  (n(n-1)/2 = %,d)%n", longestChain(adv1, 1000, mod1000), totalComparisons(adv1, 1000, mod1000), (long) n * (n - 1) / 2);

        System.out.println();
        System.out.println("2. fixed hash h(x) = x & (m-1), m = 1024 (a power-of-two table), n = " + n + " keys");
        Hash mask = x -> x & 1023;
        int[] adv2 = new int[n];
        for (int i = 0; i < n; i++) adv2[i] = i << 10;               // low 10 bits all zero
        int[] adv2b = new int[n];
        for (int i = 0; i < n; i++) adv2b[i] = (i << 10) | 37;       // low 10 bits all equal 37
        System.out.printf("   random keys           : longest chain %4d, total comparisons %,10d%n", longestChain(random, 1024, mask), totalComparisons(random, 1024, mask));
        System.out.printf("   multiples of 1024     : longest chain %4d, total comparisons %,10d%n", longestChain(adv2, 1024, mask), totalComparisons(adv2, 1024, mask));
        System.out.printf("   i*1024 + 37           : longest chain %4d, total comparisons %,10d%n", longestChain(adv2b, 1024, mask), totalComparisons(adv2b, 1024, mask));
        int[] even = new int[n];
        for (int i = 0; i < n; i++) even[i] = 2 * i;
        System.out.printf("   even numbers 0,2,4,...: longest chain %4d (only half the buckets are ever used)%n", longestChain(even, 1024, mask));

        System.out.println();
        System.out.println("3. a scrambled function is no safer: h(x) = (x * 2654435761L mod 2^32) >>> 22  (10 bits, m = 1024)");
        Hash scr = x -> (int) (((x * 2654435761L) & 0xFFFFFFFFL) >>> 22);
        int[] found = new int[n]; int cnt = 0; long tried = 0;
        for (int x = 0; cnt < n; x++) { tried++; if (scr.of(x) == 0) found[cnt++] = x; }
        System.out.printf("   searching x = 0,1,2,... for keys with h(x) = 0: %d keys found after trying %,d values (about m * n = %,d)%n", n, tried, 1024L * n);
        System.out.printf("   random keys   : longest chain %4d, total comparisons %,10d%n", longestChain(random, 1024, scr), totalComparisons(random, 1024, scr));
        System.out.printf("   searched keys : longest chain %4d, total comparisons %,10d%n", longestChain(found, 1024, scr), totalComparisons(found, 1024, scr));
        System.out.println("   first five colliding keys: " + found[0] + " " + found[1] + " " + found[2] + " " + found[3] + " " + found[4]);
    }
}
