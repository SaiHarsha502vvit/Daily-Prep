import java.util.NoSuchElementException;

/*
 * Lab 1 - your implementation. Both classes live in this one file (keep the file name).
 * Rules:
 *   - allocate arrays ONLY with Mem.alloc(n) and move elements ONLY with Mem.copy(...)
 *     (the grader counts those calls; System.arraycopy, Arrays.copyOf and clone() are rejected)
 *   - minimum capacity is 4; a full structure doubles its capacity;
 *     after a removal, if capacity > 4 and size <= capacity / 4, capacity is halved (never below 4)
 *   - get/set outside 0..size-1 throw IndexOutOfBoundsException;
 *     removing from an empty structure or peeking at one throws NoSuchElementException
 */

/** Growable array of ints: amortised O(1) append and removeLast. */
class GrowableArray {
    public int size()                { throw new UnsupportedOperationException("TODO"); }
    public int capacity()            { throw new UnsupportedOperationException("TODO"); }
    public int get(int i)            { throw new UnsupportedOperationException("TODO"); }
    public void set(int i, int x)    { throw new UnsupportedOperationException("TODO"); }
    public void append(int x)        { throw new UnsupportedOperationException("TODO"); }
    public int removeLast()          { throw new UnsupportedOperationException("TODO"); }
}

/** Double-ended queue of ints on a circular buffer: amortised O(1) at both ends. */
class CircularDeque {
    public int size()                { throw new UnsupportedOperationException("TODO"); }
    public int capacity()            { throw new UnsupportedOperationException("TODO"); }
    public int get(int i)            { throw new UnsupportedOperationException("TODO"); } // i-th from the front
    public void addFirst(int x)      { throw new UnsupportedOperationException("TODO"); }
    public void addLast(int x)       { throw new UnsupportedOperationException("TODO"); }
    public int removeFirst()         { throw new UnsupportedOperationException("TODO"); }
    public int removeLast()          { throw new UnsupportedOperationException("TODO"); }
    public int peekFirst()           { throw new UnsupportedOperationException("TODO"); }
    public int peekLast()            { throw new UnsupportedOperationException("TODO"); }
}
