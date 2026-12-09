import java.util.Arrays;
import java.util.NoSuchElementException;
import java.util.Random;

/**
 * Provided class: the test harness behind check_lab4.py. Usage: java Lab4Check <test-name>
 * Prints exactly one line, "OK <detail>" or "FAIL <detail>". Do not edit.
 *
 * Correctness is checked against a plain-array model and against sorting; the heap shape is checked through
 * heapArray() and priorityOf(); comparison budgets are enforced by PrioCounter, which throws when a limit is passed.
 */
public class Lab4Check {

    static final class Failure extends RuntimeException {
        Failure(String m) { super(m); }
    }

    static void need(boolean ok, String msg) { if (!ok) throw new Failure(msg); }

    static int log2floor(long n) { return 63 - Long.numberOfLeadingZeros(n); }

    // ------------------------------------------------------------------ counted calls

    /** Runs op with at most limit comparisons and returns how many it used. */
    static long counted(long limit, String what, Runnable op) {
        PrioCounter.reset(limit);
        try {
            op.run();
        } catch (PrioCounter.LimitExceeded e) {
            throw new Failure(what + " made more than " + limit + " comparisons");
        } finally {
            // keep the count readable below
        }
        long used = PrioCounter.count();
        PrioCounter.reset();
        return used;
    }

    static long countedInsert(IndexedMinHeap h, int key, long p) {
        int after = h.size() + 1;
        return counted(log2floor(after), "insert (size after = " + after + ", limit floor(log2 size) = " + log2floor(after) + ")", () -> h.insert(key, p));
    }

    static int lastExtracted;

    static long countedExtract(IndexedMinHeap h) {
        int before = h.size();
        return counted(2L * log2floor(before), "extractMin (size before = " + before + ", limit 2*floor(log2 size) = " + 2 * log2floor(before) + ")", () -> lastExtracted = h.extractMin());
    }

    static long countedDecrease(IndexedMinHeap h, int key, long p) {
        int sz = h.size();
        return counted(log2floor(sz), "decreaseKey (size " + sz + ", limit floor(log2 size) = " + log2floor(sz) + ")", () -> h.decreaseKey(key, p));
    }

    // ------------------------------------------------------------------ structure

    /** Heap order, position map and size, read through the public accessors. O(n). */
    static void structure(IndexedMinHeap h, int capacity, String where) {
        int[] a = h.heapArray();
        need(a.length == h.size(), where + ": heapArray() has " + a.length + " entries but size() = " + h.size());
        boolean[] seen = new boolean[capacity];
        for (int i = 0; i < a.length; i++) {
            int k = a[i];
            need(k >= 0 && k < capacity, where + ": heap position " + i + " holds " + k + ", not a key");
            need(!seen[k], where + ": key " + k + " appears twice in the heap array");
            seen[k] = true;
            need(h.contains(k), where + ": key " + k + " is in the heap array but contains(" + k + ") is false");
        }
        for (int k = 0; k < capacity; k++)
            need(seen[k] || !h.contains(k), where + ": contains(" + k + ") is true but the key is not in the heap array");
        for (int i = 1; i < a.length; i++) {
            int p = (i - 1) / 2;
            need(h.priorityOf(a[p]) <= h.priorityOf(a[i]), where + ": heap order violated: position " + p + " (key " + a[p]
                    + ", priority " + h.priorityOf(a[p]) + ") is larger than its child at position " + i + " (key " + a[i] + ", priority " + h.priorityOf(a[i]) + ")");
        }
    }

    static void expectThrows(Class<? extends Throwable> type, String what, Runnable r) {
        try {
            r.run();
        } catch (UnsupportedOperationException u) {
            throw u;
        } catch (Throwable t) {
            need(type.isInstance(t), what + ": expected " + type.getSimpleName() + " but got " + t.getClass().getSimpleName());
            return;
        }
        throw new Failure(what + ": expected " + type.getSimpleName() + " but nothing was thrown");
    }

    // ------------------------------------------------------------------ tests

    static String basic() {
        IndexedMinHeap h = new IndexedMinHeap(6);
        need(h.size() == 0 && !h.contains(0), "new heap: size 0 and contains(0) false expected");
        expectThrows(NoSuchElementException.class, "extractMin on an empty heap", () -> h.extractMin());
        long[] pr = {20, 10, 40, 50, 70};
        int[] order = {3, 0, 4, 1, 2};                       // insert key 3 first, then 0, 4, 1, 2
        long[] ip = {50, 20, 70, 10, 40};
        for (int i = 0; i < 5; i++) {
            h.insert(order[i], ip[i]);
            structure(h, 6, "after insert " + (i + 1));
        }
        need(h.size() == 5, "size after 5 inserts is " + h.size());
        need(h.minKey() == 1, "minKey() = " + h.minKey() + ", expected 1 (priority 10)");
        need(h.contains(4) && !h.contains(5), "contains(4) must be true and contains(5) false");
        need(h.priorityOf(4) == 70, "priorityOf(4) = " + h.priorityOf(4) + ", expected 70");
        expectThrows(IllegalArgumentException.class, "inserting a key twice", () -> h.insert(3, 1));
        expectThrows(IllegalArgumentException.class, "inserting key 6 into a heap of capacity 6", () -> h.insert(6, 1));
        expectThrows(IllegalArgumentException.class, "decreaseKey of a key that is not in the heap", () -> h.decreaseKey(5, 1));
        expectThrows(IllegalArgumentException.class, "decreaseKey to a larger priority", () -> h.decreaseKey(1, 11));
        need(h.size() == 5, "failed operations must not change the heap: size is " + h.size());
        h.decreaseKey(1, 10);                                // equal priority: allowed, no change
        h.decreaseKey(4, 5);                                 // key 4: 70 -> 5, becomes the minimum
        structure(h, 6, "after decreaseKey(4, 5)");
        need(h.minKey() == 4, "after decreaseKey(4, 5) minKey() = " + h.minKey() + ", expected 4");
        int[] expect = {4, 1, 0, 2, 3};
        for (int i = 0; i < 5; i++) {
            int k = h.extractMin();
            need(k == expect[i], "extraction " + (i + 1) + " returned key " + k + ", expected " + expect[i]);
            need(!h.contains(k), "contains(" + k + ") is still true after extractMin returned it");
            need(h.size() == 4 - i, "size after extraction " + (i + 1) + " is " + h.size() + ", expected " + (4 - i));
            structure(h, 6, "after extraction " + (i + 1));
        }
        expectThrows(NoSuchElementException.class, "extractMin on a heap that was emptied", () -> h.extractMin());
        h.insert(2, 3);                                      // a removed key may be inserted again
        need(h.size() == 1 && h.minKey() == 2 && h.priorityOf(2) == 3, "re-inserting a removed key failed");
        IndexedMinHeap one = new IndexedMinHeap(1);
        one.insert(0, 0);
        one.decreaseKey(0, -5);
        need(one.extractMin() == 0 && one.size() == 0, "heap of capacity 1");
        return "5 inserts, extractions in priority order, decreaseKey, five kinds of misuse rejected, re-insertion, capacity 1";
    }

    static String randomSmall() {
        Random r = new Random(41);
        int ops = 0;
        for (int run = 0; run < 300; run++) {
            int cap = 1 + r.nextInt(40);
            IndexedMinHeap h = new IndexedMinHeap(cap);
            long[] mp = new long[cap];
            boolean[] in = new boolean[cap];
            int size = 0;
            for (int step = 0; step < 300; step++) {
                String where = "run " + run + " (capacity " + cap + "), step " + step;
                int kind = r.nextInt(10);
                if (kind < 4 && size < cap) {
                    int k; do { k = r.nextInt(cap); } while (in[k]);
                    long p = r.nextInt(30);
                    h.insert(k, p); in[k] = true; mp[k] = p; size++;
                } else if (kind < 7 && size > 0) {
                    long min = Long.MAX_VALUE;
                    for (int k = 0; k < cap; k++) if (in[k]) min = Math.min(min, mp[k]);
                    int got = h.extractMin();
                    need(got >= 0 && got < cap && in[got], where + ": extractMin returned " + got + ", which is not in the heap");
                    need(mp[got] == min, where + ": extractMin returned key " + got + " with priority " + mp[got] + ", but the minimum is " + min);
                    in[got] = false; size--;
                } else if (size > 0) {
                    int k; do { k = r.nextInt(cap); } while (!in[k]);
                    long np = mp[k] - r.nextInt(12);
                    h.decreaseKey(k, np); mp[k] = np;
                } else continue;
                ops++;
                need(h.size() == size, where + ": size() = " + h.size() + ", expected " + size);
                structure(h, cap, where);
                for (int k = 0; k < cap; k++) {
                    need(h.contains(k) == in[k], where + ": contains(" + k + ") = " + h.contains(k) + ", expected " + in[k]);
                    if (in[k]) need(h.priorityOf(k) == mp[k], where + ": priorityOf(" + k + ") = " + h.priorityOf(k) + ", expected " + mp[k]);
                }
            }
        }
        return "300 random runs, " + ops + " operations, every one compared with a plain-array model and followed by a full structure check";
    }

    static String insertBounds() {
        int n = 100_000;
        String[] names = {"random", "increasing", "decreasing"};
        long[] totals = new long[3];
        for (int t = 0; t < 3; t++) {
            Random r = new Random(7);
            IndexedMinHeap h = new IndexedMinHeap(n);
            for (int i = 0; i < n; i++) {
                long p = t == 0 ? r.nextInt(1_000_000) : (t == 1 ? i : n - i);
                totals[t] += countedInsert(h, i, p);
                if (i % 20_000 == 0) structure(h, n, names[t] + " inserts, after " + (i + 1));
            }
            structure(h, n, names[t] + " inserts, at the end");
        }
        return "n=" + n + ": every insert within floor(log2 size) comparisons; totals random " + String.format("%,d", totals[0])
                + ", increasing " + String.format("%,d", totals[1]) + ", decreasing " + String.format("%,d", totals[2]);
    }

    static String extractBounds() {
        int n = 100_000;
        Random r = new Random(8);
        long[] p = new long[n];
        IndexedMinHeap h = new IndexedMinHeap(n);
        for (int i = 0; i < n; i++) { p[i] = r.nextInt(1_000_000); h.insert(i, p[i]); }
        long[] sorted = p.clone();
        Arrays.sort(sorted);
        long total = 0, max = 0;
        for (int i = 0; i < n; i++) {
            long c = countedExtract(h);
            total += c; max = Math.max(max, c);
            int k = lastExtracted;
            need(p[k] == sorted[i], "extraction " + (i + 1) + " returned priority " + p[k] + ", expected " + sorted[i]);
            need(!h.contains(k), "contains(" + k + ") is still true after extractMin returned it");
            if (i % 25_000 == 0) structure(h, n, "after extraction " + (i + 1));
        }
        need(h.size() == 0, "size is " + h.size() + " after extracting everything");
        // the counter must really count: any comparison sort needs at least log2(n!) comparisons (L06)
        int m = 2000;
        double lg = 0;
        for (int i = 2; i <= m; i++) lg += Math.log(i) / Math.log(2);
        PrioCounter.reset();
        IndexedMinHeap g = new IndexedMinHeap(m);
        Random r2 = new Random(9);
        for (int i = 0; i < m; i++) g.insert(i, r2.nextInt(1_000_000));
        for (int i = 0; i < m; i++) g.extractMin();
        long used = PrioCounter.count();
        PrioCounter.reset();
        need(used >= Math.ceil(lg), "sorting " + m + " keys through the heap used only " + used + " counted comparisons, fewer than log2(" + m + "!) = "
                + (long) Math.ceil(lg) + ": some comparison does not go through PrioCounter.less");
        return "n=" + n + ": all extractions in sorted order, each within 2*floor(log2 size) comparisons (largest used " + max + ", total " + String.format("%,d", total)
                + "); counter plausible (" + String.format("%,d", used) + " >= log2(2000!) = " + (long) Math.ceil(lg) + ")";
    }

    static String decreaseBounds() {
        int n = 50_000, ops = 200_000;
        Random r = new Random(10);
        long[] mp = new long[n];
        IndexedMinHeap h = new IndexedMinHeap(n);
        for (int i = 0; i < n; i++) { mp[i] = 1_000_000 + r.nextInt(1_000_000); h.insert(i, mp[i]); }
        long total = 0, max = 0, nonzero = 0, globalMin = Long.MAX_VALUE;
        for (long x : mp) globalMin = Math.min(globalMin, x);
        for (int i = 0; i < ops; i++) {
            int k = r.nextInt(n);
            long np = i % 4 == 0 ? globalMin - 1 : mp[k] - r.nextInt(1_000_000);   // every fourth: a new overall minimum
            globalMin = Math.min(globalMin, np);
            long c = countedDecrease(h, k, np);
            mp[k] = np;
            total += c; max = Math.max(max, c);
            if (c > 0) nonzero++;
            if (i % 50_000 == 0) structure(h, n, "after decreaseKey #" + (i + 1));
            need(h.priorityOf(k) == np, "priorityOf(" + k + ") = " + h.priorityOf(k) + " after decreaseKey to " + np);
        }
        structure(h, n, "after all decreases");
        long[] sorted = mp.clone();
        Arrays.sort(sorted);
        for (int i = 0; i < n; i++) {
            int k = h.extractMin();
            need(mp[k] == sorted[i], "extraction " + (i + 1) + " returned priority " + mp[k] + ", expected " + sorted[i]);
        }
        return "n=" + n + ", " + String.format("%,d", ops) + " decreases (every fourth to a new minimum): each within floor(log2 size) comparisons (largest used " + max
                + ", total " + String.format("%,d", total) + "); extraction order matches sorting the final priorities";
    }

    static String heapifyBounds() {
        for (int n : new int[]{0, 1, 2, 3, 4, 7}) {
            long[] p = new long[n];
            for (int i = 0; i < n; i++) p[i] = n - i;
            IndexedMinHeap h = IndexedMinHeap.heapify(p);
            need(h.size() == n, "heapify of " + n + " priorities: size() = " + h.size());
            structure(h, n, "heapify of " + n + " priorities");
        }
        int n = 100_000;
        String[] names = {"random", "increasing", "decreasing"};
        StringBuilder sb = new StringBuilder();
        for (int t = 0; t < 3; t++) {
            Random r = new Random(11);
            long[] p = new long[n];
            for (int i = 0; i < n; i++) p[i] = t == 0 ? r.nextInt(1_000_000) : (t == 1 ? i : n - i);
            IndexedMinHeap[] out = new IndexedMinHeap[1];
            long c = counted(2L * n, "heapify of " + n + " " + names[t] + " priorities (limit 2n = " + (2L * n) + ")", () -> out[0] = IndexedMinHeap.heapify(p));
            IndexedMinHeap h = out[0];
            need(h.size() == n, "heapify: size() = " + h.size() + ", expected " + n);
            structure(h, n, "heapify of " + names[t] + " priorities");
            for (int i = 0; i < n; i += 997)
                need(h.contains(i) && h.priorityOf(i) == p[i], "heapify: key " + i + " must have priority " + p[i]);
            long[] sorted = p.clone();
            Arrays.sort(sorted);
            for (int i = 0; i < n; i++) {
                int k = h.extractMin();
                need(p[k] == sorted[i], "after heapify (" + names[t] + "), extraction " + (i + 1) + " returned priority " + p[k] + ", expected " + sorted[i]);
            }
            sb.append(names[t]).append(' ').append(String.format("%,d", c)).append(t < 2 ? ", " : "");
        }
        return "n=" + n + ": comparisons within 2n = 200,000 (" + sb + "); structure and extraction order correct";
    }

    public static void main(String[] args) {
        String key = args.length > 0 ? args[0] : "";
        try {
            String detail;
            switch (key) {
                case "basic": detail = basic(); break;
                case "random_small": detail = randomSmall(); break;
                case "insert_bounds": detail = insertBounds(); break;
                case "extract_bounds": detail = extractBounds(); break;
                case "decrease_bounds": detail = decreaseBounds(); break;
                case "heapify_bounds": detail = heapifyBounds(); break;
                default: System.out.println("FAIL unknown test " + key); return;
            }
            System.out.println("OK " + detail);
        } catch (Failure f) {
            System.out.println("FAIL " + f.getMessage());
        } catch (UnsupportedOperationException e) {
            System.out.println("FAIL " + e.getMessage());
        } catch (StackOverflowError e) {
            System.out.println("FAIL StackOverflowError: the code recurses too deeply");
        } catch (Throwable t) {
            System.out.println("FAIL " + t.getClass().getSimpleName() + ": " + t.getMessage());
        }
    }
}
