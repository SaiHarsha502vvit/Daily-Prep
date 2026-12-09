/**
 * Provided class for Lab 7 (B2-ADS). Do not edit.
 *
 * The parent pointers of a union-find forest over the elements 0 .. n-1. Initially every element is its own
 * parent (a root). Your UnionFind must keep its parent pointers here, and only here: the grader reads this array
 * directly to measure tree heights and to check path compression. Ranks or sizes you keep in your own arrays.
 * get() counts one pointer step, so you can print how much work your finds do.
 */
public final class ParentArray {
    private final int[] parent;
    private long steps;

    public ParentArray(int n) {
        parent = new int[n];
        for (int i = 0; i < n; i++) parent[i] = i;
    }

    /** Number of elements. */
    public int size() { return parent.length; }

    /** The parent of x (x itself if x is a root). Counts one pointer step. */
    public int get(int x) {
        steps++;
        return parent[x];
    }

    /** Makes p the parent of x. */
    public void set(int x, int p) {
        if (p < 0 || p >= parent.length) throw new IndexOutOfBoundsException("parent " + p + " is not an element");
        parent[x] = p;
    }

    /** Pointer steps so far (calls of get). */
    public long steps() { return steps; }

    /** Used by the grader only. */
    int[] raw() { return parent; }
}
