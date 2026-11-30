import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Random;

/**
 * Provided class: the test harness behind check_lab6.py. Usage: java -Xss1m Lab6Check <test-name>
 * Prints exactly one line, "OK <detail>" or "FAIL <detail>". Do not edit.
 *
 * Answers are checked with CERTIFICATES where possible (properties that only correct answers have), so the
 * harness does not need its own copy of the algorithms you write: BFS distances, topological orders and the
 * numbering of components are verified edge by edge. Components of small graphs are compared with brute-force
 * reachability; components of the large graph with an independent algorithm (iterative Tarjan).
 */
public class Lab6Check {

    static final class Failure extends RuntimeException {
        Failure(String m) { super(m); }
    }

    static void need(boolean ok, String msg) { if (!ok) throw new Failure(msg); }

    // ------------------------------------------------------------------ graph generators (fixed seeds)

    static int[][] randomEdges(Random r, int n, int m) {
        int[][] e = new int[m][];
        for (int i = 0; i < m; i++) e[i] = new int[]{r.nextInt(n), r.nextInt(n)};
        return e;
    }

    /** A random DAG: edges go forward in a random permutation of the vertices. */
    static int[][] randomDag(Random r, int n, int m) {
        int[] perm = new int[n];
        for (int i = 0; i < n; i++) perm[i] = i;
        for (int i = n - 1; i > 0; i--) { int j = r.nextInt(i + 1); int t = perm[i]; perm[i] = perm[j]; perm[j] = t; }
        int[][] e = new int[m][];
        for (int i = 0; i < m; i++) {
            int a = r.nextInt(n), b = r.nextInt(n);
            while (a == b) b = r.nextInt(n);
            if (a > b) { int t = a; a = b; b = t; }
            e[i] = new int[]{perm[a], perm[b]};
        }
        return e;
    }

    static int[][] path(int n, boolean closeCycle) {
        int[][] e = new int[closeCycle ? n : n - 1][];
        for (int i = 0; i + 1 < n; i++) e[i] = new int[]{i, i + 1};
        if (closeCycle) e[n - 1] = new int[]{n - 1, 0};
        return e;
    }

    static int[][] concat(int[][] a, int[][] b) {
        int[][] c = Arrays.copyOf(a, a.length + b.length);
        System.arraycopy(b, 0, c, a.length, b.length);
        return c;
    }

    // ------------------------------------------------------------------ certificates

    /** True BFS distances are exactly the labels that pass these three tests (see the lab page). */
    static void checkBfs(int n, int[][] edges, int s, int[] d, String where) {
        need(d != null, where + ": bfs returned null");
        need(d.length == n, where + ": dist has length " + d.length + ", expected " + n);
        need(d[s] == 0, where + ": dist[s] = " + d[s] + ", expected 0");
        for (int v = 0; v < n; v++) need(d[v] >= -1 && (d[v] != 0 || v == s), where + ": dist[" + v + "] = " + d[v] + " is not a valid label");
        boolean[] hasParent = new boolean[n];
        hasParent[s] = true;
        for (int[] e : edges) {
            int u = e[0], v = e[1];
            if (d[u] >= 0) {
                need(d[v] >= 0, where + ": " + v + " is reachable through the edge " + u + "->" + v + " but has dist -1");
                need(d[v] <= d[u] + 1, where + ": edge " + u + "->" + v + " has dist " + d[u] + " -> " + d[v] + " (a shorter path exists)");
                if (d[v] == d[u] + 1) hasParent[v] = true;
            }
        }
        for (int v = 0; v < n; v++)
            need(d[v] < 0 || hasParent[v], where + ": dist[" + v + "] = " + d[v] + " but no edge comes from a vertex at distance " + (d[v] - 1));
    }

    static void checkTopo(int n, int[][] edges, int[] order, String where) {
        need(order != null, where + ": returned null for a graph without cycles");
        need(order.length == n, where + ": order has " + order.length + " entries, expected " + n);
        int[] pos = new int[n];
        Arrays.fill(pos, -1);
        for (int i = 0; i < n; i++) {
            int v = order[i];
            need(v >= 0 && v < n, where + ": order contains " + v + ", not a vertex");
            need(pos[v] == -1, where + ": vertex " + v + " appears twice");
            pos[v] = i;
        }
        for (int[] e : edges)
            need(pos[e[0]] < pos[e[1]], where + ": edge " + e[0] + "->" + e[1] + " goes backwards in the order");
    }

    /** Values 0..c-1, all used, comp[u] <= comp[v] on every edge. Returns c. */
    static int checkNumbering(int n, int[][] edges, int[] comp, String where) {
        need(comp != null, where + ": components returned null");
        need(comp.length == n, where + ": comp has length " + comp.length + ", expected " + n);
        int c = 0;
        for (int v = 0; v < n; v++) {
            need(comp[v] >= 0 && comp[v] < n, where + ": comp[" + v + "] = " + comp[v] + " is out of range");
            c = Math.max(c, comp[v] + 1);
        }
        boolean[] used = new boolean[c];
        for (int x : comp) used[x] = true;
        for (int x = 0; x < c; x++) need(used[x], where + ": component number " + x + " is skipped (numbers must be 0.." + (c - 1) + ")");
        for (int[] e : edges)
            need(comp[e[0]] <= comp[e[1]], where + ": edge " + e[0] + "->" + e[1] + " goes from component " + comp[e[0]]
                    + " to component " + comp[e[1]] + " (numbering must follow the edges)");
        return c;
    }

    /** Relabel by first occurrence so that two labellings of the same partition become equal. */
    static int[] canonical(int[] comp) {
        int[] map = new int[comp.length + 1];
        Arrays.fill(map, -1);
        int[] out = new int[comp.length];
        int next = 0;
        for (int v = 0; v < comp.length; v++) {
            if (map[comp[v]] == -1) map[comp[v]] = next++;
            out[v] = map[comp[v]];
        }
        return out;
    }

    static void samePartition(int[] got, int[] expected, String where) {
        int[] a = canonical(got), b = canonical(expected);
        for (int v = 0; v < a.length; v++) {
            if (a[v] != b[v]) {
                int w = -1;
                for (int u = 0; u < v && w < 0; u++) if ((a[u] == a[v]) != (b[u] == b[v])) w = u;
                if (w < 0) w = 0;
                throw new Failure(where + ": vertices " + w + " and " + v + (b[w] == b[v] ? " reach each other but got different components"
                        : " do not reach each other but got the same component"));
            }
        }
    }

    // ------------------------------------------------------------------ independent references

    /** Brute force: u ~ v iff each reaches the other, by one BFS per vertex. For small n only. */
    static int[] bruteComponents(int n, int[][] edges) {
        List<List<Integer>> g = new ArrayList<>();
        for (int i = 0; i < n; i++) g.add(new ArrayList<Integer>());
        for (int[] e : edges) g.get(e[0]).add(e[1]);
        boolean[][] reach = new boolean[n][n];
        for (int s = 0; s < n; s++) {
            ArrayDeque<Integer> q = new ArrayDeque<>();
            q.add(s); reach[s][s] = true;
            while (!q.isEmpty()) { int v = q.poll(); for (int w : g.get(v)) if (!reach[s][w]) { reach[s][w] = true; q.add(w); } }
        }
        int[] comp = new int[n];
        Arrays.fill(comp, -1);
        int c = 0;
        for (int v = 0; v < n; v++) {
            if (comp[v] != -1) continue;
            for (int w = v; w < n; w++) if (reach[v][w] && reach[w][v]) comp[w] = c;
            c++;
        }
        return comp;
    }

    /** Iterative Tarjan on offset arrays built here (not through Digraph). */
    static int[] tarjan(int n, int[][] edges) {
        int[] off = new int[n + 1];
        for (int[] e : edges) off[e[0] + 1]++;
        for (int v = 0; v < n; v++) off[v + 1] += off[v];
        int[] tgt = new int[edges.length], nx = Arrays.copyOf(off, n);
        for (int[] e : edges) tgt[nx[e[0]]++] = e[1];
        int[] index = new int[n], low = new int[n], stack = new int[n], comp = new int[n], callV = new int[n], callI = new int[n];
        Arrays.fill(index, -1);
        boolean[] on = new boolean[n];
        int sp = 0, idx = 0, c = 0;
        for (int s = 0; s < n; s++) {
            if (index[s] != -1) continue;
            int top = 0; callV[0] = s; callI[0] = off[s];
            index[s] = low[s] = idx++; stack[sp++] = s; on[s] = true;
            while (top >= 0) {
                int v = callV[top];
                if (callI[top] < off[v + 1]) {
                    int w = tgt[callI[top]++];
                    if (index[w] == -1) {
                        index[w] = low[w] = idx++; stack[sp++] = w; on[w] = true;
                        top++; callV[top] = w; callI[top] = off[w];
                    } else if (on[w]) low[v] = Math.min(low[v], index[w]);
                } else {
                    if (low[v] == index[v]) { int w; do { w = stack[--sp]; on[w] = false; comp[w] = c; } while (w != v); c++; }
                    top--;
                    if (top >= 0) { int u = callV[top]; low[u] = Math.min(low[u], low[v]); }
                }
            }
        }
        return comp;
    }

    // ------------------------------------------------------------------ measured calls

    static long reads;

    static int[] runBfs(int n, int[][] edges, int s) {
        Digraph g = new Digraph(n, edges);
        g.resetEdgeReads();
        int[] d = Lab6Student.bfs(g, s);
        reads = g.edgeReads();
        return d;
    }

    static int[] runTopo(int n, int[][] edges) {
        Digraph g = new Digraph(n, edges);
        g.resetEdgeReads();
        int[] o = Lab6Student.topologicalOrder(g);
        reads = g.edgeReads();
        return o;
    }

    static int[] runScc(int n, int[][] edges) {
        Digraph g = new Digraph(n, edges);
        g.resetEdgeReads();
        int[] c = Lab6Student.components(g);
        reads = g.edgeReads();
        return c;
    }

    static void readsAtMost(long bound, String what) {
        need(reads <= bound, what + ": " + reads + " edge reads, allowed at most " + bound);
    }

    // ------------------------------------------------------------------ tests

    static String bfsSmall() {
        int[][] lecture = {{0,1},{1,0},{0,2},{2,0},{1,3},{3,1},{2,3},{3,2},{3,4},{4,3},{5,6},{6,5}};
        int[] d = runBfs(7, lecture, 0);
        need(Arrays.equals(d, new int[]{0, 1, 1, 2, 3, -1, -1}), "lecture graph from 0: got " + Arrays.toString(d) + ", expected [0, 1, 1, 2, 3, -1, -1]");
        // a long branch listed first and a direct edge listed last: depth-first order finds the long one
        int[][] trap = {{0,1},{1,2},{2,3},{3,4},{0,4}};
        d = runBfs(5, trap, 0);
        need(d != null && d.length == 5 && d[4] == 1, "edges 0->1->2->3->4 and 0->4: dist[4] = " + (d == null ? "null" : d[4]) + ", expected 1");
        checkBfs(5, trap, 0, d, "edges 0->1->2->3->4 and 0->4");
        d = runBfs(1, new int[0][], 0);
        need(Arrays.equals(d, new int[]{0}), "single vertex: got " + Arrays.toString(d));
        int[][] directed = {{3,0},{0,1},{1,3},{2,3}};
        d = runBfs(4, directed, 3);
        need(Arrays.equals(d, new int[]{1, 2, -1, 0}), "directed edges, start 3: got " + Arrays.toString(d) + ", expected [1, 2, -1, 0] (2 cannot be reached)");
        return "4 hand-made graphs, including one where depth-first order gives a longer path";
    }

    static String bfsRandom() {
        Random r = new Random(61);
        long worst = 0;
        for (int t = 0; t < 400; t++) {
            int n = 1 + r.nextInt(60), m = r.nextInt(4 * n + 1), s = r.nextInt(n);
            int[][] e = randomEdges(r, n, m);
            int[] d = runBfs(n, e, s);
            checkBfs(n, e, s, d, "random graph #" + t + " (n=" + n + ", m=" + m + ", s=" + s + ")");
            readsAtMost(m, "random graph #" + t);
            worst = Math.max(worst, reads);
        }
        return "400 random digraphs certified; every call used at most m edge reads";
    }

    static String bfsLarge() {
        Random r = new Random(62);
        int n = 200_000, m = 1_000_000;
        int[][] e = randomEdges(r, n, m);
        int[] d = runBfs(n, e, 0);
        checkBfs(n, e, 0, d, "n=200,000 m=1,000,000");
        readsAtMost(m, "n=200,000 m=1,000,000");
        int reached = 0;
        for (int x : d) if (x >= 0) reached++;
        return String.format("n=200,000 m=1,000,000: %,d vertices reached, %,d edge reads (bound m)", reached, reads);
    }

    static String topoSmall() {
        int[][] courses = {{0,2},{1,2},{2,3},{2,4},{4,5}};
        checkTopo(6, courses, runTopo(6, courses), "course DAG from L11");
        readsAtMost(2 * courses.length, "course DAG");
        need(runTopo(3, new int[][]{{0,1},{1,2},{2,0}}) == null, "3-cycle: expected null");
        need(runTopo(2, new int[][]{{0,1},{1,1}}) == null, "self-loop 1->1: expected null");
        int[][] tail = {{0,1},{1,2},{2,3},{3,1},{4,0}};
        need(runTopo(5, tail) == null, "cycle 1->2->3->1 reached from 4->0->1: expected null");
        checkTopo(0, new int[0][], runTopo(0, new int[0][]), "empty graph");
        checkTopo(4, new int[0][], runTopo(4, new int[0][]), "4 vertices, no edges");
        int[][] parallel = {{1,0},{1,0},{2,1}};
        checkTopo(3, parallel, runTopo(3, parallel), "parallel edges 1->0 twice");
        return "course DAG, three cyclic graphs, empty graph, isolated vertices, parallel edges";
    }

    static String topoRandom() {
        Random r = new Random(63);
        for (int t = 0; t < 300; t++) {
            int n = 2 + r.nextInt(60), m = r.nextInt(3 * n + 1);
            int[][] e = randomDag(r, n, m);
            checkTopo(n, e, runTopo(n, e), "random DAG #" + t + " (n=" + n + ", m=" + m + ")");
            readsAtMost(2L * m, "random DAG #" + t);
            // plant a cycle: close a path a -> ... -> b that the DAG already has, or add a 2-cycle
            int[][] c = Arrays.copyOf(e, m + 2);
            int a = r.nextInt(n), b = r.nextInt(n);
            while (b == a) b = r.nextInt(n);
            c[m] = new int[]{a, b};
            c[m + 1] = new int[]{b, a};
            need(runTopo(n, c) == null, "random DAG #" + t + " plus the 2-cycle " + a + "<->" + b + ": expected null");
        }
        Random big = new Random(64);
        int n = 200_000, m = 1_000_000;
        int[][] e = randomDag(big, n, m);
        checkTopo(n, e, runTopo(n, e), "random DAG n=200,000 m=1,000,000");
        readsAtMost(2L * m, "random DAG n=200,000 m=1,000,000");
        return String.format("300 random DAGs and 300 planted cycles; large DAG used %,d edge reads (bound 2m)", reads);
    }

    static String topoDeep() {
        int n = 1_000_000;
        int[][] p = path(n, false);
        checkTopo(n, p, runTopo(n, p), "path of 1,000,000 vertices");
        int[][] back = concat(p, new int[][]{{n - 1, n / 2}});
        need(runTopo(n, back) == null, "path of 1,000,000 vertices plus the edge " + (n - 1) + "->" + (n / 2) + ": expected null");
        return "path of 1,000,000 vertices ordered; the same path with one back edge rejected";
    }

    static String sccSmall() {
        int[][] lecture = {{0,1},{1,2},{2,0},{2,3},{3,4},{4,5},{5,3},{6,5},{6,7},{7,6}};
        int[] c = runScc(8, lecture);
        int k = checkNumbering(8, lecture, c, "lecture graph");
        need(k == 3, "lecture graph: " + k + " components, expected 3");
        samePartition(c, new int[]{0, 0, 0, 1, 1, 1, 2, 2}, "lecture graph");
        readsAtMost(3L * lecture.length, "lecture graph");
        int[][] one = {{2,1}};
        c = runScc(3, one);
        k = checkNumbering(3, one, c, "3 vertices, edge 2->1");
        need(k == 3, "3 vertices and the single edge 2->1: " + k + " components, expected 3 (1 and 2 do not reach each other)");
        Random r = new Random(65);
        for (int t = 0; t < 400; t++) {
            int n = 1 + r.nextInt(40), m = r.nextInt(3 * n + 1);
            int[][] e = randomEdges(r, n, m);
            c = runScc(n, e);
            String where = "random graph #" + t + " (n=" + n + ", m=" + m + ")";
            checkNumbering(n, e, c, where);
            samePartition(c, bruteComponents(n, e), where);
            readsAtMost(3L * m, where);
        }
        return "lecture graph, the 2->1 trap, 400 random digraphs against brute-force reachability";
    }

    static String sccDeep() {
        int n = 1_000_000;
        int[][] p = path(n, false);
        int[] c = runScc(n, p);
        int k = checkNumbering(n, p, c, "path of 1,000,000 vertices");
        need(k == n, "path of 1,000,000 vertices: " + k + " components, expected " + n);
        int[][] ring = path(n, true);
        c = runScc(n, ring);
        k = checkNumbering(n, ring, c, "cycle of 1,000,000 vertices");
        need(k == 1, "cycle of 1,000,000 vertices: " + k + " components, expected 1");
        return "path of 1,000,000 vertices (n components) and a cycle of 1,000,000 vertices (1 component)";
    }

    static String sccLarge() {
        Random r = new Random(66);
        int n = 200_000, m = 1_000_000;
        int[][] e = randomEdges(r, n, m);
        int[] c = runScc(n, e);
        int k = checkNumbering(n, e, c, "n=200,000 m=1,000,000");
        samePartition(c, tarjan(n, e), "n=200,000 m=1,000,000");
        readsAtMost(3L * m, "n=200,000 m=1,000,000");
        return String.format("n=200,000 m=1,000,000: %,d components, %,d edge reads (bound 3m)", k, reads);
    }

    public static void main(String[] args) {
        String key = args.length > 0 ? args[0] : "";
        String detail;
        try {
            if (key.equals("bfs_small")) detail = bfsSmall();
            else if (key.equals("bfs_random")) detail = bfsRandom();
            else if (key.equals("bfs_large")) detail = bfsLarge();
            else if (key.equals("topo_small")) detail = topoSmall();
            else if (key.equals("topo_random")) detail = topoRandom();
            else if (key.equals("topo_deep")) detail = topoDeep();
            else if (key.equals("scc_small")) detail = sccSmall();
            else if (key.equals("scc_deep")) detail = sccDeep();
            else if (key.equals("scc_large")) detail = sccLarge();
            else { System.out.println("FAIL unknown test " + key); return; }
            System.out.println("OK " + detail);
        } catch (Failure f) {
            System.out.println("FAIL " + f.getMessage());
        } catch (StackOverflowError so) {
            System.out.println("FAIL StackOverflowError: the code recurses once per vertex; use an explicit stack or queue");
        } catch (UnsupportedOperationException u) {
            System.out.println("FAIL " + u.getMessage());
        } catch (OutOfMemoryError oom) {
            System.out.println("FAIL OutOfMemoryError: the code uses far more than O(n + m) memory");
        } catch (Throwable t) {
            System.out.println("FAIL " + t.getClass().getSimpleName() + ": " + t.getMessage());
        }
    }
}
