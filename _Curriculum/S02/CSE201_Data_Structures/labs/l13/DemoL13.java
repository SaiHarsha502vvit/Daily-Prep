import java.util.*;

/**
 * Every number in lecture L13 comes from this file.
 * Usage:  java DemoL13 <coin|interval|knapsack|huffman|recursion|lcs|knapdp|wis>
 * Java 8 syntax.  Counts operations (calls, table cells, probes), never wall-clock time.
 */
public class DemoL13 {

    // ---------- coin change ----------
    /** Greedy: largest coin first. d must be ascending and contain 1. */
    static int greedyCoins(int[] d, int amt, List<Integer> used) {
        int c = 0;
        for (int i = d.length - 1; i >= 0; i--) while (amt >= d[i]) { amt -= d[i]; c++; if (used != null) used.add(d[i]); }
        return c;
    }
    /** opt[a] = fewest coins that sum to a (DP over the amount). */
    static int[] optCoins(int[] d, int max) {
        int[] opt = new int[max + 1];
        for (int a = 1; a <= max; a++) {
            opt[a] = Integer.MAX_VALUE;
            for (int c : d) if (c <= a && opt[a - c] + 1 < opt[a]) opt[a] = opt[a - c] + 1;
        }
        return opt;
    }
    static void coin() {
        int[] d = {1, 3, 4};
        List<Integer> used = new ArrayList<>();
        int g = greedyCoins(d, 6, used);
        int[] opt = optCoins(d, 1000);
        System.out.println("denominations {1,3,4}, amount 6: greedy uses " + g + " coins " + used + ", optimum " + opt[6]);
        StringBuilder a = new StringBuilder(), b = new StringBuilder(), c = new StringBuilder();
        for (int x = 1; x <= 12; x++) { a.append(String.format("%3d", x)); b.append(String.format("%3d", greedyCoins(d, x, null))); c.append(String.format("%3d", opt[x])); }
        System.out.println("amount   " + a); System.out.println("greedy   " + b); System.out.println("optimum  " + c);
        int[][] sets = {{1, 3, 4}, {1, 5, 10, 25}, {1, 5, 12}, {1, 2, 5, 10, 20, 50}, {1, 5, 10, 20, 25}};
        for (int[] s : sets) {
            int[] o = optCoins(s, 1000); int bad = 0, first = -1;
            for (int x = 1; x <= 1000; x++) if (greedyCoins(s, x, null) != o[x]) { bad++; if (first < 0) first = x; }
            System.out.println("denominations " + Arrays.toString(s) + ": amounts 1..1000 where greedy is not optimal: " + bad + (bad > 0 ? " (first: " + first + ")" : ""));
        }
    }

    // ---------- interval scheduling ----------
    static boolean compat(int[] x, int[] y) { return x[1] <= y[0] || y[1] <= x[0]; } // half-open [s,f)
    static int bruteMax(int[][] iv) {
        int n = iv.length, best = 0;
        for (int mask = 0; mask < (1 << n); mask++) {
            int cnt = Integer.bitCount(mask); if (cnt <= best) continue;
            boolean ok = true;
            for (int i = 0; i < n && ok; i++) if ((mask >> i & 1) != 0) for (int j = i + 1; j < n; j++) if ((mask >> j & 1) != 0 && !compat(iv[i], iv[j])) { ok = false; break; }
            if (ok) best = cnt;
        }
        return best;
    }
    /** Greedy with a given ordering: scan in that order, keep an interval if it is compatible with all kept ones. */
    static List<int[]> greedy(int[][] iv, Comparator<int[]> order) {
        int[][] s = iv.clone(); Arrays.sort(s, order);
        List<int[]> kept = new ArrayList<>();
        for (int[] x : s) { boolean ok = true; for (int[] k : kept) if (!compat(k, x)) { ok = false; break; } if (ok) kept.add(x); }
        return kept;
    }
    static final Comparator<int[]> BY_FINISH = new Comparator<int[]>() { public int compare(int[] a, int[] b) { return a[1] != b[1] ? a[1] - b[1] : a[0] - b[0]; } };
    static final Comparator<int[]> BY_START = new Comparator<int[]>() { public int compare(int[] a, int[] b) { return a[0] != b[0] ? a[0] - b[0] : a[1] - b[1]; } };
    static final Comparator<int[]> BY_LEN = new Comparator<int[]>() { public int compare(int[] a, int[] b) { int la = a[1] - a[0], lb = b[1] - b[0]; return la != lb ? la - lb : a[0] - b[0]; } };
    static String show(List<int[]> l) { StringBuilder sb = new StringBuilder(); for (int[] x : l) sb.append("[" + x[0] + "," + x[1] + ") "); return sb.toString().trim(); }

    static void interval() {
        int[][] ex = {{0, 6}, {1, 4}, {3, 5}, {3, 8}, {4, 7}, {5, 9}, {6, 10}, {8, 11}};
        System.out.println("8 intervals, earliest finish first keeps: " + show(greedy(ex, BY_FINISH)) + "  (brute-force optimum size " + bruteMax(ex) + ")");
        int[][] a = {{0, 10}, {1, 3}, {4, 6}};
        System.out.println("earliest START on {[0,10),[1,3),[4,6)}: " + show(greedy(a, BY_START)) + " (size " + greedy(a, BY_START).size() + "), optimum " + bruteMax(a));
        int[][] b = {{0, 5}, {4, 7}, {6, 11}};
        System.out.println("SHORTEST first on {[0,5),[4,7),[6,11)}: " + show(greedy(b, BY_LEN)) + " (size " + greedy(b, BY_LEN).size() + "), optimum " + bruteMax(b));
        Random r = new Random(13);
        int trials = 5000, n = 12, badF = 0, badS = 0, badL = 0, needSwap = 0, swapOk = 0;
        for (int t = 0; t < trials; t++) {
            int[][] iv = new int[n][];
            for (int i = 0; i < n; i++) { int s = r.nextInt(50); iv[i] = new int[]{s, s + 1 + r.nextInt(15)}; }
            int opt = bruteMax(iv);
            List<int[]> gf = greedy(iv, BY_FINISH);
            if (gf.size() < opt) badF++;
            if (greedy(iv, BY_START).size() < opt) badS++;
            if (greedy(iv, BY_LEN).size() < opt) badL++;
            // exchange step: take an optimal solution, replace its first interval by greedy's first choice
            List<int[]> optSet = optimalSet(iv, opt);
            Collections.sort(optSet, BY_FINISH);
            int[] g1 = gf.get(0), o1 = optSet.get(0);
            if (!Arrays.equals(g1, o1)) {
                needSwap++;
                List<int[]> swapped = new ArrayList<>(optSet); swapped.set(0, g1);
                boolean ok = swapped.size() == opt; for (int i = 0; i < swapped.size() && ok; i++) for (int j = i + 1; j < swapped.size(); j++) if (!compat(swapped.get(i), swapped.get(j))) ok = false;
                if (ok) swapOk++;
            }
        }
        System.out.println("5000 random instances of 12 intervals (starts 0..49, lengths 1..15), compared with brute force over all 4096 subsets:");
        System.out.println("  earliest finish first: not optimal in " + badF + " instances");
        System.out.println("  earliest start first:  not optimal in " + badS + " instances");
        System.out.println("  shortest first:        not optimal in " + badL + " instances");
        System.out.println("exchange step (replace the optimum's first interval by greedy's first choice): needed in " + needSwap + " instances, result still a valid optimum in " + swapOk);
    }
    static List<int[]> optimalSet(int[][] iv, int size) {
        int n = iv.length;
        for (int mask = 0; mask < (1 << n); mask++) {
            if (Integer.bitCount(mask) != size) continue;
            List<int[]> s = new ArrayList<>(); boolean ok = true;
            for (int i = 0; i < n; i++) if ((mask >> i & 1) != 0) { for (int[] k : s) if (!compat(k, iv[i])) ok = false; s.add(iv[i]); }
            if (ok) return s;
        }
        return null;
    }

    // ---------- knapsack: greedy by ratio ----------
    static int[] knapBest(int[] w, int[] v, int cap) { // 1-D DP, returns {best value}
        int[] dp = new int[cap + 1];
        for (int i = 0; i < w.length; i++) for (int c = cap; c >= w[i]; c--) dp[c] = Math.max(dp[c], dp[c - w[i]] + v[i]);
        return dp;
    }
    static int[] ratioOrder(final int[] w, final int[] v) {
        Integer[] idx = new Integer[w.length]; for (int i = 0; i < idx.length; i++) idx[i] = i;
        Arrays.sort(idx, new Comparator<Integer>() { public int compare(Integer a, Integer b) { return Integer.compare(v[b] * w[a], v[a] * w[b]); } });
        int[] o = new int[idx.length]; for (int i = 0; i < o.length; i++) o[i] = idx[i]; return o;
    }
    static int greedy01(int[] w, int[] v, int cap) { int val = 0; for (int i : ratioOrder(w, v)) if (w[i] <= cap) { cap -= w[i]; val += v[i]; } return val; }
    static double fractional(int[] w, int[] v, int cap) {
        double val = 0; for (int i : ratioOrder(w, v)) { if (w[i] <= cap) { cap -= w[i]; val += v[i]; } else { val += v[i] * (double) cap / w[i]; break; } } return val;
    }
    static void knapsack() {
        int[] w = {10, 20, 30}, v = {60, 100, 120}; int cap = 50;
        System.out.println("items (w,v) = (10,60) (20,100) (30,120), capacity 50; ratios 6.0 5.0 4.0");
        System.out.println("  greedy by ratio, whole items: value " + greedy01(w, v, cap));
        System.out.println("  fractional knapsack, greedy by ratio: value " + fractional(w, v, cap));
        System.out.println("  0/1 optimum (DP): value " + knapBest(w, v, cap)[cap]);
        Random r = new Random(13); int trials = 5000, bad = 0, fracBelow = 0; double worst = 1;
        for (int t = 0; t < trials; t++) {
            int n = 6; int[] ww = new int[n], vv = new int[n]; int tot = 0;
            for (int i = 0; i < n; i++) { ww[i] = 1 + r.nextInt(20); vv[i] = 1 + r.nextInt(30); tot += ww[i]; }
            int c = tot / 2; int opt = knapBest(ww, vv, c)[c], g = greedy01(ww, vv, c);
            if (g < opt) { bad++; worst = Math.min(worst, (double) g / opt); }
            if (fractional(ww, vv, c) + 1e-9 < opt) fracBelow++;
        }
        System.out.println("5000 random instances (6 items, w 1..20, v 1..30, capacity = half the total weight): ratio-greedy not optimal in " + bad
            + "; worst value ratio greedy/optimum " + String.format("%.3f", worst) + "; fractional value below the 0/1 optimum in " + fracBelow);
        int[] w2 = {1, 100}, v2 = {2, 100}; // classic arbitrarily bad case
        System.out.println("items (1,2) and (100,100), capacity 100: greedy " + greedy01(w2, v2, 100) + ", optimum " + knapBest(w2, v2, 100)[100]);
    }

    // ---------- Huffman ----------
    static class Node implements Comparable<Node> {
        long f; int id; Node l, r; int sym = -1;
        public int compareTo(Node o) { return f != o.f ? Long.compare(f, o.f) : Integer.compare(id, o.id); }
    }
    static int[] huffmanLengths(long[] f, int[] heapOps) {
        PriorityQueue<Node> pq = new PriorityQueue<>(); int id = 0;
        for (int i = 0; i < f.length; i++) { Node x = new Node(); x.f = f[i]; x.sym = i; x.id = id++; pq.add(x); }
        while (pq.size() > 1) { Node a = pq.poll(), b = pq.poll(); Node p = new Node(); p.f = a.f + b.f; p.l = a; p.r = b; p.id = id++; pq.add(p); if (heapOps != null) heapOps[0] += 3; }
        int[] len = new int[f.length]; walk(pq.poll(), 0, len); return len;
    }
    static void walk(Node x, int d, int[] len) { if (x.sym >= 0) { len[x.sym] = Math.max(d, 1); return; } walk(x.l, d + 1, len); walk(x.r, d + 1, len); }
    static long cost(long[] f, int[] len) { long c = 0; for (int i = 0; i < f.length; i++) c += f[i] * len[i]; return c; }
    static void enumerate(int n, int i, int[] len, double kraft, List<int[]> out) {
        if (i == n) { if (Math.abs(kraft - 1.0) < 1e-12) out.add(len.clone()); return; }
        for (int l = 1; l <= n - 1; l++) { double k = kraft + Math.pow(2, -l); if (k <= 1.0 + 1e-12) { len[i] = l; enumerate(n, i + 1, len, k, out); } }
    }
    static void huffman() {
        String names = "abcdef"; long[] f = {35, 20, 15, 12, 10, 8};
        int[] ops = {0}; int[] len = huffmanLengths(f, ops);
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < f.length; i++) sb.append(names.charAt(i)).append(":").append(f[i]).append("->").append(len[i]).append(" bits  ");
        System.out.println("frequencies per 100 symbols, Huffman code lengths: " + sb.toString().trim());
        double ent = 0; for (long x : f) ent += x / 100.0 * (Math.log(100.0 / x) / Math.log(2));
        System.out.println("Huffman cost " + cost(f, len) + " bits per 100 symbols; fixed-length (3 bits) " + 300 + "; entropy bound " + String.format("%.2f", ent * 100) + " bits per 100 symbols");
        System.out.println("merges " + (f.length - 1) + ", heap operations (2 removals + 1 insertion per merge) " + ops[0]);
        // ties: different trees, same cost
        long[] g = {1, 1, 2, 2}; int[] lg = huffmanLengths(g, null);
        System.out.println("frequencies 1,1,2,2: Huffman lengths " + Arrays.toString(lg) + " cost " + cost(g, lg) + "; the length vector 2,2,2,2 also costs " + cost(g, new int[]{2, 2, 2, 2}) + ", and 3,3,1,2 costs " + cost(g, new int[]{3, 3, 1, 2}) + " (a different tree, same cost)");
        List<int[]> all = new ArrayList<>(); int n = 7; enumerate(n, 0, new int[n], 0.0, all);
        System.out.println("length vectors for n=7 satisfying sum 2^-length = 1 (every symbol a leaf of a full binary tree): " + all.size());
        Random r = new Random(13); int trials = 2000, mism = 0;
        for (int t = 0; t < trials; t++) {
            long[] ff = new long[n]; for (int i = 0; i < n; i++) ff[i] = 1 + r.nextInt(100);
            long best = Long.MAX_VALUE; for (int[] l : all) best = Math.min(best, cost(ff, l));
            if (cost(ff, huffmanLengths(ff, null)) != best) mism++;
        }
        System.out.println("2000 random frequency vectors with n=7: Huffman cost differs from the best over all full binary trees in " + mism + " cases");
    }

    // ---------- recursion -> memoisation -> table ----------
    static long calls;
    static long fibNaive(int n) { calls++; return n < 2 ? n : fibNaive(n - 1) + fibNaive(n - 2); }
    static long[] memo;
    static long fibMemo(int n) { calls++; if (n < 2) return n; if (memo[n] != 0) return memo[n]; return memo[n] = fibMemo(n - 1) + fibMemo(n - 2); }
    static int lcsCalls; static int[][] lcsMemo; static String A, B;
    static int lcsNaive(int i, int j) { lcsCalls++; if (i == 0 || j == 0) return 0; if (A.charAt(i - 1) == B.charAt(j - 1)) return 1 + lcsNaive(i - 1, j - 1); return Math.max(lcsNaive(i - 1, j), lcsNaive(i, j - 1)); }
    static int lcsMem(int i, int j) { lcsCalls++; if (i == 0 || j == 0) return 0; if (lcsMemo[i][j] >= 0) return lcsMemo[i][j];
        int r = A.charAt(i - 1) == B.charAt(j - 1) ? 1 + lcsMem(i - 1, j - 1) : Math.max(lcsMem(i - 1, j), lcsMem(i, j - 1)); return lcsMemo[i][j] = r; }
    static void recursion() {
        System.out.println("Fibonacci F(n) by the recursion F(n)=F(n-1)+F(n-2):");
        System.out.println("      n   naive calls   memoised calls   table additions");
        for (int n : new int[]{10, 20, 30, 35, 40}) {
            calls = 0; long a = fibNaive(n); long nc = calls; memo = new long[n + 1]; calls = 0; long b = fibMemo(n);
            System.out.println(String.format("%7d %13d %16d %17d   F(n)=%d %s", n, nc, calls, n - 1, a, a == b ? "" : "MISMATCH"));
        }
        System.out.println("LCS recursion on two strings with no common letter (worst case), length n each:");
        System.out.println("      n   naive calls   memoised calls   distinct subproblems (n+1)^2");
        for (int n : new int[]{4, 6, 8, 10, 12, 14}) {
            StringBuilder s = new StringBuilder(), t = new StringBuilder(); for (int i = 0; i < n; i++) { s.append('a'); t.append('b'); }
            A = s.toString(); B = t.toString(); lcsCalls = 0; lcsNaive(n, n); int nc = lcsCalls;
            lcsMemo = new int[n + 1][n + 1]; for (int[] row : lcsMemo) Arrays.fill(row, -1); lcsCalls = 0; lcsMem(n, n);
            System.out.println(String.format("%7d %13d %16d %27d", n, nc, lcsCalls, (n + 1) * (n + 1)));
        }
    }

    // ---------- LCS table, reconstruction, two rows ----------
    static int[][] lcsTable(String a, String b) {
        int[][] t = new int[a.length() + 1][b.length() + 1];
        for (int i = 1; i <= a.length(); i++) for (int j = 1; j <= b.length(); j++)
            t[i][j] = a.charAt(i - 1) == b.charAt(j - 1) ? t[i - 1][j - 1] + 1 : Math.max(t[i - 1][j], t[i][j - 1]);
        return t;
    }
    static String lcsBuild(String a, String b, int[][] t) { // re-evaluates the recurrence, no parent pointers
        StringBuilder sb = new StringBuilder(); int i = a.length(), j = b.length();
        while (i > 0 && j > 0) {
            if (a.charAt(i - 1) == b.charAt(j - 1)) { sb.append(a.charAt(i - 1)); i--; j--; }
            else if (t[i - 1][j] >= t[i][j - 1]) i--; else j--;
        }
        return sb.reverse().toString();
    }
    static long cells2;
    static int lcsTwoRows(String a, String b) {
        int m = b.length(); int[] prev = new int[m + 1], cur = new int[m + 1];
        for (int i = 1; i <= a.length(); i++) {
            for (int j = 1; j <= m; j++) { cells2++; cur[j] = a.charAt(i - 1) == b.charAt(j - 1) ? prev[j - 1] + 1 : Math.max(prev[j], cur[j - 1]); }
            int[] tmp = prev; prev = cur; cur = tmp;
        }
        return prev[m];
    }
    static void lcs() {
        String a = "BANANAS", b = "ANTENNA"; int[][] t = lcsTable(a, b);
        System.out.println("LCS of " + a + " and " + b + ": table (rows = prefixes of the first string)");
        StringBuilder h = new StringBuilder("    _"); for (int j = 0; j < b.length(); j++) h.append(String.format("%3c", b.charAt(j))); System.out.println(h);
        for (int i = 0; i <= a.length(); i++) { StringBuilder row = new StringBuilder(i == 0 ? " _ " : " " + a.charAt(i - 1) + " "); for (int j = 0; j <= b.length(); j++) row.append(String.format("%3d", t[i][j])); System.out.println(row); }
        System.out.println("length " + t[a.length()][b.length()] + ", reconstructed subsequence \"" + lcsBuild(a, b, t) + "\"; cells computed (n+1)(m+1) = " + (a.length() + 1) * (b.length() + 1));
        Random r = new Random(13); int n = 2000; StringBuilder s = new StringBuilder(), u = new StringBuilder();
        for (int i = 0; i < n; i++) { s.append((char) ('a' + r.nextInt(4))); u.append((char) ('a' + r.nextInt(4))); }
        int[][] big = lcsTable(s.toString(), u.toString()); cells2 = 0; int len2 = lcsTwoRows(s.toString(), u.toString());
        System.out.println("n = m = 2000 random strings over 4 letters: full table " + (n + 1) * (n + 1) + " ints, length " + big[n][n]
            + "; two rows " + 2 * (n + 1) + " ints, length " + len2 + ", cells computed " + cells2 + " (the same count; only the memory changes)");
    }

    // ---------- 0/1 knapsack DP ----------
    static void knapdp() {
        int[] w = {0, 10, 20, 30}, v = {0, 60, 100, 120}; int n = 3, W = 50;
        int[][] dp = new int[n + 1][W + 1]; long cells = 0;
        for (int i = 1; i <= n; i++) for (int c = 0; c <= W; c++) { cells++; dp[i][c] = dp[i - 1][c]; if (c >= w[i]) dp[i][c] = Math.max(dp[i][c], dp[i - 1][c - w[i]] + v[i]); }
        System.out.println("items (10,60) (20,100) (30,120), W=50: rows 1.." + n + ", columns 0.." + W + ", cells computed " + cells + ", optimum " + dp[n][W]);
        StringBuilder row = new StringBuilder("row 3 at capacities 0,10,...,50: ");
        for (int c = 0; c <= W; c += 10) row.append(dp[3][c]).append(' '); System.out.println(row.toString().trim());
        List<Integer> picked = new ArrayList<>(); int i = n, c = W; // the traceback from 04a_DP_Internals, verbatim logic
        while (i > 0 && c > 0) { if (dp[i][c] == dp[i - 1][c]) i--; else { picked.add(i); c -= w[i]; i--; } }
        System.out.println("traceback by re-evaluating the recurrence picks items " + picked);
        int[] fw = {2}, fv = {10}; int cap = 6;
        int[] back = new int[cap + 1]; for (int cc = cap; cc >= fw[0]; cc--) back[cc] = Math.max(back[cc], back[cc - fw[0]] + fv[0]);
        int[] fwd = new int[cap + 1]; for (int cc = fw[0]; cc <= cap; cc++) fwd[cc] = Math.max(fwd[cc], fwd[cc - fw[0]] + fv[0]);
        System.out.println("one item (w=2,v=10), capacity 6: backward inner loop gives " + back[cap] + " (0/1), forward inner loop gives " + fwd[cap] + " (unbounded)");
        System.out.println("pseudo-polynomial growth: 20 items with weights 1..W/4, values 1..1000, 1-D table, counting inner-loop iterations");
        System.out.println("  bits of W   W          iterations   iterations / previous row");
        long prev = 0;
        for (int bits = 10; bits <= 20; bits += 2) {
            int Wd = 1 << bits; Random r = new Random(13 + bits); int[] ww = new int[20], vv = new int[20];
            for (int k = 0; k < 20; k++) { ww[k] = 1 + r.nextInt(Wd / 4); vv[k] = 1 + r.nextInt(1000); }
            int[] d = new int[Wd + 1]; long it = 0;
            for (int k = 0; k < 20; k++) for (int cc = Wd; cc >= ww[k]; cc--) { it++; d[cc] = Math.max(d[cc], d[cc - ww[k]] + vv[k]); }
            System.out.println(String.format("  %9d %10d %12d   %s", bits + 1, Wd, it, prev == 0 ? "-" : String.format("%.2f", (double) it / prev)));
            prev = it;
        }
    }

    // ---------- weighted interval scheduling ----------
    static int wisCmp(int[] a, int[] b) { return a[1] != b[1] ? a[1] - b[1] : a[0] - b[0]; }
    static long probes;
    /** jobs {s,f,w}. Returns optimum weight; fills chosen (indices into the sorted array). */
    static long wis(int[][] jobs, List<int[]> chosen) {
        int n = jobs.length; final int[][] s = jobs.clone();
        Arrays.sort(s, new Comparator<int[]>() { public int compare(int[] a, int[] b) { return wisCmp(a, b); } });
        int[] p = new int[n + 1]; // p[j] = number of jobs (in finish order) that finish by the start of job j, i.e. largest index i < j with f_i <= s_j
        for (int j = 1; j <= n; j++) {
            int lo = 0, hi = j - 1; // binary search over jobs 1..j-1
            while (lo < hi) { probes++; int mid = (lo + hi + 1) >>> 1; if (s[mid - 1][1] <= s[j - 1][0]) lo = mid; else hi = mid - 1; }
            p[j] = lo;
        }
        long[] opt = new long[n + 1];
        for (int j = 1; j <= n; j++) opt[j] = Math.max(opt[j - 1], s[j - 1][2] + opt[p[j]]);
        if (chosen != null) { int j = n; while (j > 0) { if (opt[j] == opt[j - 1]) j--; else { chosen.add(s[j - 1]); j = p[j]; } } Collections.reverse(chosen); }
        return opt[n];
    }
    static long bruteW(int[][] jobs) {
        int n = jobs.length; long best = 0;
        for (int mask = 0; mask < (1 << n); mask++) {
            long sum = 0; boolean ok = true;
            for (int i = 0; i < n && ok; i++) if ((mask >> i & 1) != 0) { sum += jobs[i][2]; for (int j = i + 1; j < n; j++) if ((mask >> j & 1) != 0 && !compat(jobs[i], jobs[j])) { ok = false; break; } }
            if (ok) best = Math.max(best, sum);
        }
        return best;
    }
    static long greedyW(int[][] jobs) { int[][] s = jobs.clone(); Arrays.sort(s, BY_FINISH_W); List<int[]> kept = new ArrayList<>(); long sum = 0;
        for (int[] x : s) { boolean ok = true; for (int[] k : kept) if (!compat(k, x)) { ok = false; break; } if (ok) { kept.add(x); sum += x[2]; } } return sum; }
    static final Comparator<int[]> BY_FINISH_W = new Comparator<int[]>() { public int compare(int[] a, int[] b) { return wisCmp(a, b); } };
    static void wisCmd() {
        int[][] jobs = {{0, 3, 2}, {1, 5, 4}, {4, 6, 4}, {3, 8, 7}, {5, 9, 2}, {7, 10, 3}, {8, 11, 1}};
        List<int[]> ch = new ArrayList<>(); probes = 0; long opt = wis(jobs, ch);
        StringBuilder sb = new StringBuilder(); for (int[] x : ch) sb.append("[" + x[0] + "," + x[1] + ") w=" + x[2] + "  ");
        System.out.println("7 jobs (start, finish, weight): optimum weight " + opt + " with " + sb.toString().trim());
        System.out.println("earliest finish first (ignoring weights) gets weight " + greedyW(jobs) + "; brute force over 128 subsets gives " + bruteW(jobs));
        int[][] tiny = {{0, 6, 10}, {0, 3, 1}, {3, 6, 1}};
        System.out.println("jobs [0,6) w=10, [0,3) w=1, [3,6) w=1: earliest finish first gets weight " + greedyW(tiny) + ", the DP gets " + wis(tiny, null));
        Random r = new Random(13); int trials = 5000, n = 12, badG = 0, badDP = 0;
        for (int t = 0; t < trials; t++) {
            int[][] iv = new int[n][];
            for (int i = 0; i < n; i++) { int s = r.nextInt(50); iv[i] = new int[]{s, s + 1 + r.nextInt(15), 1 + r.nextInt(20)}; }
            long b = bruteW(iv); if (greedyW(iv) < b) badG++; if (wis(iv, null) != b) badDP++;
        }
        System.out.println("5000 random instances of 12 weighted intervals: earliest-finish greedy not optimal in " + badG + "; the DP differs from brute force in " + badDP);
        int N = 100000; int[][] big = new int[N][]; for (int i = 0; i < N; i++) { int s = r.nextInt(10 * N); big[i] = new int[]{s, s + 1 + r.nextInt(50), 1 + r.nextInt(100)}; }
        probes = 0; long v = wis(big, null);
        System.out.println("n = 100000 random jobs: table cells " + (N + 1) + ", binary-search probes " + probes + " (n lg n = " + (long) (N * Math.log(N) / Math.log(2)) + "), optimum weight " + v);
    }

    public static void main(String[] args) {
        String cmd = args.length > 0 ? args[0] : "";
        switch (cmd) {
            case "coin": coin(); break;
            case "interval": interval(); break;
            case "knapsack": knapsack(); break;
            case "huffman": huffman(); break;
            case "recursion": recursion(); break;
            case "lcs": lcs(); break;
            case "knapdp": knapdp(); break;
            case "wis": wisCmd(); break;
            default: System.out.println("usage: java DemoL13 <coin|interval|knapsack|huffman|recursion|lcs|knapdp|wis>");
        }
    }
}
