import java.util.Random;

/** L05 demo: probe counts of linear probing, quadratic probing, double hashing and ideal random probing, versus the formulas. */
public class ProbeCurves {
    static final int LOG = 16, M = 1 << LOG, MASK = M - 1;

    static int fmix(int h) { h ^= h >>> 16; h *= 0x85ebca6b; h ^= h >>> 13; h *= 0xc2b2ae35; h ^= h >>> 16; return h; }

    /** probe i of the key: slot examined at step i */
    interface Scheme { int slot(int key, int i); String name(); }
    static final Scheme LINEAR = new Scheme() {
        public int slot(int k, int i) { return (fmix(k) + i) & MASK; }
        public String name() { return "linear"; } };
    static final Scheme QUADRATIC = new Scheme() { // triangular numbers: visits every slot of a power-of-two table
        public int slot(int k, int i) { return (fmix(k) + (i * (i + 1)) / 2) & MASK; }
        public String name() { return "quadratic"; } };
    static final Scheme DOUBLE = new Scheme() { // step is odd, so coprime to 2^16: the sequence is a permutation
        public int slot(int k, int i) { return (fmix(k) + i * (fmix(k ^ 0x9E3779B9) | 1)) & MASK; }
        public String name() { return "double"; } };
    static final Scheme RANDOM = new Scheme() { // idealised: an independent hash for every probe
        public int slot(int k, int i) { return fmix(k * 0x9E3779B1 + i * 0x7F4A7C15 + 12345) & MASK; }
        public String name() { return "ideal random"; } };

    static class Table {
        final int[] key = new int[M]; final boolean[] used = new boolean[M]; int n = 0; final Scheme s;
        Table(Scheme s) { this.s = s; }
        /** probes made to find the key (slots examined, last one included) or to reach an empty slot */
        int search(int k, boolean[] found) {
            int i = 0;
            while (true) {
                int p = s.slot(k, i++);
                if (!used[p]) { found[0] = false; return i; }
                if (key[p] == k) { found[0] = true; return i; }
                if (i > 4 * M) { found[0] = false; return i; }   // safety: a sequence that never reaches an empty slot
            }
        }
        boolean insert(int k) {
            boolean[] f = new boolean[1]; search(k, f); if (f[0]) return false;
            for (int i = 0; ; i++) { int p = s.slot(k, i); if (!used[p]) { used[p] = true; key[p] = k; n++; return true; } if (i > 4 * M) return false; }
        }
    }

    static int longestRun(Table t) {
        int best = 0, cur = 0;
        for (int i = 0; i < 2 * M; i++) { if (t.used[i & MASK]) { cur++; best = Math.max(best, Math.min(cur, M)); } else cur = 0; }
        return best;
    }

    public static void main(String[] args) {
        double[] alphas = {0.25, 0.50, 0.70, 0.80, 0.90, 0.95};
        Scheme[] schemes = {LINEAR, QUADRATIC, DOUBLE, RANDOM};
        int trials = 5, queries = 20_000;
        double[][] uns = new double[schemes.length][alphas.length], suc = new double[schemes.length][alphas.length];
        int[] run = new int[alphas.length], runDouble = new int[alphas.length];
        for (int s = 0; s < schemes.length; s++) {
            for (int tr = 0; tr < trials; tr++) {
                Random r = new Random(100 + tr);
                Table t = new Table(schemes[s]);
                int[] inserted = new int[M];
                int cnt = 0;
                for (int a = 0; a < alphas.length; a++) {
                    int target = (int) Math.round(alphas[a] * M);
                    while (t.n < target) { int k = r.nextInt(); if (t.insert(k)) inserted[cnt++] = k; }
                    boolean[] f = new boolean[1];
                    long u = 0, v = 0;
                    Random q = new Random(999 + tr);
                    for (int i = 0; i < queries; i++) { int k = q.nextInt(); u += t.search(k, f); }
                    for (int i = 0; i < queries; i++) { int k = inserted[q.nextInt(cnt)]; v += t.search(k, f); }
                    uns[s][a] += u / (double) queries / trials;
                    suc[s][a] += v / (double) queries / trials;
                    if (s == 0) run[a] = Math.max(run[a], longestRun(t));
                    if (s == 2) runDouble[a] = Math.max(runDouble[a], longestRun(t));
                }
            }
        }
        System.out.println("table of m = " + M + " slots, " + trials + " fills averaged, " + queries + " successful and " + queries + " unsuccessful searches per load");
        System.out.println();
        System.out.println("UNSUCCESSFUL search: average probes (slots examined)");
        System.out.printf("%6s | %9s %9s | %9s %9s %9s %9s%n", "alpha", "lin meas", "lin theory", "quad", "double", "rand", "1/(1-a)");
        for (int a = 0; a < alphas.length; a++) { double al = alphas[a];
            System.out.printf("%6.2f | %9.2f %9.2f | %9.2f %9.2f %9.2f %9.2f%n", al, uns[0][a], 0.5 * (1 + 1 / ((1 - al) * (1 - al))), uns[1][a], uns[2][a], uns[3][a], 1 / (1 - al)); }
        System.out.println();
        System.out.println("SUCCESSFUL search: average probes");
        System.out.printf("%6s | %9s %9s | %9s %9s %9s %9s%n", "alpha", "lin meas", "lin theory", "quad", "double", "rand", "ln-formula");
        for (int a = 0; a < alphas.length; a++) { double al = alphas[a];
            System.out.printf("%6.2f | %9.2f %9.2f | %9.2f %9.2f %9.2f %9.2f%n", al, suc[0][a], 0.5 * (1 + 1 / (1 - al)), suc[1][a], suc[2][a], suc[3][a], (1 / al) * Math.log(1 / (1 - al))); }
        System.out.println();
        System.out.println("longest run of consecutive occupied slots (max over fills)");
        System.out.printf("%6s | %8s %8s%n", "alpha", "linear", "double");
        for (int a = 0; a < alphas.length; a++) System.out.printf("%6.2f | %8d %8d%n", alphas[a], run[a], runDouble[a]);
    }
}
