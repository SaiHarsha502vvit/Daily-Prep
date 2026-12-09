import java.util.Random;

/** L04 demo: a chaining table that rehashes. Counts the entries moved by rehashing under two growth rules. */
public class ResizeDemo {
    static int[] head, key, nxt; static int m, n;
    static long moves = 0, resizes = 0;

    static void init(int m0, int cap) { m = m0; head = new int[m]; java.util.Arrays.fill(head, -1); key = new int[cap]; nxt = new int[cap]; n = 0; }
    static int idx(int x, int mm) { return (x & 0x7fffffff) % mm; }

    static void rehash(int newM) {
        int[] nh = new int[newM]; java.util.Arrays.fill(nh, -1);
        for (int b = 0; b < m; b++) {
            int p = head[b];
            while (p != -1) { int q = nxt[p]; int nb = idx(key[p], newM); nxt[p] = nh[nb]; nh[nb] = p; p = q; moves++; }
        }
        head = nh; m = newM; resizes++;
    }
    static void insert(int x, boolean doubling, int step) {
        if ((double) (n + 1) / m > 0.75) rehash(doubling ? 2 * m : m + step);
        int b = idx(x, m); key[n] = x; nxt[n] = head[b]; head[b] = n++;
    }

    public static void main(String[] args) {
        System.out.println("rehash cost while inserting n keys (resize when n/m would pass 0.75), start m = 16");
        System.out.printf("%-26s %10s %9s %14s %12s%n", "growth rule", "n", "resizes", "entries moved", "moved per n");
        for (int nn : new int[]{10_000, 100_000, 1_000_000}) {
            Random r = new Random(3); moves = 0; resizes = 0; init(16, nn);
            for (int i = 0; i < nn; i++) insert(r.nextInt(), true, 0);
            System.out.printf("%-26s %,10d %9d %,14d %12.2f%n", "double (m -> 2m)", nn, resizes, moves, moves / (double) nn);
        }
        for (int nn : new int[]{10_000, 100_000, 400_000}) {
            Random r = new Random(3); moves = 0; resizes = 0; init(16, nn);
            for (int i = 0; i < nn; i++) insert(r.nextInt(), false, 1000);
            System.out.printf("%-26s %,10d %9d %,14d %12.2f%n", "add 1000 buckets (m + 1000)", nn, resizes, moves, moves / (double) nn);
        }
    }
}
