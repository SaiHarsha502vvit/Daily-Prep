import java.util.ArrayDeque;
import java.util.Arrays;

/** Lab 6 mutant: a plausible WRONG solution for testing the grader (see LAB6, "How the grader was tested"). */
public class Lab6Student {

    /** Task 1: FIFO queue in a plain array; a vertex is labelled when it is appended, so it enters once. */
    public static int[] bfs(Digraph g, int s) {
        int n = g.n();
        int[] dist = new int[n];
        Arrays.fill(dist, -1);
        int[] queue = new int[n];
        int head = 0, tail = 0;
        dist[s] = 0;
        queue[tail++] = s;
        while (head < tail) {
            int v = queue[head++];
            for (int i = 0; i < g.outDegree(v); i++) {
                int w = g.target(v, i);
                if (dist[w] == -1) { dist[w] = dist[v] + 1; queue[tail++] = w; }
            }
        }
        return dist;
    }

    /** Task 2: Kahn's algorithm; the output array doubles as the queue. Fewer than n outputs means a cycle. */
    public static int[] topologicalOrder(Digraph g) {
        int n = g.n();
        int[] indeg = new int[n];
        for (int v = 0; v < n; v++)
            for (int i = 0; i < g.outDegree(v); i++) indeg[g.target(v, i)]++;
        int[] order = new int[n];
        int head = 0, tail = 0;
        for (int v = 0; v < n; v++) if (indeg[v] == 0) order[tail++] = v;
        while (head < tail) {
            int v = order[head++];
            for (int i = 0; i < g.outDegree(v); i++) {
                int w = g.target(v, i);
                if (--indeg[w] == 0) order[tail++] = w;
            }
        }
        return tail == n ? order : null;
    }

    static boolean[] sn; static int[] fn; static int fc;
    static void dfs(Digraph g, int v) {
        sn[v] = true;
        for (int i = 0; i < g.outDegree(v); i++) { int w = g.target(v, i); if (!sn[w]) dfs(g, w); }
        fn[fc++] = v;
    }
    public static int[] components(Digraph g) {
        int n = g.n();
        sn = new boolean[n]; fn = new int[n]; fc = 0;
        for (int v = 0; v < n; v++) if (!sn[v]) dfs(g, v);
        int[] fin = fn;
        Digraph r = g.reverse();
        int[] comp = new int[n];
        Arrays.fill(comp, -1);
        int c = 0;
        int[] stack = new int[n];
        for (int i = n - 1; i >= 0; i--) {
            int s = fin[i];
            if (comp[s] != -1) continue;
            int sp = 0;
            stack[sp++] = s; comp[s] = c;
            while (sp > 0) {
                int v = stack[--sp];
                for (int j = 0; j < r.outDegree(v); j++) {
                    int w = r.target(v, j);
                    if (comp[w] == -1) { comp[w] = c; stack[sp++] = w; }
                }
            }
            c++;
        }
        return comp;
    }
}
