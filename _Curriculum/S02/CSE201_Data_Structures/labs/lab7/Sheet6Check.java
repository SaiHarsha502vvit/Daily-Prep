import java.util.*;

/**
 * Reproduces every computed answer of Exercise Sheet 6 (B2-ADS, lecture L12).
 * Usage: javac Sheet6Check.java && java Sheet6Check
 */
public class Sheet6Check {
    static final long INF = Long.MAX_VALUE;

    static String fmt(long[] d) {
        StringBuilder b = new StringBuilder("[");
        for (int i = 0; i < d.length; i++) { b.append(d[i] == INF ? "inf" : String.valueOf(d[i])); if (i + 1 < d.length) b.append(", "); }
        return b.append("]").toString();
    }

    /** Dijkstra that prints the heap after every settled vertex; stale entries are marked when popped. */
    static long[] dijkstraTrace(int n, int[][] edges, int s, String[] name) {
        List<List<int[]>> g = new ArrayList<>();
        for (int i = 0; i < n; i++) g.add(new ArrayList<int[]>());
        for (int[] e : edges) g.get(e[0]).add(new int[]{e[1], e[2]});
        long[] d = new long[n]; Arrays.fill(d, INF); d[s] = 0;
        PriorityQueue<long[]> pq = new PriorityQueue<>((a, b) -> a[0] != b[0] ? Long.compare(a[0], b[0]) : Long.compare(a[1], b[1]));
        pq.add(new long[]{0, s});
        while (!pq.isEmpty()) {
            long[] t = pq.poll(); int v = (int) t[1];
            if (t[0] > d[v]) { System.out.println("   pop (" + t[0] + "," + name[v] + ") stale"); continue; }
            for (int[] e : g.get(v)) if (d[v] + e[1] < d[e[0]]) { d[e[0]] = d[v] + e[1]; pq.add(new long[]{d[e[0]], e[0]}); }
            List<long[]> h = new ArrayList<>(pq); h.sort((a, b) -> a[0] != b[0] ? Long.compare(a[0], b[0]) : Long.compare(a[1], b[1]));
            StringBuilder sb = new StringBuilder();
            for (long[] x : h) sb.append("(").append(x[0]).append(",").append(name[(int) x[1]]).append(") ");
            System.out.println("   settle " + name[v] + " at " + d[v] + "; heap: " + sb.toString().trim());
        }
        return d;
    }

    /** Dijkstra without trace (settle once, refuse updates to settled vertices). */
    static long[] dijkstra(int n, int[][] edges, int s) {
        List<List<int[]>> g = new ArrayList<>();
        for (int i = 0; i < n; i++) g.add(new ArrayList<int[]>());
        for (int[] e : edges) g.get(e[0]).add(new int[]{e[1], e[2]});
        long[] d = new long[n]; Arrays.fill(d, INF); d[s] = 0; boolean[] done = new boolean[n];
        PriorityQueue<long[]> pq = new PriorityQueue<>((a, b) -> Long.compare(a[0], b[0]));
        pq.add(new long[]{0, s});
        while (!pq.isEmpty()) {
            long[] t = pq.poll(); int v = (int) t[1];
            if (done[v]) continue; done[v] = true;
            for (int[] e : g.get(v)) if (!done[e[0]] && d[v] + e[1] < d[e[0]]) { d[e[0]] = d[v] + e[1]; pq.add(new long[]{d[e[0]], e[0]}); }
        }
        return d;
    }

    /** Bellman-Ford over the edge list in the given order, printing d after every round. */
    static long[] bellmanFordTrace(int n, int[][] edges, int s, boolean print) {
        long[] d = new long[n]; Arrays.fill(d, INF); d[s] = 0;
        for (int r = 1; r <= n; r++) {
            boolean ch = false;
            for (int[] e : edges) if (d[e[0]] != INF && d[e[0]] + e[2] < d[e[1]]) { d[e[1]] = d[e[0]] + e[2]; ch = true; }
            if (print) System.out.println("   after round " + r + ": " + fmt(d) + (ch ? "" : "  (no change: stop)"));
            if (!ch) return d;
            if (r == n) return null;
        }
        return d;
    }

    static int find(int[] p, int x) { while (p[x] != x) x = p[x]; return x; }

    public static void main(String[] args) {
        // ---------------------------------------------------------------- Exercise 1
        System.out.println("Exercise 1: Dijkstra from s");
        String[] n1 = {"s", "a", "b", "c", "d", "e"};
        int[][] g1 = {{0,1,6},{0,2,2},{2,1,3},{2,3,7},{1,3,1},{1,4,5},{3,4,1},{3,5,6},{4,5,2}};
        long[] d1 = dijkstraTrace(6, g1, 0, n1);
        System.out.println("   distances " + fmt(d1));

        // ---------------------------------------------------------------- Exercise 2
        System.out.println("Exercise 2: Bellman-Ford rounds, edges in the given order");
        int[][] g2 = {{3,4,2},{2,3,-3},{1,2,4},{0,1,3},{0,2,8},{1,3,6}};
        bellmanFordTrace(5, g2, 0, true);

        // ---------------------------------------------------------------- Exercise 3
        int[][] g3 = {{0,1,1},{0,2,2},{2,1,-2}};
        System.out.println("Exercise 3: three vertices s,a,b; Dijkstra " + fmt(dijkstra(3, g3, 0)) + ", Bellman-Ford " + fmt(bellmanFordTrace(3, g3, 0, false)));

        // ---------------------------------------------------------------- Exercise 5: Kruskal, Prim, number of MSTs
        int[][] g5 = {{0,1,2},{0,2,3},{1,2,2},{1,3,4},{2,3,4},{2,4,5},{3,4,1}};
        int n5 = 5;
        int[][] sorted = g5.clone();
        Arrays.sort(sorted, (x, y) -> Integer.compare(x[2], y[2]));   // stable: ties keep input order
        int[] p = new int[n5]; for (int i = 0; i < n5; i++) p[i] = i;
        StringBuilder ks = new StringBuilder(); long kw = 0;
        for (int[] e : sorted) {
            int a = find(p, e[0]), b = find(p, e[1]);
            if (a != b) { p[a] = b; kw += e[2]; ks.append(e[0]).append('-').append(e[1]).append('(').append(e[2]).append(") "); }
            else ks.append("[skip ").append(e[0]).append('-').append(e[1]).append("] ");
        }
        System.out.println("Exercise 5: Kruskal (ties in input order): " + ks.toString().trim() + "  total " + kw);
        int m5 = g5.length, best = Integer.MAX_VALUE, count = 0;
        List<String> trees = new ArrayList<>();
        for (int mask = 0; mask < (1 << m5); mask++) {
            if (Integer.bitCount(mask) != n5 - 1) continue;
            int[] q = new int[n5]; for (int i = 0; i < n5; i++) q[i] = i;
            boolean ok = true; int w = 0; StringBuilder t = new StringBuilder();
            for (int i = 0; i < m5 && ok; i++) if ((mask >> i & 1) == 1) {
                int a = find(q, g5[i][0]), b = find(q, g5[i][1]);
                if (a == b) ok = false; else { q[a] = b; w += g5[i][2]; t.append(g5[i][0]).append('-').append(g5[i][1]).append(' '); }
            }
            if (!ok) continue;
            if (w < best) { best = w; count = 0; trees.clear(); }
            if (w == best) { count++; trees.add("{" + t.toString().trim() + "}"); }
        }
        System.out.println("   minimum weight " + best + ", number of minimum spanning trees " + count + ": " + trees);

        // ---------------------------------------------------------------- Exercise 7: union by rank, then path compression
        int n7 = 8; int[] par = new int[n7], rank = new int[n7]; for (int i = 0; i < n7; i++) par[i] = i;
        int[][] ops = {{0,1},{2,3},{0,2},{4,5},{6,7},{4,6},{0,4}};
        for (int[] o : ops) {
            int a = find(par, o[0]), b = find(par, o[1]);
            if (a == b) continue;
            if (rank[a] < rank[b]) { int t = a; a = b; b = t; }
            par[b] = a; if (rank[a] == rank[b]) rank[a]++;
        }
        System.out.println("Exercise 7: after the unions parent " + Arrays.toString(par) + " rank " + Arrays.toString(rank));
        int x = 7, root = find(par, 7);
        StringBuilder path = new StringBuilder("7"); int y = 7; while (par[y] != y) { y = par[y]; path.append("->").append(y); }
        while (par[x] != root) { int nx = par[x]; par[x] = root; x = nx; }
        System.out.println("   find(7) walks " + path + "; after compression parent " + Arrays.toString(par));

        // ---------------------------------------------------------------- Exercise 8: bottleneck paths
        int n8 = 5; int[][] g8 = {{0,1,4},{0,2,9},{1,2,7},{1,3,8},{2,3,3},{2,4,6},{3,4,5}};
        int bestMax = Integer.MAX_VALUE; String bestPath = "";
        List<List<int[]>> ug = new ArrayList<>(); for (int i = 0; i < n8; i++) ug.add(new ArrayList<int[]>());
        for (int[] e : g8) { ug.get(e[0]).add(new int[]{e[1], e[2]}); ug.get(e[1]).add(new int[]{e[0], e[2]}); }
        List<String> all = new ArrayList<>();
        dfsPaths(ug, 0, 4, 1, 0, "0", all);
        for (String s : all) { String[] parts = s.split(":"); int mx = Integer.parseInt(parts[1]); if (mx < bestMax) { bestMax = mx; bestPath = parts[0]; } }
        int[][] s8 = g8.clone(); Arrays.sort(s8, (a, b) -> Integer.compare(a[2], b[2]));
        int[] q8 = new int[n8]; for (int i = 0; i < n8; i++) q8[i] = i; StringBuilder mst = new StringBuilder();
        for (int[] e : s8) { int a = find(q8, e[0]), b = find(q8, e[1]); if (a != b) { q8[a] = b; mst.append(e[0]).append('-').append(e[1]).append('(').append(e[2]).append(") "); } }
        System.out.println("Exercise 8: " + all.size() + " simple paths 0..4; smallest maximum edge " + bestMax + " on " + bestPath + "; MST " + mst.toString().trim());

        // ---------------------------------------------------------------- Exercise 9: DAG shortest paths
        String[] n9 = {"s", "a", "b", "c", "d", "t"};
        int[][] g9 = {{0,1,5},{0,2,3},{1,2,2},{1,3,6},{2,3,7},{2,4,4},{2,5,2},{3,4,-1},{3,5,1},{4,5,-2}};
        int[] topo = {0, 1, 2, 3, 4, 5};
        long[] d9 = new long[6]; Arrays.fill(d9, INF); d9[0] = 0;
        List<List<int[]>> dg = new ArrayList<>(); for (int i = 0; i < 6; i++) dg.add(new ArrayList<int[]>());
        for (int[] e : g9) dg.get(e[0]).add(new int[]{e[1], e[2]});
        for (int v : topo) if (d9[v] != INF) for (int[] e : dg.get(v)) d9[e[0]] = Math.min(d9[e[0]], d9[v] + e[1]);
        System.out.println("Exercise 9: DAG relaxation in topological order " + fmt(d9) + ", Bellman-Ford " + fmt(bellmanFordTrace(6, g9, 0, false)));

        // ---------------------------------------------------------------- Exercise 10: arbitrage
        String[] cur = {"USD", "EUR", "GBP", "JPY"};
        double[][] rate = {{1, 0.90, 0.80, 150.0}, {1.12, 1, 0.88, 166.0}, {1.25, 1.13, 1, 190.0}, {0.0066, 0.0060, 0.0052, 1}};
        double best10 = 0; String cyc = "";
        for (int a = 0; a < 4; a++) for (int b = 0; b < 4; b++) for (int c = 0; c < 4; c++) {
            if (a == b || b == c || a == c) continue;
            double two = rate[a][b] * rate[b][a];
            double three = rate[a][b] * rate[b][c] * rate[c][a];
            if (two > best10) { best10 = two; cyc = cur[a] + "->" + cur[b] + "->" + cur[a]; }
            if (three > best10) { best10 = three; cyc = cur[a] + "->" + cur[b] + "->" + cur[c] + "->" + cur[a]; }
        }
        // Bellman-Ford with weights -ln(rate) from USD
        double[] dd = new double[4]; Arrays.fill(dd, Double.POSITIVE_INFINITY); dd[0] = 0; boolean neg = false;
        for (int r = 1; r <= 4; r++) {
            boolean ch = false;
            for (int a = 0; a < 4; a++) for (int b = 0; b < 4; b++) if (a != b && dd[a] - Math.log(rate[a][b]) < dd[b] - 1e-12) { dd[b] = dd[a] - Math.log(rate[a][b]); ch = true; }
            if (!ch) break;
            if (r == 4) neg = true;
        }
        System.out.printf("Exercise 10: best cycle of length <= 3: %s multiplies money by %.4f; Bellman-Ford on -ln(rate) reports a negative cycle: %b%n", cyc, best10, neg);
        System.out.printf("   EUR->GBP->USD->EUR: %.4f   USD->EUR->USD: %.4f   USD->JPY->USD: %.4f%n",
                rate[1][2] * rate[2][0] * rate[0][1], rate[0][1] * rate[1][0], rate[0][3] * rate[3][0]);
    }

    static void dfsPaths(List<List<int[]>> g, int v, int target, int mask, int mx, String path, List<String> out) {
        if (v == target) { out.add(path + ":" + mx); return; }
        for (int[] e : g.get(v)) if ((mask >> e[0] & 1) == 0) dfsPaths(g, e[0], target, mask | 1 << e[0], Math.max(mx, e[1]), path + "-" + e[0], out);
    }
}
