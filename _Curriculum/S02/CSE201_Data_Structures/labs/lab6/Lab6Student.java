import java.util.ArrayDeque;
import java.util.Arrays;

/**
 * Lab 6 (B2-ADS) — write your code in this file only.
 *
 * Rules (the grader checks them):
 *  - Read edges only through g.target(v, i) and g.outDegree(v); g.reverse() gives the reversed graph.
 *  - Every method must handle graphs with up to 1,000,000 vertices on a path, so it must not recurse once per
 *    vertex: the grader runs Java with a 1 MB thread stack (-Xss1m). Use explicit stacks and queues.
 *  - Do not start threads.
 *  - Each method may read each edge a small constant number of times (see the lab page for the exact bounds).
 */
public class Lab6Student {

    /**
     * Task 1. Breadth-first search.
     * Returns dist[] with dist[v] = the fewest edges on a path from s to v, and dist[v] = -1 if s cannot reach v.
     * At most m edge reads.
     */
    public static int[] bfs(Digraph g, int s) {
        throw new UnsupportedOperationException("Task 1 (bfs) is not written yet");
    }

    /**
     * Task 2. Topological order.
     * Returns an array holding every vertex exactly once such that for every edge u -> v, u comes before v;
     * returns null if g has a directed cycle (a self-loop v -> v is a cycle). At most 2m edge reads.
     */
    public static int[] topologicalOrder(Digraph g) {
        throw new UnsupportedOperationException("Task 2 (topologicalOrder) is not written yet");
    }

    /**
     * Task 3. Strongly connected components.
     * Returns comp[] with values 0 .. c-1 (c = number of components, every value used) such that
     *   comp[u] == comp[v]  exactly when u and v are reachable from each other, and
     *   comp[u] <= comp[v]  for every edge u -> v   (components numbered in topological order).
     * At most 3m edge reads in total on g and g.reverse().
     */
    public static int[] components(Digraph g) {
        throw new UnsupportedOperationException("Task 3 (components) is not written yet");
    }
}
