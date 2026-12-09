> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 12 · Lecture: [L12 Graphs II](../lectures/L12_Shortest_Paths_And_Minimum_Spanning_Trees.md) · Exercises: [Sheet 6](../exercises/SHEET6_Shortest_Paths_And_Spanning_Trees.md)

# Lab 7 — Shortest Paths, Union–Find and Minimum Spanning Trees

| | |
| --- | --- |
| **Goal** | Watch Dijkstra fail on a negative edge and Bellman–Ford overflow on ∞, measure what stale heap entries and naive union–find cost, then implement Dijkstra (within an edge-read budget), Bellman–Ford with negative-cycle detection, union–find with union by rank and path compression, and Kruskal's algorithm. |
| **Outcomes tested** | B2-ADS outcomes 8 (shortest paths and minimum spanning trees, when each is correct and how fast) and 10 (compare implementations by counted operations) |
| **Time** | about 5 hours |
| **Environment** | Any OS with a JDK 8 or newer (`javac` and `java` on the path) and Python 3.10 or newer. Nothing is downloaded by this lab; if you have no JDK, install one yourself first (the syllabus gives the command for WSL2). All code is Java 8 syntax. No check depends on speed: the budgets are **counts of edge reads** and **tree heights read from memory**; the 90-second timeout per check only stops endless loops. |
| **Files** | Everything is in [`lab7/`](lab7/). Lecture demo: [`DemoL12.java`](lab7/DemoL12.java). Provided classes: [`WeightedDigraph.java`](lab7/WeightedDigraph.java) (counts edge reads), [`ParentArray.java`](lab7/ParentArray.java) (holds union–find parent pointers) and `Lab7Check.java` (the test harness). **Your file: [`Lab7Student.java`](lab7/Lab7Student.java).** Checker: `check_lab7.py`. Wrong implementations to try the checker on: [`mutants/`](lab7/mutants/) |
| **Graded by** | `python check_lab7.py Lab7Student.java` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | Windows 11 Home (10.0.26200), Oracle JDK 1.8.0_211 (Git Bash), Python 3.13.14. Every count below depends only on the Java code and the fixed random seeds, so your numbers must match exactly. |

## Setup

Work on a copy, so that the repository stays clean (from this course's `labs/` folder):

```bash
cp -r lab7 ~/ads-lab7 && cd ~/ads-lab7
javac -version && java -version     # expected: 1.8 or newer
python --version                    # expected: 3.10 or newer (use python3 on Linux or macOS)
javac DemoL12.java                  # compiles the lecture demo; no output means success
```

## Step 1 — Dijkstra by hand, then by machine

Draw the graph with edges 0→1 (4), 0→2 (1), 2→1 (2), 1→3 (1), 2→3 (5), 3→4 (3). Run Dijkstra from 0 on paper: write down the heap contents (key, vertex) after each settled vertex, and mark the entries that are stale when they come out. Then run:

```bash
java DemoL12 dijkstra
```

**Expected output:**

```text
Dijkstra from 0:      [0, 3, 1, 4, 7]  pushes 7, pops 7, edge scans 6
Bellman-Ford from 0:  [0, 3, 1, 4, 7]  rounds used 2
```

**Check.** Your paper trace must have 7 pushes: (0,0), then (4,1), (1,2), (3,1), (6,3), (4,3), (7,4). Two of the 7 pops are stale: (4,1) after 1 was settled at 3, and (6,3) after 3 was settled at 4. Edge scans are 6, one per edge, because stale entries are dropped before their lists are read.

## Step 2 — What skipping stale entries saves (predict, then run)

**Predict first.** On a random graph with n = 100,000 and m = 500,000, the correct version scans each edge of a reached vertex once. The faulty version re-reads a vertex's list every time a stale entry of it comes out. There were 44,284 more pushes than reached vertices. Estimate the extra edge scans of the faulty version: each stale pop re-reads about five edges, the average out-degree. Then run:

```bash
java DemoL12 stale
```

**Expected output:**

```text
random n=100,000 m=500,000: 99,205 vertices reached, 495,940 edges leave them; edge scans 495,940, pushes 143,489, pops 143,489; (m+n)log2 n = 9,965,784
same graph, stale entries NOT skipped: edge scans 717,574, pushes 143,489, pops 143,489; distances equal: true
```

**Check.** 717,574 − 495,940 = 221,634 extra scans for 44,284 stale pops, about 5.0 per stale pop, as predicted. The answers are still equal, which is why this mistake survives testing that only compares answers. The grader's test `dij_stale` uses a graph where every estimate improves many times; there the faulty version reads 4,455,399 edges instead of 44,850.

## Step 3 — Negative edges and the ∞ trap

```bash
java DemoL12 negative
java DemoL12 overflow
```

**Expected output:**

```text
negative edge, Dijkstra:     [0, 2, 5, 3]   (vertices 1 and 3 are wrong)
negative edge, Bellman-Ford: [0, 1, 5, 2]   rounds used 2
negative cycle 1->2->1 (weight -1) reachable from 0: Bellman-Ford returns null
negative cycle 2->3->2 NOT reachable from 0:        Bellman-Ford returns [0, 1, inf, inf]
with the guard:    [0, 3, inf, inf]
without the guard: [0, 3, inf, -9223372036854775802]   (inf + 7 wraps around to -9223372036854775802; inf - 5 is below inf)
```

**Check.** For the first graph (0→1 (2), 0→2 (5), 2→1 (−4), 1→3 (1)), write down the order in which Dijkstra settles the vertices and the moment the edge 2 → 1 is refused (L12 §3). For the last line, compute `Long.MAX_VALUE + 7` by hand in two's complement: 2⁶³ − 1 + 7 = 2⁶³ + 6, which wraps around to −2⁶³ + 6 = −9,223,372,036,854,775,802.

## Step 4 — Union–find variants (predict, then run)

**Predict first.** Sequence A is union(0, k) for k = 1 … 65,535, then find(v) for every v. For each of the four variants (naive linking, union by rank only, path compression only, both), predict the tree height after the unions and the cost of the single most expensive find. Then run:

```bash
java DemoL12 mst
java DemoL12 uf
```

**Expected output** (first two lines and sequence A; the full table is in L12 §6):

```text
Kruskal adds, in order: 1-2(1) 1-3(2) 3-4(2) 0-2(3) 4-5(6)   total 14
Prim from 0 adds:       0-2(3) 2-1(1) 1-3(2) 3-4(2) 4-5(6)   total 14
sequence A: union(0,k) for k = 1..n-1, then find(v) for every v
  naive linking            height after unions  65535   total pointer steps  4,294,836,225   worst single find  65,535
  union by rank only       height after unions      1   total pointer steps         65,535   worst single find       1
  path compression only    height after unions  65534   total pointer steps        262,136   worst single find  65,534
  rank + path compression  height after unions      1   total pointer steps         65,535   worst single find       1
```

**Check.** Explain in your notes why "path compression only" has a small total but a worst single find of 65,534: which find pays, and what does it leave behind? This is the reason the grader checks union by rank *structurally* (every tree height ≤ log₂ n at all times) and path compression *structurally* (after find(x), x points at its root), rather than by a total step count that compression alone would also pass.

## Step 5 — The graded task

Implement the four parts of [`Lab7Student.java`](lab7/Lab7Student.java). Their comments are the specification.

**Part A — shortest paths** (`WeightedDigraph`: `outDegree(v)`, `target(v, i)` counted, `weight(v, i)` not counted)

1. **`long[] dijkstra(WeightedDigraph g, int s)`** — weights ≥ 0; `INF` (`Long.MAX_VALUE`) for unreachable vertices; **at most m edge reads**, so skip stale heap entries before reading any edge.
2. **`long[] bellmanFord(WeightedDigraph g, int s)`** — any weights; `null` exactly when a negative cycle is **reachable from s**; never compute `INF + w`. The API reads edges vertex by vertex, so one round scans the vertices 0 … n − 1 and their lists. One test is a path 49 → 48 → … → 0 from s = 49, which in that scan order gains one edge per round and needs all n − 1 rounds.

**Part B — spanning trees** (`ParentArray`: `get(x)`, `set(x, p)`)

3. **`UnionFind`** — keep the parent pointers in the `ParentArray` you are given (your own `rank` or `size` array is fine). Required: **union by rank or size** (every tree height ≤ log₂ n at all times) and **path compression** (after `find(x)`, `x` points directly at its root).
4. **`long kruskal(int n, int[][] edges, List<int[]> chosen)`** — a minimum spanning **forest** (the graph may be disconnected); weights may be negative and anywhere in the `int` range; add the chosen `int[]` objects themselves to `chosen`; do not reorder `edges`.

Run the checker on the starter first; every task must fail:

```bash
python check_lab7.py Lab7Student.java
```

```text
[PASS] Rules: no threads, no reflection: ok
[FAIL] A1 dijkstra: L12 examples, self-loops, parallel and zero-weight edges, unreachable vertices: Part A Task 1 (dijkstra) is not written yet
[FAIL] A1 dijkstra: 400 random graphs certified, at most m edge reads: Part A Task 1 (dijkstra) is not written yet
[FAIL] A1 dijkstra: n=100,000 m=500,000 certified, at most m edge reads: Part A Task 1 (dijkstra) is not written yet
[FAIL] A1 dijkstra: estimates improved many times, at most m edge reads (stale entries skipped): Part A Task 1 (dijkstra) is not written yet
[FAIL] A2 bellmanFord: L12 examples, unreachable cycles and edges, a path needing all n-1 rounds: Part A Task 2 (bellmanFord) is not written yet
[FAIL] A2 bellmanFord: 500 random graphs with negative weights, cycles confirmed independently: Part A Task 2 (bellmanFord) is not written yet
[FAIL] B3 UnionFind: 10 elements, union return values and find answers: Part B Task 3 (UnionFind.find) is not written yet
[FAIL] B3 UnionFind: n=65,536, every tree height <= log2 n on three sequences: Part B Task 3 (UnionFind.union) is not written yet
[FAIL] B3 UnionFind: after find(x), x points directly at its root: Part B Task 3 (UnionFind.union) is not written yet
[FAIL] B4 kruskal: L12 example, disconnected graph, negative weights, self-loop, parallel edges: Part B Task 4 (kruskal) is not written yet
[FAIL] B4 kruskal: 300 random graphs with ties, forests checked against Prim: Part B Task 4 (kruskal) is not written yet
[FAIL] B4 kruskal: n=100,000 m=500,000 with weights anywhere in the int range: Part B Task 4 (kruskal) is not written yet
RESULT: SOME FAILED
```

When your code is finished, the same command must print:

```text
[PASS] Rules: no threads, no reflection: ok
[PASS] A1 dijkstra: L12 examples, self-loops, parallel and zero-weight edges, unreachable vertices: L12 example and Challenge 1, self-loops, parallel and zero-weight edges, unreachable vertices
[PASS] A1 dijkstra: 400 random graphs certified, at most m edge reads: 400 random graphs with weights 0..20 certified; at most m edge reads each
[PASS] A1 dijkstra: n=100,000 m=500,000 certified, at most m edge reads: n=100,000 m=500,000 certified, 496,248 edge reads (bound m)
[PASS] A1 dijkstra: estimates improved many times, at most m edge reads (stale entries skipped): m = 44,850 edges, 44,850 edge reads
[PASS] A2 bellmanFord: L12 examples, unreachable cycles and edges, a path needing all n-1 rounds: L12 examples, unreachable cycles and edges, self-loop, zero-weight cycle, a path needing all n-1 rounds
[PASS] A2 bellmanFord: 500 random graphs with negative weights, cycles confirmed independently: 500 random graphs with weights -6..20 (144 with a reachable negative cycle)
[PASS] B3 UnionFind: 10 elements, union return values and find answers: 10 elements: union return values and find answers match
[PASS] B3 UnionFind: n=65,536, every tree height <= log2 n on three sequences: n = 65,536, every height <= 16: A: height 1  B: height 1  C: height 4
[PASS] B3 UnionFind: after find(x), x points directly at its root: height 16 before the finds; every element points at its root after find
[PASS] B4 kruskal: L12 example, disconnected graph, negative weights, self-loop, parallel edges: L12 example (14), a disconnected graph, negative weights, self-loop and parallel edges
[PASS] B4 kruskal: 300 random graphs with ties, forests checked against Prim: 300 random graphs with many equal weights, often disconnected
[PASS] B4 kruskal: n=100,000 m=500,000 with weights anywhere in the int range: n=100,000 m=500,000 with weights anywhere in the int range: minimum spanning forest
RESULT: ALL PASS
```

The edge-read counts and heights are those of the reference solution. Yours may differ (a union by size gives different heights), but they must stay within the stated bounds.

## How the grader decides what is correct

- **Distances: a certificate.** For an answer d[·] the grader checks four things. (1) d[s] = 0. (2) d[v] = INF exactly for the vertices s cannot reach. (3) No edge u → v between reachable vertices can still be relaxed: d[u] + w ≥ d[v]. (4) Every reachable vertex can be reached from s along **tight** edges, d[u] + w = d[v]. Condition (3) forces every d[v] to be at most the true distance (sum it along a shortest path). Condition (4) gives every d[v] a real path of exactly that length, so it is at least the true distance. And (3) cannot hold at all when a negative cycle is reachable (sum it around the cycle). So the four conditions hold exactly for the true distances, and the grader needs no copy of your algorithm. When you answer `null`, an independent Bellman–Ford confirms that a negative cycle is reachable.
- **Union–find: structure, not counts.** The grader reads the parent array directly. It measures every tree height after the unions (must be ≤ log₂ n), checks that `find` returns the root the array leads to, and checks that a found element points straight at its root.
- **Kruskal: an edge-by-edge check plus an independent weight.** The chosen edges must be input edges, chosen once each, close no cycle, number n minus the number of components, and add up to the returned weight. That weight must equal the minimum spanning forest weight computed by an independent Prim.

## How the grader was tested

The checker was run on the empty starter (every task fails, output above), on the reference solution below (all pass, output above), and on nine plausible mistakes kept in [`mutants/`](lab7/mutants/):

| Mutant | The mistake | First FAIL line |
| --- | --- | --- |
| `m1_dijkstra_no_stale_skip.java` | Stale heap entries not skipped | L12 example: 8 edge reads, allowed 6 |
| `m2_dijkstra_settle_on_push.java` | A vertex's distance fixed when it is first pushed | L12 example: got [0, 4, 1, 6, 9], expected [0, 3, 1, 4, 7] |
| `m3_bf_no_inf_guard.java` | Relaxes edges out of vertices with d = INF | negative cycle 2->3->2 that 0 cannot reach: got null, expected [0, 1, INF, INF] |
| `m4_bf_one_round_short.java` | Declares a cycle after n − 1 rounds instead of n | path 49->48->...->0 with weight -1 from s = 49 (needs all n-1 rounds): got null |
| `m5_bf_any_negative_cycle.java` | Returns null for any negative cycle in the graph | negative cycle 2->3->2 that 0 cannot reach: got null, expected [0, 1, INF, INF] |
| `m6_uf_naive_linking.java` | Path compression but no union by rank | sequence A (union(0,k) for k=1..n-1), n = 65,536: a tree has height 65534 > log2 n = 16 |
| `m7_uf_no_compression.java` | Union by rank but no path compression | after find(65535) (depth 16 before), its parent is 65534, not the root 0 |
| `m8_kruskal_subtracting_comparator.java` | Sorts with `(x, y) -> x[2] - y[2]` | n=100,000 m=500,000 with weights anywhere in the int range: IllegalArgumentException: Comparison method violates its general contract! |
| `m9_kruskal_sorts_the_input.java` | Sorts `edges` itself instead of a copy | two triangles, negative weights, disconnected: the array 'edges' was reordered |

Two of these were caught only after the tests were strengthened, which is the reason this table exists. The comparator mutant first passed, because weights in [−10⁹, 10⁹] never overflow an `int` difference; the large test now draws weights from the whole `int` range. The one-round-short mutant first passed too, because a path listed backwards in the *edge list* does not slow down an algorithm that scans vertex by vertex; the test now uses a path that runs downwards through the vertex numbers. Try any mutant yourself: `python check_lab7.py mutants/m7_uf_no_compression.java`.

## Reference solution

Read this only after your own attempt passes or after you have spent the lab time on it.

<details><summary>Reference solution and why it is correct</summary>

```java
import java.util.Arrays;
import java.util.List;
import java.util.PriorityQueue;

/** Lab 7 reference solution. */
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
```

**Why it is correct and within budget.**

- *Dijkstra.* An entry is pushed only when an estimate strictly drops, so each vertex has at most one entry whose key equals its final distance. With non-negative weights, that entry is the only one that passes the stale test, because the estimate cannot drop again after the vertex comes out (L12 §2). Each vertex's list is therefore read once: at most m edge reads. Correctness is the proof of L12 §2.
- *Bellman–Ford.* The lemma of L12 §4 still holds when a round updates estimates in place, because an in-place update can only make an estimate smaller, never larger than its bound. Without a reachable negative cycle all estimates are exact after n − 1 rounds, so round n changes nothing. With one, no round is ever change-free (the summing argument of L12 §4), so round n changes something and the method returns null. Skipping vertices with d = INF means a negative cycle that s cannot reach never changes anything, and `INF + w` is never computed.
- *Union–find.* Union by rank keeps every height ≤ log₂ n by the theorem of L12 §6; compression only shortens paths, so the bound holds throughout. The second loop of `find` re-points every vertex on the path, the root's direct children included, so x ends with parent = root.
- *Kruskal.* Edges are taken in increasing weight on a copy. An edge is added exactly when its endpoints lie in different components, so it is the lightest edge crossing the cut between that component and the rest, and the cut property (L12 §5) makes it safe. Each component of the graph ends up spanned, which gives a minimum spanning forest. `Integer.compare` never overflows, unlike `x[2] - y[2]`.

</details>

## Questions to answer in your lab notes

1. Your Dijkstra pushes duplicates instead of decreasing keys. What is the largest number of entries the heap can hold at once, in terms of n and m? How would L08's indexed heap change that bound and the number of heap operations?
2. Bellman–Ford here scans vertex by vertex, and one round can extend many paths at once. Construct a graph with 5 vertices on which your implementation needs exactly 4 rounds to find all distances, and one on which it needs 1.
3. Kruskal on a graph whose edges are already sorted: which part of the cost remains, and how close to linear time does the algorithm get? Use the measurement from L12 §6.
4. Replace union by rank by union by **size** (hang the smaller tree under the larger). Prove that heights still stay at most log₂ n.

## Clean-up

```bash
cd ~ && rm -rf ~/ads-lab7
```
