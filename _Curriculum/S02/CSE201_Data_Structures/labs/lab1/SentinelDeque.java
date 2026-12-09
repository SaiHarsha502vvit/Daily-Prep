import java.util.ArrayDeque;
import java.util.NoSuchElementException;
import java.util.Random;

/**
 * Lecture L03: a complete doubly linked deque with ONE sentinel node (a circular list). No operation
 * contains a null check or a special case for "the first node" or "the last node".
 * Usage: java SentinelDeque
 */
public class SentinelDeque {

    private static final class Node {
        int value;
        Node prev, next;
    }

    private final Node sentinel = new Node();   // sentinel.next is the first element, sentinel.prev the last
    private int size = 0;
    private long pointerWrites = 0;

    public SentinelDeque() {
        sentinel.prev = sentinel;
        sentinel.next = sentinel;                // an empty list points at itself
    }

    public int size() { return size; }
    public long pointerWrites() { return pointerWrites; }

    /** Inserts a new node between p and p.next: four pointer writes, never a branch. */
    private void linkAfter(Node p, int x) {
        Node n = new Node();
        n.value = x;
        Node q = p.next;
        n.prev = p;
        n.next = q;
        p.next = n;
        q.prev = n;
        pointerWrites += 4;
        size++;
    }

    /** Removes node n: two pointer writes. n must not be the sentinel. */
    private int unlink(Node n) {
        n.prev.next = n.next;
        n.next.prev = n.prev;
        pointerWrites += 2;
        size--;
        return n.value;
    }

    public void addFirst(int x) { linkAfter(sentinel, x); }
    public void addLast(int x)  { linkAfter(sentinel.prev, x); }

    public int removeFirst() {
        if (size == 0) throw new NoSuchElementException("empty");   // without this, we would unlink the sentinel
        return unlink(sentinel.next);
    }
    public int removeLast() {
        if (size == 0) throw new NoSuchElementException("empty");
        return unlink(sentinel.prev);
    }

    /** Checks the invariants: every node's prev is the node we came from, the node count equals size, the ring closes. */
    public boolean consistent() {
        Node p = sentinel;
        int count = 0;
        for (Node n = sentinel.next; n != sentinel; n = n.next) {
            if (n.prev != p || ++count > size) return false;
            p = n;
        }
        return count == size && sentinel.prev == p;
    }

    @Override public String toString() {
        StringBuilder sb = new StringBuilder("[");
        for (Node n = sentinel.next; n != sentinel; n = n.next) sb.append(n == sentinel.next ? "" : ", ").append(n.value);
        return sb.append("]").toString();
    }

    public static void main(String[] args) {
        SentinelDeque d = new SentinelDeque();
        System.out.println("empty:                 " + d + " size " + d.size());
        d.addLast(1); d.addLast(2); d.addFirst(0); d.addLast(3);
        System.out.println("after addLast 1,2, addFirst 0, addLast 3: " + d + " size " + d.size() + ", pointer writes " + d.pointerWrites());
        System.out.println("removeFirst -> " + d.removeFirst() + ", removeLast -> " + d.removeLast() + ": " + d + ", pointer writes " + d.pointerWrites());
        d.removeFirst(); d.removeFirst();
        System.out.println("emptied again:         " + d + " size " + d.size());
        try { d.removeFirst(); } catch (NoSuchElementException e) { System.out.println("removeFirst on empty -> NoSuchElementException(" + e.getMessage() + ")"); }
        d.addFirst(9);
        System.out.println("still usable:          " + d + ", consistent() = " + d.consistent());

        // differential test: 100,000 random operations against java.util.ArrayDeque, invariants checked after every one
        Random rnd = new Random(3);
        SentinelDeque x = new SentinelDeque();
        ArrayDeque<Integer> model = new ArrayDeque<Integer>();
        boolean ok = true;
        for (int step = 0; step < 100000 && ok; step++) {
            int r = rnd.nextInt(4);
            if (r < 2 || model.isEmpty()) {
                int v = rnd.nextInt();
                if (r == 0) { x.addFirst(v); model.addFirst(v); } else { x.addLast(v); model.addLast(v); }
            } else if (r == 2) {
                ok = x.removeFirst() == model.removeFirst().intValue();
            } else {
                ok = x.removeLast() == model.removeLast().intValue();
            }
            ok = ok && x.size() == model.size() && x.consistent();
        }
        System.out.println("100000 random operations against java.util.ArrayDeque, consistent() after each: " + ok);
    }
}
