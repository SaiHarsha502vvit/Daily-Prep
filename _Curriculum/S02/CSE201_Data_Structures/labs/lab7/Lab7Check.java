import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.PriorityQueue;
import java.util.Random;

/**
 * Provided class: the test harness behind check_lab7.py. Usage: java -Xss1m Lab7Check <test-name>
 * Prints exactly one line, "OK <detail>" or "FAIL <detail>". Do not edit.
 *
 * Distances are checked with a CERTIFICATE: d[s] = 0; d[v] = INF exactly for unreachable v; no edge between
 * reachable vertices can still be relaxed; and every reachable vertex can be reached from s along "tight" edges
 * (d[u] + w = d[v]). Together these hold exactly for the true distances, and they cannot hold at all if a negative
 * cycle is reachable. A null answer ("negative cycle") is confirmed with an independent Bellman-Ford.
 * Union-find trees are inspected directly in the ParentArray. Spanning forests are checked edge by edge and their
 * weight is compared with an independent Prim.
 */
public class Lab7Check {

    static final long INF = Long.MAX_VALUE;

    static final class Failure extends RuntimeException {
        Failure(String m) { super(m); }
    }

    static void need(boolean ok, String msg) { if (!ok) throw new Failure(msg); }

    static String show(long[] d) {
        if (d == null) return "null";
        StringBuilder b = new StringBuilder("[");
        for (int i = 0; i < d.length && i < 12; i++) { b.append(d[i] == INF ? "INF" : String.valueOf(d[i])); if (i + 1 < d.length) b.append(", "); }
        if (d.length > 12) b.append("...");
        return b.append("]").toString();
    }

    // ------------------------------------------------------------------ shortest-path certificate

    static boolean[] reachable(int n, int[][] edges, int s) {
        List<List<Integer>> g = new ArrayList<>();
        for (int i = 0; i < n; i++) g.add(new ArrayList<Integer>());
        for (int[] e : edges) g.get(e[0]).add(e[1]);
        boolean[] r = new boolean[n];
        ArrayDeque<Integer> q = new ArrayDeque<>();
        r[s] = true; q.add(s);
        while (!q.isEmpty()) { int v = q.poll(); for (int w : g.get(v)) if (!r[w]) { r[w] = true; q.add(w); } }
        return r;
    }

    static void checkDistances(int n, int[][] edges, int s, long[] d, String where) {
        need(d != null, where + ": returned null, but no negative cycle is reachable from " + s);
        need(d.length == n, where + ": result has length " + d.length + ", expected " + n);
        boolean[] r = reachable(n, edges, s);
        for (int v = 0; v < n; v++) {
            if (!r[v]) need(d[v] == INF, where + ": vertex " + v + " cannot be reached but d[" + v + "] = " + d[v] + " (expected INF)");
            else need(d[v] != INF, where + ": vertex " + v + " can be reached but d[" + v + "] = INF");
        }
        need(d[s] == 0, where + ": d[s] = " + d[s] + ", expected 0");
        List<List<int[]>> tight = new ArrayList<>();
        for (int i = 0; i < n; i++) tight.add(new ArrayList<int[]>());
        for (int[] e : edges) {
            int u = e[0], v = e[1];
            if (!r[u]) continue;
            need(d[u] + e[2] >= d[v], where + ": edge " + u + "->" + v + " (weight " + e[2] + ") still relaxes: d[" + u + "] + w = "
                    + (d[u] + e[2]) + " < d[" + v + "] = " + d[v]);
            if (d[u] + e[2] == d[v]) tight.get(u).add(e);
        }
        boolean[] seen = new boolean[n];
        ArrayDeque<Integer> q = new ArrayDeque<>();
        seen[s] = true; q.add(s);
        while (!q.isEmpty()) { int v = q.poll(); for (int[] e : tight.get(v)) if (!seen[e[1]]) { seen[e[1]] = true; q.add(e[1]); } }
        for (int v = 0; v < n; v++)
            need(!r[v] || seen[v], where + ": d[" + v + "] = " + d[v] + " is smaller than the length of any path from " + s);
    }

    /** Independent Bellman-Ford: true if a negative cycle is reachable from s. */
    static boolean negativeCycleReachable(int n, int[][] edges, int s) {
        long[] d = new long[n];
        Arrays.fill(d, INF);
        d[s] = 0;
        for (int round = 0; round < n; round++) {
            boolean changed = false;
            for (int[] e : edges) if (d[e[0]] != INF && d[e[0]] + e[2] < d[e[1]]) { d[e[1]] = d[e[0]] + e[2]; changed = true; }
            if (!changed) return false;
        }
        return true;
    }

    static long reads;

    static long[] runDijkstra(int n, int[][] edges, int s) {
        WeightedDigraph g = new WeightedDigraph(n, edges);
        g.resetEdgeReads();
        long[] d = Lab7Student.dijkstra(g, s);
        reads = g.edgeReads();
        return d;
    }

    static long[] runBellmanFord(int n, int[][] edges, int s) {
        WeightedDigraph g = new WeightedDigraph(n, edges);
        return Lab7Student.bellmanFord(g, s);
    }

    static void checkBellmanFord(int n, int[][] edges, int s, String where) {
        long[] d = runBellmanFord(n, edges, s);
        boolean cyc = negativeCycleReachable(n, edges, s);
        if (cyc) need(d == null, where + ": a negative cycle is reachable from " + s + " but the result is " + show(d) + " instead of null");
        else checkDistances(n, edges, s, d, where);
    }

    static int[][] randomEdges(Random r, int n, int m, int lo, int hi) {
        int[][] e = new int[m][];
        for (int i = 0; i < m; i++) e[i] = new int[]{r.nextInt(n), r.nextInt(n), lo + r.nextInt(hi - lo + 1)};
        return e;
    }

    // ------------------------------------------------------------------ Part A tests

    static String dijSmall() {
        int[][] lecture = {{0,1,4},{0,2,1},{2,1,2},{1,3,1},{2,3,5},{3,4,3}};
        long[] d = runDijkstra(5, lecture, 0);
        need(Arrays.equals(d, new long[]{0, 3, 1, 4, 7}), "L12 example: got " + show(d) + ", expected [0, 3, 1, 4, 7]");
        need(reads <= lecture.length, "L12 example: " + reads + " edge reads, allowed " + lecture.length);
        int[][] c1 = {{0,1,7},{0,2,2},{2,1,3},{2,3,8},{1,3,1},{3,4,2},{1,4,6}};
        d = runDijkstra(5, c1, 0);
        need(Arrays.equals(d, new long[]{0, 5, 2, 6, 8}), "L12 Challenge 1: got " + show(d) + ", expected [0, 5, 2, 6, 8]");
        int[][] odd = {{1,0,1},{0,0,5},{0,2,0},{0,2,3},{2,3,0}};   // self-loop, parallel edges, zero weights, 1 and 4 unreachable
        d = runDijkstra(5, odd, 0);
        checkDistances(5, odd, 0, d, "self-loop, parallel and zero-weight edges");
        d = runDijkstra(1, new int[0][], 0);
        need(Arrays.equals(d, new long[]{0}), "single vertex: got " + show(d));
        return "L12 example and Challenge 1, self-loops, parallel and zero-weight edges, unreachable vertices";
    }

    static String dijRandom() {
        Random r = new Random(71);
        for (int t = 0; t < 400; t++) {
            int n = 1 + r.nextInt(60), m = r.nextInt(4 * n + 1), s = r.nextInt(n);
            int[][] e = randomEdges(r, n, m, 0, 20);
            String where = "random graph #" + t + " (n=" + n + ", m=" + m + ", s=" + s + ")";
            checkDistances(n, e, s, runDijkstra(n, e, s), where);
            need(reads <= m, where + ": " + reads + " edge reads, allowed at most m = " + m);
        }
        return "400 random graphs with weights 0..20 certified; at most m edge reads each";
    }

    static String dijLarge() {
        Random r = new Random(72);
        int n = 100_000, m = 500_000;
        int[][] e = randomEdges(r, n, m, 1, 100);
        long[] d = runDijkstra(n, e, 0);
        checkDistances(n, e, 0, d, "n=100,000 m=500,000");
        need(reads <= m, "n=100,000 m=500,000: " + reads + " edge reads, allowed at most m");
        return String.format("n=100,000 m=500,000 certified, %,d edge reads (bound m)", reads);
    }

    /** Vertex j's estimate improves once for every i < j - 1: many stale heap entries. */
    static String dijStale() {
        int k = 300;
        List<int[]> list = new ArrayList<>();
        for (int i = 0; i < k; i++) {
            if (i + 1 < k) list.add(new int[]{i, i + 1, 1});
            for (int j = i + 2; j < k; j++) list.add(new int[]{i, j, 2 * (j - i)});
        }
        int[][] e = list.toArray(new int[0][]);
        long[] d = runDijkstra(k, e, 0);
        checkDistances(k, e, 0, d, "300 vertices, every estimate improved many times");
        need(reads <= e.length, String.format("300 vertices, every estimate improved many times: %,d edge reads, allowed at most m = %,d (are stale heap entries skipped?)", reads, e.length));
        return String.format("m = %,d edges, %,d edge reads", e.length, reads);
    }

    static String bfSmall() {
        int[][] neg = {{0,1,2},{0,2,5},{2,1,-4},{1,3,1}};
        long[] d = runBellmanFord(4, neg, 0);
        need(Arrays.equals(d, new long[]{0, 1, 5, 2}), "L12 negative edge: got " + show(d) + ", expected [0, 1, 5, 2]");
        need(runBellmanFord(3, new int[][]{{0,1,1},{1,2,-2},{2,1,1}}, 0) == null, "reachable negative cycle 1->2->1: expected null");
        d = runBellmanFord(4, new int[][]{{0,1,1},{2,3,-2},{3,2,1}}, 0);
        need(Arrays.equals(d, new long[]{0, 1, INF, INF}), "negative cycle 2->3->2 that 0 cannot reach: got " + show(d) + ", expected [0, 1, INF, INF]");
        d = runBellmanFord(4, new int[][]{{0,1,3},{2,1,-5},{2,3,7}}, 0);
        need(Arrays.equals(d, new long[]{0, 3, INF, INF}), "edges leaving the unreachable vertex 2: got " + show(d) + ", expected [0, 3, INF, INF] (INF + w?)");
        d = runBellmanFord(3, new int[][]{{1,2,-5},{2,1,7}}, 0);
        need(Arrays.equals(d, new long[]{0, INF, INF}), "only unreachable edges: got " + show(d) + ", expected [0, INF, INF]");
        need(runBellmanFord(2, new int[][]{{0,1,1},{1,1,-1}}, 0) == null, "reachable negative self-loop 1->1: expected null");
        d = runBellmanFord(3, new int[][]{{0,1,1},{1,2,-3},{2,1,3}}, 0);
        need(Arrays.equals(d, new long[]{0, 1, -2}), "zero-weight cycle 1->2->1: got " + show(d) + ", expected [0, 1, -2]");
        // the path 49 -> 48 -> ... -> 0 from s = 49: scanning vertices in increasing order, each round extends it by one edge
        int n = 50;
        int[][] down = new int[n - 1][];
        for (int i = 0; i < n - 1; i++) down[i] = new int[]{i + 1, i, -1};
        d = runBellmanFord(n, down, n - 1);
        need(d != null && d[0] == -(n - 1), "path 49->48->...->0 with weight -1 from s = 49 (needs all n-1 rounds): got "
                + show(d) + (d == null ? "" : ", d[0] = " + d[0] + ", expected -49"));
        int[][] late = Arrays.copyOf(down, n + 1);
        late[n - 1] = new int[]{0, n, 1};
        late[n] = new int[]{n, 0, -2};
        need(runBellmanFord(n + 1, late, n - 1) == null, "the same path ending in the negative cycle 0->50->0: expected null");
        return "L12 examples, unreachable cycles and edges, self-loop, zero-weight cycle, a path needing all n-1 rounds";
    }

    static String bfRandom() {
        Random r = new Random(73);
        int cycles = 0;
        for (int t = 0; t < 500; t++) {
            int n = 1 + r.nextInt(30), m = r.nextInt(3 * n + 1), s = r.nextInt(n);
            int[][] e = randomEdges(r, n, m, -6, 20);
            if (negativeCycleReachable(n, e, s)) cycles++;
            checkBellmanFord(n, e, s, "random graph #" + t + " (n=" + n + ", m=" + m + ", s=" + s + ")");
        }
        return "500 random graphs with weights -6..20 (" + cycles + " with a reachable negative cycle)";
    }

    // ------------------------------------------------------------------ Part B: union-find

    static int depth(int[] parent, int x) { int d = 0; while (parent[x] != x) { x = parent[x]; d++; } return d; }

    static int height(int[] parent) { int h = 0; for (int x = 0; x < parent.length; x++) h = Math.max(h, depth(parent, x)); return h; }

    static int rawRoot(int[] parent, int x) { while (parent[x] != x) x = parent[x]; return x; }

    static int log2(int n) { int k = 0; while ((1 << (k + 1)) <= n) k++; return k; }

    /** Simple reference partition (union by size, path halving) kept by the harness. */
    static final class Ref {
        final int[] p, sz;
        Ref(int n) { p = new int[n]; sz = new int[n]; for (int i = 0; i < n; i++) { p[i] = i; sz[i] = 1; } }
        int find(int x) { while (p[x] != x) { p[x] = p[p[x]]; x = p[x]; } return x; }
        boolean union(int a, int b) { a = find(a); b = find(b); if (a == b) return false; if (sz[a] < sz[b]) { int t = a; a = b; b = t; } p[b] = a; sz[a] += sz[b]; return true; }
    }

    static void unionBoth(Lab7Student.UnionFind uf, Ref ref, int a, int b, String where) {
        boolean got = uf.union(a, b), exp = ref.union(a, b);
        need(got == exp, where + ": union(" + a + ", " + b + ") returned " + got + ", expected " + exp);
    }

    static void agree(Lab7Student.UnionFind uf, Ref ref, ParentArray pa, Random r, int queries, String where) {
        int n = pa.size();
        for (int q = 0; q < queries; q++) {
            int a = r.nextInt(n), b = r.nextInt(n);
            int fa = uf.find(a), fb = uf.find(b);
            need(fa == rawRoot(pa.raw(), a), where + ": find(" + a + ") = " + fa + " but the ParentArray leads to " + rawRoot(pa.raw(), a)
                    + " (are the parent pointers kept in the ParentArray?)");
            need((fa == fb) == (ref.find(a) == ref.find(b)), where + ": " + a + " and " + b
                    + (fa == fb ? " are reported in the same set but are not" : " are in the same set but find gives " + fa + " and " + fb));
        }
    }

    static String ufBasic() {
        int n = 10;
        ParentArray pa = new ParentArray(n);
        Lab7Student.UnionFind uf = new Lab7Student.UnionFind(pa);
        Ref ref = new Ref(n);
        for (int x = 0; x < n; x++) need(uf.find(x) == x, "new structure: find(" + x + ") = " + uf.find(x) + ", expected " + x);
        int[][] ops = {{0,1},{2,3},{1,3},{0,2},{4,5},{6,7},{5,7},{8,9},{9,8},{4,0}};
        for (int[] o : ops) unionBoth(uf, ref, o[0], o[1], "10 elements");
        agree(uf, ref, pa, new Random(74), 200, "10 elements");
        return "10 elements: union return values and find answers match";
    }

    static String ufRank() {
        int n = 1 << 16, bound = log2(n);
        StringBuilder sb = new StringBuilder();
        for (String seq : new String[]{"A", "B", "C"}) {
            ParentArray pa = new ParentArray(n);
            Lab7Student.UnionFind uf = new Lab7Student.UnionFind(pa);
            Ref ref = new Ref(n);
            String where = "sequence " + seq + (seq.equals("A") ? " (union(0,k) for k=1..n-1)" : seq.equals("B") ? " (union(k,k+1))" : " (random unions)");
            if (seq.equals("A")) for (int k = 1; k < n; k++) unionBoth(uf, ref, 0, k, where);
            else if (seq.equals("B")) for (int k = 0; k + 1 < n; k++) unionBoth(uf, ref, k, k + 1, where);
            else { Random r = new Random(75); for (int i = 0; i < n; i++) unionBoth(uf, ref, r.nextInt(n), r.nextInt(n), where); }
            int h = height(pa.raw());
            need(h <= bound, where + ", n = 65,536: a tree has height " + h + " > log2 n = " + bound + " (union by rank or size missing?)");
            agree(uf, ref, pa, new Random(76), 2000, where);
            sb.append(seq).append(": height ").append(h).append("  ");
        }
        return "n = 65,536, every height <= 16: " + sb.toString().trim();
    }

    static String ufCompress() {
        int n = 1 << 16;
        ParentArray pa = new ParentArray(n);
        Lab7Student.UnionFind uf = new Lab7Student.UnionFind(pa);
        Ref ref = new Ref(n);
        for (int s = 1; s < n; s *= 2)
            for (int i = 0; i + s < n; i += 2 * s) unionBoth(uf, ref, i, i + s, "binomial pattern");
        int[] raw = pa.raw();
        int before = height(raw), deepest = 0;
        for (int x = 0; x < n; x++) if (depth(raw, x) > depth(raw, deepest)) deepest = x;
        int root = uf.find(deepest);
        need(raw[deepest] == root, "after find(" + deepest + ") (depth " + depth(raw, deepest) + " before), its parent is "
                + raw[deepest] + ", not the root " + root + " (path compression missing?)");
        for (int x = 0; x < n; x++) uf.find(x);
        for (int x = 0; x < n; x++)
            need(raw[raw[x]] == raw[x], "after find(x) for every x, element " + x + " still has depth " + depth(raw, x) + " (path compression missing?)");
        agree(uf, ref, pa, new Random(77), 2000, "binomial pattern");
        return "height " + before + " before the finds; every element points at its root after find";
    }

    // ------------------------------------------------------------------ Part B: Kruskal

    /** Independent Prim over every component: weight of a minimum spanning forest, and the number of components. */
    static long[] primForest(int n, int[][] edges) {
        List<List<long[]>> g = new ArrayList<>();
        for (int i = 0; i < n; i++) g.add(new ArrayList<long[]>());
        for (int[] e : edges) { g.get(e[0]).add(new long[]{e[1], e[2]}); g.get(e[1]).add(new long[]{e[0], e[2]}); }
        boolean[] in = new boolean[n];
        long total = 0, comps = 0;
        PriorityQueue<long[]> pq = new PriorityQueue<>((a, b) -> Long.compare(a[1], b[1]));
        for (int s = 0; s < n; s++) {
            if (in[s]) continue;
            comps++;
            pq.add(new long[]{s, 0});
            boolean first = true;
            while (!pq.isEmpty()) {
                long[] t = pq.poll();
                int v = (int) t[0];
                if (in[v]) continue;
                in[v] = true;
                if (!first) total += t[1];
                first = false;
                for (long[] e : g.get(v)) if (!in[(int) e[0]]) pq.add(e);
            }
        }
        return new long[]{total, comps};
    }

    static void checkKruskal(int n, int[][] edges, String where) {
        int[][] before = edges.clone();
        List<int[]> chosen = new ArrayList<>();
        long w = Lab7Student.kruskal(n, edges, chosen);
        for (int i = 0; i < edges.length; i++) need(edges[i] == before[i], where + ": the array 'edges' was reordered");
        long[] ref = primForest(n, edges);
        IdentityHashMap<int[], Boolean> input = new IdentityHashMap<>();
        for (int[] e : edges) input.put(e, Boolean.TRUE);
        IdentityHashMap<int[], Boolean> used = new IdentityHashMap<>();
        Ref uf = new Ref(n);
        long sum = 0;
        for (int[] e : chosen) {
            need(e != null && input.containsKey(e), where + ": a chosen edge is not one of the input arrays");
            need(!used.containsKey(e), where + ": edge " + Arrays.toString(e) + " was chosen twice");
            used.put(e, Boolean.TRUE);
            need(uf.union(e[0], e[1]), where + ": chosen edge " + Arrays.toString(e) + " closes a cycle");
            sum += e[2];
        }
        need(chosen.size() == n - ref[1], where + ": " + chosen.size() + " edges chosen, a spanning forest has n - components = " + (n - ref[1]));
        need(sum == w, where + ": returned weight " + w + " but the chosen edges add up to " + sum);
        need(w == ref[0], where + ": weight " + w + ", the minimum is " + ref[0]);
    }

    static String kruskalSmall() {
        int[][] lecture = {{0,1,4},{0,2,3},{1,2,1},{1,3,2},{2,3,4},{3,4,2},{4,5,6},{3,5,7}};
        List<int[]> ch = new ArrayList<>();
        need(Lab7Student.kruskal(6, lecture, ch) == 14, "L12 example: weight is not 14");
        checkKruskal(6, lecture, "L12 example");
        checkKruskal(6, new int[][]{{0,1,5},{1,2,5},{2,0,1},{3,4,-2},{4,5,-3},{5,3,0}}, "two triangles, negative weights, disconnected");
        checkKruskal(1, new int[0][], "one vertex, no edges");
        checkKruskal(3, new int[][]{{0,0,-9},{0,1,4},{0,1,2},{1,2,2},{2,1,1}}, "self-loop and parallel edges");
        return "L12 example (14), a disconnected graph, negative weights, self-loop and parallel edges";
    }

    static String kruskalRandom() {
        Random r = new Random(78);
        for (int t = 0; t < 300; t++) {
            int n = 1 + r.nextInt(60), m = r.nextInt(3 * n + 1);
            int[][] e = new int[m][];
            for (int i = 0; i < m; i++) e[i] = new int[]{r.nextInt(n), r.nextInt(n), r.nextInt(10)};   // many ties
            checkKruskal(n, e, "random graph #" + t + " (n=" + n + ", m=" + m + ")");
        }
        return "300 random graphs with many equal weights, often disconnected";
    }

    static String kruskalLarge() {
        Random r = new Random(79);
        int n = 100_000, m = 500_000;
        int[][] e = new int[m][];
        for (int i = 0; i < m; i++) e[i] = new int[]{r.nextInt(n), r.nextInt(n), r.nextInt()};   // any int: differences overflow
        checkKruskal(n, e, "n=100,000 m=500,000, weights anywhere in the int range");
        return "n=100,000 m=500,000 with weights anywhere in the int range: minimum spanning forest";
    }

    public static void main(String[] args) {
        String key = args.length > 0 ? args[0] : "";
        String detail;
        try {
            if (key.equals("dij_small")) detail = dijSmall();
            else if (key.equals("dij_random")) detail = dijRandom();
            else if (key.equals("dij_large")) detail = dijLarge();
            else if (key.equals("dij_stale")) detail = dijStale();
            else if (key.equals("bf_small")) detail = bfSmall();
            else if (key.equals("bf_random")) detail = bfRandom();
            else if (key.equals("uf_basic")) detail = ufBasic();
            else if (key.equals("uf_rank")) detail = ufRank();
            else if (key.equals("uf_compress")) detail = ufCompress();
            else if (key.equals("kruskal_small")) detail = kruskalSmall();
            else if (key.equals("kruskal_random")) detail = kruskalRandom();
            else if (key.equals("kruskal_large")) detail = kruskalLarge();
            else { System.out.println("FAIL unknown test " + key); return; }
            System.out.println("OK " + detail);
        } catch (Failure f) {
            System.out.println("FAIL " + f.getMessage());
        } catch (StackOverflowError so) {
            System.out.println("FAIL StackOverflowError: recursion too deep (is union by rank keeping the trees flat?)");
        } catch (UnsupportedOperationException u) {
            System.out.println("FAIL " + u.getMessage());
        } catch (OutOfMemoryError oom) {
            System.out.println("FAIL OutOfMemoryError: far more memory than O(n + m)");
        } catch (Throwable t) {
            System.out.println("FAIL " + t.getClass().getSimpleName() + ": " + t.getMessage());
        }
    }
}
