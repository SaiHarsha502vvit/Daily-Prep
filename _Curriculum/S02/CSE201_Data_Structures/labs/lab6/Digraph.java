/**
 * Provided class for Lab 6 (B2-ADS). Do not edit.
 *
 * An immutable directed graph stored as offset arrays (lecture L11, section 2): the out-neighbours of v are
 * target(v, 0) ... target(v, outDegree(v) - 1), in the order the edges were given to the constructor.
 * Every call of target() counts as one EDGE READ; the grader uses the count to check that your algorithms
 * look at each edge a constant number of times. reverse() returns the graph with every edge turned around;
 * it is built once, without counting, and its reads count towards the same total.
 */
public final class Digraph {
    private final int n;
    private final int[] offsets;   // length n + 1
    private final int[] targets;   // length m
    private final long[] reads;    // shared with the reversed graph
    private Digraph reversed;

    /** Builds a graph with vertices 0 .. n-1; each edge is {from, to}. */
    public Digraph(int n, int[][] edges) {
        this(n, edges, new long[1]);
    }

    private Digraph(int n, int[][] edges, long[] reads) {
        if (n < 0) throw new IllegalArgumentException("n must be >= 0");
        this.n = n;
        this.reads = reads;
        offsets = new int[n + 1];
        for (int[] e : edges) {
            if (e.length != 2 || e[0] < 0 || e[0] >= n || e[1] < 0 || e[1] >= n)
                throw new IllegalArgumentException("bad edge " + java.util.Arrays.toString(e));
            offsets[e[0] + 1]++;
        }
        for (int v = 0; v < n; v++) offsets[v + 1] += offsets[v];
        targets = new int[edges.length];
        int[] next = new int[n];
        for (int v = 0; v < n; v++) next[v] = offsets[v];
        for (int[] e : edges) targets[next[e[0]]++] = e[1];
    }

    /** Number of vertices. */
    public int n() { return n; }

    /** Number of edges. */
    public int m() { return targets.length; }

    /** Number of edges leaving v. */
    public int outDegree(int v) { return offsets[v + 1] - offsets[v]; }

    /** The i-th out-neighbour of v (0 <= i < outDegree(v)). Counts one edge read. */
    public int target(int v, int i) {
        if (i < 0 || i >= offsets[v + 1] - offsets[v])
            throw new IndexOutOfBoundsException("target(" + v + ", " + i + ") but outDegree(" + v + ") = " + outDegree(v));
        reads[0]++;
        return targets[offsets[v] + i];
    }

    /** The reversed graph: an edge v -> u for every edge u -> v. Built once; not counted. */
    public Digraph reverse() {
        if (reversed == null) {
            int[][] rev = new int[targets.length][];
            int k = 0;
            for (int v = 0; v < n; v++)
                for (int j = offsets[v]; j < offsets[v + 1]; j++) rev[k++] = new int[]{targets[j], v};
            reversed = new Digraph(n, rev, reads);
            reversed.reversed = this;
        }
        return reversed;
    }

    /** Edge reads so far, on this graph and its reverse together. */
    public long edgeReads() { return reads[0]; }

    /** Used by the grader before each measured call. */
    void resetEdgeReads() { reads[0] = 0; }
}
