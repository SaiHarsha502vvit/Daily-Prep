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
    static int[] color, out; static int k; static boolean cyc;
    static void visit(Digraph g, int v) {
        color[v] = 1;
        for (int i = 0; i < g.outDegree(v); i++) { int w = g.target(v, i); if (color[w] == 1) cyc = true; else if (color[w] == 0) visit(g, w); }
        color[v] = 2; out[--k] = v;
    }
    public static int[] topologicalOrder(Digraph g) {
        int n = g.n(); color = new int[n]; out = new int[n]; k = n; cyc = false;
        for (int v = 0; v < n; v++) if (color[v] == 0) visit(g, v);
        if (true) return cyc ? null : out;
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

    /** Task 3: Kosaraju. Pass 1 records true finishing order with frames (vertex, next edge index);
     *  pass 2 searches the reversed graph in decreasing finishing order. */
    public static int[] components(Digraph g) {
        int n = g.n();
        boolean[] seen = new boolean[n];
        int[] fin = new int[n];
        int f = 0;
        int[] frameV = new int[n], frameI = new int[n];
        for (int s = 0; s < n; s++) {
            if (seen[s]) continue;
            int top = 0;
            frameV[0] = s; frameI[0] = 0; seen[s] = true;
            while (top >= 0) {
                int v = frameV[top];
                if (frameI[top] < g.outDegree(v)) {
                    int w = g.target(v, frameI[top]++);
                    if (!seen[w]) { seen[w] = true; top++; frameV[top] = w; frameI[top] = 0; }
                } else {
                    fin[f++] = v;
                    top--;
                }
            }
        }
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
