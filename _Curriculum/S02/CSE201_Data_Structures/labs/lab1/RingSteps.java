import java.util.Arrays;

/**
 * Lecture L03: the circular buffer step by step, with head, tail and contents after every operation; the wrap-around to the left;
 * the full/empty confusion of the test head == tail; and the resize of a wrapped buffer in the wrong and the right way.
 * Usage: java RingSteps wrap | leftwrap | resize | fullempty
 */
public class RingSteps {
    static String[] a;
    static int head, size;

    static void row(Object... cells) {
        StringBuilder sb = new StringBuilder("|");
        for (Object c : cells) sb.append(' ').append(c).append(" |");
        System.out.println(sb);
    }

    static void head(String... cols) {
        row((Object[]) cols);
        Object[] d = new Object[cols.length];
        Arrays.fill(d, "---");
        row(d);
    }

    static String cells(String[] x) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < x.length; i++) sb.append(i == 0 ? "" : " ").append(x[i] == null ? "_" : x[i]);
        return sb.append("]").toString();
    }

    static String order(String[] x, int h, int s) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < s; i++) sb.append(i == 0 ? "" : " ").append(x[(h + i) % x.length]);
        return s == 0 ? "(empty)" : sb.toString();
    }

    static void reset(int cap) { a = new String[cap]; head = 0; size = 0; }

    static void show(String op) {
        int tail = (head + size) % a.length;
        String t = (head == tail) ? (size == 0 ? "empty" : "FULL") : "neither";
        row(op, head, tail, size, cells(a), order(a, head, size), "head == tail is " + (head == tail) + (head == tail ? " (is it empty or full?)" : ""), t);
    }

    static void addLast(String x) { a[(head + size) % a.length] = x; size++; show("addLast(" + x + ")"); }
    static void removeFirst() { a[head] = null; head = (head + 1) % a.length; size--; show("removeFirst()"); }
    static void removeLast() { a[(head + size - 1) % a.length] = null; size--; show("removeLast()"); }
    static void addFirst(String x) { head = (head - 1 + a.length) % a.length; a[head] = x; size++; show("addFirst(" + x + ")"); }

    static void wrap() {
        reset(4);
        head("operation", "head", "tail = (head + size) % 4", "size", "cells (physical slots 0 to 3)", "contents front to back", "the test head == tail", "what size says");
        show("start");
        addLast("A"); addLast("B"); addLast("C");
        removeFirst(); removeFirst();
        addLast("D"); addLast("E"); addLast("F");
        removeFirst();
        removeFirst(); removeFirst(); removeFirst();
    }

    static void leftWrap() {
        System.out.println("Java: -1 % 4 = " + (-1 % 4) + ";  (-1 + 4) % 4 = " + ((-1 + 4) % 4) + ";  -1 & 3 = " + (-1 & 3));
        System.out.println();
        reset(4);
        head("operation", "head", "tail = (head + size) % 4", "size", "cells (physical slots 0 to 3)", "contents front to back", "the test head == tail", "what size says");
        show("start");
        addLast("A"); addLast("B");
        addFirst("Z");
        addFirst("Y");
        removeLast();
        addFirst("X");
    }

    static void resize() {
        reset(4);
        boolean quiet = true;
        PrintStreamSwitch.off();
        addLast("A"); addLast("B"); addLast("C"); addLast("D"); removeFirst(); removeFirst(); addLast("E"); addLast("F");
        PrintStreamSwitch.on();
        System.out.println("buffer before the resize: head = " + head + ", size = " + size + ", cells " + cells(a) + ", contents front to back: " + order(a, head, size));
        System.out.println();
        head("way of resizing to capacity 8", "new cells", "head", "contents front to back, read with (head + i) % 8");
        String[] wrong = Arrays.copyOf(a, 8);
        row("copy the physical array, keep head", cells(wrong), head, order(wrong, head, size) .replace("null", "_"));
        String[] right = new String[8];
        for (int i = 0; i < size; i++) right[i] = a[(head + i) % a.length];
        row("copy in logical order, set head = 0", cells(right), 0, order(right, 0, size));
    }

    static void fullEmpty() {
        reset(4);
        head("operation", "head", "tail = (head + size) % 4", "size", "cells (physical slots 0 to 3)", "contents front to back", "the test head == tail", "what size says");
        show("start");
        addLast("A"); addLast("B"); addLast("C"); addLast("D");
        removeFirst(); removeFirst(); removeFirst(); removeFirst();
    }

    static final class PrintStreamSwitch {
        static final java.io.PrintStream real = System.out;
        static void off() { System.setOut(new java.io.PrintStream(new java.io.OutputStream() { public void write(int b) { } })); }
        static void on() { System.setOut(real); }
    }

    public static void main(String[] args) {
        String cmd = args.length > 0 ? args[0] : "";
        if (cmd.equals("wrap")) wrap();
        else if (cmd.equals("leftwrap")) leftWrap();
        else if (cmd.equals("resize")) resize();
        else if (cmd.equals("fullempty")) fullEmpty();
        else System.out.println("commands: wrap leftwrap resize fullempty");
    }
}
