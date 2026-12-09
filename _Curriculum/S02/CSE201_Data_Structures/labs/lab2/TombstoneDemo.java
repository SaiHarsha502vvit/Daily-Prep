import java.util.Random;

/** L05 demo: deleting from a linear-probing table. Naive deletion, tombstones, and tombstone build-up under churn. */
public class TombstoneDemo {
    static final byte EMPTY = 0, FULL = 1, DEAD = 2;

    // ---- Part 1: a tiny table with h(k) = k mod 8 so the chain is visible ----
    static int[] key = new int[8]; static byte[] st = new byte[8];
    static String dump() {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < 8; i++) sb.append(i).append(':').append(st[i] == EMPTY ? "." : st[i] == FULL ? String.valueOf(key[i]) : "x").append("  ");
        return sb.toString();
    }
    static void put(int k) { int i = k & 7; while (st[i] == FULL) i = (i + 1) & 7; st[i] = FULL; key[i] = k; }
    static boolean get(int k) {   // stops at the first EMPTY slot, skips DEAD slots
        int i = k & 7;
        for (int n = 0; n < 8 && st[i] != EMPTY; n++, i = (i + 1) & 7) if (st[i] == FULL && key[i] == k) return true;
        return false;
    }
    static void remove(int k, boolean tombstone) {
        int i = k & 7;
        for (int n = 0; n < 8 && st[i] != EMPTY; n++, i = (i + 1) & 7) if (st[i] == FULL && key[i] == k) { st[i] = tombstone ? DEAD : EMPTY; return; }
    }

    // ---- Part 2: churn on a big table ----
    static int fmix(int h) { h ^= h >>> 16; h *= 0x85ebca6b; h ^= h >>> 13; h *= 0xc2b2ae35; h ^= h >>> 16; return h; }
    static class Big {
        final int m; final int[] key; final byte[] st; int live = 0, dead = 0; long probes = 0;
        Big(int m) { this.m = m; key = new int[m]; st = new byte[m]; }
        int find(int k, boolean count) { // returns slot of k or -1; counts slots examined
            int i = fmix(k) & (m - 1), n = 0;
            while (st[i] != EMPTY && n < m) { n++; if (st[i] == FULL && key[i] == k) { if (count) probes += n; return i; } i = (i + 1) & (m - 1); }
            if (count) probes += n + (n < m ? 1 : 0);
            return -1;
        }
        void insertNew(int k) { // k known to be absent: take the first DEAD or EMPTY slot on its path
            int i = fmix(k) & (m - 1);
            while (st[i] == FULL) i = (i + 1) & (m - 1);
            if (st[i] == DEAD) dead--;
            st[i] = FULL; key[i] = k; live++;
        }
        void remove(int k) { int i = find(k, false); if (i >= 0) { st[i] = DEAD; live--; dead++; } }
        /** Backward-shift deletion (Knuth, Algorithm R): no tombstone; later keys of the cluster move back into the hole. */
        void removeShift(int k) {
            int i = find(k, false);
            if (i < 0) return;
            int mask = m - 1;
            while (true) {
                st[i] = EMPTY; live--;
                int j = i;
                while (true) {
                    j = (j + 1) & mask;
                    if (st[j] == EMPTY) return;
                    int r = fmix(key[j]) & mask;                  // home slot of the key now at j
                    boolean stays = (i <= j) ? (i < r && r <= j) : (i < r || r <= j);
                    if (!stays) break;                            // key[j] may move back into the hole at i
                }
                key[i] = key[j]; st[i] = FULL; live++;            // move it, and the hole is now at j
                i = j;
            }
        }
        void rebuild() {
            int[] ks = new int[live]; int c = 0;
            for (int i = 0; i < m; i++) if (st[i] == FULL) ks[c++] = key[i];
            java.util.Arrays.fill(st, EMPTY); live = 0; dead = 0;
            for (int k : ks) insertNew(k);
        }
    }

    public static void main(String[] args) {
        System.out.println("1. table of 8 slots, h(k) = k mod 8, linear probing. Insert 3, 11, 19 (all hash to slot 3) and 4.");
        for (int mode = 0; mode < 2; mode++) {
            java.util.Arrays.fill(st, EMPTY);
            put(3); put(11); put(19); put(4);
            System.out.println("   " + (mode == 0 ? "naive deletion:   " : "tombstone:       ") + "start      " + dump());
            remove(11, mode == 1);
            System.out.println("   " + (mode == 0 ? "                  " : "                  ") + "remove(11) " + dump());
            System.out.println("   " + "                  get(19) -> " + get(19) + "   get(4) -> " + get(4) + "   get(11) -> " + get(11));
        }
        System.out.println("   ('.' empty, 'x' tombstone)");

        System.out.println();
        int m = 1 << 14, liveTarget = (int) (0.30 * m);
        System.out.println("2. churn: m = " + m + " slots, " + liveTarget + " live keys (alpha = 0.30) held constant; each step removes a random live key and inserts a new one");
        for (int policy = 0; policy < 3; policy++) {
            Big t = new Big(m); Random r = new Random(77);
            int[] live = new int[liveTarget];
            for (int i = 0; i < liveTarget; i++) { int k = r.nextInt(); live[i] = k; t.insertNew(k); }
            System.out.println("   policy: " + (policy == 0 ? "tombstones never cleaned" : policy == 1 ? "rebuild when live + tombstones > 0.5 m" : "backward-shift deletion (no tombstones at all)"));
            System.out.printf("   %10s %8s %8s %10s %14s %14s%n", "steps", "live", "tombs", "(l+t)/m", "unsucc probes", "succ probes");
            int steps = 0, rebuilds = 0;
            for (int cp : new int[]{0, 1000, 5000, 10000, 20000, 40000, 80000}) {
                while (steps < cp) {
                    int j = r.nextInt(liveTarget);
                    if (policy == 2) t.removeShift(live[j]); else t.remove(live[j]);
                    int k; do { k = r.nextInt(); } while (t.find(k, false) >= 0);
                    live[j] = k; t.insertNew(k); steps++;
                    if (policy == 1 && t.live + t.dead > m / 2) { t.rebuild(); rebuilds++; }
                }
                t.probes = 0; Random q = new Random(5);
                for (int i = 0; i < 5000; i++) t.find(q.nextInt(), true);
                double u = t.probes / 5000.0; t.probes = 0;
                for (int i = 0; i < 5000; i++) t.find(live[q.nextInt(liveTarget)], true);
                double s = t.probes / 5000.0;
                System.out.printf("   %10d %8d %8d %10.3f %14.2f %14.2f%n", steps, t.live, t.dead, (t.live + t.dead) / (double) m, u, s);
            }
            if (policy == 1) System.out.println("   rebuilds performed: " + rebuilds);
            if (policy == 2) { int bad = 0; for (int k : live) if (t.find(k, false) < 0) bad++; System.out.println("   live keys missing after all those deletions: " + bad + " of " + liveTarget); }
        }
        double a = 0.30;
        System.out.printf("   formulas at alpha = 0.30 with no tombstones: unsuccessful %.2f, successful %.2f%n", 0.5 * (1 + 1 / ((1 - a) * (1 - a))), 0.5 * (1 + 1 / (1 - a)));
    }
}
