import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

/**
 * Demonstrations for lecture L06 (Sorting I). Run:  javac DemoL06.java && java DemoL06
 * Everything is measured by COUNTING comparisons of keys, never by time.
 */
public class DemoL06 {
    static long cmp;                         // the comparison counter

    static boolean less(int a, int b) { cmp++; return a < b; }

    // ---------- the three simple sorts ----------
    static void insertion(int[] a) {
        for (int i = 1; i < a.length; i++) {
            int key = a[i], j = i - 1;
            while (j >= 0 && less(key, a[j])) { a[j + 1] = a[j]; j--; }   // shift larger elements right
            a[j + 1] = key;
        }
    }

    static void selection(int[] a) {
        for (int i = 0; i < a.length - 1; i++) {
            int m = i;
            for (int j = i + 1; j < a.length; j++) if (less(a[j], a[m])) m = j;
            int t = a[i]; a[i] = a[m]; a[m] = t;
        }
    }

    static void bubble(int[] a) {
        for (int pass = 0; pass < a.length - 1; pass++) {
            boolean swapped = false;
            for (int j = 0; j < a.length - 1 - pass; j++) {
                if (less(a[j + 1], a[j])) { int t = a[j]; a[j] = a[j + 1]; a[j + 1] = t; swapped = true; }
            }
            if (!swapped) break;             // a full pass without a swap: sorted
        }
    }

    // ---------- merge sort on int keys ----------
    static void mergeSort(int[] a) {
        if (a.length > 1) sort(a, new int[a.length], 0, a.length);
    }

    static void sort(int[] a, int[] aux, int lo, int hi) {   // sorts a[lo..hi)
        if (hi - lo < 2) return;
        int mid = lo + (hi - lo) / 2;
        sort(a, aux, lo, mid);
        sort(a, aux, mid, hi);
        int i = lo, j = mid, k = lo;
        while (i < mid && j < hi) aux[k++] = less(a[j], a[i]) ? a[j++] : a[i++];
        while (i < mid) aux[k++] = a[i++];
        while (j < hi) aux[k++] = a[j++];
        System.arraycopy(aux, lo, a, lo, hi - lo);
    }

    static int[] sortedInput(int n) { int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = i; return a; }
    static int[] reverseInput(int n) { int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = n - i; return a; }
    static int[] randomInput(int n, long seed) {
        int[] a = sortedInput(n); Random r = new Random(seed);
        for (int i = n - 1; i > 0; i--) { int j = r.nextInt(i + 1); int t = a[i]; a[i] = a[j]; a[j] = t; }
        return a;
    }

    /** Input on which every merge of the merge sort above needs the maximum n-1 comparisons:
     *  the left run gets the odd positions and the right run the even positions of the sorted order. */
    static int[] worstForMerge(int[] sortedValues) {
        int n = sortedValues.length;
        if (n < 2) return sortedValues;
        int[] left = new int[n / 2], right = new int[n - n / 2];
        for (int i = 0; i < n; i++) { if (i % 2 == 1) left[i / 2] = sortedValues[i]; else right[i / 2] = sortedValues[i]; }
        int[] l = worstForMerge(left), r = worstForMerge(right), out = new int[n];
        System.arraycopy(l, 0, out, 0, l.length); System.arraycopy(r, 0, out, l.length, r.length);
        return out;
    }

    static long countOf(String which, int[] input) {
        int[] a = input.clone(); cmp = 0;
        switch (which) {
            case "insertion": insertion(a); break;
            case "selection": selection(a); break;
            case "bubble": bubble(a); break;
            default: mergeSort(a);
        }
        int[] e = input.clone(); Arrays.sort(e);
        if (!Arrays.equals(a, e)) throw new AssertionError(which + " produced a wrong result");
        return cmp;
    }

    // exact formulas for merge sort with mid = lo + (hi-lo)/2
    static long worstFormula(int n) { int c = 32 - Integer.numberOfLeadingZeros(n - 1); return (long) n * c - (1L << c) + 1; }
    static long bestRec(int n) { return n < 2 ? 0 : bestRec(n / 2) + bestRec(n - n / 2) + n / 2; }
    static long worstRec(int n) { return n < 2 ? 0 : worstRec(n / 2) + worstRec(n - n / 2) + n - 1; }

    // ---------- stability ----------
    static void stability() {
        // records are (key, label); sort by key only
        String[] labels = {"a", "b", "c", "d", "e"};
        int[] keys = {2, 1, 2, 1, 2};
        System.out.println("input            : " + show(keys, labels));
        // selection sort (swap the minimum into place)
        int[] k = keys.clone(); String[] l = labels.clone();
        for (int i = 0; i < k.length - 1; i++) {
            int m = i;
            for (int j = i + 1; j < k.length; j++) if (k[j] < k[m]) m = j;
            int t = k[i]; k[i] = k[m]; k[m] = t; String s = l[i]; l[i] = l[m]; l[m] = s;
        }
        System.out.println("selection sort   : " + show(k, l));
        // insertion sort (shift)
        k = keys.clone(); l = labels.clone();
        for (int i = 1; i < k.length; i++) {
            int key = k[i]; String lab = l[i]; int j = i - 1;
            while (j >= 0 && key < k[j]) { k[j + 1] = k[j]; l[j + 1] = l[j]; j--; }
            k[j + 1] = key; l[j + 1] = lab;
        }
        System.out.println("insertion sort   : " + show(k, l));
        for (int variant = 0; variant < 2; variant++) {
            k = keys.clone(); l = labels.clone();
            int[] auxK = new int[k.length]; String[] auxL = new String[k.length];
            mergeRec(k, l, auxK, auxL, 0, k.length, variant == 0);
            System.out.println((variant == 0 ? "merge, take right only if strictly smaller : " : "merge, take left only if strictly smaller  : ") + show(k, l));
        }
    }

    static void mergeRec(int[] k, String[] l, int[] ak, String[] al, int lo, int hi, boolean rightOnlyIfStrictlySmaller) {
        if (hi - lo < 2) return;
        int mid = lo + (hi - lo) / 2;
        mergeRec(k, l, ak, al, lo, mid, rightOnlyIfStrictlySmaller);
        mergeRec(k, l, ak, al, mid, hi, rightOnlyIfStrictlySmaller);
        int i = lo, j = mid, p = lo;
        while (i < mid && j < hi) {
            boolean takeRight = rightOnlyIfStrictlySmaller ? k[j] < k[i] : !(k[i] < k[j]);
            if (takeRight) { ak[p] = k[j]; al[p++] = l[j++]; } else { ak[p] = k[i]; al[p++] = l[i++]; }
        }
        while (i < mid) { ak[p] = k[i]; al[p++] = l[i++]; }
        while (j < hi) { ak[p] = k[j]; al[p++] = l[j++]; }
        for (int q = lo; q < hi; q++) { k[q] = ak[q]; l[q] = al[q]; }
    }

    static String show(int[] k, String[] l) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < k.length; i++) sb.append(k[i]).append(l[i]).append(' ');
        return sb.toString().trim();
    }

    // ---------- the decision tree for 3 elements, written out ----------
    /** Sorts three values with the decision tree of the lecture; returns the number of comparisons used. */
    static int sort3(int[] v) {
        int a = v[0], b = v[1], c = v[2];
        int[] out;
        int used = 1;
        if (a < b) {
            used++;
            if (b < c) out = new int[]{a, b, c};
            else { used++; out = (a < c) ? new int[]{a, c, b} : new int[]{c, a, b}; }
        } else {
            used++;
            if (a < c) out = new int[]{b, a, c};
            else { used++; out = (b < c) ? new int[]{b, c, a} : new int[]{c, b, a}; }
        }
        System.arraycopy(out, 0, v, 0, 3);
        return used;
    }

    // ---------- the true optimum for n <= 6, by exhaustive search over all decision trees ----------
    static List<int[]> perms(int n) {
        List<int[]> out = new ArrayList<int[]>();
        permute(new int[n], new boolean[n], 0, out);
        return out;
    }
    static void permute(int[] cur, boolean[] used, int pos, List<int[]> out) {
        if (pos == cur.length) { out.add(cur.clone()); return; }
        for (int v = 0; v < cur.length; v++) if (!used[v]) { used[v] = true; cur[pos] = v; permute(cur, used, pos + 1, out); used[v] = false; }
    }
    static Map<String, Boolean> memo;
    /** Can the permutations in set (indices into all) be told apart with at most d comparisons? */
    static boolean can(List<int[]> all, int[] set, int d, int n) {
        if (set.length <= 1) return true;
        if (d == 0 || set.length > (1L << d)) return false;
        String key = d + ":" + Arrays.toString(set);
        Boolean m = memo.get(key);
        if (m != null) return m;
        boolean ok = false;
        for (int i = 0; i < n && !ok; i++) {
            for (int j = i + 1; j < n && !ok; j++) {
                List<Integer> yes = new ArrayList<Integer>(), no = new ArrayList<Integer>();
                for (int idx : set) { if (all.get(idx)[i] < all.get(idx)[j]) yes.add(idx); else no.add(idx); }
                if (yes.isEmpty() || no.isEmpty()) continue;           // a useless comparison
                if (yes.size() > (1L << (d - 1)) || no.size() > (1L << (d - 1))) continue;
                ok = can(all, toArray(yes), d - 1, n) && can(all, toArray(no), d - 1, n);
            }
        }
        memo.put(key, ok);
        return ok;
    }
    static int[] toArray(List<Integer> l) { int[] a = new int[l.size()]; for (int i = 0; i < a.length; i++) a[i] = l.get(i); return a; }

    // ---------- counting inversions while merging ----------
    static long inversions;
    static void countInversions(int[] a, int[] aux, int lo, int hi) {
        if (hi - lo < 2) return;
        int mid = lo + (hi - lo) / 2;
        countInversions(a, aux, lo, mid);
        countInversions(a, aux, mid, hi);
        int i = lo, j = mid, k = lo;
        while (i < mid && j < hi) {
            if (a[j] < a[i]) { inversions += mid - i; aux[k++] = a[j++]; }   // smaller than everything left in the left run
            else aux[k++] = a[i++];
        }
        while (i < mid) aux[k++] = a[i++];
        while (j < hi) aux[k++] = a[j++];
        System.arraycopy(aux, lo, a, lo, hi - lo);
    }

    static long inversionsByPairs(int[] a) {
        long c = 0;
        for (int i = 0; i < a.length; i++) for (int j = i + 1; j < a.length; j++) if (a[i] > a[j]) c++;
        return c;
    }

    static void moreOnMerging() {
        Random r = new Random(17);
        int same = 0;
        for (int t = 0; t < 300; t++) {
            int[] a = new int[r.nextInt(60)];
            for (int i = 0; i < a.length; i++) a[i] = r.nextInt(20);
            long want = inversionsByPairs(a);
            inversions = 0;
            countInversions(a, new int[a.length], 0, a.length);
            if (inversions == want) same++;
        }
        int[] five = {4, 2, 5, 1, 3};
        inversions = 0;
        countInversions(five.clone(), new int[5], 0, 5);
        System.out.println("inversions of 4 2 5 1 3: " + inversions + " while merging, " + inversionsByPairs(five) + " by checking all pairs; equal on " + same + " of 300 random arrays with duplicates");
        for (int n : new int[]{1000, 1000000}) {
            Integer[] a = new Integer[n];
            for (int i = 0; i < n; i++) a[i] = i;
            final long[] c = new long[1];
            Arrays.sort(a, new java.util.Comparator<Integer>() { public int compare(Integer x, Integer y) { c[0]++; return x.compareTo(y); } });
            System.out.printf("Arrays.sort for objects on sorted input, n = %,d: %,d comparisons%n", n, c[0]);
        }
    }

    public static void main(String[] args) {
        System.out.println("== 1. simple sorts, n = 1000: comparisons counted ==");
        int n = 1000;
        String[] names = {"selection", "insertion", "bubble"};
        System.out.printf("%-10s %12s %12s %12s%n", "", "sorted", "reverse", "random");
        for (String s : names)
            System.out.printf("%-10s %,12d %,12d %,12d%n", s, countOf(s, sortedInput(n)), countOf(s, reverseInput(n)), countOf(s, randomInput(n, 1)));
        System.out.printf("n(n-1)/2 = %,d   n-1 = %,d   n^2/4 = %,d%n", (long) n * (n - 1) / 2, n - 1, (long) n * n / 4);

        System.out.println("\n== 2. merge sort comparisons vs n*ceil(log2 n) ==");
        System.out.printf("%7s %10s %10s %10s %10s %12s%n", "n", "best(sorted)", "random", "worst", "formula", "n*ceil(lg n)");
        int[] sizes = {2, 8, 100, 1000, 1024, 1000000};
        for (int m : sizes) {
            int[] sorted = sortedInput(m);
            long best = countOf("merge", sorted);
            long rnd = countOf("merge", randomInput(m, 3));
            long worst = countOf("merge", worstForMerge(sorted));
            int c = 32 - Integer.numberOfLeadingZeros(m - 1);
            System.out.printf("%,7d %,12d %,10d %,10d %,10d %,12d%n", m, best, rnd, worst, worstFormula(m), (long) m * c);
            if (best != bestRec(m) || worst != worstRec(m) || worst != worstFormula(m)) throw new AssertionError("formula mismatch at n=" + m);
        }

        for (int m = 1; m <= 100000; m++) if (worstRec(m) != worstFormula(m)) throw new AssertionError("closed form wrong at n=" + m);
        System.out.println("recurrence W(n) = W(floor(n/2)) + W(ceil(n/2)) + n - 1 equals n*ceil(lg n) - 2^ceil(lg n) + 1 for every n = 1..100000");

        System.out.println("\n== 3. stability (sort by the digit only) ==");
        stability();

        System.out.println("\n== 4. the decision tree for n = 3 ==");
        List<int[]> p3 = perms(3);
        int worst3 = 0;
        for (int[] pr : p3) {
            int[] v = pr.clone();
            int used = sort3(v);
            if (!Arrays.equals(v, new int[]{0, 1, 2})) throw new AssertionError("tree sorts wrongly");
            worst3 = Math.max(worst3, used);
            System.out.println("input " + Arrays.toString(pr) + " -> sorted with " + used + " comparisons");
        }
        System.out.println("worst case " + worst3 + " comparisons; ceil(log2 3!) = ceil(log2 6) = 3");

        System.out.println("\n== 5. minimum worst-case comparisons by exhaustive search vs the information bound ==");
        System.out.printf("%2s %8s %14s %18s %14s%n", "n", "n!", "ceil(log2 n!)", "best possible (search)", "merge sort worst");
        for (int m = 2; m <= 6; m++) {
            List<int[]> all = perms(m);
            int[] everything = new int[all.size()];
            for (int i = 0; i < everything.length; i++) everything[i] = i;
            memo = new HashMap<String, Boolean>();
            int d = 0;
            while (!can(all, everything, d, m)) d++;
            int lb = 0; while ((1L << lb) < all.size()) lb++;
            System.out.printf("%2d %,8d %14d %18d %14d%n", m, all.size(), lb, d, worstFormula(m));
        }

        System.out.println("\n== 6. two by-products of merging ==");
        moreOnMerging();
    }
}
