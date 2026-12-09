/**
 * Provided class for Lab 7 (B2-ADS). Do not edit.
 *
 * An immutable weighted directed graph stored as offset arrays (lecture L11, section 2). The out-edges of v are
 * (target(v, i), weight(v, i)) for i = 0 ... outDegree(v) - 1, in the order the edges were given to the constructor.
 * Every call of target() counts as one EDGE READ; the grader uses the count to check that each edge is looked at
 * a bounded number of times. weight() is not counted (call it right after target() for the same edge).
 */
public final class WeightedDigraph {
    private final int n;
    private final int[] offsets;   // length n + 1
    private final int[] targets;   // length m
    private final int[] weights;   // length m
    private long reads;

    /** Builds a graph with vertices 0 .. n-1; each edge is {from, to, weight}. */
    public WeightedDigraph(int n, int[][] edges) {
        if (n < 0) throw new IllegalArgumentException("n must be >= 0");
        this.n = n;
        offsets = new int[n + 1];
        for (int[] e : edges) {
            if (e.length != 3 || e[0] < 0 || e[0] >= n || e[1] < 0 || e[1] >= n)
                throw new IllegalArgumentException("bad edge " + java.util.Arrays.toString(e));
            offsets[e[0] + 1]++;
        }
        for (int v = 0; v < n; v++) offsets[v + 1] += offsets[v];
        targets = new int[edges.length];
        weights = new int[edges.length];
        int[] next = new int[n];
        for (int v = 0; v < n; v++) next[v] = offsets[v];
        for (int[] e : edges) { int k = next[e[0]]++; targets[k] = e[1]; weights[k] = e[2]; }
    }

    /** Number of vertices. */
    public int n() { return n; }

    /** Number of edges. */
    public int m() { return targets.length; }

    /** Number of edges leaving v. */
    public int outDegree(int v) { return offsets[v + 1] - offsets[v]; }

    /** Head of the i-th out-edge of v (0 <= i < outDegree(v)). Counts one edge read. */
    public int target(int v, int i) {
        check(v, i);
        reads++;
        return targets[offsets[v] + i];
    }

    /** Weight of the i-th out-edge of v. Not counted. */
    public int weight(int v, int i) {
        check(v, i);
        return weights[offsets[v] + i];
    }

    private void check(int v, int i) {
        if (i < 0 || i >= offsets[v + 1] - offsets[v])
            throw new IndexOutOfBoundsException("edge " + i + " of vertex " + v + " but outDegree(" + v + ") = " + outDegree(v));
    }

    /** Edge reads so far. */
    public long edgeReads() { return reads; }

    /** Used by the grader before each measured call. */
    void resetEdgeReads() { reads = 0; }
}
