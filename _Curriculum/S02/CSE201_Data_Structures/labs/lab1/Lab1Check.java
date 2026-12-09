import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.NoSuchElementException;
import java.util.Random;

/**
 * Provided class: the test harness behind check_lab1.py. Usage: java Lab1Check <test-name>
 * Prints exactly one line, "OK <detail>" or "FAIL <detail>". Do not edit.
 */
public class Lab1Check {

    static final class Failure extends RuntimeException {
        Failure(String m) { super(m); }
    }

    static void need(boolean ok, String msg) { if (!ok) throw new Failure(msg); }

    /** What the capacity must be after a removal, per the rules in Lab1Student.java. */
    static int shrunk(int cap, int size) {
        return (cap > 4 && size <= cap / 4) ? Math.max(4, cap / 2) : cap;
    }

    static void expectThrows(Class<?> type, Runnable r, String what) {
        try {
            r.run();
        } catch (Throwable t) {
            if (type.isInstance(t)) return;
            throw new Failure(what + ": expected " + type.getSimpleName() + " but got " + t);
        }
        throw new Failure(what + ": expected " + type.getSimpleName() + " but nothing was thrown");
    }

    // ------------------------------------------------------------ GrowableArray

    static String gaBasic() {
        GrowableArray a = new GrowableArray();
        need(a.size() == 0, "new array: size() should be 0, got " + a.size());
        need(a.capacity() == 4, "new array: capacity() should be 4, got " + a.capacity());
        for (int i = 0; i < 1000; i++) a.append(i * 7);
        need(a.size() == 1000, "size after 1000 appends is " + a.size());
        for (int i = 0; i < 1000; i++) need(a.get(i) == i * 7, "get(" + i + ") = " + a.get(i) + ", expected " + (i * 7));
        a.set(0, -5); a.set(999, -6); a.set(500, -7);
        need(a.get(0) == -5 && a.get(999) == -6 && a.get(500) == -7, "set() did not store the value");
        for (int i = 999; i >= 0; i--) {
            int v = a.removeLast();
            int expect = i == 999 ? -6 : i == 500 ? -7 : i == 0 ? -5 : i * 7;
            need(v == expect, "removeLast() returned " + v + " at size " + (i + 1) + ", expected " + expect);
        }
        need(a.size() == 0, "size after removing everything is " + a.size());
        a.append(42);
        need(a.size() == 1 && a.get(0) == 42, "the array is not reusable after being emptied");
        return "1000 appends, sets, 1000 removals";
    }

    static String gaBounds() {
        final GrowableArray a = new GrowableArray();
        expectThrows(NoSuchElementException.class, new Runnable() { public void run() { a.removeLast(); } }, "removeLast() on empty");
        expectThrows(IndexOutOfBoundsException.class, new Runnable() { public void run() { a.get(0); } }, "get(0) on empty");
        a.append(1); a.append(2); a.append(3);
        expectThrows(IndexOutOfBoundsException.class, new Runnable() { public void run() { a.get(3); } }, "get(size)");
        expectThrows(IndexOutOfBoundsException.class, new Runnable() { public void run() { a.get(-1); } }, "get(-1)");
        expectThrows(IndexOutOfBoundsException.class, new Runnable() { public void run() { a.set(3, 0); } }, "set(size, x)");
        expectThrows(IndexOutOfBoundsException.class, new Runnable() { public void run() { a.set(-1, 0); } }, "set(-1, x)");
        need(a.size() == 3 && a.get(2) == 3, "a failed call changed the contents");
        return "get/set/removeLast reject bad indices";
    }

    static String gaCapacity() {
        GrowableArray a = new GrowableArray();
        int cap = 4;
        for (int k = 1; k <= 300; k++) {
            a.append(k);
            if (k > cap) cap *= 2;
            need(a.capacity() == cap, "after " + k + " appends capacity() is " + a.capacity() + ", expected " + cap);
        }
        for (int k = 299; k >= 0; k--) {
            a.removeLast();
            cap = shrunk(cap, k);
            need(a.capacity() == cap, "after removing down to size " + k + " capacity() is " + a.capacity() + ", expected " + cap);
        }
        return "capacity follows 4, 8, 16, ... up and halves at size <= capacity/4 down";
    }

    static String gaRandom() {
        Random rnd = new Random(12345);
        GrowableArray a = new GrowableArray();
        ArrayList<Integer> model = new ArrayList<Integer>();
        int ops = 200000;
        Mem.reset(2L * ops);
        for (int step = 0; step < ops; step++) {
            // alternate growing and shrinking phases so the size goes up and down by thousands
            boolean growing = (step / 5000) % 2 == 0;
            int r = rnd.nextInt(100);
            if (r < (growing ? 85 : 15)) {
                int v = rnd.nextInt();
                a.append(v); model.add(v);
            } else if (!model.isEmpty()) {
                int got = a.removeLast();
                int want = model.remove(model.size() - 1);
                need(got == want, "step " + step + ": removeLast() = " + got + ", expected " + want);
            }
            need(a.size() == model.size(), "step " + step + ": size() = " + a.size() + ", expected " + model.size());
            need(a.size() <= a.capacity(), "step " + step + ": size " + a.size() + " exceeds capacity " + a.capacity());
            need(a.capacity() == 4 || a.size() > a.capacity() / 4,
                 "step " + step + ": capacity " + a.capacity() + " is more than 4x the size " + a.size());
            if (!model.isEmpty() && step % 7 == 0) {
                int i = rnd.nextInt(model.size());
                need(a.get(i) == model.get(i), "step " + step + ": get(" + i + ") differs");
            }
        }
        for (int i = 0; i < model.size(); i++) need(a.get(i) == model.get(i), "final contents differ at index " + i);
        return "200000 random ops match java.util.ArrayList; copies=" + Mem.copies() + " (limit " + (2L * ops) + ")";
    }

    static String gaAppendCopies() {
        int n = 100000;
        GrowableArray a = new GrowableArray();
        Mem.reset(2L * n);
        for (int i = 0; i < n; i++) a.append(i);
        need(a.size() == n, "size is " + a.size());
        return n + " appends cost " + Mem.copies() + " element copies (limit " + (2L * n) + ")";
    }

    static String gaThrash() {
        GrowableArray a = new GrowableArray();
        for (int i = 0; i < 4096; i++) a.append(i);
        Mem.reset(3000);
        while (a.size() > 2048) a.removeLast();        // half full: a thrashing shrink rule fires here
        for (int i = 0; i < 20000; i++) { a.append(i); a.removeLast(); }
        while (a.size() > 1025) a.removeLast();
        for (int i = 0; i < 20000; i++) { a.removeLast(); a.append(i); }  // sits on the shrink boundary
        need(a.size() == 1025, "size is " + a.size());
        return "40000 operations at the 1/2 and 1/4 boundaries cost " + Mem.copies() + " copies (limit 3000)";
    }

    // ------------------------------------------------------------ CircularDeque

    static String dqBasic() {
        CircularDeque d = new CircularDeque();
        need(d.size() == 0 && d.capacity() == 4, "new deque: size " + d.size() + ", capacity " + d.capacity() + " (expected 0 and 4)");
        for (int i = 0; i < 1000; i++) d.addLast(i);
        for (int i = 0; i < 1000; i++) need(d.get(i) == i, "get(" + i + ") = " + d.get(i));
        for (int i = 0; i < 1000; i++) {
            int v = d.removeFirst();
            need(v == i, "removeFirst() returned " + v + ", expected " + i + " (queue order broken)");
        }
        for (int i = 0; i < 1000; i++) d.addFirst(i);
        for (int i = 999; i >= 0; i--) {
            int v = d.removeFirst();
            need(v == i, "removeFirst() returned " + v + ", expected " + i + " (stack order broken)");
        }
        for (int i = 0; i < 1000; i++) d.addFirst(i);
        for (int i = 0; i < 1000; i++) {
            int v = d.removeLast();
            need(v == i, "removeLast() returned " + v + ", expected " + i);
        }
        need(d.size() == 0, "size is " + d.size());
        return "queue, stack and reverse-queue use of 1000 elements";
    }

    static String dqWrapFirst() {
        CircularDeque d = new CircularDeque();
        d.addFirst(1); d.addFirst(2); d.addFirst(3);          // head moves left from index 0: it must wrap to the end
        need(d.get(0) == 3 && d.get(1) == 2 && d.get(2) == 1, "after addFirst 1,2,3 the order is " + d.get(0) + "," + d.get(1) + "," + d.get(2));
        need(d.peekFirst() == 3 && d.peekLast() == 1, "peekFirst/peekLast = " + d.peekFirst() + "/" + d.peekLast());
        d.addFirst(4);                                          // exactly full (4 of 4)
        need(d.size() == 4 && d.capacity() == 4, "full deque: size " + d.size() + " capacity " + d.capacity());
        d.addFirst(5);                                          // must grow, keeping order
        int[] want = {5, 4, 3, 2, 1};
        need(d.size() == 5 && d.capacity() == 8, "after growth: size " + d.size() + " capacity " + d.capacity());
        for (int i = 0; i < 5; i++) need(d.get(i) == want[i], "after growth get(" + i + ") = " + d.get(i) + ", expected " + want[i]);
        return "addFirst on an empty deque wraps; growth keeps front-to-back order";
    }

    static String dqEmpty() {
        final CircularDeque d = new CircularDeque();
        expectThrows(NoSuchElementException.class, new Runnable() { public void run() { d.removeFirst(); } }, "removeFirst() on empty");
        expectThrows(NoSuchElementException.class, new Runnable() { public void run() { d.removeLast(); } }, "removeLast() on empty");
        expectThrows(NoSuchElementException.class, new Runnable() { public void run() { d.peekFirst(); } }, "peekFirst() on empty");
        expectThrows(NoSuchElementException.class, new Runnable() { public void run() { d.peekLast(); } }, "peekLast() on empty");
        expectThrows(IndexOutOfBoundsException.class, new Runnable() { public void run() { d.get(0); } }, "get(0) on empty");
        for (int i = 0; i < 50; i++) { d.addLast(i); d.removeFirst(); }     // empty again, head is somewhere in the middle
        expectThrows(NoSuchElementException.class, new Runnable() { public void run() { d.removeFirst(); } }, "removeFirst() on re-emptied deque");
        d.addLast(1); d.addLast(2); d.addLast(3); d.addLast(4);              // exactly full
        need(d.size() == 4 && d.peekFirst() == 1 && d.peekLast() == 4, "a full deque lost elements");
        for (int i = 1; i <= 4; i++) need(d.removeFirst() == i, "draining a full deque gave a wrong value");
        expectThrows(NoSuchElementException.class, new Runnable() { public void run() { d.removeLast(); } }, "removeLast() after draining");
        return "empty vs full is told apart; exceptions on empty";
    }

    static String dqWrapResize() {
        CircularDeque d = new CircularDeque();
        for (int i = 1; i <= 4; i++) d.addLast(i);            // physical [1 2 3 4], head 0
        d.removeFirst(); d.removeFirst(); d.removeFirst();   // holds [4], head 3 (size 1, capacity 4: no shrink)
        d.addLast(5); d.addLast(6); d.addLast(7);            // wraps: physical [5 6 7 4], head 3, logical 4 5 6 7
        need(d.size() == 4 && d.capacity() == 4, "setup: size " + d.size() + " capacity " + d.capacity());
        d.addLast(8);                                         // full AND wrapped: resize must copy in logical order
        for (int i = 0; i < 5; i++) need(d.get(i) == 4 + i, "after resize of a wrapped buffer get(" + i + ") = " + d.get(i) + ", expected " + (4 + i));
        d.addFirst(3); d.addFirst(2); d.addFirst(1);
        for (int i = 0; i < 8; i++) need(d.get(i) == 1 + i, "after addFirst x3 get(" + i + ") = " + d.get(i) + ", expected " + (1 + i));
        need(d.capacity() == 8, "capacity is " + d.capacity() + ", expected 8");
        for (int i = 1; i <= 8; i++) need(d.removeFirst() == i, "drain order wrong at " + i);
        return "resizing a wrapped, full buffer keeps the logical order";
    }

    static String dqRandom() {
        Random rnd = new Random(777);
        CircularDeque d = new CircularDeque();
        ArrayDeque<Integer> model = new ArrayDeque<Integer>();
        int ops = 300000;
        Mem.reset(2L * ops);
        for (int step = 0; step < ops; step++) {
            boolean growing = (step / 4000) % 2 == 0;
            int r = rnd.nextInt(100);
            int addLimit = growing ? 70 : 30;
            if (r < addLimit) {
                int v = rnd.nextInt();
                if (rnd.nextBoolean()) { d.addFirst(v); model.addFirst(v); } else { d.addLast(v); model.addLast(v); }
            } else if (!model.isEmpty()) {
                int got, want;
                if (rnd.nextBoolean()) { got = d.removeFirst(); want = model.removeFirst(); }
                else { got = d.removeLast(); want = model.removeLast(); }
                need(got == want, "step " + step + ": remove returned " + got + ", expected " + want);
            }
            need(d.size() == model.size(), "step " + step + ": size() = " + d.size() + ", expected " + model.size());
            need(d.size() <= d.capacity() && (d.capacity() == 4 || d.size() > d.capacity() / 4),
                 "step " + step + ": size " + d.size() + " with capacity " + d.capacity() + " breaks the grow/shrink rules");
            if (!model.isEmpty()) {
                need(d.peekFirst() == model.peekFirst().intValue() && d.peekLast() == model.peekLast().intValue(), "step " + step + ": peek differs");
            }
        }
        int i = 0;
        for (Integer v : model) { need(d.get(i) == v, "final contents differ at index " + i); i++; }
        return "300000 random two-ended ops match java.util.ArrayDeque; copies=" + Mem.copies() + " (limit " + (2L * ops) + ")";
    }

    static String dqSteadyQueue() {
        CircularDeque d = new CircularDeque();
        for (int i = 0; i < 50000; i++) d.addLast(i);
        Mem.reset(100);
        for (int i = 50000; i < 150000; i++) {
            d.addLast(i);
            int v = d.removeFirst();
            need(v == i - 50000, "removeFirst() returned " + v + ", expected " + (i - 50000));
        }
        need(d.size() == 50000, "size is " + d.size());
        return "100000 enqueue+dequeue pairs on 50000 elements cost " + Mem.copies() + " copies (limit 100)";
    }

    static String dqThrash() {
        CircularDeque d = new CircularDeque();
        for (int i = 0; i < 4096; i++) d.addLast(i);
        Mem.reset(3000);
        while (d.size() > 2048) d.removeFirst();
        for (int i = 0; i < 20000; i++) { d.addFirst(i); d.removeLast(); }
        while (d.size() > 1025) d.removeFirst();
        for (int i = 0; i < 20000; i++) { d.removeFirst(); d.addLast(i); }
        need(d.size() == 1025, "size is " + d.size());
        return "40000 operations at the 1/2 and 1/4 boundaries cost " + Mem.copies() + " copies (limit 3000)";
    }

    // ------------------------------------------------------------ driver

    public static void main(String[] args) {
        String name = args.length > 0 ? args[0] : "";
        try {
            String detail;
            if (name.equals("ga_basic")) detail = gaBasic();
            else if (name.equals("ga_bounds")) detail = gaBounds();
            else if (name.equals("ga_capacity")) detail = gaCapacity();
            else if (name.equals("ga_random")) detail = gaRandom();
            else if (name.equals("ga_append_copies")) detail = gaAppendCopies();
            else if (name.equals("ga_thrash")) detail = gaThrash();
            else if (name.equals("dq_basic")) detail = dqBasic();
            else if (name.equals("dq_wrap_first")) detail = dqWrapFirst();
            else if (name.equals("dq_empty")) detail = dqEmpty();
            else if (name.equals("dq_wrap_resize")) detail = dqWrapResize();
            else if (name.equals("dq_random")) detail = dqRandom();
            else if (name.equals("dq_steady_queue")) detail = dqSteadyQueue();
            else if (name.equals("dq_thrash")) detail = dqThrash();
            else { System.out.println("FAIL unknown test " + name); return; }
            System.out.println("OK " + detail);
        } catch (Mem.BudgetExceeded e) {
            System.out.println("FAIL too many element copies: " + e.getMessage());
        } catch (UnsupportedOperationException e) {
            System.out.println("FAIL not implemented yet (" + e.getMessage() + ")");
        } catch (Failure e) {
            System.out.println("FAIL " + e.getMessage());
        } catch (Throwable t) {
            System.out.println("FAIL " + t);
        }
    }
}
