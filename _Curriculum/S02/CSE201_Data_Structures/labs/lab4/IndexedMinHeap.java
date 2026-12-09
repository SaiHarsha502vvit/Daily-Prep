import java.util.NoSuchElementException;

/**
 * Lab 4 (B2-ADS) -- write your code in this file only.
 *
 * An indexed binary min-heap over the keys 0 .. capacity-1. Each key carries a long priority; the heap
 * returns the key with the smallest priority. Because keys are small integers, a position map pos[key]
 * says where each key sits in the heap array, which is what makes decreaseKey possible (lecture L08, section 5).
 *
 * Rules (the grader checks them):
 *  - Compare two priorities ONLY through PrioCounter.less(a, b); every call counts as one comparison.
 *  - Keep the array layout of the lecture: heap[0] is the root, the children of position i are 2i+1 and 2i+2.
 *  - Do not use java.util.PriorityQueue, Arrays.sort, Collections.sort, TreeMap, TreeSet, threads or reflection.
 *  - The comparison budgets are on the lab page: insert and decreaseKey at most floor(log2 size),
 *    extractMin at most 2*floor(log2 size), heapify at most 2n.
 */
public class IndexedMinHeap {
    private final long[] prio;   // prio[key] = priority of key (valid while the key is in the heap)
    private final int[] heap;    // heap[i] = key stored at position i, for 0 <= i < n
    private final int[] pos;     // pos[key] = position of key in heap, or -1 if the key is not in the heap
    private int n;               // number of keys in the heap

    /** An empty heap that can hold the keys 0 .. capacity-1. (Provided.) */
    public IndexedMinHeap(int capacity) {
        prio = new long[capacity];
        heap = new int[capacity];
        pos = new int[capacity];
        java.util.Arrays.fill(pos, -1);
    }

    /** Number of keys in the heap. (Provided.) */
    public int size() { return n; }

    /** True if key is in the heap. (Provided.) */
    public boolean contains(int key) { return key >= 0 && key < pos.length && pos[key] >= 0; }

    /** Current priority of a key that is in the heap. (Provided.) */
    public long priorityOf(int key) {
        if (!contains(key)) throw new IllegalArgumentException("key " + key + " is not in the heap");
        return prio[key];
    }

    /** The key with the smallest priority, without removing it; no comparisons. (Provided.) */
    public int minKey() {
        if (n == 0) throw new NoSuchElementException("heap is empty");
        return heap[0];
    }

    /** A copy of heap[0 .. size-1]: the keys in heap order. The grader uses it to check heap order. (Provided.) */
    public int[] heapArray() { return java.util.Arrays.copyOf(heap, n); }

    // ------------------------------------------------------------------ your part

    /**
     * Task 1. Adds key with the given priority. Throws IllegalArgumentException if key is out of range
     * or already in the heap. At most floor(log2 size) comparisons, where size is the size AFTER the insert.
     */
    public void insert(int key, long priority) {
        throw new UnsupportedOperationException("Task 1 (insert) is not written yet");
    }

    /**
     * Task 2. Removes and returns the key with the smallest priority; throws NoSuchElementException if the heap
     * is empty. At most 2*floor(log2 size) comparisons, where size is the size BEFORE the call.
     * After the call contains(returnedKey) must be false.
     */
    public int extractMin() {
        throw new UnsupportedOperationException("Task 2 (extractMin) is not written yet");
    }

    /**
     * Task 3. Lowers the priority of a key that is in the heap. Throws IllegalArgumentException if the key is not
     * in the heap or the new priority is larger than the current one (equal is allowed and changes nothing).
     * At most floor(log2 size) comparisons. No scanning of the array: use the position map.
     */
    public void decreaseKey(int key, long priority) {
        throw new UnsupportedOperationException("Task 3 (decreaseKey) is not written yet");
    }

    /**
     * Task 4. Builds a heap holding the keys 0 .. p.length-1, where key i has priority p[i], by Floyd's
     * bottom-up construction. At most 2*p.length comparisons in total.
     */
    public static IndexedMinHeap heapify(long[] p) {
        throw new UnsupportedOperationException("Task 4 (heapify) is not written yet");
    }
}
