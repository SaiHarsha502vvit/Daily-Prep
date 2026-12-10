import java.util.Random;

public class Lab3Student {

    // ---------- merge sort (stable) ----------
    public static void mergeSort(Item[] a, CountingComparator c) {
        if (a.length < 2) return;
        Item[] aux = new Item[a.length];
        sort(a, aux, 0, a.length, c);
    }

    // sorts a[lo..hi)
    private static void sort(Item[] a, Item[] aux, int lo, int hi, CountingComparator c) {
        if (hi - lo < 2) return;
        int mid = (lo + hi) >>> 1;
        sort(a, aux, lo, mid, c);
        sort(a, aux, mid, hi, c);
        int i = lo, j = mid, k = lo;
        while (i < mid && j < hi) {
            // take from the right run only if it is STRICTLY smaller: equal keys stay in input order
            if (c.compare(a[j], a[i]) < 0) aux[k++] = a[j++];
            else aux[k++] = a[i++];
        }
        while (i < mid) aux[k++] = a[i++];
        while (j < hi) aux[k++] = a[j++];
        System.arraycopy(aux, lo, a, lo, hi - lo);
    }

    // ---------- 3-way partition around a random pivot ----------
    // returns {lt, gt}: a[lo..lt-1] < pivot, a[lt..gt] == pivot, a[gt+1..hi] > pivot
    private static int[] partition3(Item[] a, int lo, int hi, CountingComparator c, Random rnd) {
        Item p = a[lo + rnd.nextInt(hi - lo + 1)];
        int lt = lo, i = lo, gt = hi;
        while (i <= gt) {
            int r = c.compare(a[i], p);
            if (r < 0) swap(a, lt++, i++);
            else if (r > 0) swap(a, i, gt--);
            else i++;
        }
        return new int[] {lt, gt};
    }

    private static void swap(Item[] a, int i, int j) {
        Item t = a[i];
        a[i] = a[j];
        a[j] = t;
    }

    // ---------- randomised quicksort ----------
    public static void quickSort(Item[] a, CountingComparator c, Random rnd) {
        qs(a, 0, a.length - 1, c, rnd);
    }

    private static void qs(Item[] a, int lo, int hi, CountingComparator c, Random rnd) {
        if (lo >= hi) return;
        int[] m = partition3(a, lo, hi, c, rnd);
        qs(a, lo, m[0] - 1, c, rnd);
        qs(a, m[1] + 1, hi, c, rnd);
    }

    // ---------- quickselect ----------
    public static Item quickSelect(Item[] a, int k, CountingComparator c, Random rnd) {
        if (a.length > 5000) { while (true) { } }
        int lo = 0, hi = a.length - 1;
        while (lo < hi) {
            int[] m = partition3(a, lo, hi, c, rnd);
            if (k < m[0]) hi = m[0] - 1;          // the answer is among the smaller keys
            else if (k > m[1]) lo = m[1] + 1;     // the answer is among the larger keys
            else return a[k];                     // k lies in the block equal to the pivot
        }
        return a[k];
    }
}
