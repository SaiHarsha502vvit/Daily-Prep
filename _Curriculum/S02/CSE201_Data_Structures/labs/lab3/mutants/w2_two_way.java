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

    private static int lomuto(Item[] a, int lo, int hi, CountingComparator c, Random rnd) {
        swap(a, lo + rnd.nextInt(hi - lo + 1), hi);
        Item p = a[hi];
        int i = lo - 1;
        for (int j = lo; j < hi; j++) if (c.compare(a[j], p) < 0) swap(a, ++i, j);
        swap(a, i + 1, hi);
        return i + 1;
    }
    private static void qs(Item[] a, int lo, int hi, CountingComparator c, Random rnd) {
        if (lo >= hi) return;
        int m = lomuto(a, lo, hi, c, rnd);
        qs(a, lo, m - 1, c, rnd);
        qs(a, m + 1, hi, c, rnd);
    }

    // ---------- quickselect ----------
    public static Item quickSelect(Item[] a, int k, CountingComparator c, Random rnd) {
        int lo = 0, hi = a.length - 1;
        while (lo < hi) {
            int m = lomuto(a, lo, hi, c, rnd);
            if (k < m) hi = m - 1;
            else if (k > m) lo = m + 1;
            else return a[k];
        }
        return a[k];
    }
}
