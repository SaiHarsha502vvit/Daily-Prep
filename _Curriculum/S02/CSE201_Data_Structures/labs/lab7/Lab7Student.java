import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.PriorityQueue;

/**
 * Lab 7 (B2-ADS) — write your code in this file only.
 *
 * Rules (the grader checks them): read graph edges only through g.target(v, i) and g.weight(v, i); keep union-find
 * parent pointers only in the ParentArray you are given; no threads, no reflection. Distances are long;
 * Long.MAX_VALUE means "unreachable".
 */
public class Lab7Student {

    public static final long INF = Long.MAX_VALUE;

    /**
     * Part A, Task 1. Dijkstra's algorithm. All weights are >= 0.
     * Returns d[] with d[v] = the length of a shortest path from s to v, or INF if s cannot reach v.
     * At most m edge reads: every vertex's edges are read at most once (skip stale heap entries).
     */
    public static long[] dijkstra(WeightedDigraph g, int s) {
        throw new UnsupportedOperationException("Part A Task 1 (dijkstra) is not written yet");
    }

    /**
     * Part A, Task 2. Bellman-Ford. Weights may be negative.
     * Returns null if a negative cycle can be reached from s; otherwise d[] as for dijkstra
     * (INF for vertices s cannot reach). A negative cycle that s cannot reach must NOT cause null.
     */
    public static long[] bellmanFord(WeightedDigraph g, int s) {
        throw new UnsupportedOperationException("Part A Task 2 (bellmanFord) is not written yet");
    }

    /**
     * Part B, Task 3. Union-find with union by rank (or by size) AND path compression.
     * The parent pointers live in the ParentArray p (p.get(x), p.set(x, parent)); every element starts as a root.
     * The grader checks: answers; every tree height <= log2(n) at all times; and that after find(x) the element x
     * points directly at its root.
     */
    public static final class UnionFind {
        private final ParentArray p;

        public UnionFind(ParentArray p) {
            this.p = p;
        }

        /** The root of x's tree. */
        public int find(int x) {
            throw new UnsupportedOperationException("Part B Task 3 (UnionFind.find) is not written yet");
        }

        /** Merges the sets of a and b; returns false if they were already in the same set. */
        public boolean union(int a, int b) {
            throw new UnsupportedOperationException("Part B Task 3 (UnionFind.union) is not written yet");
        }
    }

    /**
     * Part B, Task 4. Kruskal's algorithm on an undirected graph with vertices 0 .. n-1 and edges {u, v, weight}
     * (weights may be negative or large; the graph may be disconnected).
     * Adds the chosen edges (the int[] objects from 'edges') to 'chosen' and returns their total weight:
     * a minimum spanning forest. Use your UnionFind. Do not reorder the array 'edges' itself.
     */
    public static long kruskal(int n, int[][] edges, List<int[]> chosen) {
        throw new UnsupportedOperationException("Part B Task 4 (kruskal) is not written yet");
    }
}
