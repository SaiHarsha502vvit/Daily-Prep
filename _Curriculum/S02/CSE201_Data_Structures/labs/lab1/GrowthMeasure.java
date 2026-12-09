/**
 * Lecture L02: how many element copies do n appends cost under different growth rules?
 * The array itself is not needed to COUNT copies: a resize from capacity c with c elements costs c copies.
 * Usage: java GrowthMeasure
 */
public class GrowthMeasure {

    interface Growth { long next(long cap); }

    static long[] run(Growth g, long n) {
        long cap = 4, size = 0, copies = 0, worst = 0;
        for (long i = 0; i < n; i++) {
            if (size == cap) {
                long c = size;               // copy every element into the bigger array
                copies += c;
                if (c > worst) worst = c;
                cap = g.next(cap);
            }
            size++;
        }
        return new long[] {copies, worst};
    }

    public static void main(String[] args) {
        String[] names = {"+1", "+16", "+1024", "x1.5", "x2", "x4"};
        Growth[] rules = {
            new Growth() { public long next(long c) { return c + 1; } },
            new Growth() { public long next(long c) { return c + 16; } },
            new Growth() { public long next(long c) { return c + 1024; } },
            new Growth() { public long next(long c) { return c + c / 2; } },
            new Growth() { public long next(long c) { return 2 * c; } },
            new Growth() { public long next(long c) { return 4 * c; } },
        };
        long[] sizes = {1000, 10000, 100000, 1000000};
        System.out.printf("%-8s", "rule");
        for (long n : sizes) System.out.printf("%24s", "n=" + n);
        System.out.println();
        for (int r = 0; r < rules.length; r++) {
            System.out.printf("%-8s", names[r]);
            for (long n : sizes) {
                long[] res = run(rules[r], n);
                System.out.printf("%14d (%6.2f/n)", res[0], res[0] / (double) n);
            }
            System.out.println();
        }
        System.out.println();
        System.out.println("largest single append (copies) for n = 1,000,000:");
        for (int r = 0; r < rules.length; r++) {
            System.out.printf("  %-6s %d%n", names[r], run(rules[r], 1000000)[1]);
        }
    }
}
