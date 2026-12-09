import java.util.*;

/**
 * Every number in lecture L12 comes from this file.
 * Usage:  java DemoL12 <dijkstra|negative|overflow|stale|scale|mst|uf|challenges>
 * Java 8 syntax.  Counts operations, never wall-clock time.
 */
public class DemoL12 {
    static final long INF = Long.MAX_VALUE;
    static long pushes, pops, scans;

    static List<List<int[]>> adj(int n, int[][] edges) {
        List<List<int[]>> g = new ArrayList<>();
        for (int i = 0; i < n; i++) g.add(new ArrayList<int[]>());
        for (int[] e : edges) g.get(e[0]).add(new int[]{e[1], e[2]});
        return g;
    }

    /** Dijkstra with java.util.PriorityQueue (a binary heap) and lazy deletion of stale entries. */
    static long[] dijkstra(int n, int[][] edges, int s, boolean skipStale) {
        List<List<int[]>> g = adj(n, edges);
        long[] d = new long[n]; Arrays.fill(d, INF); d[s] = 0;
        boolean[] done = new boolean[n];
        PriorityQueue<long[]> pq = new PriorityQueue<>((a, b) -> Long.compare(a[0], b[0]));
        pq.add(new long[]{0, s}); pushes++;
        while (!pq.isEmpty()) {
            long[] top = pq.poll(); pops++; int v = (int) top[1];
            if (skipStale && top[0] > d[v]) continue;          // stale: v was settled with a smaller distance
            done[v] = true;
            for (int[] e : g.get(v)) {
                scans++;
                int w = e[0];
                if (!done[w] && d[v] + e[1] < d[w]) { d[w] = d[v] + e[1]; pq.add(new long[]{d[w], w}); pushes++; }
            }
        }
        return d;
    }

    /** Bellman-Ford: returns null if a negative cycle is reachable from s.  guardInf = skip edges out of unreached vertices. */
    static long[] bellmanFord(int n, int[][] edges, int s, boolean guardInf, int[] rounds) {
        long[] d = new long[n]; Arrays.fill(d, INF); d[s] = 0;
        for (int round = 1; round <= n - 1; round++) {
            boolean changed = false;
            for (int[] e : edges) {
                if (guardInf && d[e[0]] == INF) continue;
                if (d[e[0]] + e[2] < d[e[1]]) { d[e[1]] = d[e[0]] + e[2]; changed = true; }
            }
            rounds[0] = round;
            if (!changed) break;
        }
        for (int[] e : edges) {
            if (guardInf && d[e[0]] == INF) continue;
            if (d[e[0]] + e[2] < d[e[1]]) return null;
        }
        return d;
    }

    static String fmt(long[] d) {
        if (d == null) return "null";
        StringBuilder b = new StringBuilder("[");
        for (int i = 0; i < d.length; i++) { b.append(d[i] == INF ? "inf" : String.valueOf(d[i])); if (i + 1 < d.length) b.append(", "); }
        return b.append("]").toString();
    }

    // ------------------------------------------------------------------ union-find variants
    static int[] parent, rank;
    static boolean compress, byRank;
    static long steps, worstFind;

    static void ufInit(int n, boolean r, boolean c) {
        parent = new int[n]; rank = new int[n];
        for (int i = 0; i < n; i++) parent[i] = i;
        byRank = r; compress = c; steps = 0; worstFind = 0;
    }
    static int find(int x) {
        int root = x; long s = 0;
        while (parent[root] != root) { root = parent[root]; s++; }
        if (compress) while (parent[x] != root) { int next = parent[x]; parent[x] = root; x = next; }
        steps += s; worstFind = Math.max(worstFind, s);
        return root;
    }
    static boolean union(int a, int b) {
        int ra = find(a), rb = find(b);
        if (ra == rb) return false;
        if (byRank) {
            if (rank[ra] < rank[rb]) { int t = ra; ra = rb; rb = t; }
            parent[rb] = ra;
            if (rank[ra] == rank[rb]) rank[ra]++;
        } else parent[ra] = rb;                    // naive: hang a's root under b's root
        return true;
    }
    static int height() {
        int h = 0;
        for (int v = 0; v < parent.length; v++) { int d = 0, x = v; while (parent[x] != x) { x = parent[x]; d++; } h = Math.max(h, d); }
        return h;
    }

    static long kruskal(int n, int[][] edges, List<int[]> chosen) {
        int[][] e = edges.clone();
        Arrays.sort(e, (x, y) -> Integer.compare(x[2], y[2]));
        ufInit(n, true, true);
        long w = 0;
        for (int[] ed : e) if (union(ed[0], ed[1])) { w += ed[2]; chosen.add(ed); }
        return w;
    }
    static long prim(int n, int[][] edges, List<String> order) {
        List<List<int[]>> g = new ArrayList<>();
        for (int i = 0; i < n; i++) g.add(new ArrayList<int[]>());
        for (int[] e : edges) { g.get(e[0]).add(new int[]{e[1], e[2], e[0]}); g.get(e[1]).add(new int[]{e[0], e[2], e[1]}); }
        boolean[] in = new boolean[n];
        PriorityQueue<int[]> pq = new PriorityQueue<>((a, b) -> Integer.compare(a[1], b[1]));
        pq.add(new int[]{0, 0, -1}); long w = 0;
        while (!pq.isEmpty()) {
            int[] t = pq.poll();
            if (in[t[0]]) continue;
            in[t[0]] = true; w += t[1];
            if (t[2] >= 0) order.add(t[2] + "-" + t[0] + "(" + t[1] + ")");
            for (int[] e : g.get(t[0])) if (!in[e[0]]) pq.add(e);
        }
        return w;
    }

    public static void main(String[] args) {
        String cmd = args.length > 0 ? args[0] : "dijkstra";
        int[] r = new int[1];
        if (cmd.equals("dijkstra")) {
            int[][] e = {{0,1,4},{0,2,1},{2,1,2},{1,3,1},{2,3,5},{3,4,3}};
            pushes = pops = scans = 0;
            System.out.println("Dijkstra from 0:      " + fmt(dijkstra(5, e, 0, true)) + "  pushes " + pushes + ", pops " + pops + ", edge scans " + scans);
            System.out.println("Bellman-Ford from 0:  " + fmt(bellmanFord(5, e, 0, true, r)) + "  rounds used " + r[0]);
        } else if (cmd.equals("negative")) {
            int[][] neg = {{0,1,2},{0,2,5},{2,1,-4},{1,3,1}};
            System.out.println("negative edge, Dijkstra:     " + fmt(dijkstra(4, neg, 0, true)) + "   (vertices 1 and 3 are wrong)");
            System.out.println("negative edge, Bellman-Ford: " + fmt(bellmanFord(4, neg, 0, true, r)) + "   rounds used " + r[0]);
            int[][] cyc = {{0,1,1},{1,2,-2},{2,1,1}};
            System.out.println("negative cycle 1->2->1 (weight -1) reachable from 0: Bellman-Ford returns " + fmt(bellmanFord(3, cyc, 0, true, r)));
            int[][] far = {{0,1,1},{2,3,-2},{3,2,1}};
            System.out.println("negative cycle 2->3->2 NOT reachable from 0:        Bellman-Ford returns " + fmt(bellmanFord(4, far, 0, true, r)));
        } else if (cmd.equals("overflow")) {
            int[][] e = {{0,1,3},{2,1,-5},{2,3,7}};   // vertex 2 is unreachable from 0
            System.out.println("with the guard:    " + fmt(bellmanFord(4, e, 0, true, r)));
            System.out.println("without the guard: " + fmt(bellmanFord(4, e, 0, false, r))
                    + "   (inf + 7 wraps around to " + (Long.MAX_VALUE + 7) + "; inf - 5 is below inf)");
        } else if (cmd.equals("stale") || cmd.equals("scale")) {
            Random rnd = new Random(7); int n = 100_000, m = 500_000; int[][] big = new int[m][];
            for (int i = 0; i < m; i++) big[i] = new int[]{rnd.nextInt(n), rnd.nextInt(n), 1 + rnd.nextInt(100)};
            pushes = pops = scans = 0; long[] d = dijkstra(n, big, 0, true);
            int reached = 0; for (long x : d) if (x != INF) reached++;
            long reachedEdges = 0; for (int[] e : big) if (d[e[0]] != INF) reachedEdges++;
            double bound = (m + n) * (Math.log(n) / Math.log(2));
            System.out.printf("random n=%,d m=%,d: %,d vertices reached, %,d edges leave them; edge scans %,d, pushes %,d, pops %,d; (m+n)log2 n = %,.0f%n",
                    n, m, reached, reachedEdges, scans, pushes, pops, bound);
            if (cmd.equals("stale")) {
                pushes = pops = scans = 0; long[] d2 = dijkstra(n, big, 0, false);
                System.out.printf("same graph, stale entries NOT skipped: edge scans %,d, pushes %,d, pops %,d; distances equal: %b%n",
                        scans, pushes, pops, Arrays.equals(d, d2));
            }
        } else if (cmd.equals("mst")) {
            int[][] e = {{0,1,4},{0,2,3},{1,2,1},{1,3,2},{2,3,4},{3,4,2},{4,5,6},{3,5,7}};
            List<int[]> ch = new ArrayList<>(); long kw = kruskal(6, e, ch);
            StringBuilder sb = new StringBuilder();
            for (int[] c : ch) sb.append(c[0]).append('-').append(c[1]).append('(').append(c[2]).append(") ");
            System.out.println("Kruskal adds, in order: " + sb.toString().trim() + "   total " + kw);
            List<String> po = new ArrayList<>(); long pw = prim(6, e, po);
            System.out.println("Prim from 0 adds:       " + String.join(" ", po) + "   total " + pw);
        } else if (cmd.equals("uf")) {
            int n = 1 << 16;
            String[] names = {"naive linking          ", "union by rank only     ", "path compression only  ", "rank + path compression"};
            for (String seq : new String[]{"A", "B", "C"}) {
                System.out.println("sequence " + seq + (seq.equals("A") ? ": union(0,k) for k = 1..n-1, then find(v) for every v"
                        : seq.equals("B") ? ": union(k,k+1) for k = 0..n-2, then find(v) for every v"
                        : ": 2n random operations, half unions, half finds (seed 5)"));
                for (int var = 0; var < 4; var++) {
                    ufInit(n, var == 1 || var == 3, var >= 2);
                    if (seq.equals("A")) { for (int k = 1; k < n; k++) union(0, k); }
                    else if (seq.equals("B")) { for (int k = 0; k + 1 < n; k++) union(k, k + 1); }
                    int h = height();
                    if (seq.equals("C")) {
                        Random rr = new Random(5);
                        for (int i = 0; i < 2 * n; i++) { if (rr.nextBoolean()) union(rr.nextInt(n), rr.nextInt(n)); else find(rr.nextInt(n)); }
                        h = height();
                    } else for (int v = 0; v < n; v++) find(v);
                    System.out.printf("  %s  height after unions %6d   total pointer steps %,14d   worst single find %,7d%n", names[var], h, steps, worstFind);
                }
            }
            System.out.println("n = 65,536, so log2 n = 16");
        } else if (cmd.equals("challenges")) {
            int[][] c1 = {{0,1,7},{0,2,2},{2,1,3},{2,3,8},{1,3,1},{3,4,2},{1,4,6}};
            System.out.println("Challenge 1, Dijkstra from 0:            " + fmt(dijkstra(5, c1, 0, true)));
            int[][] c4 = {{0,3,1},{0,1,-1},{1,2,-1},{2,3,2}};
            System.out.println("Challenge 4, Bellman-Ford, original:      " + fmt(bellmanFord(4, c4, 0, true, r)));
            int[][] c4b = {{0,3,2},{0,1,0},{1,2,0},{2,3,3}};
            System.out.println("Challenge 4, Dijkstra after adding 1:     " + fmt(dijkstra(4, c4b, 0, true)));
            int[][] fwd = {{0,1,1},{1,2,1},{2,3,1},{3,4,1}}, rev = {{3,4,1},{2,3,1},{1,2,1},{0,1,1}};
            bellmanFord(5, fwd, 0, true, r); int a = r[0];
            bellmanFord(5, rev, 0, true, r);
            System.out.println("Challenge 5, rounds used: path order " + a + ", reverse order " + r[0]);
        } else System.out.println("unknown command " + cmd);
    }
}
