> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 11 · Lecture: [L11 Graphs I](../lectures/L11_Graphs_Traversal_Topological_Order_And_Components.md) · Exercises: [Sheet 5](../exercises/SHEET5_Balanced_Trees_And_Graph_Traversal.md) (Part B)

# Lab 6 — Graph Traversal: BFS, Topological Order, Strongly Connected Components

| | |
| --- | --- |
| **Goal** | See where recursive DFS breaks and why a stack of bare vertices is not DFS, then implement BFS distances, a topological sort with cycle detection and Kosaraju's strongly connected components, all without recursion and within a counted budget of edge reads. |
| **Outcomes tested** | B2-ADS outcomes 7 (graph traversal for reachability, topological order and components) and 10 (compare implementations by counted operations) |
| **Time** | about 5 hours |
| **Environment** | Any OS with a JDK 8 or newer (`javac` and `java` on the path) and Python 3.10 or newer. Nothing is downloaded by this lab; if you have no JDK, install one yourself first (the syllabus gives the command for WSL2). All code is Java 8 syntax. No check depends on speed: the budgets are **counts of edge reads**, and the 90-second timeout per check only stops endless loops. |
| **Files** | Everything is in [`lab6/`](lab6/). Lecture demo: [`DemoL11.java`](lab6/DemoL11.java). Provided classes: [`Digraph.java`](lab6/Digraph.java) (the graph, counts edge reads) and `Lab6Check.java` (the test harness). **Your file: [`Lab6Student.java`](lab6/Lab6Student.java).** Checker: `check_lab6.py`. Wrong implementations to try the checker on: [`mutants/`](lab6/mutants/) |
| **Graded by** | `python check_lab6.py Lab6Student.java` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | Windows 11 Home (10.0.26200), Oracle JDK 1.8.0_211 (Git Bash), Python 3.13.14. Every count below depends only on the Java code and the fixed random seeds, so your numbers must match exactly, except the stack-depth numbers of Step 2, which depend on the JVM. |

## Setup

Work on a copy, so that the repository stays clean (from this course's `labs/` folder):

```bash
cp -r lab6 ~/ads-lab6 && cd ~/ads-lab6
javac -version && java -version     # expected: 1.8 or newer
python --version                    # expected: 3.10 or newer (use python3 on Linux or macOS)
javac DemoL11.java                  # compiles the lecture demo; no output means success
```

## Step 1 — BFS and Kahn's algorithm on the lecture examples

```bash
java DemoL11 bfs
java DemoL11 topo
```

**Expected output:**

```text
BFS distances from 0: [0, 1, 1, 2, 3, -1, -1]  (steps 15 = vertices taken from the queue + edge ends scanned)
topological order: ProgI Discrete ADS Databases OS Networks
topological order of a 3-cycle: none (no vertex has in-degree 0, so 0 of 3 were output)
```

**Check.** Draw the undirected graph {0,1}, {0,2}, {1,3}, {2,3}, {3,4}, {5,6}. Confirm the step count by hand: 5 vertices leave the queue, and their adjacency lists hold 2 + 2 + 2 + 3 + 1 = 10 entries. Then write down a *second* valid topological order of the six courses (L11 §5 shows there are several) and check every arrow against it.

## Step 2 — How deep can recursion go? (predict, then run)

**Predict first.** `DemoL11 deep` runs a recursive DFS along a path 0 → 1 → … → n − 1 for n = 1,000, 10,000, 100,000 and 1,000,000. Each call holds one small frame. Write down which of the four you expect to finish. Then run it, twice with different stack sizes:

```bash
java DemoL11 deep
java -Xss512k DemoL11 deep
```

**Expected output** (the frame counts are from the verification machine; yours will differ — that is the point):

```text
path of     1,000 vertices: recursive DFS visited 1000; iterative DFS finished all 1,000
path of    10,000 vertices: recursive DFS visited 10000; iterative DFS finished all 10,000
path of   100,000 vertices: recursive DFS StackOverflowError after 25122 frames; iterative DFS finished all 100,000
path of 1,000,000 vertices: recursive DFS StackOverflowError after 25096 frames; iterative DFS finished all 1,000,000
path of     1,000 vertices: recursive DFS visited 1000; iterative DFS finished all 1,000
path of    10,000 vertices: recursive DFS StackOverflowError after 6010 frames; iterative DFS finished all 10,000
path of   100,000 vertices: recursive DFS StackOverflowError after 12020 frames; iterative DFS finished all 100,000
path of 1,000,000 vertices: recursive DFS StackOverflowError after 11994 frames; iterative DFS finished all 1,000,000
```

**Check.** Answer in your notes: (a) Why did the second run fail at 10,000 when the first did not? (b) Why can the limit *rise* from about 6,000 to about 12,000 within one run? (L11 §4: the JIT compiler replaces the method by a version with smaller frames.) (c) The grader runs with `-Xss1m` and uses paths of 1,000,000 vertices. What does that mean for your code?

## Step 3 — A stack of vertices is not DFS

```bash
java DemoL11 scc
java DemoL11 fake
```

**Expected output:**

```text
finishing order: [5, 4, 3, 2, 1, 0, 7, 6]
strongly connected components: 3  component of each vertex: [1, 1, 1, 2, 2, 2, 0, 0]
3 vertices, one edge 2->1: true DFS order gives components [2, 1, 0], the shortcut gives [0, 1, 1]
random digraphs with 3-5 vertices: 20000 tried, the shortcut was wrong on 12762
```

**Check.** Trace the shortcut (`shortcutOrder` in `DemoL11.java`) by hand on the graph with three vertices and the single edge 2 → 1. It marks 0, then 1, then 2, and its reversed marking order is [2, 1, 0]: it claims that 2 finished first and 0 last. The second pass starts from the latest finisher, 0, which is alone; then from 1, and in the reversed graph the edge 1 → 2 lets it reach 2, so 1 and 2 share a component. Now trace the true finishing order [0, 1, 2]: 0 finishes, then 1, then 2 (its only edge leads to the already finished 1). The second pass starts from 2, which has no edge in the reversed graph, so every vertex ends up alone. Explain in one sentence which piece of information the shortcut threw away. (Answer: where each vertex's loop over its edges had got to, so it never knows when a vertex is finished.)

## Step 4 — The graph class and the edge-read budget

Open [`Digraph.java`](lab6/Digraph.java). The graph is stored as offset arrays (L11 §2). You read the out-neighbours of v with

```java
for (int i = 0; i < g.outDegree(v); i++) {
    int w = g.target(v, i);      // one edge read
    ...
}
```

`g.reverse()` returns the reversed graph; building it costs you nothing, but reads on it count towards the same total. The grader resets the counter before each call to your method and checks it afterwards:

| Method | Edge reads allowed | Why that is enough |
| --- | --- | --- |
| `bfs` | m | each reached vertex's list is read once |
| `topologicalOrder` | 2m | once to count in-degrees, once while outputting |
| `components` | 3m | one pass over g, one over g.reverse(), and one spare pass |

An implementation that rescans lists (for example, recomputing in-degrees in a loop, or restarting a vertex's edge loop from 0 every time it returns to the top of the stack) exceeds the budget even when its answers are right.

## Step 5 — The graded task

Implement the three methods in [`Lab6Student.java`](lab6/Lab6Student.java). Their comments are the specification:

1. **`int[] bfs(Digraph g, int s)`** — fewest-edge distances from s, `-1` for unreachable vertices.
2. **`int[] topologicalOrder(Digraph g)`** — every vertex once, every edge pointing forward; `null` if g has a cycle (a self-loop counts).
3. **`int[] components(Digraph g)`** — component numbers 0 … c − 1, equal exactly for mutually reachable vertices, **numbered so that every edge u → v has comp[u] ≤ comp[v]**. Kosaraju's second pass (L11 §6) produces exactly this numbering if you give out numbers in the order the components are found.

Rules, checked by the grader: read edges only through `g.target`; no recursion once per vertex (deep tests run with a 1 MB stack); no threads and no reflection.

Run the checker on the starter first; every task must fail:

```bash
python check_lab6.py Lab6Student.java
```

```text
[PASS] Rules: no threads, no reflection: ok
[FAIL] Task 1 bfs: hand-made graphs, including a long first branch and a direct edge: Task 1 (bfs) is not written yet
[FAIL] Task 1 bfs: 400 random digraphs, distances certified, at most m edge reads: Task 1 (bfs) is not written yet
[FAIL] Task 1 bfs: n=200,000 m=1,000,000, at most m edge reads: Task 1 (bfs) is not written yet
[FAIL] Task 2 topologicalOrder: course DAG, cycles, self-loop, empty and edgeless graphs: Task 2 (topologicalOrder) is not written yet
[FAIL] Task 2 topologicalOrder: 300 random DAGs, 300 planted cycles, large DAG, at most 2m edge reads: Task 2 (topologicalOrder) is not written yet
[FAIL] Task 2 topologicalOrder: path of 1,000,000 vertices, with and without a back edge: Task 2 (topologicalOrder) is not written yet
[FAIL] Task 3 components: lecture graph, the 2->1 trap, 400 random digraphs vs brute force: Task 3 (components) is not written yet
[FAIL] Task 3 components: path and cycle of 1,000,000 vertices: Task 3 (components) is not written yet
[FAIL] Task 3 components: n=200,000 m=1,000,000 vs an independent algorithm, at most 3m edge reads: Task 3 (components) is not written yet
RESULT: SOME FAILED
```

When your code is finished, the same command must print:

```text
[PASS] Rules: no threads, no reflection: ok
[PASS] Task 1 bfs: hand-made graphs, including a long first branch and a direct edge: 4 hand-made graphs, including one where depth-first order gives a longer path
[PASS] Task 1 bfs: 400 random digraphs, distances certified, at most m edge reads: 400 random digraphs certified; every call used at most m edge reads
[PASS] Task 1 bfs: n=200,000 m=1,000,000, at most m edge reads: n=200,000 m=1,000,000: 198,642 vertices reached, 993,205 edge reads (bound m)
[PASS] Task 2 topologicalOrder: course DAG, cycles, self-loop, empty and edgeless graphs: course DAG, three cyclic graphs, empty graph, isolated vertices, parallel edges
[PASS] Task 2 topologicalOrder: 300 random DAGs, 300 planted cycles, large DAG, at most 2m edge reads: 300 random DAGs and 300 planted cycles; large DAG used 2,000,000 edge reads (bound 2m)
[PASS] Task 2 topologicalOrder: path of 1,000,000 vertices, with and without a back edge: path of 1,000,000 vertices ordered; the same path with one back edge rejected
[PASS] Task 3 components: lecture graph, the 2->1 trap, 400 random digraphs vs brute force: lecture graph, the 2->1 trap, 400 random digraphs against brute-force reachability
[PASS] Task 3 components: path and cycle of 1,000,000 vertices: path of 1,000,000 vertices (n components) and a cycle of 1,000,000 vertices (1 component)
[PASS] Task 3 components: n=200,000 m=1,000,000 vs an independent algorithm, at most 3m edge reads: n=200,000 m=1,000,000: 2,770 components, 2,000,000 edge reads (bound 3m)
RESULT: ALL PASS
```

The edge-read counts are those of the reference solution. Yours may be lower (for example, a BFS that stops once every vertex has a label), but never above the bound.

## How the grader decides what is correct

Most checks do not compare your output with a stored answer; they check a **certificate**, a property that only correct answers have. This is a useful habit in its own right: checking an answer is often much easier than computing it.

- **BFS.** Labels d[·] are exactly the fewest-edge distances if and only if (1) d[s] = 0 and no other vertex has 0; (2) for every edge u → v with d[u] ≥ 0, d[v] is between 0 and d[u] + 1; (3) every v with d[v] > 0 has an incoming edge from some u with d[u] = d[v] − 1. Condition (2) makes every label at most the true distance (walk along a shortest path); condition (3) gives every label an actual path of that length, so it is at least the true distance; and (2) also forces every reachable vertex to have a label.
- **Topological order.** A permutation of the vertices in which every edge points forward. For cyclic inputs the grader plants the cycle, so it knows the answer must be `null`.
- **Components.** The numbering condition comp[u] ≤ comp[v] is checked edge by edge. The partition itself is compared with brute force (one BFS from every vertex) on 400 small graphs, and with an independent algorithm (an iterative version of Tarjan's) on the large graph.

## How the grader was tested

The checker counts only if it rejects wrong code. It was run on the empty starter (every task fails, output above), on the reference solution below (all pass, output above), and on six plausible mistakes kept in [`mutants/`](lab6/mutants/):

| Mutant | The mistake | Result |
| --- | --- | --- |
| `w1_bfs_stack.java` | BFS takes vertices from the back of the array (a stack) | FAIL: random graph #1 (n=44, m=89, s=1): edge 24->27 has dist 3 -> 9 (a shorter path exists) |
| `w2_topo_recursive.java` | Correct topological sort by recursive DFS | FAIL: path of 1,000,000 vertices: StackOverflowError: the code recurses once per vertex |
| `w3_topo_no_cycle_check.java` | Kahn's algorithm without the `tail == n` test | FAIL: 3-cycle: expected null |
| `w4_scc_shortcut.java` | Kosaraju fed with the push-all-neighbours shortcut | FAIL: lecture graph: 2 components, expected 3 |
| `w5_scc_no_reverse.java` | Kosaraju's second pass on g instead of g.reverse() | FAIL: lecture graph: edge 2->3 goes from component 1 to component 0 (numbering must follow the edges) |
| `w6_scc_recursive.java` | Correct Kosaraju with a recursive first pass | FAIL: path and cycle of 1,000,000 vertices: StackOverflowError |

Each mutant fails at least one check and passes the others it should (for example, `w1` passes the hand-made BFS graphs, because it still labels vertices when they are pushed; only the random graphs expose it). Try them yourself: `python check_lab6.py mutants/w4_scc_shortcut.java`.

## Reference solution

Read this only after your own attempt passes or after you have spent the lab time on it.

<details><summary>Reference solution and why it is correct</summary>

```java
import java.util.ArrayDeque;
import java.util.Arrays;

/** Lab 6 reference solution. */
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
```

**Why it is correct and within budget.**

- *BFS* labels a vertex the moment it is appended, so each vertex is appended at most once and the array of size n never overflows; the queue invariant of L11 §3 makes the labels distances. Only reached vertices are dequeued, and each list is read once: at most m reads.
- *Kahn's algorithm* reads every edge once to count in-degrees and once when its source is output: exactly 2m reads on a DAG, fewer on a cyclic graph. If the loop stops before n vertices are output, every remaining vertex still has an incoming edge from a remaining vertex, so a cycle exists (L11 §5). Using `order` as the queue works because every vertex is appended to it exactly when it may be output.
- *Kosaraju's first pass* keeps two arrays as the explicit stack: `frameV[top]` is the vertex and `frameI[top]` the index of its next edge, exactly what a recursive call would keep in its frame. A vertex is appended to `fin` when its frame is popped, after all its edges have been read, which is its true finishing time. Each edge of g is read once: m reads. Both stacks hold at most n entries, because a vertex is pushed only when it is first seen.
- *Kosaraju's second pass* starts each search at the unassigned vertex with the largest finishing time, which by the lemma of L11 §6 lies in a source component of what remains of g, that is, in a sink of what remains of the reversed graph. The search therefore labels exactly that component. Components are numbered in the order they are found, which is a topological order of the condensation, so every edge u → v has comp[u] ≤ comp[v]. Each edge of the reversed graph is read once: m reads, 2m in total.

</details>

## Questions to answer in your lab notes

1. The BFS budget is exactly m, yet the reference used 993,205 reads on a graph with m = 1,000,000. Where did the other 6,795 edges go? (Use the number of vertices reached.)
2. Your `topologicalOrder` returns `null` for a cyclic graph. Change a copy so that it returns the vertices of one cycle instead. Which vertices are candidates after Kahn's loop stops, and how do you extract a single cycle from them in O(n + m)?
3. Kosaraju numbers components in topological order. Tarjan's algorithm finds them in the reverse order. If you used Tarjan, what single line would make its output satisfy the numbering rule?
4. The `components` budget is 3m but the reference uses 2m. Describe a correct implementation that needs the third m.

## Clean-up

```bash
cd ~ && rm -rf ~/ads-lab6
```
