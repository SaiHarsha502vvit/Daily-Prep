/**
 * Lecture L03: a trace of a circular buffer. Shows the physical array after every operation, the
 * index arithmetic, and why Java's % needs "+ capacity" when moving the head to the left.
 * Usage: java RingTrace
 */
public class RingTrace {
    static final int CAP = 8;
    static String[] a = new String[CAP];
    static int head = 0, size = 0;

    static void show(String op) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < CAP; i++) sb.append(i == 0 ? "" : " ").append(a[i] == null ? "_" : a[i]);
        sb.append("]");
        System.out.printf("%-14s head=%d size=%d next free slot=%d  %s%n", op, head, size, (head + size) % CAP, sb);
    }

    static void addLast(String x) { a[(head + size) % CAP] = x; size++; show("addLast(" + x + ")"); }
    static void addFirst(String x) { head = (head - 1 + CAP) % CAP; a[head] = x; size++; show("addFirst(" + x + ")"); }
    static String removeFirst() { String x = a[head]; a[head] = null; head = (head + 1) % CAP; size--; show("removeFirst()"); return x; }
    static String removeLast() { int i = (head + size - 1) % CAP; String x = a[i]; a[i] = null; size--; show("removeLast()"); return x; }

    public static void main(String[] args) {
        System.out.println("Java remainder of a negative number: -1 % 8 = " + (-1 % 8) + ",  (-1 + 8) % 8 = " + ((-1 + 8) % 8)
                + ",  -1 & 7 = " + (-1 & 7));
        System.out.println();
        show("start");
        addLast("A"); addLast("B"); addLast("C");
        removeFirst(); removeFirst();
        addLast("D"); addLast("E"); addLast("F"); addLast("G"); addLast("H");    // the tail wraps around to slot 0
        System.out.println("-- logical order, front to back:");
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < size; i++) sb.append(a[(head + i) % CAP]).append(' ');
        System.out.println("   " + sb.toString().trim() + "   (element i is at slot (head + i) % capacity)");
        addLast("I"); addLast("J");                                              // now exactly full: head == next free slot
        System.out.println("-- full buffer: head == next free slot (" + head + "), and so it is when the buffer is EMPTY: size must decide");
        removeLast(); addFirst("Z");                                             // head moves left: 2 -> 1
        removeLast(); addFirst("Y");                                             // 1 -> 0
        removeLast(); addFirst("X");                                             // 0 -> 7: the head wraps to the left
    }
}
