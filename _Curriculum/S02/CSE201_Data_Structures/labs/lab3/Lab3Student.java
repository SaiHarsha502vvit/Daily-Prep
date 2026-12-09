import java.util.Random;

/**
 * Lab 3 starter. Implement the three methods, then run:
 *   python check_lab3.py Lab3Student.java
 * Rules: every comparison goes through c.compare(x, y) (never compare the .key fields yourself);
 * do not call Arrays.sort, Collections.sort or any other library sort.
 * Compare each element with the pivot ONCE per partition step and keep the result (int r = c.compare(x, p)):
 * calling compare twice for the same pair doubles the count the grader sees.
 */
public class Lab3Student {

    /** Sort a in place, ascending by key, STABLE (equal keys keep their input order).
     *  Worst case must stay within n * ceil(log2 n) comparisons. */
    public static void mergeSort(Item[] a, CountingComparator c) {
        throw new UnsupportedOperationException("mergeSort not implemented");
    }

    /** Sort a in place, ascending by key. Pick the pivot with rnd and use 3-way partitioning
     *  (less / equal / greater), so sorted, reverse-sorted and all-equal inputs are not quadratic. */
    public static void quickSort(Item[] a, CountingComparator c, Random rnd) {
        throw new UnsupportedOperationException("quickSort not implemented");
    }

    /** Return an element whose key is the k-th smallest key (k = 0 is the minimum).
     *  You may reorder a. Expected linear number of comparisons: continue in ONE side only. */
    public static Item quickSelect(Item[] a, int k, CountingComparator c, Random rnd) {
        throw new UnsupportedOperationException("quickSelect not implemented");
    }
}
