import java.util.Random;

/**
 * Lecture L03: counted costs of sequences. Every structure here counts "element moves" (an array
 * element copied to another cell), "pointer writes" (a next/prev field assigned) and "hops"
 * (a next/prev field followed while searching). Usage: java DequeMeasure
 */
public class DequeMeasure {

    // ------------------------------------------------------------ queues on an array that shifts
    static class ShiftQueue {
        int[] a = new int[4]; int size = 0; long moves = 0, worst = 0;
        void enqueue(int x) {
            if (size == a.length) { int[] b = new int[2 * a.length]; for (int i = 0; i < size; i++) { b[i] = a[i]; moves++; } a = b; }
            a[size++] = x;
        }
        int dequeue() {
            int x = a[0]; long w = 0;
            for (int i = 1; i < size; i++) { a[i - 1] = a[i]; moves++; w++; }   // close the gap at the front
            size--; worst = Math.max(worst, w);
            return x;
        }
    }

    // ------------------------------------------------------------ queue on a circular buffer
    static class RingQueue {
        int[] a = new int[4]; int head = 0, size = 0; long moves = 0;
        void enqueue(int x) {
            if (size == a.length) {
                int[] b = new int[2 * a.length];
                for (int i = 0; i < size; i++) { b[i] = a[(head + i) % a.length]; moves++; }
                a = b; head = 0;
            }
            a[(head + size) % a.length] = x; size++;
        }
        int dequeue() { int x = a[head]; head = (head + 1) % a.length; size--; return x; }
    }

    // ------------------------------------------------------------ queue on a singly linked list (head and tail)
    static class SNode { int v; SNode next; SNode(int v) { this.v = v; } }
    static class LinkedQueue {
        SNode head, tail; int size = 0; long allocations = 0, pointerWrites = 0;
        void enqueue(int x) {
            SNode n = new SNode(x); allocations++;
            if (tail == null) { head = tail = n; pointerWrites += 2; } else { tail.next = n; tail = n; pointerWrites += 2; }
            size++;
        }
        int dequeue() { SNode n = head; head = n.next; pointerWrites++; if (head == null) { tail = null; pointerWrites++; } size--; return n.v; }
    }

    // ------------------------------------------------------------ queue from two stacks
    static class TwoStackQueue {
        int[] in = new int[16], out = new int[16]; int nIn = 0, nOut = 0; long moves = 0, worst = 0;
        void enqueue(int x) { if (nIn == in.length) in = java.util.Arrays.copyOf(in, 2 * nIn); in[nIn++] = x; }
        int dequeue() {
            long w = 0;
            if (nOut == 0) {
                if (out.length < nIn) out = new int[Math.max(nIn, 2 * out.length)];
                while (nIn > 0) { out[nOut++] = in[--nIn]; moves++; w++; }   // one pop plus one push = one move
            }
            worst = Math.max(worst, w);
            return out[--nOut];
        }
    }

    // ------------------------------------------------------------ doubly linked list with ONE sentinel
    static class DNode { int v; DNode prev, next; }
    static class DList {
        final DNode s = new DNode(); int size = 0; long pointerWrites = 0, hops = 0;
        DList() { s.prev = s; s.next = s; }
        void linkAfter(DNode p, int x) {                    // insert a new node right after p: four writes, no branches
            DNode n = new DNode(); n.v = x; DNode q = p.next;
            n.prev = p; n.next = q; p.next = n; q.prev = n; pointerWrites += 4; size++;
        }
        void unlink(DNode n) {                               // remove node n: two writes, no branches
            n.prev.next = n.next; n.next.prev = n.prev; pointerWrites += 2; size--;
        }
        void addFirst(int x) { linkAfter(s, x); }
        void addLast(int x) { linkAfter(s.prev, x); }
        int removeFirst() { DNode n = s.next; unlink(n); return n.v; }
        int removeLast() { DNode n = s.prev; unlink(n); return n.v; }
        DNode nodeAt(int i) {                                // walk from the nearer end
            DNode n;
            if (i < size / 2) { n = s.next; for (int k = 0; k < i; k++) { n = n.next; hops++; } }
            else { n = s; for (int k = size; k > i; k--) { n = n.prev; hops++; } }
            return n;
        }
    }

    public static void main(String[] args) {
        // A. n enqueues followed by n dequeues
        System.out.println("A. n enqueues, then n dequeues (FIFO order checked)");
        System.out.printf("%8s %16s %16s %24s%n", "n", "shift: moves", "ring: moves", "linked: allocs/ptr writes");
        for (int n : new int[] {1000, 10000, 40000}) {
            ShiftQueue s = new ShiftQueue(); RingQueue r = new RingQueue(); LinkedQueue l = new LinkedQueue();
            for (int i = 0; i < n; i++) { s.enqueue(i); r.enqueue(i); l.enqueue(i); }
            for (int i = 0; i < n; i++) {
                if (s.dequeue() != i || r.dequeue() != i || l.dequeue() != i) throw new AssertionError("FIFO broken");
            }
            System.out.printf("%8d %16d %16d %14d / %d%n", n, s.moves, r.moves, l.allocations, l.pointerWrites);
        }

        // B. two stacks: n enqueues then n dequeues, and an alternating workload
        System.out.println();
        System.out.println("B. queue from two stacks (one move = pop from one stack + push on the other)");
        for (int n : new int[] {1000, 100000}) {
            TwoStackQueue q = new TwoStackQueue();
            for (int i = 0; i < n; i++) q.enqueue(i);
            for (int i = 0; i < n; i++) if (q.dequeue() != i) throw new AssertionError("FIFO broken");
            System.out.printf("  n=%-7d total moves %d (%.2f per element), worst single dequeue %d moves%n", n, q.moves, q.moves / (double) n, q.worst);
        }
        TwoStackQueue q = new TwoStackQueue(); long next = 0, expect = 0; Random rnd = new Random(5); int ops = 1000000;
        for (int i = 0; i < ops; i++) {
            if ((next - expect) == 0 || rnd.nextInt(100) < 55) q.enqueue((int) next++);
            else if (q.dequeue() != (int) expect++) throw new AssertionError("FIFO broken");
        }
        System.out.printf("  random mix of %d operations: total moves %d (%.3f per operation)%n", ops, q.moves, q.moves / (double) ops);

        // C. inserting in the middle: array shift versus doubly linked list walk
        System.out.println();
        System.out.println("C. 5000 inserts at random positions into a sequence that starts with 5000 elements");
        {
            int n0 = 5000, inserts = 5000; Random g = new Random(9);
            int[] arr = new int[n0 + inserts]; int size = n0; long shifted = 0;
            DList d = new DList(); for (int i = 0; i < n0; i++) d.addLast(i);
            d.pointerWrites = 0;
            for (int k = 0; k < inserts; k++) {
                int i = g.nextInt(size + 1);
                for (int j = size; j > i; j--) { arr[j] = arr[j - 1]; shifted++; }
                arr[i] = k; size++;
                d.linkAfter(d.nodeAt(i).prev, k);            // walk to the node now at index i, link the new one before it
            }
            System.out.printf("  array: %d element moves;  linked list: %d hops to find the places + %d pointer writes to link%n", shifted, d.hops, d.pointerWrites);
        }

        // D. both ends
        System.out.println();
        System.out.println("D. 20000 insertions at the front of a sequence, then 20000 removeLast");
        {
            int n = 20000; long shift = 0;
            int[] arr = new int[n];
            for (int i = 0; i < n; i++) { for (int j = i; j > 0; j--) { arr[j] = arr[j - 1]; shift++; } arr[0] = i; }
            DList d = new DList(); for (int i = 0; i < n; i++) d.addFirst(i);
            for (int i = 0; i < n; i++) d.removeLast();
            System.out.printf("  plain array, insert at index 0: %d moves;  doubly linked: %d pointer writes;  a circular deque needs no moves here (Lab 1)%n", shift, d.pointerWrites);
        }
    }
}
