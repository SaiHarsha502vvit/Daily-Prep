/** Reproduces every computed answer of Exercise Sheet 5, Part B (B2-ADS). Usage: javac Sheet5PartBCheck.java && java Sheet5PartBCheck */
import java.util.*;
public class Sheet5PartBCheck {
    static List<List<Integer>> und(int n, int[][] e) { List<List<Integer>> g = new ArrayList<>(); for (int i = 0; i < n; i++) g.add(new ArrayList<Integer>()); for (int[] x : e) { g.get(x[0]).add(x[1]); g.get(x[1]).add(x[0]); } for (List<Integer> l : g) Collections.sort(l); return g; }
    // DFS classification
    static List<List<Integer>> dg; static int[] d, f, col, low; static int clock;
    static void dfs(int u) { d[u] = ++clock; col[u] = 1;
        for (int v : dg.get(u)) { String k = col[v] == 0 ? "tree" : col[v] == 1 ? "back" : (d[u] < d[v] ? "forward" : "cross"); System.out.println("   " + u + "->" + v + " " + k); if (col[v] == 0) dfs(v); }
        col[u] = 2; f[u] = ++clock; fin.add(u); }
    static List<Integer> fin = new ArrayList<>();
    // blocks via edge stack
    static Deque<String> es = new ArrayDeque<>(); static List<List<String>> blocks = new ArrayList<>();
    static void bl(int v, int p) { d[v] = low[v] = ++clock;
        for (int w : dg.get(v)) {
            if (d[w] == 0) { es.push(v + "-" + w); bl(w, v); low[v] = Math.min(low[v], low[w]);
                if (low[w] >= d[v]) { List<String> b = new ArrayList<>(); String e; do { e = es.pop(); b.add(e); } while (!e.equals(v + "-" + w)); blocks.add(b); System.out.println("   pop at " + v + "-" + w + " (low[" + w + "]=" + low[w] + " >= d[" + v + "]=" + d[v] + "): " + b); } }
            else if (w != p && d[w] < d[v]) { es.push(v + "-" + w); low[v] = Math.min(low[v], d[w]); } } }
    public static void main(String[] a) {
        // B2: BFS trace with queue contents, parents, counts of shortest paths (B8)
        int[][] e2 = {{0,1},{0,2},{1,3},{2,3},{2,4},{3,5},{4,5},{5,6}};
        List<List<Integer>> g = und(8, e2);
        int[] dist = new int[8], par = new int[8]; long[] cnt = new long[8]; Arrays.fill(dist, -1); Arrays.fill(par, -1);
        ArrayDeque<Integer> q = new ArrayDeque<>(); dist[0] = 0; cnt[0] = 1; q.add(0);
        System.out.println("B2 queue before each removal:");
        while (!q.isEmpty()) { System.out.println("   " + q); int v = q.poll();
            for (int w : g.get(v)) { if (dist[w] == -1) { dist[w] = dist[v] + 1; par[w] = v; q.add(w); } if (dist[w] == dist[v] + 1) cnt[w] += cnt[v]; } }
        System.out.println("B2 dist " + Arrays.toString(dist) + " parent " + Arrays.toString(par));
        System.out.println("B8 shortest-path counts " + Arrays.toString(cnt));
        // bipartite check on B2 graph: any edge within a layer?
        boolean bip = true; for (int[] x : e2) if (dist[x[0]] >= 0 && dist[x[0]] == dist[x[1]]) bip = false;
        System.out.println("B2 graph: edge inside a BFS layer? " + (!bip));
        // B3/B5: directed graph
        int[][] lists = {{1,3,4},{2},{0,3},{1},{3,5},{}};
        dg = new ArrayList<>(); for (int[] l : lists) { List<Integer> x = new ArrayList<>(); for (int v : l) x.add(v); dg.add(x); }
        d = new int[6]; f = new int[6]; col = new int[6]; clock = 0;
        System.out.println("B3 edges in examination order:");
        for (int s = 0; s < 6; s++) if (col[s] == 0) dfs(s);
        for (int i = 0; i < 6; i++) System.out.println("   " + i + " d/f " + d[i] + "/" + f[i]);
        System.out.println("B5 finishing order " + fin);
        // Kosaraju second pass
        List<List<Integer>> rev = new ArrayList<>(); for (int i = 0; i < 6; i++) rev.add(new ArrayList<Integer>());
        for (int u = 0; u < 6; u++) for (int v : dg.get(u)) rev.get(v).add(u);
        int[] comp = new int[6]; Arrays.fill(comp, -1); int c = 0;
        for (int i = 5; i >= 0; i--) { int s = fin.get(i); if (comp[s] != -1) continue; List<Integer> found = new ArrayList<>();
            ArrayDeque<Integer> st = new ArrayDeque<>(); st.push(s); comp[s] = c; while (!st.isEmpty()) { int v = st.pop(); found.add(v); for (int w : rev.get(v)) if (comp[w] == -1) { comp[w] = c; st.push(w); } }
            Collections.sort(found); System.out.println("   start " + s + " -> component " + c + " = " + found); c++; }
        // B6: blocks of the lecture graph
        dg = und(7, new int[][]{{0,1},{1,2},{2,0},{1,3},{3,4},{4,5},{5,3},{4,6}});
        d = new int[7]; low = new int[7]; clock = 0;
        System.out.println("B6 lists " + dg);
        bl(0, -1);
        System.out.println("B6 blocks " + blocks);
        // B4 check: number of topological orders of two small DAGs by brute force
        System.out.println("B4 orders of 0->1->2 plus 0->2: " + countTopo(3, new int[][]{{0,1},{1,2},{0,2}}) + "; of 0->1, 0->2: " + countTopo(3, new int[][]{{0,1},{0,2}}));
    }
    static int countTopo(int n, int[][] e) { int[] p = new int[n]; for (int i = 0; i < n; i++) p[i] = i; return perm(p, 0, e); }
    static int perm(int[] p, int k, int[][] e) { if (k == p.length) { int[] pos = new int[p.length]; for (int i = 0; i < p.length; i++) pos[p[i]] = i; for (int[] x : e) if (pos[x[0]] > pos[x[1]]) return 0; return 1; }
        int s = 0; for (int i = k; i < p.length; i++) { int t = p[k]; p[k] = p[i]; p[i] = t; s += perm(p, k + 1, e); t = p[k]; p[k] = p[i]; p[i] = t; } return s; }
}
