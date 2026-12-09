import java.util.Random;

/** L05 demo: cuckoo hashing with two tables. Lookup examines at most 2 slots; inserts evict. Measures when inserts start failing. */
public class CuckooDemo {
    static int fmix(int h) { h ^= h >>> 16; h *= 0x85ebca6b; h ^= h >>> 13; h *= 0xc2b2ae35; h ^= h >>> 16; return h; }

    static class Cuckoo {
        final int r; final int[] t1, t2; final boolean[] u1, u2; final int seed1, seed2; int n = 0; long kicks = 0;
        Cuckoo(int r, int s1, int s2) { this.r = r; t1 = new int[r]; t2 = new int[r]; u1 = new boolean[r]; u2 = new boolean[r]; seed1 = s1; seed2 = s2; }
        int h1(int k) { return fmix(k ^ seed1) & (r - 1); }
        int h2(int k) { return fmix(k + seed2) & (r - 1); }
        boolean contains(int k) { int a = h1(k), b = h2(k); return (u1[a] && t1[a] == k) || (u2[b] && t2[b] == k); }
        /** returns true if the key is placed within maxLoop evictions; on false one key is left homeless (table must be rebuilt) */
        boolean insert(int k, int maxLoop) {
            if (contains(k)) return true;
            for (int i = 0; i < maxLoop; i++) {
                int a = h1(k);
                if (!u1[a]) { u1[a] = true; t1[a] = k; n++; return true; }
                int e = t1[a]; t1[a] = k; k = e; kicks++;           // evict the occupant of table 1
                int b = h2(k);
                if (!u2[b]) { u2[b] = true; t2[b] = k; n++; return true; }
                e = t2[b]; t2[b] = k; k = e; kicks++;               // evict the occupant of table 2
            }
            return false;
        }
    }

    public static void main(String[] args) {
        int r = 1 << 14, trials = 20, maxLoop = 500;
        System.out.println("two tables of " + r + " slots each (2r = " + 2 * r + "), n keys, load = n / 2r, maxLoop = " + maxLoop + " evictions, " + trials + " fresh tables per row");
        System.out.printf("%6s %9s %24s %22s%n", "load", "n", "builds that completed", "evictions per insert");
        for (double load : new double[]{0.30, 0.40, 0.45, 0.48, 0.50, 0.52, 0.55}) {
            int n = (int) (load * 2 * r), ok = 0; long kicks = 0; long inserts = 0;
            for (int tr = 0; tr < trials; tr++) {
                Random rnd = new Random(1000 * tr + 17);
                Cuckoo c = new Cuckoo(r, rnd.nextInt(), rnd.nextInt());
                boolean good = true;
                for (int i = 0; i < n; i++) if (!c.insert(rnd.nextInt(), maxLoop)) { good = false; break; }
                if (good) { ok++; kicks += c.kicks; inserts += n; }
            }
            System.out.printf("%6.2f %,9d %14d of %d %22s%n", load, n, ok, trials, inserts > 0 ? String.format("%.3f", kicks / (double) inserts) : "-");
        }
        // lookup cost is at most two slot examinations, whatever the load
        Random rnd = new Random(5); Cuckoo c = new Cuckoo(r, rnd.nextInt(), rnd.nextInt());
        int[] ks = new int[(int) (0.4 * 2 * r)]; for (int i = 0; i < ks.length; i++) { ks[i] = rnd.nextInt(); c.insert(ks[i], maxLoop); }
        int found = 0; for (int k : ks) if (c.contains(k)) found++;
        System.out.println("\nat load 0.40: " + found + " of " + ks.length + " inserted keys found; every contains() examines exactly 2 slots (h1 in table 1, h2 in table 2)");
    }
}
