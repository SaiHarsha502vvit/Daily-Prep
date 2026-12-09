import java.util.*;

/**
 * Every number in lecture L08 comes from this file.
 * Usage:  java DemoL08 <naive|trace|ops|heapify|decrease|dary|binomial|topk|pitfalls>
 * Java 8 syntax.  Counts operations (priority comparisons, swaps, element moves), never wall-clock time.
 */
public class DemoL08 {
    static long cmp;      // every comparison of two priorities goes through less()
    static long swaps;    // every exchange of two heap slots

    static boolean less(long a, long b) { cmp++; return a < b; }

    static long[] randomPrios(int n, long seed) {
        Random r = new Random(seed);
        long[] p = new long[n];
        for (int i = 0; i < n; i++) p[i] = r.nextInt(1_000_000_000);
        return p;
    }

    static int log2floor(long n) { return 63 - Long.numberOfLeadingZeros(n); }

    // =============================================================== indexed d-ary min-heap
    /** Min-heap over keys 0..cap-1 with long priorities; d children per node; pos[] is the position map. */
    static final class IHeap {
        final int d;
        final long[] prio;
        final int[] heap;   // heap[i] = key stored at position i
        final int[] pos;    // pos[key] = position of key, -1 if absent
        int n;

        IHeap(int cap, int d) {
            this.d = d;
            prio = new long[cap];
            heap = new int[cap];
            pos = new int[cap];
            Arrays.fill(pos, -1);
        }

        void swap(int i, int j) {
            int a = heap[i], b = heap[j];
            heap[i] = b; heap[j] = a;
            pos[b] = i; pos[a] = j;
            swaps++;
        }

        void siftUp(int i) {
            while (i > 0) {
                int p = (i - 1) / d;
                if (less(prio[heap[i]], prio[heap[p]])) { swap(i, p); i = p; } else break;
            }
        }

        void siftDown(int i) {
            while (true) {
                int first = d * i + 1;
                if (first >= n) break;
                int best = first, end = Math.min(first + d, n);
                for (int c = first + 1; c < end; c++) if (less(prio[heap[c]], prio[heap[best]])) best = c;
                if (less(prio[heap[best]], prio[heap[i]])) { swap(i, best); i = best; } else break;
            }
        }

        void insert(int key, long p) {
            prio[key] = p; heap[n] = key; pos[key] = n; n++;
            siftUp(n - 1);
        }

        int extractMin() {
            int top = heap[0];
            swap(0, n - 1);
            pos[top] = -1; n--;
            siftDown(0);
            return top;
        }

        void decreaseKey(int key, long p) {
            prio[key] = p;
            siftUp(pos[key]);
        }

        /** Floyd's bottom-up construction: key i gets priority p[i]. */
        static IHeap heapify(long[] p, int d) {
            IHeap h = new IHeap(p.length, d);
            for (int i = 0; i < p.length; i++) { h.prio[i] = p[i]; h.heap[i] = i; h.pos[i] = i; }
            h.n = p.length;
            for (int i = (h.n - 2) / d; i >= 0; i--) h.siftDown(i);
            return h;
        }

        String arr() {
            StringBuilder sb = new StringBuilder("[");
            for (int i = 0; i < n; i++) sb.append(i > 0 ? ", " : "").append(prio[heap[i]]);
            return sb.append("]").toString();
        }
    }

    // =============================================================== naive structures
    static void naive() {
        for (int n : new int[]{1_000, 10_000, 100_000}) {
            long[] p = randomPrios(n, 1);
            System.out.println("n=" + String.format("%,d", n) + ": n inserts, then n extract-mins");

            // unsorted array: insert at the end, extract-min scans everything
            long[] a = new long[n]; int sz = 0; cmp = 0; long moves = 0;
            for (int i = 0; i < n; i++) a[sz++] = p[i];
            long chk = 0;
            while (sz > 0) {
                int best = 0;
                for (int i = 1; i < sz; i++) if (less(a[i], a[best])) best = i;
                chk += a[best]; a[best] = a[--sz]; moves++;
            }
            System.out.println(String.format("  unsorted array   comparisons=%,d  element moves=%,d", cmp, moves));

            // sorted array (largest first, so the minimum is at the end): insert = binary search + shift
            a = new long[n]; sz = 0; cmp = 0; moves = 0;
            for (int i = 0; i < n; i++) {
                int lo = 0, hi = sz;                      // find first slot whose value is < p[i]
                while (lo < hi) { int mid = (lo + hi) >>> 1; if (less(a[mid], p[i])) hi = mid; else lo = mid + 1; }
                moves += sz - lo;
                System.arraycopy(a, lo, a, lo + 1, sz - lo);
                a[lo] = p[i]; sz++;
            }
            long insertCmp = cmp;
            long chk2 = 0;
            while (sz > 0) chk2 += a[--sz];               // extract-min = remove the last element, no comparison
            System.out.println(String.format("  sorted array     comparisons=%,d  element moves=%,d", insertCmp, moves));

            // binary heap
            IHeap h = new IHeap(n, 2); cmp = 0; swaps = 0;
            for (int i = 0; i < n; i++) h.insert(i, p[i]);
            long c1 = cmp;
            long chk3 = 0;
            for (int i = 0; i < n; i++) chk3 += h.prio[h.extractMin()];
            System.out.println(String.format("  binary heap      comparisons=%,d (inserts %,d + extracts %,d)  swaps=%,d", cmp, c1, cmp - c1, swaps));
            if (chk != chk2 || chk != chk3) throw new AssertionError();
        }
    }

    // =============================================================== trace on a small example
    static void trace() {
        long[] seq = {50, 30, 80, 10, 90, 20, 70, 40, 60};
        IHeap h = new IHeap(seq.length, 2);
        for (int i = 0; i < seq.length; i++) {
            cmp = 0;
            h.insert(i, seq[i]);
            System.out.println("insert " + seq[i] + ": " + h.arr() + "  comparisons=" + cmp);
        }
        System.out.println("positions of keys 0.." + (seq.length - 1) + ": " + Arrays.toString(h.pos));
        while (h.n > 4) {
            cmp = 0;
            int k = h.extractMin();
            System.out.println("extract-min -> " + h.prio[k] + ": " + h.arr() + "  comparisons=" + cmp);
        }
        // decrease-key on the remaining heap
        System.out.println("positions of keys now: " + Arrays.toString(h.pos));
        int key = h.heap[h.n - 1];
        cmp = 0;
        long old = h.prio[key];
        h.decreaseKey(key, 5);
        System.out.println("decrease-key of key " + key + " from " + old + " to 5: " + h.arr() + "  comparisons=" + cmp
                + "  positions now: " + Arrays.toString(h.pos));
    }

    // =============================================================== comparison counts of insert / extract
    static void ops() {
        System.out.println("random priorities, binary heap (comparisons)");
        for (int n : new int[]{1_000, 10_000, 100_000, 1_000_000}) {
            long[] p = randomPrios(n, 2);
            IHeap h = new IHeap(n, 2);
            long total = 0, max = 0;
            for (int i = 0; i < n; i++) {
                cmp = 0; h.insert(i, p[i]);
                total += cmp; max = Math.max(max, cmp);
            }
            long insTotal = total, insMax = max;
            total = 0; max = 0;
            for (int i = 0; i < n; i++) {
                cmp = 0; h.extractMin();
                total += cmp; max = Math.max(max, cmp);
            }
            System.out.println(String.format("n=%,9d  inserts: total %,10d (%.2f per insert), max %2d; extract-mins: total %,12d (%.2f per extract), max %2d; floor(log2 n)=%d, 2*floor(log2 n)=%d",
                    n, insTotal, insTotal / (double) n, insMax, total, total / (double) n, max, log2floor(n), 2 * log2floor(n)));
            System.out.println(String.format("            n*log2(n) = %,.0f; 2*n*log2(n) = %,.0f", n * (Math.log(n) / Math.log(2)), 2 * n * (Math.log(n) / Math.log(2))));
        }
        System.out.println("decreasing priorities (every insert becomes the new minimum)");
        for (int n : new int[]{1_000, 10_000, 100_000}) {
            IHeap h = new IHeap(n, 2);
            long total = 0, max = 0;
            for (int i = 0; i < n; i++) {
                cmp = 0; h.insert(i, n - i);
                total += cmp; max = Math.max(max, cmp);
            }
            System.out.println(String.format("n=%,9d  inserts: total %,10d (%.2f per insert), max %2d; floor(log2 n)=%d", n, total, total / (double) n, max, log2floor(n)));
        }
        System.out.println("increasing priorities (no insert moves)");
        for (int n : new int[]{100_000}) {
            IHeap h = new IHeap(n, 2);
            cmp = 0;
            for (int i = 0; i < n; i++) h.insert(i, i);
            System.out.println(String.format("n=%,9d  inserts: total %,d", n, cmp));
        }
    }

    // =============================================================== bottom-up heapify
    static void heapify() {
        System.out.println("perfect trees n = 2^k - 1: heapify of a DEcreasing array (every element sinks to a leaf) against 2n - 2k");
        for (int k : new int[]{4, 10, 17, 20}) {
            int n = (1 << k) - 1;
            long[] p = new long[n];
            for (int i = 0; i < n; i++) p[i] = n - i;
            cmp = 0; IHeap.heapify(p, 2);
            System.out.println(String.format("k=%2d n=%,9d  comparisons=%,10d  2n-2k=%,10d  2n=%,10d", k, n, cmp, 2L * n - 2L * k, 2L * n));
        }
        int n = 1_000_000;
        System.out.println("n=1,000,000: three ways to build a heap, in comparisons");
        long[] rnd = randomPrios(n, 3);
        long[] asc = new long[n], desc = new long[n];
        for (int i = 0; i < n; i++) { asc[i] = i; desc[i] = n - i; }
        long[][] inputs = {rnd, asc, desc};
        String[] names = {"random", "increasing", "decreasing"};
        for (int t = 0; t < 3; t++) {
            cmp = 0; IHeap.heapify(inputs[t], 2);
            long floyd = cmp;
            IHeap h = new IHeap(n, 2); cmp = 0;
            for (int i = 0; i < n; i++) h.insert(i, inputs[t][i]);
            long ins = cmp;
            System.out.println(String.format("  %-10s  bottom-up heapify %,10d (%.3f n)   n inserts %,11d (%.3f n)", names[t], floyd, floyd / (double) n, ins, ins / (double) n));
        }
        // average over 20 random permutations for n = 100,000
        long sum = 0, max = 0;
        for (int s = 0; s < 20; s++) {
            cmp = 0; IHeap.heapify(randomPrios(100_000, 100 + s), 2);
            sum += cmp; max = Math.max(max, cmp);
        }
        System.out.println(String.format("n=100,000, 20 random inputs: heapify averages %,.0f comparisons (%.3f n), at most %,d; 2n = %,d", sum / 20.0, sum / 20.0 / 100_000, max, 200_000));
        // the sum that bounds it
        double s = 0;
        for (int h = 0; h < 60; h++) s += h / Math.pow(2, h);
        System.out.println("sum of h/2^h for h = 0..59: " + s);
    }

    // =============================================================== decrease-key vs lazy deletion
    static void decrease() {
        int n = 100_000, m = 500_000;
        long[] init = randomPrios(n, 4);
        Random r = new Random(5);
        int[] dk = new int[m]; double[] frac = new double[m];
        for (int i = 0; i < m; i++) { dk[i] = r.nextInt(n); frac[i] = r.nextDouble(); }

        // (a) indexed heap
        IHeap h = IHeap.heapify(init, 2);
        cmp = 0; long builtCmp = 0;
        long dcmp = 0, applied = 0;
        long[] cur = init.clone();
        for (int i = 0; i < m; i++) {
            long np = (long) (cur[dk[i]] * frac[i]);
            if (np >= cur[dk[i]]) continue;
            cur[dk[i]] = np; applied++;
            long c0 = cmp; h.decreaseKey(dk[i], np); dcmp += cmp - c0;
        }
        long c1 = cmp; long[] outA = new long[n];
        for (int i = 0; i < n; i++) outA[i] = h.prio[h.extractMin()];
        long ecmp = cmp - c1;
        System.out.println(String.format("indexed heap: n=%,d, %,d decrease-keys requested, %,d applied (new priority below the old one)", n, m, applied));
        System.out.println(String.format("  decrease-keys: %,d comparisons (%.2f each); %,d extract-mins: %,d comparisons (%.2f each); heap size never above %,d",
                dcmp, dcmp / (double) applied, n, ecmp, ecmp / (double) n, n));

        // (b) lazy deletion with java.util.PriorityQueue: every decrease pushes a NEW entry
        final long[] counter = new long[1];
        PriorityQueue<long[]> pq = new PriorityQueue<>(new Comparator<long[]>() {
            public int compare(long[] a, long[] b) { counter[0]++; return a[0] < b[0] ? -1 : (a[0] == b[0] ? 0 : 1); }
        });
        long[] cur2 = init.clone();
        for (int i = 0; i < n; i++) pq.add(new long[]{init[i], i});
        long buildB = counter[0];
        int peak = pq.size();
        for (int i = 0; i < m; i++) {
            long np = (long) (cur2[dk[i]] * frac[i]);
            if (np >= cur2[dk[i]]) continue;
            cur2[dk[i]] = np;
            pq.add(new long[]{np, dk[i]});
            peak = Math.max(peak, pq.size());
        }
        long afterDecr = counter[0];
        boolean[] done = new boolean[n]; long[] outB = new long[n]; int got = 0; long polls = 0;
        while (got < n) {
            long[] e = pq.poll(); polls++;
            int key = (int) e[1];
            if (done[key] || e[0] != cur2[key]) continue;      // stale entry: skip it
            done[key] = true; outB[got++] = e[0];
        }
        long extractB = counter[0] - afterDecr;
        System.out.println(String.format("lazy deletion (java.util.PriorityQueue, new entry per decrease): inserts %,d comparisons; %,d decreases (pushes) %,d comparisons (%.2f each);",
                buildB, applied, afterDecr - buildB, (afterDecr - buildB) / (double) applied));
        System.out.println(String.format("  queue peaked at %,d entries; %,d polls to get all %,d keys out (%,d stale); %,d comparisons (%.2f per poll)",
                peak, polls, n, polls - n, extractB, extractB / (double) polls));
        System.out.println("  same priorities extracted in the same order by both: " + Arrays.equals(outA, outB));
        long bh = builtCmpOf(init);
        System.out.println(String.format("  totals: indexed heap %,d (heapify %,d + decreases %,d + extracts %,d); lazy %,d (inserts %,d + pushes %,d + polls %,d)",
                bh + dcmp + ecmp, bh, dcmp, ecmp, counter[0], buildB, afterDecr - buildB, extractB));

        // (c) no position map: find the key by scanning the heap array
        IHeap g = IHeap.heapify(init, 2);
        long scanned = 0; int tries = 2000, done2 = 0;
        long[] cur3 = init.clone();
        Random r2 = new Random(6);
        for (int t = 0; t < tries; t++) {
            int key = r2.nextInt(n);
            long np = cur3[key] / 2;
            if (np >= cur3[key]) continue;
            int p = 0; while (g.heap[p] != key) { p++; scanned++; } scanned++;
            cur3[key] = np; g.decreaseKey(key, np); done2++;
        }
        System.out.println(String.format("no position map: finding the key by scanning the array examined %,.0f positions per decrease-key on average (n/2 = %,d), over %,d decreases",
                scanned / (double) done2, n / 2, done2));
    }

    static long builtCmpOf(long[] init) { long c = cmp; cmp = 0; IHeap.heapify(init, 2); long r = cmp; cmp = c; return r; }

    // =============================================================== d-ary heaps
    static void dary() {
        int n = 200_000, m = 1_000_000;
        long[] init = randomPrios(n, 7);
        Random r = new Random(8);
        int[] dk = new int[m]; double[] frac = new double[m];
        for (int i = 0; i < m; i++) { dk[i] = r.nextInt(n); frac[i] = r.nextDouble(); }
        System.out.println(String.format("n=%,d keys; W1 = heapify then n extract-mins; W2 = heapify, %,d decrease-keys (random key to a random lower priority), then n extract-mins", n, m));
        System.out.println("  d   height   W1 build   W1 extracts   W1 total   |  W2 decreases   W2 extracts   W2 total   |  W3 decreases   W3 total");
        for (int d : new int[]{2, 3, 4, 8, 16, 32}) {
            cmp = 0; IHeap h = IHeap.heapify(init, d); long build = cmp;
            cmp = 0; for (int i = 0; i < n; i++) h.extractMin(); long ext = cmp;
            h = IHeap.heapify(init, d);
            long[] cur = init.clone();
            cmp = 0;
            for (int i = 0; i < m; i++) {
                long np = (long) (cur[dk[i]] * frac[i]);
                if (np >= cur[dk[i]]) continue;
                cur[dk[i]] = np; h.decreaseKey(dk[i], np);
            }
            long dec = cmp;
            cmp = 0; for (int i = 0; i < n; i++) h.extractMin(); long ext2 = cmp;
            h = IHeap.heapify(init, d);
            cmp = 0;
            for (int i = 0; i < m; i++) h.decreaseKey(dk[i], -(i + 1));   // every decrease makes the key the new minimum
            long dec3 = cmp;
            cmp = 0; for (int i = 0; i < n; i++) h.extractMin(); long ext3 = cmp;
            int height = 0; long cap = 1, levelSize = 1;
            while (cap < n) { levelSize *= d; cap += levelSize; height++; }
            System.out.println(String.format("%3d   %5d   %,9d   %,11d   %,9d   |  %,12d   %,11d   %,9d   |  %,12d   %,9d", d, height, build, ext, build + ext, dec, ext2, build + dec + ext2, dec3, build + dec3 + ext3));
        }
    }

    // =============================================================== binomial heaps
    static final class BNode {
        long prio; int key; BNode parent; final ArrayList<BNode> child = new ArrayList<>();
        BNode(long p, int k) { prio = p; key = k; }
        int rank() { return child.size(); }
    }

    /** Binomial heap as a binary counter: slot[r] holds the root of the tree B_r, or null. */
    static final class BHeap {
        final BNode[] slot = new BNode[40];
        long n;
        long links;           // number of link operations (each costs exactly one comparison)

        BNode link(BNode a, BNode b) {
            links++;
            if (less(b.prio, a.prio)) { BNode t = a; a = b; b = t; }
            b.parent = a; a.child.add(b);
            return a;
        }

        void insert(BNode x) {
            BNode t = x; int r = 0;
            while (slot[r] != null) { t = link(slot[r], t); slot[r] = null; r++; }
            slot[r] = t; n++;
        }

        /** Binary addition with carry: a full adder per rank. */
        void meld(BHeap o) {
            BNode carry = null;
            for (int r = 0; r < slot.length; r++) {
                BNode[] in = {slot[r], o.slot[r], carry};
                int c = 0; for (BNode x : in) if (x != null) c++;
                BNode a = null, b = null, keep = null;
                for (BNode x : in) if (x != null) { if (keep == null) keep = x; else if (a == null) a = x; else b = x; }
                carry = null; slot[r] = null;
                if (c == 1 || c == 3) slot[r] = keep;
                if (c == 2) carry = link(keep, a);
                if (c == 3) carry = link(a, b);
                o.slot[r] = null;
            }
            n += o.n; o.n = 0;
        }

        BNode extractMin() {
            int best = -1;
            for (int r = 0; r < slot.length; r++)
                if (slot[r] != null && (best < 0 || less(slot[r].prio, slot[best].prio))) best = r;
            BNode m = slot[best]; slot[best] = null; n -= 1L << best;
            BHeap rest = new BHeap();
            for (BNode c : m.child) { c.parent = null; rest.slot[c.rank()] = c; }
            rest.n = (1L << best) - 1;
            meld(rest);
            return m;
        }

        String shape() {
            StringBuilder sb = new StringBuilder();
            for (int r = slot.length - 1; r >= 0; r--) if (slot[r] != null) sb.append(sb.length() > 0 ? " " : "").append("B").append(r);
            return sb.toString();
        }
    }

    static void binomial() {
        // structure: sizes and levels of B_k
        BHeap b4 = new BHeap();
        for (int i = 0; i < 16; i++) b4.insert(new BNode(i * 5 % 16, i));
        System.out.println("16 inserts -> trees " + b4.shape() + "; nodes per depth in that tree: " + depthCounts(b4.slot[4]));
        BHeap h = new BHeap();
        for (int i = 0; i < 13; i++) h.insert(new BNode(i * 7 % 13, i));
        System.out.println("13 inserts -> trees " + h.shape() + "   (13 = 1101 in binary); links so far " + h.links);

        System.out.println("insert cost: links per insert = number of trailing 1 bits of the old size");
        for (int n : new int[]{1_000, 100_000, 1_000_000}) {
            BHeap b = new BHeap(); Random r = new Random(9); long maxLinks = 0;
            for (int i = 0; i < n; i++) { long l0 = b.links; b.insert(new BNode(r.nextInt(1_000_000_000), i)); maxLinks = Math.max(maxLinks, b.links - l0); }
            System.out.println(String.format("  n=%,9d: total links %,9d = n - popcount(n) = %,d - %d; max links in one insert %d; amortised %.3f per insert",
                    n, b.links, n, Integer.bitCount(n), maxLinks, b.links / (double) n));
        }
        {
            BHeap b = new BHeap(); int n = (1 << 16) - 1;
            for (int i = 0; i < n; i++) b.insert(new BNode(n - i, i));
            long l0 = b.links; b.insert(new BNode(0, n));
            System.out.println("  one insert into a heap of 2^16 - 1 = 65,535 elements: " + (b.links - l0) + " links; trees afterwards: " + b.shape());
        }
        // compare with a binary heap on the same random priorities
        for (int n : new int[]{100_000}) {
            long[] p = randomPrios(n, 10);
            BHeap b = new BHeap(); cmp = 0;
            for (int i = 0; i < n; i++) b.insert(new BNode(p[i], i));
            long bin = cmp;
            IHeap g = new IHeap(n, 2); cmp = 0;
            for (int i = 0; i < n; i++) g.insert(i, p[i]);
            System.out.println(String.format("  n=%,d random inserts: binomial %,d comparisons, binary heap %,d comparisons", n, bin, cmp));
            cmp = 0; BHeap b2 = new BHeap(); for (int i = 0; i < n; i++) b2.insert(new BNode(n - i, i));
            long bdec = cmp;
            IHeap g2 = new IHeap(n, 2); cmp = 0; for (int i = 0; i < n; i++) g2.insert(i, n - i);
            System.out.println(String.format("  n=%,d decreasing inserts: binomial %,d comparisons, binary heap %,d comparisons", n, bdec, cmp));
            // extract all
            cmp = 0; for (int i = 0; i < n; i++) b.extractMin(); long be = cmp;
            cmp = 0; for (int i = 0; i < n; i++) g.extractMin(); long ge = cmp;
            System.out.println(String.format("  n=%,d extract-mins: binomial %,d comparisons (%.2f each), binary heap %,d (%.2f each)", n, be, be / (double) n, ge, ge / (double) n));
        }
        // meld
        for (int[] ab : new int[][]{{65_535, 65_535}, {100_000, 50_000}, {1_000_000, 1_000_000}}) {
            long[] pa = randomPrios(ab[0], 11), pb = randomPrios(ab[1], 12);
            BHeap x = new BHeap(), y = new BHeap();
            for (int i = 0; i < ab[0]; i++) x.insert(new BNode(pa[i], i));
            for (int i = 0; i < ab[1]; i++) y.insert(new BNode(pb[i], i));
            String sx = x.shape(), sy = y.shape();
            cmp = 0; x.meld(y); long mc = cmp;
            long[] all = new long[ab[0] + ab[1]];
            System.arraycopy(pa, 0, all, 0, ab[0]); System.arraycopy(pb, 0, all, ab[0], ab[1]);
            cmp = 0; IHeap.heapify(all, 2); long bc = cmp;
            System.out.println(String.format("meld %,d + %,d: binomial %d comparisons (%s) + (%s) -> (%s); binary heap (concatenate, then heapify) %,d comparisons",
                    ab[0], ab[1], mc, sx, sy, x.shape(), bc));
        }
    }

    /** Counts the nodes of a binomial tree at each depth by walking the real child lists. */
    static String depthCounts(BNode root) {
        ArrayList<BNode> level = new ArrayList<>();
        level.add(root);
        StringBuilder sb = new StringBuilder();
        while (!level.isEmpty()) {
            sb.append(sb.length() > 0 ? " " : "").append(level.size());
            ArrayList<BNode> next = new ArrayList<>();
            for (BNode x : level) next.addAll(x.child);
            level = next;
        }
        return sb.toString();
    }

    // =============================================================== pitfalls of java.util.PriorityQueue
    static final class Item {
        static long equalsCalls;
        final long prio; final int id;
        Item(long p, int id) { prio = p; this.id = id; }
        @Override public boolean equals(Object o) { equalsCalls++; return o instanceof Item && ((Item) o).id == id; }
        @Override public int hashCode() { return id; }
    }

    static void pitfalls() {
        // 1. remove(Object) scans the queue's array
        int n = 100_000;
        PriorityQueue<Item> pq = new PriorityQueue<>(new Comparator<Item>() {
            public int compare(Item a, Item b) { return Long.compare(a.prio, b.prio); }
        });
        Item[] items = new Item[n];
        Random r = new Random(14);
        for (int i = 0; i < n; i++) { items[i] = new Item(r.nextInt(1_000_000_000), i); pq.add(items[i]); }
        Item.equalsCalls = 0;
        int trials = 100;
        for (int t = 0; t < trials; t++) pq.remove(items[r.nextInt(n)]);
        System.out.println(String.format("PriorityQueue.remove(Object) on a queue of %,d: %,.0f equals() calls per removal on average (n/2 = %,d)", n, Item.equalsCalls / (double) trials, n / 2));

        // 2. changing the priority of an element that is inside the queue
        PriorityQueue<long[]> q = new PriorityQueue<>(new Comparator<long[]>() {
            public int compare(long[] a, long[] b) { return Long.compare(a[0], b[0]); }
        });
        long[] nine = null;
        for (long v : new long[]{5, 3, 8, 1, 9, 2, 7}) { long[] e = {v}; if (v == 9) nine = e; q.add(e); }
        nine[0] = 0;                                    // "decrease-key" by editing the object: the queue is not told
        StringBuilder sb = new StringBuilder();
        while (!q.isEmpty()) sb.append(q.poll()[0]).append(' ');
        System.out.println("priorities 5 3 8 1 9 2 7, the 9 edited to 0 inside the queue; polled in the order: " + sb);

        // 3. equal priorities are not served first-in-first-out
        IHeap h = new IHeap(12, 2);
        for (int i = 0; i < 12; i++) h.insert(i, 7);
        sb = new StringBuilder();
        while (h.n > 0) sb.append(h.extractMin()).append(' ');
        System.out.println("12 items of equal priority inserted as 0..11 come out as: " + sb);
    }

    // =============================================================== top-k
    static void topk() {
        int n = 1_000_000;
        long[] p = randomPrios(n, 13);
        double lg = 0; for (int i = 2; i <= n; i++) lg += Math.log(i) / Math.log(2);
        System.out.println(String.format("n=%,d random priorities; log2(n!) = %,.0f is the fewest comparisons any comparison sort can make", n, lg));
        for (int k : new int[]{10, 1000, 100_000}) {
            // keep the k LARGEST: a min-heap of size k whose root is the smallest of them
            long[] first = Arrays.copyOf(p, k);
            cmp = 0;
            IHeap h = IHeap.heapify(first, 2);
            long build = cmp;
            int replaced = 0;
            for (int i = k; i < n; i++) {
                if (less(h.prio[h.heap[0]], p[i])) {
                    h.prio[h.heap[0]] = p[i]; h.siftDown(0); replaced++;
                }
            }
            long[] sorted = p.clone(); Arrays.sort(sorted);
            long[] got = new long[k]; for (int i = 0; i < k; i++) got[i] = h.prio[i];
            Arrays.sort(got);
            boolean ok = Arrays.equals(got, Arrays.copyOfRange(sorted, n - k, n));
            double expect = 0; for (int i = k + 1; i <= n; i++) expect += k / (double) i;   // element i replaces the root with probability k/i
            System.out.println(String.format("  k=%,7d: %,10d comparisons in total (%.3f per element; heap build %,d); root replaced %,d times (expected %,.0f); result equals the k largest: %b",
                    k, cmp, cmp / (double) n, build, replaced, expect, ok));
        }
    }

    public static void main(String[] a) {
        if (a.length == 0) { System.out.println("usage: java DemoL08 <naive|trace|ops|heapify|decrease|dary|binomial|topk|pitfalls>"); return; }
        switch (a[0]) {
            case "naive": naive(); break;
            case "trace": trace(); break;
            case "ops": ops(); break;
            case "heapify": heapify(); break;
            case "decrease": decrease(); break;
            case "dary": dary(); break;
            case "binomial": binomial(); break;
            case "topk": topk(); break;
            case "pitfalls": pitfalls(); break;
            default: System.out.println("unknown command " + a[0]);
        }
    }
}
