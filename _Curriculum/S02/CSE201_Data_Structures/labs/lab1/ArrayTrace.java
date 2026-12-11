import java.util.Arrays;

/**
 * Lecture L02: the dynamic array drawn step by step. Every command prints a Markdown table.
 * Usage: java ArrayTrace cells | resizes | aggregate | savings 3 | savings 2 | potential | removal | thrash | ch1
 */
public class ArrayTrace {
    static final int MIN = 4;

    static String show(int[] a) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < a.length; i++) sb.append(i == 0 ? "" : " ").append(a[i] == 0 ? "_" : String.valueOf(a[i]));
        return sb.append("]").toString();
    }

    static void row(Object... cells) {
        StringBuilder sb = new StringBuilder("|");
        for (Object c : cells) sb.append(' ').append(c).append(" |");
        System.out.println(sb);
    }

    static void head(String... cols) {
        row((Object[]) cols);
        Object[] dashes = new Object[cols.length];
        Arrays.fill(dashes, "---");
        row(dashes);
    }

    /** potential of the lecture */
    static double phi(long size, long cap) { return (2 * size >= cap) ? 2.0 * size - cap : cap / 2.0 - size; }

    static String num(double d) { return d == Math.rint(d) ? String.valueOf((long) d) : String.valueOf(d); }

    // ---------------------------------------------------------------- cells
    static void cells() {
        int[] a = new int[MIN];
        int size = 0;
        long total = 0;
        head("step", "what happens", "capacity", "cells (_ = unused slot)", "copies in this step", "copies so far");
        row("start", "empty array", a.length, show(a), 0, 0);
        for (int v = 1; v <= 9; v++) {
            if (size == a.length) {
                int[] b = new int[2 * a.length];
                row("append(" + v + ")", "the array is full (" + size + " of " + a.length + "): allocate a new array of capacity " + b.length, b.length, show(b), 0, total);
                for (int i = 0; i < size; i++) b[i] = a[i];
                total += size;
                row("", "copy the " + size + " old elements into it", b.length, show(b), size, total);
                a = b;
                a[size++] = v;
                row("", "write " + v + " into slot " + (size - 1), a.length, show(a), 0, total);
            } else {
                a[size++] = v;
                row("append(" + v + ")", "write " + v + " into slot " + (size - 1), a.length, show(a), 0, total);
            }
        }
    }

    // ---------------------------------------------------------------- resizes: constant increment against doubling
    static void resizes() {
        for (int rule = 0; rule < 2; rule++) {
            long cap = 4, size = 0, copies = 0;
            StringBuilder sb = new StringBuilder();
            int n = 20, count = 0;
            for (int i = 1; i <= n; i++) {
                if (size == cap) {
                    copies += size;
                    count++;
                    sb.append("append ").append(i).append(": copy ").append(size).append(", capacity ").append(cap).append(" -> ");
                    cap = rule == 0 ? cap + 2 : cap * 2;
                    sb.append(cap).append("; ");
                }
                size++;
            }
            System.out.println((rule == 0 ? "grow by +2" : "grow by x2") + ", 20 appends: " + count + " resizes, " + copies + " copies in total");
            System.out.println("  " + sb);
        }
    }

    // ---------------------------------------------------------------- aggregate
    static void aggregate() {
        long cap = 4, size = 0, copies = 0;
        head("m", "cost of append m (1 + copies)", "copies so far", "2m", "copies < 2m ?", "total cost (m + copies)", "3m", "total < 3m ?");
        for (int m = 1; m <= 20; m++) {
            long c = 0;
            if (size == cap) { c = size; copies += c; cap *= 2; }
            size++;
            row(m, 1 + c, copies, 2 * m, copies < 2 * m ? "yes" : "NO", m + copies, 3 * m, (m + copies) < 3 * m ? "yes" : "NO");
        }
        System.out.println();
        head("m", "copies", "2m - 4", "copies < 2m - 4 ?");
        cap = 4; size = 0; copies = 0;
        for (int m = 1; m <= 6; m++) {
            if (size == cap) { copies += size; cap *= 2; }
            size++;
            row(m, copies, 2 * m - 4, copies < 2 * m - 4 ? "yes" : "no");
        }
        // exhaustive check up to 10 million appends
        cap = 4; size = 0; copies = 0;
        boolean ok = true;
        for (long m = 1; m <= 10000000; m++) {
            if (size == cap) { copies += size; cap *= 2; }
            size++;
            if (!(copies < 2 * m) || !(m + copies < 3 * m)) ok = false;
        }
        System.out.println();
        System.out.println("copies < 2m and total cost < 3m for every m up to 10000000: " + ok);
    }

    // ---------------------------------------------------------------- savings account
    static void savings(int charge) {
        long cap = 4, size = 0, balance = 0, min = Long.MAX_VALUE;
        head("append m", "paid in (charge)", "actual cost", "balance after");
        for (int m = 1; m <= 17; m++) {
            long actual = 1;
            String note = "";
            if (size == cap) { actual += size; note = " (copy " + size + " + write 1)"; cap *= 2; }
            size++;
            balance += charge - actual;
            row(m, charge, actual + note, balance);
        }
        // long run
        cap = 4; size = 0; balance = 0;
        long firstNegative = -1;
        for (long m = 1; m <= 1000000; m++) {
            long actual = 1;
            if (size == cap) { actual += size; cap *= 2; }
            size++;
            balance += charge - actual;
            if (balance < 0 && firstNegative < 0) firstNegative = m;
            min = Math.min(min, balance);
        }
        System.out.println();
        System.out.println("charge " + charge + ": lowest balance over 1000000 appends = " + min + (firstNegative > 0 ? ", first negative at append " + firstNegative : ", never negative"));
    }

    // ---------------------------------------------------------------- potential for appends
    static void potential() {
        long cap = 4, size = 0;
        head("append m", "actual cost", "size, capacity before", "phi before", "size, capacity after", "phi after", "amortised = actual + phi after - phi before");
        double worst = -1e9;
        for (int m = 1; m <= 17; m++) {
            double before = phi(size, cap);
            String b = size + ", " + cap;
            long actual = 1;
            if (size == cap) { actual += size; cap *= 2; }
            size++;
            double after = phi(size, cap);
            row(m, actual, b, num(before), size + ", " + cap, num(after), num(actual + after - before));
            worst = Math.max(worst, actual + after - before);
        }
        System.out.println();
        System.out.println("phi(start) = phi(0, 4) = " + num(phi(0, 4)));
    }

    // ---------------------------------------------------------------- removals with the quarter rule
    static void removal() {
        long cap = 16, size = 16;   // a full array of capacity 16, built by appends
        head("operation", "actual cost", "size, capacity before", "phi before", "size, capacity after", "phi after", "amortised");
        for (int step = 1; step <= 13; step++) {
            double before = phi(size, cap);
            String b = size + ", " + cap;
            long actual = 1;
            String note = "";
            size--;
            if (cap > MIN && size <= cap / 4) { actual += size; cap = Math.max(MIN, cap / 2); note = " (shrink: copy " + size + ")"; }
            double after = phi(size, cap);
            row("removeLast #" + step, actual + note, b, num(before), size + ", " + cap, num(after), num(actual + after - before));
            if (cap == 8 && size == 4 && step >= 12) break;
        }
    }

    // ---------------------------------------------------------------- thrashing
    static void thrash() {
        for (int divisor : new int[] {2, 4}) {
            long cap = MIN, size = 0, copies = 0;
            for (int i = 0; i < 16; i++) { if (size == cap) { copies += size; cap *= 2; } size++; }
            while (size > 8) {
                size--;
                if (cap > MIN && size <= cap / divisor) { copies += size; cap = Math.max(MIN, cap / 2); }
            }
            System.out.println("rule: shrink to half the capacity when size <= cap/" + divisor + ". State before the test: size " + size + ", capacity " + cap);
            head("operation", "size after", "capacity after", "copies in this operation", "copies so far in the test");
            long start = copies;
            for (int i = 1; i <= 3; i++) {
                long before = copies;
                if (size == cap) { copies += size; cap *= 2; }
                size++;
                row("append #" + i, size, cap, copies - before, copies - start);
                before = copies;
                size--;
                if (cap > MIN && size <= cap / divisor) { copies += size; cap = Math.max(MIN, cap / 2); }
                row("removeLast #" + i, size, cap, copies - before, copies - start);
            }
            System.out.println();
        }
    }

    // ---------------------------------------------------------------- challenge 1
    static void ch1() {
        long cap = 100, size = 0, copies = 0, resizes = 0;
        for (long i = 0; i < 1000000; i++) {
            if (size == cap) { copies += size; cap += 100; resizes++; }
            size++;
        }
        System.out.println("grow by +100 from capacity 100, 10^6 appends: " + resizes + " resizes, " + copies + " copies; n^2/(2k) = " + (1000000L * 1000000L / 200));
    }

    public static void main(String[] args) {
        String cmd = args.length > 0 ? args[0] : "";
        if (cmd.equals("cells")) cells();
        else if (cmd.equals("resizes")) resizes();
        else if (cmd.equals("aggregate")) aggregate();
        else if (cmd.equals("savings")) savings(args.length > 1 ? Integer.parseInt(args[1]) : 3);
        else if (cmd.equals("potential")) potential();
        else if (cmd.equals("removal")) removal();
        else if (cmd.equals("thrash")) thrash();
        else if (cmd.equals("ch1")) ch1();
        else System.out.println("commands: cells resizes aggregate savings 3 savings 2 potential removal thrash ch1");
    }
}
