import java.util.Arrays;
import java.util.Random;

/**
 * Demonstrations for lecture L07 (Sorting II). Run:  javac DemoL07.java && java DemoL07
 * Everything is measured by COUNTING comparisons of keys (and, for the non-comparison sorts,
 * array operations), never by time.
 */
public class DemoL07 {
    static long cmp, swaps;

    static int compare(int a, int b) { cmp++; return a < b ? -1 : (a == b ? 0 : 1); }

    static void swap(int[] a, int i, int j) { int t = a[i]; a[i] = a[j]; a[j] = t; swaps++; }

    static Random rnd = new Random(12345);

    // ---------- inputs ----------
    static int[] sorted(int n) { int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = i; return a; }
    static int[] reverse(int n) { int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = n - i; return a; }
    static int[] shuffled(int n, Random r) {
        int[] a = sorted(n);
        for (int i = n - 1; i > 0; i--) swap0(a, i, r.nextInt(i + 1));
        return a;
    }
    static void swap0(int[] a, int i, int j) { int t = a[i]; a[i] = a[j]; a[j] = t; }
    static int[] constant(int n) { int[] a = new int[n]; Arrays.fill(a, 7); return a; }
    static int[] fewKeys(int n, int k, Random r) { int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = r.nextInt(k); return a; }

    // ---------- partition scheme 1: Lomuto, pivot = last element (2-way) ----------
    static int lomuto(int[] a, int lo, int hi) {
        int p = a[hi], i = lo - 1;
        for (int j = lo; j < hi; j++) if (compare(a[j], p) < 0) swap(a, ++i, j);
        swap(a, i + 1, hi);
        return i + 1;
    }

    static void quickLast(int[] a, int lo, int hi) {            // pivot = last element
        if (lo >= hi) return;
        int m = lomuto(a, lo, hi);
        quickLast(a, lo, m - 1);
        quickLast(a, m + 1, hi);
    }

    static void quickRandomLomuto(int[] a, int lo, int hi) {    // pivot = uniformly random element
        if (lo >= hi) return;
        swap0(a, lo + rnd.nextInt(hi - lo + 1), hi);
        int m = lomuto(a, lo, hi);
        quickRandomLomuto(a, lo, m - 1);
        quickRandomLomuto(a, m + 1, hi);
    }

    // ---------- partition scheme 2: Hoare (two indices walking towards each other) ----------
    static int hoare(int[] a, int lo, int hi) {
        int p = a[lo], i = lo - 1, j = hi + 1;
        while (true) {
            do { j--; } while (compare(a[j], p) > 0);
            do { i++; } while (compare(a[i], p) < 0);
            if (i < j) swap(a, i, j); else return j;
        }
    }

    static void quickRandomHoare(int[] a, int lo, int hi) {
        if (lo >= hi) return;
        swap0(a, lo, lo + rnd.nextInt(hi - lo + 1));
        int j = hoare(a, lo, hi);
        quickRandomHoare(a, lo, j);
        quickRandomHoare(a, j + 1, hi);
    }

    // ---------- partition scheme 3: three-way (Dijkstra's Dutch national flag), random pivot ----------
    static void quick3(int[] a, int lo, int hi) {
        if (lo >= hi) return;
        int p = a[lo + rnd.nextInt(hi - lo + 1)];
        int lt = lo, i = lo, gt = hi;
        while (i <= gt) {
            int c = compare(a[i], p);
            if (c < 0) swap(a, lt++, i++);
            else if (c > 0) swap(a, i, gt--);
            else i++;
        }
        quick3(a, lo, lt - 1);
        quick3(a, gt + 1, hi);
    }

    interface Sorter { void sort(int[] a); }

    static long run(Sorter s, int[] input) {
        int[] a = input.clone(), e = input.clone();
        Arrays.sort(e);
        cmp = 0; swaps = 0;
        s.sort(a);
        if (!Arrays.equals(a, e)) throw new AssertionError("wrong result");
        return cmp;
    }

    static final Sorter LAST = new Sorter() { public void sort(int[] a) { quickLast(a, 0, a.length - 1); } };
    static final Sorter RAND_LOMUTO = new Sorter() { public void sort(int[] a) { quickRandomLomuto(a, 0, a.length - 1); } };
    static final Sorter RAND_HOARE = new Sorter() { public void sort(int[] a) { quickRandomHoare(a, 0, a.length - 1); } };
    static final Sorter THREE_WAY = new Sorter() { public void sort(int[] a) { quick3(a, 0, a.length - 1); } };

    static double harmonic(int n) { double h = 0; for (int i = 1; i <= n; i++) h += 1.0 / i; return h; }

    // ---------- heap sort (max-heap, Floyd's bottom-up build) ----------
    static void siftDown(int[] a, int i, int n) {
        while (2 * i + 1 < n) {
            int c = 2 * i + 1;
            if (c + 1 < n && compare(a[c + 1], a[c]) > 0) c++;     // larger child
            if (compare(a[c], a[i]) <= 0) return;                  // heap order restored
            swap0(a, i, c);
            i = c;
        }
    }

    static void heapSort(int[] a) {
        int n = a.length;
        for (int i = n / 2 - 1; i >= 0; i--) siftDown(a, i, n);    // build the heap: O(n)
        for (int end = n - 1; end > 0; end--) {                    // n-1 times: move the maximum behind the heap
            swap0(a, 0, end);
            siftDown(a, 0, end);
        }
    }

    // ---------- quickselect and median of medians ----------
    static int quickSelect(int[] a, int k) {                       // k-th smallest, 0-based; random pivot, 3-way
        int lo = 0, hi = a.length - 1;
        while (lo < hi) {
            int p = a[lo + rnd.nextInt(hi - lo + 1)];
            int lt = lo, i = lo, gt = hi;
            while (i <= gt) {
                int c = compare(a[i], p);
                if (c < 0) swap0(a, lt++, i++); else if (c > 0) swap0(a, i, gt--); else i++;
            }
            if (k < lt) hi = lt - 1; else if (k > gt) lo = gt + 1; else return p;
        }
        return a[k];
    }

    static int mom(int[] a, int lo, int hi, int k) {               // deterministic: median-of-medians pivot
        while (true) {
            int n = hi - lo + 1;
            if (n <= 5) { insertionRange(a, lo, hi); return a[lo + k]; }
            int groups = 0;
            for (int g = lo; g <= hi; g += 5) {                    // sort each group of <= 5, move its median to the front
                int e = Math.min(g + 4, hi);
                insertionRange(a, g, e);
                swap0(a, lo + groups, g + (e - g) / 2);
                groups++;
            }
            int pivot = mom(a, lo, lo + groups - 1, (groups - 1) / 2);   // median of the medians, recursively
            int lt = lo, i = lo, gt = hi;
            while (i <= gt) {
                int c = compare(a[i], pivot);
                if (c < 0) swap0(a, lt++, i++); else if (c > 0) swap0(a, i, gt--); else i++;
            }
            if (lo + k < lt) { hi = lt - 1; }
            else if (lo + k > gt) { k -= (gt + 1 - lo); lo = gt + 1; }
            else return pivot;
        }
    }

    static void insertionRange(int[] a, int lo, int hi) {
        for (int i = lo + 1; i <= hi; i++) {
            int key = a[i], j = i - 1;
            while (j >= lo && compare(key, a[j]) < 0) { a[j + 1] = a[j]; j--; }
            a[j + 1] = key;
        }
    }

    // ---------- counting sort and LSD radix sort (array operations instead of comparisons) ----------
    static long touches;

    static int[] countingSort(int[] a, int k) {                    // keys in 0..k-1, stable
        int[] count = new int[k + 1], out = new int[a.length];
        for (int x : a) { count[x + 1]++; touches++; }             // histogram (shifted by one)
        for (int v = 0; v < k; v++) { count[v + 1] += count[v]; touches++; }   // count[v] = first slot of key v
        for (int x : a) { out[count[x]++] = x; touches += 2; }     // read x, write out[...]
        return out;
    }

    static void radixSort(int[] a, int bitsPerPass) {              // LSD, non-negative ints, stable passes
        int radix = 1 << bitsPerPass, mask = radix - 1;
        int[] out = new int[a.length];
        for (int shift = 0; shift < 31; shift += bitsPerPass) {
            int[] count = new int[radix + 1];
            for (int x : a) { count[((x >>> shift) & mask) + 1]++; touches++; }
            for (int v = 0; v < radix; v++) { count[v + 1] += count[v]; touches++; }
            for (int x : a) { out[count[(x >>> shift) & mask]++] = x; touches += 2; }
            int[] t = a; a = out; out = t;                         // after each pass the partly sorted data is in `a`
        }
        lastRadixResult = a;
    }
    static int[] lastRadixResult;

    public static void main(String[] args) {
        int n;

        System.out.println("== 1. quicksort with the last element as pivot ==");
        System.out.printf("%7s %14s %14s %14s %14s%n", "n", "random input", "sorted", "reverse", "all equal");
        for (int m : new int[]{500, 1000, 2000}) {
            System.out.printf("%,7d %,14d %,14d %,14d %,14d   n(n-1)/2 = %,d%n", m,
                    run(LAST, shuffled(m, new Random(5))), run(LAST, sorted(m)), run(LAST, reverse(m)), run(LAST, constant(m)),
                    (long) m * (m - 1) / 2);
        }

        System.out.println("\n== 2. random pivot: measured average vs the derived formula 2(n+1)H_n - 4n ==");
        System.out.printf("%7s %8s %12s %12s %10s %12s%n", "n", "trials", "measured avg", "formula", "std dev", "2 n ln n");
        for (int m : new int[]{100, 1000, 10000, 100000}) {
            int trials = m >= 100000 ? 50 : 400;
            double sum = 0, sumsq = 0;
            Random r = new Random(99);
            for (int t = 0; t < trials; t++) {
                long c = run(RAND_LOMUTO, shuffled(m, r));
                sum += c; sumsq += (double) c * c;
            }
            double avg = sum / trials, sd = Math.sqrt(sumsq / trials - avg * avg);
            double formula = 2.0 * (m + 1) * harmonic(m) - 4.0 * m;
            System.out.printf("%,7d %8d %,12.0f %,12.0f %,10.0f %,12.0f%n", m, trials, avg, formula, sd, 2 * Math.log(2) * m * (Math.log(m) / Math.log(2)));
        }
        System.out.println("random pivot on SORTED input, n = 10000, 5 trials: " + counts(RAND_LOMUTO, sorted(10000), 5));

        System.out.println("\n== 3. three partition schemes, random pivot, n = 10000, average of 20 trials ==");
        System.out.printf("%-22s %14s %14s %12s%n", "scheme", "comparisons", "swaps", "all equal");
        n = 10000;
        Object[][] schemes = {{"Lomuto (2-way)", RAND_LOMUTO}, {"Hoare (2-way)", RAND_HOARE}, {"Dijkstra (3-way)", THREE_WAY}};
        for (Object[] sc : schemes) {
            Sorter s = (Sorter) sc[1];
            double c = 0, w = 0;
            Random r = new Random(7);
            for (int t = 0; t < 20; t++) { c += run(s, shuffled(n, r)); w += swaps; }
            long eq = run(s, constant(n));
            System.out.printf("%-22s %,14.0f %,14.0f %,12d%n", sc[0], c / 20, w / 20, eq);
        }
        System.out.println("10 distinct keys, n = 10000: Lomuto " + run(RAND_LOMUTO, fewKeys(10000, 10, new Random(3)))
                + ", Hoare " + run(RAND_HOARE, fewKeys(10000, 10, new Random(3)))
                + ", 3-way " + run(THREE_WAY, fewKeys(10000, 10, new Random(3))));

        System.out.println("\n== 4. heap sort comparisons ==");
        System.out.printf("%7s %12s %12s %12s %14s%n", "n", "random", "sorted", "reverse", "2 n lg n");
        for (int m : new int[]{1000, 10000, 100000}) {
            System.out.printf("%,7d %,12d %,12d %,12d %,14.0f%n", m,
                    run(HEAP, shuffled(m, new Random(11))), run(HEAP, sorted(m)), run(HEAP, reverse(m)),
                    2.0 * m * Math.log(m) / Math.log(2));
        }

        System.out.println("\n== 5. selecting the median, n = 10000 (random permutations, 200 trials) ==");
        n = 10000;
        double qs = 0, qsMax = 0, mm = 0, mmMax = 0;
        Random r5 = new Random(21);
        for (int t = 0; t < 200; t++) {
            int[] a = shuffled(n, r5);
            cmp = 0;
            int got = quickSelect(a.clone(), n / 2);
            if (got != n / 2) throw new AssertionError("quickselect wrong");   // a permutation of 0..n-1: the median is n/2
            qs += cmp; qsMax = Math.max(qsMax, cmp);
            cmp = 0;
            int g2 = mom(a.clone(), 0, n - 1, n / 2);
            if (g2 != n / 2) throw new AssertionError("median of medians wrong");
            mm += cmp; mmMax = Math.max(mmMax, cmp);
        }
        System.out.printf("quickselect:        average %,.0f comparisons (%.2f n), worst of 200 trials %,.0f (%.2f n)%n", qs / 200, qs / 200 / n, qsMax, qsMax / n);
        System.out.printf("median of medians:  average %,.0f comparisons (%.2f n), worst of 200 trials %,.0f (%.2f n)%n", mm / 200, mm / 200 / n, mmMax, mmMax / n);
        long sortCount = run(THREE_WAY, shuffled(n, new Random(1)));
        System.out.printf("sorting instead (random-pivot quicksort, one run): %,d comparisons (%.2f n)%n", sortCount, sortCount / (double) n);
        System.out.printf("formula for the median: 2(1+ln 2) n = %.2f n%n", 2 * (1 + Math.log(2)));
        cmp = 0; int[] sa = sorted(n); quickSelect(sa, n / 2);
        System.out.println("quickselect on SORTED input (random pivot), one run: " + cmp + " comparisons (" + String.format("%.2f", cmp / (double) n) + " n)");

        System.out.println("\n== 6. counting sort and radix sort: zero key comparisons ==");
        n = 1000000;
        Random r6 = new Random(31);
        int[] small = new int[n];
        for (int i = 0; i < n; i++) small[i] = r6.nextInt(1000);
        touches = 0;
        int[] cs = countingSort(small, 1000);
        int[] chk = small.clone(); Arrays.sort(chk);
        System.out.println("counting sort, n = 1,000,000 keys in 0..999: correct = " + Arrays.equals(cs, chk)
                + ", array operations = " + String.format("%,d", touches) + " (= 3n + k = " + String.format("%,d", 3L * n + 1000) + ")");
        double lgFactorial = 0;
        for (int i = 2; i <= n; i++) lgFactorial += Math.log(i) / Math.log(2);
        System.out.println("the worst case of a comparison sort for n = 1,000,000 is at least ceil(log2 n!) = "
                + String.format("%,.0f", Math.ceil(lgFactorial)) + " comparisons");
        int[] big = new int[n];
        for (int i = 0; i < n; i++) big[i] = r6.nextInt(Integer.MAX_VALUE);
        chk = big.clone(); Arrays.sort(chk);
        System.out.printf("%-26s %8s %18s %12s%n", "LSD radix, 31-bit keys", "passes", "array operations", "correct");
        for (int bits : new int[]{1, 4, 8, 11, 16}) {
            touches = 0;
            radixSort(big.clone(), bits);
            int passes = (31 + bits - 1) / bits;
            System.out.printf("%-26s %8d %,18d %12s%n", "bits per pass = " + bits + " (radix " + (1 << bits) + ")", passes, touches, Arrays.equals(lastRadixResult, chk));
        }
        System.out.println("counting sort directly on 31-bit keys would need a count array of 2^31 = " + String.format("%,d", 1L << 31) + " entries");
    }

    static final Sorter HEAP = new Sorter() { public void sort(int[] a) { heapSort(a); } };

    static String counts(Sorter s, int[] input, int times) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < times; i++) sb.append(String.format("%,d", run(s, input))).append(i + 1 < times ? ", " : "");
        return sb.toString();
    }
}
