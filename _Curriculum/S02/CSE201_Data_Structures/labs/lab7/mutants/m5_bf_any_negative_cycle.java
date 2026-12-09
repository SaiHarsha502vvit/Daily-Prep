import java.util.Arrays;
import java.util.List;
import java.util.PriorityQueue;

/** Lab 7 mutant: a plausible WRONG solution for testing the grader (see LAB7, "How the grader was tested"). */
public class Lab7Student {

    public static final long INF = Long.MAX_VALUE;

    /** A1: Dijkstra with java.util.PriorityQueue and lazy deletion: an entry whose key is larger than the
     *  current estimate is stale and is skipped before any edge of its vertex is read. */
    public static long[] dijkstra(WeightedDigraph g, int s) {
        int n = g.n();
        long[] d = new long[n];
        Arrays.fill(d, INF);
        d[s] = 0;
        PriorityQueue<long[]> pq = new PriorityQueue<long[]>((a, b) -> Long.compare(a[0], b[0]));
        pq.add(new long[]{0, s});
        while (!pq.isEmpty()) {
            long[] top = pq.poll();
            int v = (int) top[1];
            if (top[0] > d[v]) continue;                       // stale entry
            for (int i = 0; i < g.outDegree(v); i++) {
                int w = g.target(v, i);
                long nd = d[v] + g.weight(v, i);
                if (nd < d[w]) { d[w] = nd; pq.add(new long[]{nd, w}); }
            }
        }
        return d;
    }

    /** A2: Bellman-Ford. Rounds relax every edge whose source has a finite estimate; a round without change
     *  ends the loop; a change in round n proves a reachable negative cycle. */
    public static long[] bellmanFord(WeightedDigraph g, int s) {
        int n = g.n();
        long[] z = new long[n];                                // first: is there a negative cycle anywhere?
        for (int round = 1; round <= n; round++) {
            boolean ch = false;
            for (int v = 0; v < n; v++) for (int i = 0; i < g.outDegree(v); i++) { int w = g.target(v, i); if (z[v] + g.weight(v, i) < z[w]) { z[w] = z[v] + g.weight(v, i); ch = true; } }
            if (!ch) break;
            if (round == n) return null;
        }
        long[] d = new long[n];
        Arrays.fill(d, INF);
        d[s] = 0;
        for (int round = 1; round <= n; round++) {
            boolean changed = false;
            for (int v = 0; v < n; v++) {
                if (d[v] == INF) continue;                     // never compute INF + w
                for (int i = 0; i < g.outDegree(v); i++) {
                    int w = g.target(v, i);
                    long nd = d[v] + g.weight(v, i);
                    if (nd < d[w]) { d[w] = nd; changed = true; }
                }
            }
            if (!changed) return d;
            if (round == n) return null;
        }
        return d;
    }

    /** B3: union by rank (ranks in our own array) and path compression (two passes: find the root, then
     *  point every vertex on the path at it). */
    public static final class UnionFind {
        private final ParentArray p;
        private final int[] rank;

        public UnionFind(ParentArray p) {
            this.p = p;
            this.rank = new int[p.size()];
        }

        public int find(int x) {
            int root = x;
            while (p.get(root) != root) root = p.get(root);
            while (x != root) { int next = p.get(x); p.set(x, root); x = next; }
            return root;
        }

        public boolean union(int a, int b) {
            int ra = find(a), rb = find(b);
            if (ra == rb) return false;
            if (rank[ra] < rank[rb]) { int t = ra; ra = rb; rb = t; }
            p.set(rb, ra);
            if (rank[ra] == rank[rb]) rank[ra]++;
            return true;
        }
    }

    /** B4: Kruskal on a sorted copy (Integer.compare cannot overflow); union returns false for an edge
     *  inside one component, so such edges, self-loops included, are skipped. */
    public static long kruskal(int n, int[][] edges, List<int[]> chosen) {
        int[][] sorted = edges.clone();
        Arrays.sort(sorted, (x, y) -> Integer.compare(x[2], y[2]));
        UnionFind uf = new UnionFind(new ParentArray(n));
        long total = 0;
        for (int[] e : sorted) {
            if (uf.union(e[0], e[1])) { chosen.add(e); total += e[2]; }
        }
        return total;
    }
}
