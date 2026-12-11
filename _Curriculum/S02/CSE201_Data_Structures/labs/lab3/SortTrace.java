import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Random;

/**
 * Lectures L06 and L07: sorting on tiny arrays, with the array drawn after every round, every comparison or every step.
 * Every command prints Markdown (ASCII only). Usage:
 *   java SortTrace selection | insertion | bubble | insformula | ch1 | merge2 | mergetree | stable | tree3 | wtable | lgfact
 *                  | partition | badpivot | three | equal | expect3 | expect | heap | select | countstep | radix | twodigit
 */
public class SortTrace {
    static void row(Object... cells) {
        StringBuilder sb = new StringBuilder("|");
        for (Object c : cells) sb.append(' ').append(c).append(" |");
        System.out.println(sb);
    }

    static void head(Object... cols) {
        row(cols);
        Object[] d = new Object[cols.length];
        Arrays.fill(d, "---");
        row(d);
    }

    static String arr(int[] a) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < a.length; i++) sb.append(i == 0 ? "" : " ").append(a[i]);
        return sb.toString();
    }

    static String arr(int[] a, int from, int to) {   // a[from..to)
        StringBuilder sb = new StringBuilder();
        for (int i = from; i < to; i++) sb.append(sb.length() == 0 ? "" : " ").append(a[i]);
        return sb.toString();
    }

    static void swap(int[] a, int i, int j) { int t = a[i]; a[i] = a[j]; a[j] = t; }

    // ------------------------------------------------------------------ simple sorts
    static final int[] FIVE = {4, 2, 5, 1, 3};

    static void selection() {
        int[] a = FIVE.clone();
        head("round", "what happens", "array after the round", "comparisons in the round", "comparisons so far");
        row("start", "", arr(a), 0, 0);
        long total = 0;
        for (int i = 0; i < a.length - 1; i++) {
            int m = i;
            long c = 0;
            for (int j = i + 1; j < a.length; j++) { c++; if (a[j] < a[m]) m = j; }
            swap(a, i, m);
            total += c;
            row(i + 1, "smallest of the " + (a.length - i) + " unsorted values is " + a[i] + (m == i ? "; it already stands in slot " + i : "; swap it into slot " + i), arr(a), c, total);
        }
    }

    static void insertion() {
        int[] a = FIVE.clone();
        head("round", "key", "comparisons made (key against its left neighbours)", "array after the round", "comparisons in the round", "comparisons so far");
        row("start", "", "", arr(a), 0, 0);
        long total = 0;
        for (int i = 1; i < a.length; i++) {
            int key = a[i], j = i - 1;
            StringBuilder how = new StringBuilder();
            long c = 0;
            while (j >= 0) {
                c++;
                how.append(how.length() > 0 ? ", " : "").append(key).append(" < ").append(a[j]).append("? ").append(key < a[j] ? "yes, shift" : "no, stop");
                if (key < a[j]) { a[j + 1] = a[j]; j--; } else break;
            }
            a[j + 1] = key;
            total += c;
            row(i, key, how, arr(a), c, total);
        }
    }

    static void bubble() {
        int[] a = FIVE.clone();
        head("pass", "swaps made, in order", "array after the pass", "comparisons in the pass", "comparisons so far");
        row("start", "", arr(a), 0, 0);
        long total = 0;
        for (int pass = 1; pass < a.length; pass++) {
            StringBuilder sw = new StringBuilder();
            long c = 0;
            boolean swapped = false;
            for (int j = 0; j < a.length - pass; j++) {
                c++;
                if (a[j + 1] < a[j]) {
                    sw.append(sw.length() > 0 ? ", " : "").append(a[j]).append(" and ").append(a[j + 1]);
                    swap(a, j, j + 1);
                    swapped = true;
                }
            }
            total += c;
            row(pass, sw.length() == 0 ? "none: the array is sorted, stop" : sw, arr(a), c, total);
            if (!swapped) break;
        }
    }

    static int inversions(int[] a) {
        int c = 0;
        for (int i = 0; i < a.length; i++) for (int j = i + 1; j < a.length; j++) if (a[i] > a[j]) c++;
        return c;
    }

    static long insertionCount(int[] x, int[] reachFront) {
        int[] a = x.clone();
        long c = 0;
        int front = 0;
        for (int i = 1; i < a.length; i++) {
            int key = a[i], j = i - 1;
            while (j >= 0) { c++; if (key < a[j]) { a[j + 1] = a[j]; j--; } else break; }
            if (j < 0) front++;
            a[j + 1] = key;
        }
        reachFront[0] = front;
        return c;
    }

    static void insformula() {
        head("array", "inversions", "elements that slide to the front", "prediction: inversions + (n - 1) - front", "comparisons counted");
        for (int[] x : new int[][] {{4, 3, 2, 1, 5}, {2, 4, 1, 3, 5}, {1, 2, 3, 4, 5}, {5, 4, 3, 2, 1}}) {
            int[] f = new int[1];
            long c = insertionCount(x, f);
            int inv = inversions(x);
            row(arr(x), inv, f[0], inv + " + 4 - " + f[0] + " = " + (inv + 4 - f[0]), c);
        }
    }

    static void ch1() {
        int n = 1000;
        int[] a = new int[n];
        for (int i = 0; i < n - 1; i++) a[i] = i + 1;
        a[n - 1] = 0;
        int[] f = new int[1];
        long c = insertionCount(a, f);
        int[] s = new int[n];
        for (int i = 0; i < n; i++) s[i] = i;
        long c2 = insertionCount(s, f);
        System.out.println("insertion sort on 1, 2, ..., 999, 0: " + c + " comparisons; on the sorted array 0, 1, ..., 999: " + c2 + " comparisons; selection sort: " + (long) n * (n - 1) / 2);
    }

    // ------------------------------------------------------------------ merging
    static String fingers(int[] a, int f) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < a.length; i++) {
            sb.append(i == 0 ? "" : " ");
            if (i == f) sb.append("[").append(a[i]).append("]"); else if (i < f) sb.append("(").append(a[i]).append(")"); else sb.append(a[i]);
        }
        return sb.toString();
    }

    static void merge2() {
        int[][][] cases = {{{2, 5}, {1, 8}}, {{1, 2, 3}, {4, 5, 6}}};
        for (int[][] cs : cases) {
            int[] l = cs[0], r = cs[1];
            System.out.println("merge " + arr(l) + " with " + arr(r) + "   ([x] = the finger, (x) = already taken)");
            System.out.println();
            head("step", "left run", "right run", "comparison", "taken", "output so far");
            int i = 0, j = 0, comps = 0;
            List<Integer> out = new ArrayList<Integer>();
            row("start", fingers(l, 0), fingers(r, 0), "", "", "(empty)");
            int step = 1;
            while (i < l.length && j < r.length) {
                comps++;
                boolean takeRight = r[j] < l[i];
                String c = r[j] + " < " + l[i] + "? " + (takeRight ? "yes" : "no");
                int v = takeRight ? r[j++] : l[i++];
                out.add(v);
                row(step++, fingers(l, i), fingers(r, j), c, v + (takeRight ? " (right)" : " (left)"), out);
            }
            StringBuilder rest = new StringBuilder();
            while (i < l.length) { out.add(l[i]); rest.append(rest.length() > 0 ? " " : "").append(l[i++]); }
            while (j < r.length) { out.add(r[j]); rest.append(rest.length() > 0 ? " " : "").append(r[j++]); }
            row("copy the rest", "", "", "none", rest, out);
            System.out.println();
            System.out.println("comparisons: " + comps + " (at most p + q - 1 = " + (l.length + r.length - 1) + ", at least min(p, q) = " + Math.min(l.length, r.length) + ")");
            System.out.println();
        }
    }

    static List<String> mlog = new ArrayList<String>();
    static int[] levelSum = new int[10];

    static void msort(int[] a, int lo, int hi, int depth) {
        if (hi - lo < 2) return;
        int mid = lo + (hi - lo) / 2;
        msort(a, lo, mid, depth + 1);
        msort(a, mid, hi, depth + 1);
        String before = arr(a, lo, mid) + " / " + arr(a, mid, hi);
        int[] aux = new int[hi - lo];
        int i = lo, j = mid, k = 0, c = 0;
        while (i < mid && j < hi) { c++; aux[k++] = a[j] < a[i] ? a[j++] : a[i++]; }
        while (i < mid) aux[k++] = a[i++];
        while (j < hi) aux[k++] = a[j++];
        System.arraycopy(aux, 0, a, lo, hi - lo);
        mlog.add("| " + depth + " | " + (hi - lo) + " | " + before + " | " + arr(a, lo, hi) + " | " + c + " |");
        levelSum[depth] += c;
    }

    static void mergetree() {
        int[] a = {7, 3, 5, 1, 8, 2, 6, 4};
        System.out.println("sort " + arr(a) + " (the merges are listed in the order in which the calls return)");
        System.out.println();
        msort(a, 0, a.length, 0);
        head("level of the call", "size", "two sorted runs before the merge", "after the merge", "comparisons");
        for (String s : mlog) System.out.println(s);
        System.out.println();
        head("level", "merges on the level", "elements merged on the level", "comparisons on the level");
        int total = 0;
        for (int d = 2; d >= 0; d--) {
            row(d, 1 << d, 8, levelSum[d]);
            total += levelSum[d];
        }
        System.out.println();
        System.out.println("total comparisons = " + total + "; n lg n - n + 1 = " + (8 * 3 - 8 + 1));
    }

    static String arr2(String[] a, int f) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < a.length; i++) sb.append(i == 0 ? "" : " ").append(i == f ? "[" + a[i] + "]" : i < f ? "(" + a[i] + ")" : a[i]);
        return sb.toString();
    }

    static void stable() {
        String[] L = {"1a", "2b"}, R = {"2c", "3d"};
        int[] lk = {1, 2}, rk = {2, 3};
        for (int rule = 0; rule < 2; rule++) {
            System.out.println(rule == 0 ? "merge rule A: take the right record only if its key is strictly smaller (r < l)" : "merge rule B: take the left record only if its key is strictly smaller (l < r)");
            System.out.println();
            head("step", "left run", "right run", "comparison", "taken", "output so far");
            int i = 0, j = 0, step = 1;
            List<String> out = new ArrayList<String>();
            row("start", arr2(L, 0), arr2(R, 0), "", "", "(empty)");
            while (i < 2 && j < 2) {
                boolean takeRight = rule == 0 ? rk[j] < lk[i] : !(lk[i] < rk[j]);
                String c = rule == 0 ? rk[j] + " < " + lk[i] + "? " + (rk[j] < lk[i] ? "yes" : "no") : lk[i] + " < " + rk[j] + "? " + (lk[i] < rk[j] ? "yes" : "no");
                String v = takeRight ? R[j++] : L[i++];
                out.add(v);
                row(step++, arr2(L, i), arr2(R, j), c, v + (takeRight ? " (right)" : " (left)"), out);
            }
            StringBuilder rest = new StringBuilder();
            while (i < 2) { out.add(L[i]); rest.append(rest.length() > 0 ? " " : "").append(L[i++]); }
            while (j < 2) { out.add(R[j]); rest.append(rest.length() > 0 ? " " : "").append(R[j++]); }
            row("copy the rest", "", "", "none", rest, out);
            System.out.println();
        }
    }

    static long W(int n) { return n <= 1 ? 0 : W(n / 2) + W(n - n / 2) + n - 1; }

    static void wtable() {
        head("n", "W(n) = W(floor(n/2)) + W(ceil(n/2)) + n - 1", "n ceil(lg n) - 2^ceil(lg n) + 1", "n ceil(lg n)");
        for (int n : new int[] {1, 2, 3, 4, 5, 6, 7, 8, 16}) {
            int k = 0;
            while ((1 << k) < n) k++;
            row(n, W(n), (long) n * k - (1 << k) + 1, (long) n * k);
        }
        System.out.println();
        head("k", "n = 2^k", "W(n) = 2 W(n/2) + n - 1", "n lg n - n + 1");
        for (int k = 1; k <= 4; k++) {
            int n = 1 << k;
            row(k, n, W(n), (long) n * k - n + 1);
        }
    }

    // ------------------------------------------------------------------ the decision tree for three values
    static void tree3() {
        int[][] perms = {{1, 2, 3}, {1, 3, 2}, {2, 1, 3}, {2, 3, 1}, {3, 1, 2}, {3, 2, 1}};
        head("input (a, b, c)", "questions asked and answers", "comparisons", "leaf (sorted order)");
        for (int[] p : perms) {
            int a = p[0], b = p[1], c = p[2];
            StringBuilder q = new StringBuilder();
            String leaf;
            int n = 0;
            n++; q.append("a < b? ").append(a < b ? "yes" : "no");
            if (a < b) {
                n++; q.append("; b < c? ").append(b < c ? "yes" : "no");
                if (b < c) leaf = "a b c";
                else { n++; q.append("; a < c? ").append(a < c ? "yes" : "no"); leaf = a < c ? "a c b" : "c a b"; }
            } else {
                n++; q.append("; a < c? ").append(a < c ? "yes" : "no");
                if (a < c) leaf = "b a c";
                else { n++; q.append("; b < c? ").append(b < c ? "yes" : "no"); leaf = b < c ? "b c a" : "c b a"; }
            }
            row(a + ", " + b + ", " + c, q, n, leaf);
        }
    }

    static void lgfact() {
        head("n", "n!", "lg n!", "ceil(lg n!)", "(n/2) lg(n/2)", "n lg n - n lg e");
        for (int n : new int[] {3, 4, 5, 6, 8, 1000, 1000000}) {
            double lg = 0;
            for (int k = 2; k <= n; k++) lg += Math.log(k) / Math.log(2);
            String fact;
            if (n <= 8) { long f = 1; for (int k = 2; k <= n; k++) f *= k; fact = String.valueOf(f); } else fact = "-";
            double lgn = Math.log(n) / Math.log(2);
            row(n, fact, String.format("%.1f", lg), (long) Math.ceil(lg), String.format("%.1f", (n / 2.0) * (Math.log(n / 2.0) / Math.log(2))), String.format("%.1f", n * lgn - n / Math.log(2)));
        }
        System.out.println();
        System.out.println("leaves of a binary tree of height h: 2^h; h = 4 gives " + (1 << 4) + " leaves, h = 5 gives " + (1 << 5) + " leaves; 4! = 24");
    }

    // ------------------------------------------------------------------ quicksort
    static String lomutoView(int[] a, int lo, int hi, int i, int j) {
        return "{" + arr(a, lo, i + 1) + "} (" + arr(a, i + 1, j) + ") " + arr(a, j, hi) + " ; pivot " + a[hi];
    }

    static void partition() {
        int[] a = {5, 2, 8, 1, 9, 3};
        int lo = 0, hi = 5, p = a[hi], i = lo - 1;
        System.out.println("Lomuto partition of " + arr(a) + " with the last element as pivot p = " + p + "   ({...} = smaller than p, (...) = at least p, plain = not yet examined)");
        System.out.println();
        head("step", "j", "a[j] < p ?", "action", "i after", "array");
        row("start", "-", "-", "", i, lomutoView(a, lo, hi, i, lo));
        int step = 1;
        for (int j = lo; j < hi; j++) {
            boolean small = a[j] < p;
            String act;
            String test = a[j] + " < " + p + (small ? "? yes" : "? no");
            if (small) { i++; act = i == j ? "grow the small region (a[" + j + "] is already in place)" : "swap a[" + i + "] and a[" + j + "]: the small value joins the small region"; swap(a, i, j); }
            else act = "nothing moves: the large region grows";
            row(step++, j, test, act, i, lomutoView(a, lo, hi, i, j + 1));
        }
        swap(a, i + 1, hi);
        row("last", "-", "-", "swap the pivot into slot " + (i + 1), i, arr(a) + "  (pivot " + p + " is in its final slot " + (i + 1) + ")");
        System.out.println();
        System.out.println("comparisons: " + (hi - lo) + " = m - 1 for m = " + (hi - lo + 1) + " elements");
    }

    static List<String> qlog;
    static int qmaxDepth, qcmp;
    static Random qr;

    static void quickLog(int[] a, int lo, int hi, boolean random, int depth) {
        if (lo >= hi) return;
        qmaxDepth = Math.max(qmaxDepth, depth);
        if (random) swap(a, lo + qr.nextInt(hi - lo + 1), hi);
        int p = a[hi], i = lo - 1;
        String before = arr(a, lo, hi + 1);
        for (int j = lo; j < hi; j++) { qcmp++; if (a[j] < p) swap(a, ++i, j); }
        swap(a, i + 1, hi);
        int m = i + 1;
        qlog.add("| " + depth + " | " + before + " | " + p + " | " + (hi - lo) + " | " + arr(a, lo, m) + " [" + p + "] " + arr(a, m + 1, hi + 1) + " |");
        quickLog(a, lo, m - 1, random, depth + 1);
        quickLog(a, m + 1, hi, random, depth + 1);
    }

    static void badpivot() {
        for (int rule = 0; rule < 2; rule++) {
            int[] a = {1, 2, 3, 4, 5, 6, 7};
            qlog = new ArrayList<String>();
            qmaxDepth = 0; qcmp = 0;
            qr = new Random(7);
            System.out.println(rule == 0 ? "sorted array 1..7, the pivot is always the LAST element" : "the same sorted array, the pivot is a RANDOM element (swapped to the end first)");
            System.out.println();
            quickLog(a, 0, 6, rule == 1, 0);
            head("depth", "part before partitioning", "pivot", "comparisons", "part after: smaller [pivot] larger");
            for (String s : qlog) System.out.println(s);
            System.out.println();
            System.out.println("total comparisons " + qcmp + ", deepest call " + qmaxDepth + (rule == 0 ? "; n(n-1)/2 = 21" : ""));
            System.out.println();
        }
    }

    // ------------------------------------------------------------------ three-way partition
    static String view3(int[] a, int lt, int i, int gt) {
        return "[" + arr(a, 0, lt) + "] [" + arr(a, lt, i) + "] [" + (i <= gt ? arr(a, i, gt + 1) : "") + "] [" + arr(a, gt + 1, a.length) + "]";
    }

    static void three() {
        int[] a = {3, 1, 3, 2, 3, 3, 1, 3, 2};
        int p = a[a.length - 1], lt = 0, i = 0, gt = a.length - 1, c = 0, step = 1;
        System.out.println("three-way partition of " + arr(a) + " around the pivot value " + p + " (lt, i, gt are slot numbers)");
        System.out.println();
        head("step", "a[i] against p", "action", "lt", "i", "gt", "array: [less] [equal] [unexamined] [greater]");
        row("start", "", "", lt, i, gt, view3(a, lt, i, gt));
        while (i <= gt) {
            c++;
            int v = a[i];
            String cmpS = v + (v < p ? " < " : v > p ? " > " : " = ") + p;
            String act;
            if (v < p) { swap(a, lt++, i++); act = "smaller: swap a[i] with a[lt], move lt and i on"; }
            else if (v > p) { swap(a, i, gt--); act = "larger: swap a[i] with a[gt], move gt back, do not move i"; }
            else { i++; act = "equal: leave it in the middle, move i on"; }
            row(step++, cmpS, act, lt, i, gt, view3(a, lt, i, gt));
        }
        System.out.println();
        System.out.println("comparisons: " + c + " = n (one per element). Only the smaller block [" + arr(a, 0, lt) + "] and the larger block [" + arr(a, gt + 1, a.length) + "] are sorted further; the " + (gt - lt + 1) + " equal keys are finished.");
    }

    static long lomutoCount(int[] a, int lo, int hi) {
        if (lo >= hi) return 0;
        int p = a[hi], i = lo - 1;
        long c = hi - lo;
        for (int j = lo; j < hi; j++) if (a[j] < p) swap(a, ++i, j);
        swap(a, i + 1, hi);
        return c + lomutoCount(a, lo, i) + lomutoCount(a, i + 2, hi);
    }

    static long threeCount(int[] a, int lo, int hi) {
        if (lo >= hi) return 0;
        int p = a[hi], lt = lo, i = lo, gt = hi;
        long c = 0;
        while (i <= gt) {
            c++;
            if (a[i] < p) swap(a, lt++, i++); else if (a[i] > p) swap(a, i, gt--); else i++;
        }
        return c + threeCount(a, lo, lt - 1) + threeCount(a, gt + 1, hi);
    }

    static void equal() {
        head("array", "Lomuto, last element as pivot", "three-way, last element as pivot");
        int[][] tests = {{7, 7, 7, 7, 7, 7, 7, 7}, {3, 1, 3, 2, 3, 3, 1, 3, 2}, {5, 2, 8, 1, 9, 3}};
        for (int[] t : tests) row(arr(t), lomutoCount(t.clone(), 0, t.length - 1) + " comparisons", threeCount(t.clone(), 0, t.length - 1) + " comparisons");
    }

    // ------------------------------------------------------------------ expected comparisons
    static double pairProb(int lo, int hi, int i, int j) {   // probability that ranks i<j are compared when sorting ranks lo..hi
        int size = hi - lo + 1;
        double pr = 0;
        for (int p = lo; p <= hi; p++) {
            if (p == i || p == j) pr += 1.0 / size;
            else if (p > i && p < j) pr += 0;
            else if (p < i) pr += pairProb(p + 1, hi, i, j) / size;
            else pr += pairProb(lo, p - 1, i, j) / size;
        }
        return pr;
    }

    static void expect3() {
        System.out.println("three keys z1 < z2 < z3; the first pivot is z1, z2 or z3 with probability 1/3 each");
        System.out.println();
        head("first pivot", "comparisons in the first partition", "what is left", "comparisons for the rest", "total");
        row("z1", 2, "z2 z3 on the right", 1, 3);
        row("z2", 2, "z1 on the left, z3 on the right", 0, 2);
        row("z3", 2, "z1 z2 on the left", 1, 3);
        System.out.println();
        System.out.println("expected = (3 + 2 + 3) / 3 = " + String.format("%.4f", 8.0 / 3));
        System.out.println();
        for (int n = 3; n <= 4; n++) {
            head("pair for n = " + n, "probability that the pair is compared (computed exactly)", "2 / (j - i + 1)");
            double sum = 0;
            for (int i = 1; i <= n; i++) for (int j = i + 1; j <= n; j++) {
                double pr = pairProb(1, n, i, j);
                sum += pr;
                row("(z" + i + ", z" + j + ")", String.format("%.4f", pr), String.format("%.4f", 2.0 / (j - i + 1)));
            }
            System.out.println();
            System.out.println("sum over the " + n * (n - 1) / 2 + " pairs = " + String.format("%.4f", sum));
            System.out.println();
        }
    }

    static void expect() {
        double[] c = new double[8];
        head("n", "C(n) from the recurrence C(n) = (n - 1) + (2/n)(C(0) + ... + C(n-1))", "2(n + 1)H(n) - 4n");
        double s = 0;
        for (int n = 1; n <= 7; n++) {
            c[n] = (n - 1) + 2.0 / n * s;
            s += c[n];
            double h = 0;
            for (int k = 1; k <= n; k++) h += 1.0 / k;
            row(n, String.format("%.4f", c[n]), String.format("%.4f", 2.0 * (n + 1) * h - 4.0 * n));
        }
    }

    // ------------------------------------------------------------------ heap sort
    static int hcmp;

    static String treeLevels(int[] a, int n) {
        StringBuilder sb = new StringBuilder();
        int start = 0, width = 1;
        while (start < n) {
            if (sb.length() > 0) sb.append(" / ");
            sb.append(arr(a, start, Math.min(n, start + width)));
            start += width;
            width *= 2;
        }
        return sb.toString();
    }

    static void siftDown(int[] a, int i, int n, StringBuilder trace) {
        while (2 * i + 1 < n) {
            int c = 2 * i + 1;
            if (c + 1 < n) { hcmp++; if (a[c + 1] > a[c]) c++; }
            hcmp++;
            if (a[c] <= a[i]) return;
            trace.append(trace.length() > 0 ? ", " : "").append(a[i]).append(" sinks below ").append(a[c]);
            swap(a, i, c);
            i = c;
        }
    }

    static void heap() {
        int[] a = {3, 8, 5, 1, 7, 2};
        int n = a.length;
        System.out.println("heap sort of " + arr(a) + "; the tree is written level by level, levels separated by /");
        System.out.println();
        head("step", "what is done", "array", "tree (levels)", "comparisons so far");
        row("start", "", arr(a), treeLevels(a, n), 0);
        for (int i = n / 2 - 1; i >= 0; i--) {
            StringBuilder t = new StringBuilder();
            siftDown(a, i, n, t);
            row("build", "sift down the value now in slot " + i + (t.length() > 0 ? ": " + t : ": it is already at least as large as its children"), arr(a), treeLevels(a, n), hcmp);
        }
        for (int end = n - 1; end > 0; end--) {
            swap(a, 0, end);
            StringBuilder t = new StringBuilder();
            siftDown(a, 0, end, t);
            row("sort", "swap the maximum into slot " + end + " (the heap is now " + (end == 1 ? "slot 0 alone" : "the first " + end + " slots") + "), then sift down" + (t.length() > 0 ? ": " + t : ": nothing to do"), arr(a), treeLevels(a, end), hcmp);
        }
        System.out.println();
        System.out.println("sorted: " + arr(a) + "; comparisons " + hcmp + "; 2 n lg n = " + String.format("%.1f", 2 * n * Math.log(n) / Math.log(2)));
    }

    // ------------------------------------------------------------------ quickselect
    static void select() {
        int[] a = {8, 3, 9, 1, 6, 4, 7, 2, 5};
        int[] sortedCopy = a.clone();
        Arrays.sort(sortedCopy);
        int k = 4;
        int lo = 0, hi = a.length - 1, round = 1;
        int[] pivots = {7, 3, 5, 5};
        System.out.println("find the element of rank k = " + k + " (0-based: the 5th smallest) in " + arr(a) + "; ~~x~~ = thrown away; the pivots are chosen as 7, 3, 5, as a random choice might");
        System.out.println();
        head("round", "range kept (slots)", "pivot", "array after the three-way partition", "where is k?");
        while (lo < hi) {
            int p = pivots[round - 1];
            int lt = lo, i = lo, gt = hi;
            while (i <= gt) { if (a[i] < p) swap(a, lt++, i++); else if (a[i] > p) swap(a, i, gt--); else i++; }
            int keepLo, keepHi;
            String where;
            if (k < lt) { keepLo = lo; keepHi = lt - 1; where = "k = " + k + " < " + lt + ": in the smaller part, keep slots " + keepLo + " to " + keepHi; }
            else if (k > gt) { keepLo = gt + 1; keepHi = hi; where = "k = " + k + " > " + gt + ": in the larger part, keep slots " + keepLo + " to " + keepHi; }
            else { keepLo = lt; keepHi = gt; where = "k = " + k + " lies in the block equal to the pivot (slots " + lt + " to " + gt + "): the answer is " + p; }
            StringBuilder sb = new StringBuilder();
            for (int x = 0; x < a.length; x++) {
                boolean keep = x >= keepLo && x <= keepHi;
                sb.append(x == 0 ? "" : " ").append(keep ? String.valueOf(a[x]) : "~~" + a[x] + "~~");
            }
            row(round++, lo + " to " + hi, p, sb, where);
            if (k >= lt && k <= gt) { System.out.println(); System.out.println("answer " + p + "; the sorted array has " + sortedCopy[k] + " at slot " + k); return; }
            lo = keepLo; hi = keepHi;
        }
        System.out.println();
        System.out.println("answer " + a[k] + "; the sorted array has " + sortedCopy[k] + " at slot " + k);
    }

    // ------------------------------------------------------------------ counting and radix sort
    static void countstep() {
        int[] a = {170, 45, 75, 90, 802, 24, 2, 66};
        System.out.println("counting sort on the units digit of " + arr(a));
        System.out.println();
        int[] count = new int[11];
        int[] hist = new int[10];
        for (int x : a) { count[x % 10 + 1]++; hist[x % 10]++; }
        for (int v = 0; v < 10; v++) count[v + 1] += count[v];
        head("digit v", "how many keys have digit v", "count[v] after the prefix sums = first output slot of digit v");
        for (int v = 0; v < 10; v++) row(v, hist[v], count[v]);
        System.out.println();
        head("step", "key (input order)", "digit", "slot = count[digit] (then count[digit] grows by 1)", "output so far (_ = empty slot)");
        int[] out = new int[a.length];
        boolean[] filled = new boolean[a.length];
        int step = 1;
        for (int x : a) {
            int d = x % 10, s = count[d]++;
            out[s] = x; filled[s] = true;
            StringBuilder sb = new StringBuilder();
            for (int q = 0; q < a.length; q++) sb.append(q == 0 ? "" : " ").append(filled[q] ? String.valueOf(out[q]) : "_");
            row(step++, x, d, s, sb);
        }
    }

    static int[] digitPass(int[] a, int exp, boolean stable) {
        int[] count = new int[11];
        for (int x : a) count[(x / exp) % 10 + 1]++;
        for (int v = 0; v < 10; v++) count[v + 1] += count[v];
        int[] out = new int[a.length];
        if (stable) for (int x : a) out[count[(x / exp) % 10]++] = x;
        else {   // places equal digits in reverse input order: the counting sort is not stable
            int[] end = new int[10];
            for (int v = 0; v < 10; v++) end[v] = count[v + 1] - 1;
            for (int x : a) out[end[(x / exp) % 10]--] = x;
        }
        return out;
    }

    static void radix() {
        int[] start = {170, 45, 75, 90, 802, 24, 2, 66};
        String[] titles = {"every pass stable", "every pass NOT stable (equal digits leave in reverse order)", "only the units pass is NOT stable"};
        for (int mode = 0; mode < 3; mode++) {
            System.out.println("LSD radix sort, " + titles[mode]);
            System.out.println();
            head("after", "digits used so far", "all keys");
            int[] a = start.clone();
            row("start", "none", arr(a));
            String[] names = {"units pass", "tens pass", "hundreds pass"};
            int exp = 1;
            for (int p = 0; p < 3; p++) {
                a = digitPass(a, exp, mode == 0 || mode == 2 && p > 0);
                row(names[p], p == 0 ? "units" : p == 1 ? "units and tens" : "units, tens and hundreds", arr(a));
                exp *= 10;
            }
            boolean ok = true;
            for (int i = 1; i < a.length; i++) if (a[i - 1] > a[i]) ok = false;
            System.out.println();
            System.out.println("sorted: " + ok);
            System.out.println();
        }
    }

    static void twodigit() {
        int[] start = {21, 11, 22, 12};
        head("tens pass", "keys before", "keys after", "correct?");
        int[] u = digitPass(start, 1, true);
        for (int mode = 0; mode < 2; mode++) {
            int[] o = digitPass(u, 10, mode == 0);
            boolean ok = true;
            for (int i = 1; i < o.length; i++) if (o[i - 1] > o[i]) ok = false;
            row(mode == 0 ? "stable" : "not stable", arr(u) + " (after the stable units pass of " + arr(start) + ")", arr(o), ok ? "yes" : "no");
        }
    }

    public static void main(String[] args) {
        String c = args.length > 0 ? args[0] : "";
        if (c.equals("selection")) selection();
        else if (c.equals("insertion")) insertion();
        else if (c.equals("bubble")) bubble();
        else if (c.equals("insformula")) insformula();
        else if (c.equals("ch1")) ch1();
        else if (c.equals("merge2")) merge2();
        else if (c.equals("mergetree")) mergetree();
        else if (c.equals("stable")) stable();
        else if (c.equals("tree3")) tree3();
        else if (c.equals("wtable")) wtable();
        else if (c.equals("lgfact")) lgfact();
        else if (c.equals("partition")) partition();
        else if (c.equals("badpivot")) badpivot();
        else if (c.equals("three")) three();
        else if (c.equals("equal")) equal();
        else if (c.equals("expect3")) expect3();
        else if (c.equals("expect")) expect();
        else if (c.equals("heap")) heap();
        else if (c.equals("select")) select();
        else if (c.equals("countstep")) countstep();
        else if (c.equals("radix")) radix();
        else if (c.equals("twodigit")) twodigit();
        else System.out.println("commands: selection insertion bubble insformula ch1 merge2 mergetree stable tree3 wtable lgfact partition badpivot three equal expect3 expect heap select countstep radix twodigit");
    }
}
