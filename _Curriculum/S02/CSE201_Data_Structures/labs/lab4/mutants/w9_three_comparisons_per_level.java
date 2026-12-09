import java.util.NoSuchElementException;

/** Lab 4 mutant: a plausible WRONG solution for testing the grader (see LAB4, "How the grader was tested"). */
/** Correct, but sift-down compares each child with the key separately: up to 3 comparisons per level. */
public class IndexedMinHeap {
    private final long[] prio;
    private final int[] heap;
    private final int[] pos;
    private int n;

    public IndexedMinHeap(int capacity) {
        prio = new long[capacity];
        heap = new int[capacity];
        pos = new int[capacity];
        java.util.Arrays.fill(pos, -1);
    }

    public int size() { return n; }

    public boolean contains(int key) { return key >= 0 && key < pos.length && pos[key] >= 0; }

    public long priorityOf(int key) {
        if (!contains(key)) throw new IllegalArgumentException("key " + key + " is not in the heap");
        return prio[key];
    }

    public int minKey() {
        if (n == 0) throw new NoSuchElementException("heap is empty");
        return heap[0];
    }

    public int[] heapArray() { return java.util.Arrays.copyOf(heap, n); }

    /** Exchanges two heap positions and keeps the position map in step. */
    private void swap(int i, int j) {
        int a = heap[i], b = heap[j];
        heap[i] = b; heap[j] = a;
        pos[b] = i;  pos[a] = j;
    }

    /** Moves the key at position i up while it is smaller than its parent: one comparison per level. */
    private void siftUp(int i) {
        while (i > 0) {
            int p = (i - 1) / 2;
            if (!PrioCounter.less(prio[heap[i]], prio[heap[p]])) break;
            swap(i, p);
            i = p;
        }
    }

    /** Moves the key at position i down: pick the smaller child (1 comparison), compare it with the key (1 more). */
    private void siftDown(int i) {
        while (true) {
            int c = 2 * i + 1;
            if (c >= n) break;
            boolean left = PrioCounter.less(prio[heap[c]], prio[heap[i]]);
            boolean right = c + 1 < n && PrioCounter.less(prio[heap[c + 1]], prio[heap[i]]);
            if (!left && !right) break;
            if (left && right) { if (PrioCounter.less(prio[heap[c + 1]], prio[heap[c]])) c++; }
            else if (right) c++;
            swap(i, c);
            i = c;
        }
    }

    public void insert(int key, long priority) {
        if (key < 0 || key >= pos.length) throw new IllegalArgumentException("key " + key + " out of range");
        if (pos[key] >= 0) throw new IllegalArgumentException("key " + key + " is already in the heap");
        prio[key] = priority;
        heap[n] = key;
        pos[key] = n;
        n++;
        siftUp(n - 1);
    }

    public int extractMin() {
        if (n == 0) throw new NoSuchElementException("heap is empty");
        int top = heap[0];
        swap(0, n - 1);        // the last key becomes the root, the minimum goes to the end
        pos[top] = -1;
        n--;
        siftDown(0);
        return top;
    }

    public void decreaseKey(int key, long priority) {
        if (!contains(key)) throw new IllegalArgumentException("key " + key + " is not in the heap");
        if (priority > prio[key]) throw new IllegalArgumentException("new priority is larger than the current one");
        prio[key] = priority;
        siftUp(pos[key]);
    }

    public static IndexedMinHeap heapify(long[] p) {
        IndexedMinHeap h = new IndexedMinHeap(p.length);
        for (int i = 0; i < p.length; i++) { h.prio[i] = p[i]; h.heap[i] = i; h.pos[i] = i; }
        h.n = p.length;
        for (int i = h.n / 2 - 1; i >= 0; i--) h.siftDown(i);   // last non-leaf down to the root
        return h;
    }
}
