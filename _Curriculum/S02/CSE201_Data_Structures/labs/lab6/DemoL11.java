import java.util.*;

/**
 * Every number in lecture L11 comes from this file.
 * Usage:  java DemoL11 <bfs|topo|scc|deep|fake|cut|reps|scale>
 * Java 8 syntax.  Counts operations, never wall-clock time.
 */
public class DemoL11 {
    static long steps; // vertices taken out of the queue + edge ends scanned

    static List<List<Integer>> graph(int n, int[][] edges, boolean directed) {
        List<List<Integer>> g = new ArrayList<>();
        for (int i = 0; i < n; i++) g.add(new ArrayList<Integer>());
        for (int[] e : edges) { g.get(e[0]).add(e[1]); if (!directed) g.get(e[1]).add(e[0]); }
        return g;
    }

    /** BFS: dist[v] = fewest edges from s, -1 if unreachable. */
    static int[] bfs(List<List<Integer>> g, int s) {
        int[] dist = new int[g.size()]; Arrays.fill(dist, -1);
        ArrayDeque<Integer> q = new ArrayDeque<>(); dist[s] = 0; q.add(s);
        while (!q.isEmpty()) {
            int v = q.poll(); steps++;
            for (int w : g.get(v)) { steps++; if (dist[w] == -1) { dist[w] = dist[v] + 1; q.add(w); } }
        }
        return dist;
    }

    /** Kahn's algorithm: a topological order, or null if the graph has a cycle. */
    static int[] topo(List<List<Integer>> g) {
        int n = g.size(); int[] indeg = new int[n];
        for (List<Integer> out : g) for (int w : out) indeg[w]++;
        ArrayDeque<Integer> q = new ArrayDeque<>();
        for (int v = 0; v < n; v++) if (indeg[v] == 0) q.add(v);
        int[] order = new int[n]; int k = 0;
        while (!q.isEmpty()) {
            int v = q.poll(); order[k++] = v;
            for (int w : g.get(v)) if (--indeg[w] == 0) q.add(w);
        }
        return k == n ? order : null;
    }

    /** Iterative DFS with true finishing order: each stack frame is (vertex, index of the next edge to try). */
    static int[] finishOrder(List<List<Integer>> g) {
        int n = g.size(); boolean[] seen = new boolean[n]; int[] fin = new int[n]; int f = 0;
        for (int s = 0; s < n; s++) {
            if (seen[s]) continue;
            ArrayDeque<int[]> st = new ArrayDeque<>(); st.push(new int[]{s, 0}); seen[s] = true;
            while (!st.isEmpty()) {
                int[] top = st.peek(); int v = top[0];
                if (top[1] < g.get(v).size()) {
                    int w = g.get(v).get(top[1]++);
                    if (!seen[w]) { seen[w] = true; st.push(new int[]{w, 0}); }
                } else { st.pop(); fin[f++] = v; }
            }
        }
        return fin;
    }

    /** The tempting shortcut: pop, mark, push all unmarked neighbours; use the reversed marking order as "finishing order". */
    static int[] shortcutOrder(List<List<Integer>> g) {
        int n = g.size(); boolean[] mark = new boolean[n]; int[] order = new int[n]; int k = 0;
        for (int s = 0; s < n; s++) {
            if (mark[s]) continue;
            ArrayDeque<Integer> st = new ArrayDeque<>(); st.push(s);
            while (!st.isEmpty()) {
                int v = st.pop(); if (mark[v]) continue;
                mark[v] = true; order[k++] = v;
                for (int w : g.get(v)) if (!mark[w]) st.push(w);
            }
        }
        int[] fin = new int[n]; for (int i = 0; i < n; i++) fin[i] = order[n - 1 - i];
        return fin;
    }

    /** Kosaraju's second pass: search the reversed graph in decreasing finishing order. Returns comp[]. */
    static int[] secondPass(List<List<Integer>> g, int[] fin) {
        int n = g.size(); List<List<Integer>> rev = new ArrayList<>();
        for (int i = 0; i < n; i++) rev.add(new ArrayList<Integer>());
        for (int v = 0; v < n; v++) for (int w : g.get(v)) rev.get(w).add(v);
        int[] comp = new int[n]; Arrays.fill(comp, -1); int c = 0;
        for (int i = n - 1; i >= 0; i--) {
            int s = fin[i]; if (comp[s] != -1) continue;
            ArrayDeque<Integer> st = new ArrayDeque<>(); st.push(s); comp[s] = c;
            while (!st.isEmpty()) { int v = st.pop(); for (int w : rev.get(v)) if (comp[w] == -1) { comp[w] = c; st.push(w); } }
            c++;
        }
        return comp;
    }

    static int count(int[] comp) { int c = 0; for (int x : comp) c = Math.max(c, x + 1); return c; }

    static boolean samePartition(int[] a, int[] b) {
        for (int i = 0; i < a.length; i++)
            for (int j = 0; j < a.length; j++) if ((a[i] == a[j]) != (b[i] == b[j])) return false;
        return true;
    }

    // ---------------------------------------------------------------- recursion depth
    static int[][] pathAdj; static boolean[] seenRec; static int visitedRec;
    static void dfsRec(int v) { seenRec[v] = true; visitedRec++; for (int w : pathAdj[v]) if (!seenRec[w]) dfsRec(w); }

    // ---------------------------------------------------------------- articulation points and bridges
    static List<List<Integer>> ug; static int[] disc, low; static int time;
    static Set<Integer> cut = new TreeSet<>(); static List<String> bridges = new ArrayList<>();
    static void lowLink(int v, int parent) {
        disc[v] = low[v] = ++time; int children = 0;
        for (int w : ug.get(v)) {
            if (disc[w] == 0) {
                children++; lowLink(w, v);
                low[v] = Math.min(low[v], low[w]);
                if (parent != -1 && low[w] >= disc[v]) cut.add(v);
                if (low[w] > disc[v]) bridges.add(v + "-" + w);
            } else if (w != parent) low[v] = Math.min(low[v], disc[w]);
        }
        if (parent == -1 && children > 1) cut.add(v);
    }

    static long used() {
        for (int i = 0; i < 3; i++) System.gc();
        Runtime rt = Runtime.getRuntime(); return rt.totalMemory() - rt.freeMemory();
    }

    public static void main(String[] args) {
        String cmd = args.length > 0 ? args[0] : "bfs";
        if (cmd.equals("bfs")) {
            int[][] e = {{0,1},{0,2},{1,3},{2,3},{3,4},{5,6}};
            steps = 0; int[] d = bfs(graph(7, e, false), 0);
            System.out.println("BFS distances from 0: " + Arrays.toString(d)
                    + "  (steps " + steps + " = vertices taken from the queue + edge ends scanned)");
        } else if (cmd.equals("topo")) {
            String[] names = {"ProgI", "Discrete", "ADS", "Databases", "OS", "Networks"};
            int[][] e = {{0,2},{1,2},{2,3},{2,4},{4,5}};
            StringBuilder sb = new StringBuilder();
            for (int v : topo(graph(6, e, true))) sb.append(names[v]).append(' ');
            System.out.println("topological order: " + sb.toString().trim());
            int[][] cyc = {{0,1},{1,2},{2,0}};
            System.out.println("topological order of a 3-cycle: "
                    + (topo(graph(3, cyc, true)) == null ? "none (no vertex has in-degree 0, so 0 of 3 were output)" : "?"));
        } else if (cmd.equals("scc")) {
            int[][] e = {{0,1},{1,2},{2,0},{2,3},{3,4},{4,5},{5,3},{6,5},{6,7},{7,6}};
            List<List<Integer>> g = graph(8, e, true);
            int[] fin = finishOrder(g); int[] comp = secondPass(g, fin);
            System.out.println("finishing order: " + Arrays.toString(fin));
            System.out.println("strongly connected components: " + count(comp) + "  component of each vertex: " + Arrays.toString(comp));
        } else if (cmd.equals("deep")) {
            for (int n : new int[]{1_000, 10_000, 100_000, 1_000_000}) {
                pathAdj = new int[n][];
                for (int v = 0; v < n; v++) pathAdj[v] = (v + 1 < n) ? new int[]{v + 1} : new int[0];
                seenRec = new boolean[n]; visitedRec = 0; String rec;
                try { dfsRec(0); rec = "visited " + visitedRec; }
                catch (StackOverflowError err) { rec = "StackOverflowError after " + visitedRec + " frames"; }
                List<List<Integer>> g = new ArrayList<>(n);
                for (int v = 0; v < n; v++) g.add(v + 1 < n ? Collections.singletonList(v + 1) : Collections.<Integer>emptyList());
                int[] fin = finishOrder(g);
                System.out.printf("path of %,9d vertices: recursive DFS %s; iterative DFS finished all %,d%n", n, rec, fin.length);
            }
        } else if (cmd.equals("fake")) {
            List<List<Integer>> g = graph(3, new int[][]{{2,1}}, true);
            System.out.println("3 vertices, one edge 2->1: true DFS order gives components " + Arrays.toString(secondPass(g, finishOrder(g)))
                    + ", the shortcut gives " + Arrays.toString(secondPass(g, shortcutOrder(g))));
            Random r = new Random(3); int tried = 0, wrong = 0;
            for (int t = 0; t < 20000; t++) {
                int n = 3 + r.nextInt(3), m = 2 + r.nextInt(5);
                List<List<Integer>> h = new ArrayList<>();
                for (int i = 0; i < n; i++) h.add(new ArrayList<Integer>());
                for (int i = 0; i < m; i++) { int a = r.nextInt(n), b = r.nextInt(n); if (a != b && !h.get(a).contains(b)) h.get(a).add(b); }
                tried++;
                if (!samePartition(secondPass(h, finishOrder(h)), secondPass(h, shortcutOrder(h)))) wrong++;
            }
            System.out.println("random digraphs with 3-5 vertices: " + tried + " tried, the shortcut was wrong on " + wrong);
        } else if (cmd.equals("cut")) {
            int n = 7; int[][] e = {{0,1},{1,2},{2,0},{1,3},{3,4},{4,5},{5,3},{4,6}};
            ug = graph(n, e, false); disc = new int[n]; low = new int[n]; lowLink(0, -1);
            System.out.println("articulation points: " + cut + "   bridges: " + bridges);
            System.out.println("disc: " + Arrays.toString(disc) + "   low: " + Arrays.toString(low));
        } else if (cmd.equals("reps")) {
            int n = 100_000, m = 1_000_000; Random rnd = new Random(42);
            int[] from = new int[m], to = new int[m];
            for (int i = 0; i < m; i++) { from[i] = rnd.nextInt(n); to[i] = rnd.nextInt(n); }
            System.out.printf("n=%,d m=%,d: an adjacency matrix has n*n = %,d cells (%,d MB at one byte per cell)%n",
                    n, m, (long) n * n, (long) n * n / 1_000_000);
            long base = used();
            List<List<Integer>> lists = new ArrayList<>(n);
            for (int i = 0; i < n; i++) lists.add(new ArrayList<Integer>());
            for (int i = 0; i < m; i++) lists.get(from[i]).add(to[i]);
            long listBytes = used() - base;
            int[] off = new int[n + 1], tgt = new int[m];
            for (int i = 0; i < m; i++) off[from[i] + 1]++;
            for (int v = 0; v < n; v++) off[v + 1] += off[v];
            int[] pos = Arrays.copyOf(off, n);
            for (int i = 0; i < m; i++) tgt[pos[from[i]]++] = to[i];
            pos = null;                                        // the fill cursor is temporary: not part of the graph
            long csrBytes = used() - base - listBytes;
            System.out.printf("List<List<Integer>>: about %,d bytes (%.1f per edge); offsets + targets int arrays: about %,d bytes (%.1f per edge)%n",
                    listBytes, listBytes / (double) m, csrBytes, csrBytes / (double) m);
            System.out.println("(kept alive: " + lists.get(0).size() + " " + tgt[off[0]] + ")");
        } else if (cmd.equals("scale")) {
            Random r = new Random(1); int n = 200_000, m = 1_000_000; int[][] er = new int[m][];
            for (int i = 0; i < m; i++) er[i] = new int[]{r.nextInt(n), r.nextInt(n)};
            List<List<Integer>> g = graph(n, er, true);
            steps = 0; int[] d = bfs(g, 0); int reached = 0; for (int x : d) if (x >= 0) reached++;
            int[] comp = secondPass(g, finishOrder(g)); int[] size = new int[count(comp)];
            for (int c : comp) size[c]++;
            int biggest = 0; for (int s : size) biggest = Math.max(biggest, s);
            System.out.printf("random digraph n=%,d m=%,d: BFS reached %,d vertices in %,d steps (n+m = %,d); %,d SCCs, the largest has %,d vertices%n",
                    n, m, reached, steps, n + m, size.length, biggest);
        } else System.out.println("unknown command " + cmd);
    }
}
