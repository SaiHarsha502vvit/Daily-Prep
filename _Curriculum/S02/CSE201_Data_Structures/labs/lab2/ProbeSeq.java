import java.util.*;

/** L05 demo: which slots does a probe sequence reach in a table of m = 2^k slots? */
public class ProbeSeq {
    static int distinct(int m, int start, java.util.function.IntUnaryOperator offset) {
        BitSet seen = new BitSet(m);
        for (int i = 0; i < m; i++) seen.set((start + offset.applyAsInt(i)) & (m - 1));
        return seen.cardinality();
    }
    public static void main(String[] a) {
        int m = 16;
        System.out.println("m = 16, start slot 3, first 16 probes:");
        StringBuilder sb;
        String[] names = {"linear (+i)", "quadratic i*i", "quadratic i(i+1)/2", "double, step 5 (odd)", "double, step 6 (even)"};
        java.util.function.IntUnaryOperator[] f = {i -> i, i -> i * i, i -> i * (i + 1) / 2, i -> 5 * i, i -> 6 * i};
        for (int s = 0; s < f.length; s++) {
            sb = new StringBuilder();
            for (int i = 0; i < m; i++) sb.append((3 + f[s].applyAsInt(i)) & (m - 1)).append(i < m - 1 ? " " : "");
            System.out.printf("  %-22s %s   -> %d distinct slots%n", names[s], sb, distinct(m, 3, f[s]));
        }
        System.out.println();
        boolean allOk = true;
        for (int k = 1; k <= 20; k++) {
            int mm = 1 << k;
            if (distinct(mm, 0, i -> (int) (((long) i * (i + 1) / 2) & (mm - 1))) != mm) allOk = false;
        }
        System.out.println("triangular numbers i(i+1)/2 reach all m slots for every m = 2^k, k = 1..20: " + allOk);
        int m2 = 1 << 20;
        System.out.println("i*i with m = 2^20 reaches " + distinct(m2, 0, i -> (int) (((long) i * i) & (m2 - 1))) + " of " + m2 + " slots");
    }
}
