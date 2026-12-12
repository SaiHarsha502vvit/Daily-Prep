> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 11 · Previous: [L10 Search trees II](L10_AB_Trees_B_Trees_And_Red_Black_Trees.md) · Lab: [Lab 6](../labs/LAB6_Graph_Traversal.md) · Exercises: [Sheet 5](../exercises/SHEET5_Balanced_Trees_And_Graph_Traversal.md) (Part B) · Next: [L12 Graphs II](L12_Shortest_Paths_And_Minimum_Spanning_Trees.md)

# L11 — Graphs I: Representations, BFS, DFS, Topological Order and Components

| | |
| --- | --- |
| **Why this matters** | A build tool that compiles modules in the wrong order, a package manager that cannot see a circular dependency, a network with one cable whose loss cuts it in two: all are graph problems, and all have linear-time answers. This lecture shows how to choose the representation (section 2: a matrix for 100,000 vertices needs 10,000 MB, offset arrays for their million edges 4.4 MB), why a recursive search on a path of 100,000 vertices crashes the program (section 4), and how one depth-first search yields cycles, an order of tasks and the single points of failure (sections 5 to 7). |
| **Learning outcomes** | After this lecture you can (1) choose a graph representation from n, m and the operations needed, and compute its memory; (2) prove that BFS computes fewest-edge distances in O(n + m); (3) classify DFS edges and prove that a directed graph has a cycle exactly when DFS finds a back edge; (4) compute a topological order with Kahn's algorithm or with DFS finishing times, and detect when none exists; (5) compute strongly connected components with Kosaraju's two passes and explain why the second pass runs on the reversed graph; (6) find articulation points and bridges with low-links. |
| **Prerequisites** | L03 (queues and stacks), L02 (dynamic arrays); B1-DISC (graphs as sets, proof by induction) |
| **Reading** | algs4 §4.1 *Undirected Graphs*, §4.2 *Directed Graphs*; Erickson Ch 5 *Basic Graph Algorithms*, Ch 6 *Depth-First Search* |
| **Time and route** | 2 hours of lecture and 4 hours of reading, in two sittings: sections 1 to 4 (representations, BFS, DFS), then sections 5 to 9 (orders, components, failure points, practice). Core path: sections 1 to 6. Deep dives: the iterative DFS in section 4 and the low-links of section 7. Practice: eight section challenges, the self-test at the end, then [Lab 6](../labs/LAB6_Graph_Traversal.md) and [Sheet 5](../exercises/SHEET5_Balanced_Trees_And_Graph_Traversal.md) (Part B). |
| **Verified on** | Every output below was produced on Windows 11 with Oracle JDK 1.8.0_211 (HotSpot 64-Bit Server VM 25.211-b12). The program is [`../labs/lab6/DemoL11.java`](../labs/lab6/DemoL11.java); run it with `javac DemoL11.java` and `java DemoL11 <command>`, where the command is named above each output. The hand-worked examples of the self-test were computed by a separate program that does not share code with `DemoL11`. |

---

## Before you start

Four things from earlier are used all the time. Check that you can do the small example in each line.

- **Queue and stack (L03).** Add 1, 2, 3 to a queue and the first one out is 1; push 1, 2, 3 on a stack and the first one out is 3.
- **Graph words (B1-DISC, [graph theory foundations](../../../S01/CSE101_Discrete_Mathematics/11_Graph_Theory_Foundations.md)).** A triangle has 3 vertices, 3 edges and degrees 2, 2, 2; the degrees add up to 6 = 2 · 3.
- **Recursion and the call stack (L01, L03).** If `dfs(0)` calls `dfs(1)` and that calls `dfs(2)`, three frames are on the stack, and they return in the order 2, 1, 0.
- **Proof by induction (B1-DISC).** To show a claim for every distance d, show it for d = 0 and show that d implies d + 1. Example: 1 + 2 + … + n = n(n + 1)/2 holds for n = 1 and, if true for n, then adding n + 1 gives it for n + 1.

## The big picture

```mermaid
flowchart LR
    Q["Three questions: fewest steps, a valid order, what holds together"] --> R["Representation: lists cost n + m, a matrix n squared"]
    R --> B["BFS: a queue, layer by layer, fewest edges"]
    R --> D["DFS: the call stack, discovery and finishing times"]
    D --> E["Edge kinds: tree, back, forward, cross"]
    E --> C{"A back edge in a directed graph?"}
    C -->|"yes"| Y["a cycle: no topological order exists"]
    C -->|"no"| T["a DAG: decreasing finishing time is a topological order"]
    B --> K["Kahn: a queue of in-degree 0 vertices gives an order too"]
    D --> S["SCCs of any directed graph: Kosaraju, finishing times, then the reversed graph"]
    D --> L["Undirected graph: low-links find articulation points and bridges"]
```

**How to read this diagram.** Start at the three questions on the left (section 1) and the representation (section 2). The path then splits into the two searches: BFS (section 3) and DFS (section 4). The diamond leads to topological order (section 5) and the components (section 6); the last box is section 7.

**Three questions lead through the lecture.** How does a graph's representation change what a traversal costs? What does DFS know that BFS does not, and why does it need an explicit stack on deep graphs? How do the finishing times of one DFS give an order of tasks and, with a second pass, the components?

**The whole lecture in a few sentences.** A graph is vertices and edges, and almost every algorithm asks "what are the neighbours of v?" once per vertex; adjacency lists answer that in n + m steps in total, a matrix needs n². BFS visits vertices layer by layer with a queue and so finds fewest-edge distances. DFS always continues from the newest vertex, which nests the discovery and finishing times of the vertices and sorts the edges into four kinds; a back edge exists exactly when there is a cycle. Without cycles, sorting by decreasing finishing time lists every task after the tasks it needs, and Kahn's algorithm reaches the same goal with a queue. With cycles allowed, the strongly connected components are found by two DFS passes, the second on the reversed graph. On undirected graphs, the low-link value of a vertex tells whether a subtree has a second route, which finds the articulation points and bridges.

---

## 1. The problem: three questions about connections

Three questions keep coming up in software, and they look unrelated:

1. **Fewest steps.** What is the smallest number of hops from one machine to another in a network, of moves from a puzzle position to the solution, of "follows" between two accounts?
2. **A valid order.** A build tool must compile every module after the modules it imports; a course plan must put every course after its prerequisites. Is there such an order, and how do you find it?
3. **What holds together.** Which functions in a program call each other in a loop? Which single router, if it fails, cuts the network in two?

All three are questions about a **graph** G = (V, E): a set V of n **vertices** and a set E of m **edges**, each edge joining two vertices. In a **directed** graph an edge is an ordered pair u → v ("u imports v", "u links to v"); in an **undirected** graph it is an unordered pair {u, v} ("u and v share a cable"). A **path** is a sequence of vertices in which each consecutive pair is an edge; v is **reachable** from u if a path leads from u to v.

All three are answered by two ways of walking through a graph — **breadth-first** and **depth-first** search — and both cost O(n + m), time proportional to the size of the graph. Nothing faster is possible when the answer can depend on any edge, because each edge must be looked at once.

Two counting facts frame everything that follows:

- In an undirected graph each edge has two ends, so the degrees add up to twice the number of edges: Σ deg(v) = 2m. The repository's proof is in [the handshaking lemma section](../../../../03_Algorithms/05b_Graphs_Internals.md#handshaking-lemma-the-founding-theorem-of-graph-theory).
- A simple graph (no loops, no repeated edges) has at most n(n − 1)/2 undirected or n(n − 1) directed edges. Graphs near that bound are **dense**; graphs with m a small multiple of n are **sparse**. Most graphs met in practice are sparse: a road junction meets a handful of roads, and a source file imports a few dozen others. An algorithm that costs Θ(n²) on a sparse graph wastes almost all its work.

## 2. Representations: what the algorithm needs to ask

An algorithm asks a graph two kinds of question: *"is u → v an edge?"* and *"what are the neighbours of v?"*. The second one dominates: every algorithm in this lecture asks it once per vertex. Choose the representation by the cost of that question and by memory.

**Adjacency matrix.** An n × n table with a 1 in row u, column v if u → v is an edge. The edge test is one array access. Listing the neighbours of v means scanning the whole row: n steps, even if v has two neighbours. Visiting every neighbour of every vertex therefore costs n² steps however few edges there are.

**Adjacency lists.** For each vertex, a list of its out-neighbours. Listing the neighbours of v costs deg(v); visiting all of them for all vertices costs n + m (n list headers, m entries in total; 2m for an undirected graph stored in both directions). The edge test costs deg(u), unless the lists are hash sets (L04).

**Offset arrays (compressed sparse rows).** The adjacency lists packed into two plain arrays: `targets` holds all m edge ends grouped by source vertex, and `offsets[v]` says where the group of v starts, so the neighbours of v are `targets[offsets[v]]` up to `targets[offsets[v+1] − 1]`. This is adjacency lists without any per-list object. Lab 6 gives you a graph class built this way.

Measured on a random sparse directed graph with n = 100,000 and m = 1,000,000 (ten edges per vertex):

```text
$ java -Xmx2g DemoL11 reps
n=100,000 m=1,000,000: an adjacency matrix has n*n = 10,000,000,000 cells (10,000 MB at one byte per cell)
List<List<Integer>>: about 24,199,384 bytes (24.2 per edge); offsets + targets int arrays: about 4,400,208 bytes (4.4 per edge)
```

The matrix is ruled out at once: 10 GB to store 1 million edges. The two list forms differ by a factor of more than five. The offset arrays use 4 bytes per edge (one `int`) plus 4 bytes per vertex: (1,000,000 + 100,001) × 4 = 4,400,004 bytes, within a few hundred bytes of the measurement. The boxed lists use 24.2 bytes per edge, which is consistent with a 16-byte `Integer` object, a 4-byte reference to it, and the spare capacity an `ArrayList` keeps after growing (L02); the measurement does not separate the three. Heap figures come from `Runtime.totalMemory() − freeMemory()` after garbage collection, so they are approximate.

| Operation | Matrix | Adjacency lists | Offset arrays |
| --- | --- | --- | --- |
| Memory | Θ(n²) | Θ(n + m), large constant if boxed | Θ(n + m), 4 bytes per edge end |
| Is u → v an edge? | O(1) | O(deg u) | O(deg u), or O(log deg u) if each group is sorted |
| Neighbours of v | Θ(n) | Θ(deg v) | Θ(deg v) |
| All neighbours of all vertices | Θ(n²) | Θ(n + m) | Θ(n + m) |
| Add an edge | O(1) | O(1) amortised | rebuild (the arrays are fixed) |

The rule that follows: **use lists (or offset arrays for large static graphs) unless the graph is dense and you need constant-time edge tests.** Every running time in the rest of this lecture assumes lists.

🔬 **Section Challenge — Representations**

**Challenge 1 (Compute):** A graph has n = 10,000 vertices and m = 50,000,000 directed edges. Compare the memory of a byte matrix with the memory of offset arrays of `int`. Which do you choose, and what changes if the matrix stores one bit per cell?

<details><summary>Answer</summary>

Matrix: n² = 10⁸ cells, 100 MB at one byte per cell, 12.5 MB at one bit. Offset arrays: (m + n + 1) × 4 bytes = (50,000,000 + 10,001) × 4 ≈ 200 MB. This graph is half of the n(n − 1) ≈ 10⁸ possible edges, so it is dense, and the matrix is smaller even at one byte per cell; at one bit it is 16 times smaller than the lists. Neighbour scans now cost n = 10,000 per vertex against an average degree of 5,000, only a factor of 2 worse. The matrix is the right choice here.

</details>

**Challenge 2 (Explain):** An algorithm visits every neighbour of every vertex once. Explain why it costs Θ(n²) with a matrix even when the graph has only n edges, and Θ(n + m) with lists.

<details><summary>Answer</summary>

With a matrix, "the neighbours of v" is found by reading all n cells of row v, whether they hold 0 or 1, so n vertices cost n · n reads in total regardless of m. With lists, the neighbours of v are stored explicitly; reading them costs deg(v), and the sum of all out-degrees is m, so the total is n (one look at each list) plus m. With m = n edges the matrix does n² work to find n edges.

</details>

**Challenge 3 (Compute):** An undirected graph has 7 vertices with degrees 3, 3, 2, 2, 2, 1, 1. How many edges does it have, and how many entries do its adjacency lists hold in total?

<details><summary>Answer</summary>

The degrees sum to 14, so by the handshaking lemma m = 14 / 2 = 7 edges. Each undirected edge is stored in the lists of both its ends, so the lists hold 2m = 14 entries — exactly the degree sum.

</details>

## 3. Breadth-first search: fewest edges

**The question.** Given a start vertex s, compute for every vertex v the fewest edges on any path from s to v — the distance δ(s, v), or "unreachable".

**Deriving the method.** Vertices at distance 0: only s. Vertices at distance 1: the neighbours of s. Vertices at distance d + 1: those not yet found that are neighbours of some vertex at distance d. So the graph falls into **layers**, and each layer is computed from the previous one. To do this without building layer lists, put every newly found vertex at the back of a **FIFO queue** (L03) and always expand the vertex at the front. Vertices then leave the queue in the order they were found, which is layer by layer.

```java
/** BFS: dist[v] = fewest edges from s, -1 if unreachable. */
static int[] bfs(List<List<Integer>> g, int s) {
    int[] dist = new int[g.size()]; Arrays.fill(dist, -1);
    ArrayDeque<Integer> q = new ArrayDeque<>(); dist[s] = 0; q.add(s);
    while (!q.isEmpty()) {
        int v = q.poll(); steps++;
        for (int w : g.get(v)) { steps++; if (dist[w] == -1) { dist[w] = dist[v] + 1; q.add(w); } }
    }
    return dist;
}
```

**Predict before you read on.** Run it on an undirected graph with edges {0,1}, {0,2}, {1,3}, {2,3}, {3,4}, {5,6}. Which distance will vertex 3 get, which will vertex 4 get, and what happens to vertices 5 and 6? The output:

```text
$ java DemoL11 bfs
BFS distances from 0: [0, 1, 1, 2, 3, -1, -1]  (steps 15 = vertices taken from the queue + edge ends scanned)
```

```mermaid
flowchart LR
    subgraph L0["distance 0"]
        v0((0))
    end
    subgraph L1["distance 1"]
        v1((1))
        v2((2))
    end
    subgraph L2["distance 2"]
        v3((3))
    end
    subgraph L3["distance 3"]
        v4((4))
    end
    subgraph UNR["never reached"]
        v5((5))
        v6((6))
    end
    v0 --> v1
    v0 --> v2
    v1 --> v3
    v2 -.-> v3
    v3 --> v4
    v5 --- v6
```

**How to read this diagram.** Each box is one BFS layer, left to right in the order BFS empties them. A solid arrow is the edge by which a vertex was first discovered; those edges form the **BFS tree**, and following them backwards from any vertex gives a shortest path to 0. The dashed arrow 2 → 3 is an edge BFS also scans, but 3 already had its distance from vertex 1, so it changes nothing. The thing to notice is the pair 5–6: no path from 0 reaches them, so they keep −1, and BFS never even looks at their edge.

**Why it is correct.** The key fact is an invariant of the queue: *at every moment, the distances of the vertices in the queue, from front to back, are d, d, …, d, d + 1, …, d + 1 for some d.* It holds initially (only s, distance 0). Taking the front vertex (distance d) and appending its new neighbours (distance d + 1) keeps it. So vertices leave the queue in non-decreasing order of the label `dist`, and by induction on the distance the label is the true distance: a vertex v at distance d + 1 has a neighbour u at distance d; u is labelled correctly and dequeued before any vertex labelled d + 1, and when u is expanded, v is either already labelled d + 1 or gets d + 1 now. It cannot get a smaller label, because a label d' ≤ d would require a path of length d' from s. The full induction is written out in [the BFS correctness proof](../../../../03_Algorithms/05c_Graphs_Fundamentals.md#bfs-shortest-path-correctness-induction-on-distance-d).

**Why it costs O(n + m).** A vertex is labelled at most once, at the moment it is appended (its label stops being −1), so each vertex enters the queue at most once. Each time a vertex leaves the queue its list is scanned once. Total: at most n dequeues plus the sum of the list lengths. In the run above, five vertices were reached and their lists hold 2 + 2 + 2 + 3 + 1 = 10 entries: 15 steps. On a large random directed graph:

```text
$ java DemoL11 scale
random digraph n=200,000 m=1,000,000: BFS reached 198,653 vertices in 1,191,848 steps (n+m = 1,200,000); 2,751 SCCs, the largest has 197,250 vertices
```

1,191,848 steps for 198,653 reached vertices and their 993,195 out-edges: the count is exactly "reached vertices plus their edges", and below n + m.

Two details decide whether a BFS is correct and fast:

- **Mark when you append, not when you remove.** If the label were set only when a vertex leaves the queue, a vertex with many already-queued neighbours would be appended once per neighbour. Distances stay correct if you skip repeats on removal, but the queue can then hold up to m entries instead of n.
- **Depth-first order does not give distances.** If you replace the queue by a stack, the first path found to a vertex is the one along the first branch tried, which can be much longer than the shortest. That is not a slow answer but a wrong one. Use BFS when edges are unweighted; L12 handles weighted edges.

## 4. Depth-first search

Depth-first search answers a different kind of question: not "how far?" but "what is reachable from here, and in what nesting?". Its rule is to always continue from the vertex discovered **most recently**:

```java
static void dfs(int v) {
    seen[v] = true;                       // v is discovered: d[v] = ++clock
    for (int w : adj[v]) if (!seen[w]) dfs(w);
                                          // v is finished:   f[v] = ++clock
}
```

Run from every not-yet-seen vertex in turn, this visits every vertex once and scans every list once: O(n + m), by the same counting as BFS.

**Timestamps and nesting.** Give each vertex a discovery time d[v] when the call starts and a finishing time f[v] when it returns. Because calls are nested on the call stack, the intervals [d[v], f[v]] of any two vertices are either **disjoint or nested** — never overlapping halfway. The interval of v contains the interval of w exactly when w is a descendant of v in the DFS tree. (The **DFS tree** is made of the edges along which vertices were discovered; w is a **descendant** of v, and v an **ancestor** of w, when the tree path from the start to w passes through v.)

**Three colours, four kinds of edge.** While DFS runs, a vertex is *white* (not discovered), *gray* (discovered, call still on the stack) or *black* (finished). When DFS at u examines an edge u → v of a directed graph, the colour of v classifies the edge:

| v is… | Edge u → v is a… | Meaning |
| --- | --- | --- |
| white | **tree edge** | DFS goes to v now |
| gray | **back edge** | v is an ancestor of u on the current stack |
| black, d[u] < d[v] | **forward edge** | v is a descendant of u, already finished |
| black, d[u] > d[v] | **cross edge** | v is in a branch that finished earlier |

**Theorem (cycles).** A directed graph has a cycle if and only if DFS finds a back edge.

*Proof.* If u → v is a back edge, v is gray, so v is an ancestor of u and the tree path v ⇝ u plus the edge u → v is a cycle. Conversely, suppose there is a cycle, and let v be the first vertex of the cycle that DFS discovers; let u be the vertex before v on the cycle. At time d[v] every other vertex of the cycle is white, so the cycle gives a white path from v to u (a path whose vertices are all still undiscovered). A DFS call explores everything reachable from it along white vertices before it returns, so u becomes a descendant of v and is examined while v is still gray. The edge u → v is then a back edge. ∎

In an undirected graph only tree and back edges occur (Challenge 5), which section 7 relies on.

### Depth is the problem, not size

The recursive version uses one call frame per vertex on the current path. On a path graph 0 → 1 → 2 → … → n − 1, the path is the whole graph. **Predict before you read on:** a path of 1,000 vertices, of 10,000, of 100,000 and of 1,000,000. Which of the four will make the recursive version fail? The measurement:

```text
$ java DemoL11 deep
path of     1,000 vertices: recursive DFS visited 1000; iterative DFS finished all 1,000
path of    10,000 vertices: recursive DFS visited 10000; iterative DFS finished all 10,000
path of   100,000 vertices: recursive DFS StackOverflowError after 25122 frames; iterative DFS finished all 100,000
path of 1,000,000 vertices: recursive DFS StackOverflowError after 25096 frames; iterative DFS finished all 1,000,000
```

With the default 1 MB thread stack this JVM ran out after about 25,100 frames. The limit is not a property of the algorithm, and it is not even a fixed number: the two failures in the same run differ by 26 frames, and with `java -Xss512k DemoL11 deep` the same program failed after 6,010 frames on the first deep graph and after 12,020 frames on the next, probably because by then the JIT compiler had compiled the recursive method into a version with smaller frames (not verified). **Never rely on recursion depth for input-sized graphs.** A star with a million leaves is harmless (depth 1); a long chain of dependencies, a linked list stored as a graph, or a grid explored in a snake pattern is not.

**The iterative version must store what the call frame stored.** A frame of `dfs(v)` holds two things: the vertex v and *how far the loop over v's neighbours has got*. An explicit stack therefore holds pairs `{vertex, index of the next edge to try}`:

```java
/** Iterative DFS with true finishing order: each stack frame is (vertex, index of the next edge to try). */
static int[] finishOrder(List<List<Integer>> g) {
    int n = g.size(); boolean[] seen = new boolean[n]; int[] fin = new int[n]; int f = 0;
    for (int s = 0; s < n; s++) {
        if (seen[s]) continue;
        ArrayDeque<int[]> st = new ArrayDeque<>(); st.push(new int[]{s, 0}); seen[s] = true;
        while (!st.isEmpty()) {
            int[] top = st.peek(); int v = top[0];
            if (top[1] < g.get(v).size()) {
                int w = g.get(v).get(top[1]++);
                if (!seen[w]) { seen[w] = true; st.push(new int[]{w, 0}); }
            } else { st.pop(); fin[f++] = v; }
        }
    }
    return fin;
}
```

A vertex is finished exactly when its frame is popped, after all its edges were tried — the same moment the recursive call would return.

A shorter loop is often written instead: pop a vertex, mark it, push *all* its unmarked neighbours. It does visit every reachable vertex in a depth-first-looking order, but it has **no finishing times**: a vertex is "done" with as soon as its neighbours are pushed, long before they are explored. Algorithms that need finishing order then break. Kosaraju's algorithm (section 6), which labels every vertex with the number of its component, fed with the shortcut's reversed visiting order instead of true finishing order:

```text
$ java DemoL11 fake
3 vertices, one edge 2->1: true DFS order gives components [2, 1, 0], the shortcut gives [0, 1, 1]
random digraphs with 3-5 vertices: 20000 tried, the shortcut was wrong on 12762
```

On a graph with a single edge 2 → 1, the shortcut claims that 1 and 2 reach each other. On small random graphs it was wrong 64% of the time. Lab 6 includes this mistake among the implementations its grader must reject.

🔬 **Section Challenge — Traversals**

**Challenge 4 (Predict):** A graph is a star: vertex 0 is joined to vertices 1 … 1,000,000. Does recursive DFS from vertex 0 overflow the stack? Does it if you start from vertex 1?

<details><summary>Answer</summary>

Neither overflows. From 0, every call `dfs(i)` for a leaf finds only the already-seen 0 and returns, so the stack is never more than two frames deep. From leaf 1, the path is 1 → 0 → leaf, three frames. The number of frames equals the length of the current DFS path, and the longest simple path in a star has two edges. Size alone does not overflow the stack; depth does.

</details>

**Challenge 5 (Prove):** Show that DFS of an undirected graph produces no forward edges and no cross edges, so every edge is a tree edge or a back edge.

<details><summary>Answer</summary>

Take an edge {u, v} with u discovered first. When u is discovered, the edge is a white path to v, so v becomes a descendant of u: their intervals are nested, which rules out a cross edge. While v's call runs, u's loop is paused, so u examines the edge either before v is discovered — v is white, a **tree edge** — or after v has finished. In the second case v examined the edge during its own call, while u was gray, so it was already classified as a **back edge**; it can never be first seen as a forward edge. ∎

</details>

**Challenge 6 (Trace):** Run DFS on the directed graph with edges a → b, b → c, c → a, a → d, d → c (lists in this order, start at a, clock starting at 1). Give d/f for every vertex and classify every edge.

<details><summary>Answer</summary>

a discovered at 1; a → b tree, b at 2; b → c tree, c at 3; c → a: a is gray, **back edge**; c finishes at 4; b finishes at 5; a → d tree, d at 6; d → c: c is black and d[d] = 6 > d[c] = 3, **cross edge**; d finishes at 7; a finishes at 8. So a 1/8, b 2/5, c 3/4, d 6/7. The back edge c → a proves the cycle a → b → c → a. The cross edge d → c points into a branch that finished earlier, which can happen only in directed graphs.

</details>

## 5. Topological order

**The question.** Given a directed graph in which an edge u → v means "u must come before v" — a prerequisite and its course, a module and a module that imports it, a task and a task that waits for it — find an ordering of all vertices such that for every edge u → v, u comes before v. Such an ordering is a **topological order**.

If the graph has a cycle, no such order exists: the first vertex of the cycle in the ordering would need its predecessor on the cycle to come earlier. A directed graph without cycles is a **DAG**. The converse also holds, and its proof is the algorithm.

**Lemma.** Every non-empty DAG has a vertex with no incoming edges.

*Proof.* Start anywhere and walk backwards along incoming edges. If every vertex had an incoming edge you could walk forever; with only n vertices, some vertex repeats, and the walk between the repeats is a cycle. ∎

**Kahn's algorithm.** Output a vertex with in-degree 0; it can safely go first, because nothing needs to precede it. Delete it with its outgoing edges. What remains is still a DAG, so by the lemma it again has a vertex of in-degree 0. Repeat. To avoid rescanning the graph for in-degree 0 each time, keep a counter `indeg[v]` and a queue of vertices whose counter has reached 0:

```java
/** Kahn's algorithm: a topological order, or null if the graph has a cycle. */
static int[] topo(List<List<Integer>> g) {
    int n = g.size(); int[] indeg = new int[n];
    for (List<Integer> out : g) for (int w : out) indeg[w]++;
    ArrayDeque<Integer> q = new ArrayDeque<>();
    for (int v = 0; v < n; v++) if (indeg[v] == 0) q.add(v);
    int[] order = new int[n]; int k = 0;
    while (!q.isEmpty()) {
        int v = q.poll(); order[k++] = v;
        for (int w : g.get(v)) if (--indeg[w] == 0) q.add(w);
    }
    return k == n ? order : null;
}
```

Counting the in-degrees reads every edge once, and the main loop outputs each vertex once and reads its edges once: O(n + m). **Cycle detection is built in**: if fewer than n vertices come out, every remaining vertex still has an incoming edge from another remaining vertex, so by the lemma's argument the remainder contains a cycle.

A six-course plan, and a three-course cycle:

```text
$ java DemoL11 topo
topological order: ProgI Discrete ADS Databases OS Networks
topological order of a 3-cycle: none (no vertex has in-degree 0, so 0 of 3 were output)
```

```mermaid
flowchart LR
    P["ProgI (in-degree 0)"] --> A["ADS (in-degree 2)"]
    D["Discrete (in-degree 0)"] --> A
    A --> DB["Databases (in-degree 1)"]
    A --> OS["OS (in-degree 1)"]
    OS --> N["Networks (in-degree 1)"]
```

**How to read this diagram.** Each arrow means "must come before". Kahn's algorithm starts with the two courses whose in-degree is 0, ProgI and Discrete, and puts them in the queue. Outputting ProgI lowers ADS to 1; outputting Discrete lowers it to 0, so ADS joins the queue. ADS then releases Databases and OS, and OS releases Networks. The thing to notice is that the order is **not unique**: Discrete could come before ProgI, and Databases could come after Networks. Any order that respects the arrows is correct, which is why a test must check the arrows rather than compare with one expected order.

**The DFS alternative.** Run DFS over the whole graph and list the vertices in **decreasing finishing time**. For every edge u → v of a DAG, f[v] < f[u]: when u examines the edge, v is white (then v is a descendant and finishes first), or black (already finished), and it cannot be gray, because a gray v would make the edge a back edge and close a cycle. So sorting by decreasing f puts every u before its v. The same pass detects cycles: a back edge means "no order exists". Both methods are O(n + m). Kahn's needs no DFS; the DFS version is the building block for the next section. The repository's pattern page [28_Topological_Sort_Pattern](../../../../04_Patterns_Templates/28_Topological_Sort_Pattern.md) collects practice problems that reduce to this.

## 6. Strongly connected components

**The question.** In a directed graph, call u and v **strongly connected** if each is reachable from the other. This relation is reflexive, symmetric and transitive (two paths concatenate), so it splits the vertices into equivalence classes: the **strongly connected components** (SCCs). In a call graph, an SCC with more than one function is a group of mutually recursive functions.

**The condensation is a DAG.** Shrink each SCC to a single vertex and keep an edge C → C' whenever some edge goes from C to C'. This graph has no cycle: a cycle C → C' → … → C would make every vertex of C' reachable from C and back, so C and C' would be one component. Every directed graph is therefore "a DAG of SCCs", and the components can be listed in topological order.

**Why one search is not enough.** A DFS from a vertex finds everything reachable from it, which is its own SCC *plus every component downstream*. A search finds exactly one component only if it starts in a **sink component** (one with no outgoing edges in the condensation). The trick is to find such starting points cheaply.

**Lemma.** If the condensation has an edge C → C', then the largest finishing time in C is larger than the largest finishing time in C'.

*Proof.* If DFS enters C first, at some vertex x, then everything in C and C' is still white and reachable from x, so all of it becomes a descendant of x and finishes before x; x has the largest time. If DFS enters C' first, it finishes all of C' before it can ever reach C (no path leads from C' back to C, because the condensation is acyclic), so every time in C is later. ∎

So the vertex with the largest finishing time lies in a **source** component. Sources of G are sinks of the **reversed graph** Gᴿ (every edge turned around), which has the same SCCs. **Kosaraju's algorithm:**

1. DFS over G, recording finishing order.
2. Process vertices in decreasing finishing time; from each one not yet assigned, search **Gᴿ** and give every vertex reached the next component number.

Each search in step 2 starts in a component that is a sink of what remains of Gᴿ, so it finds exactly that component. Both passes are O(n + m), plus O(n + m) to build Gᴿ.

```text
$ java DemoL11 scc
finishing order: [5, 4, 3, 2, 1, 0, 7, 6]
strongly connected components: 3  component of each vertex: [1, 1, 1, 2, 2, 2, 0, 0]
```

```mermaid
flowchart LR
    subgraph C0["component 0"]
        v6((6)) --> v7((7))
        v7 --> v6
    end
    subgraph C1["component 1"]
        v0((0)) --> v1((1))
        v1 --> v2((2))
        v2 --> v0
    end
    subgraph C2["component 2"]
        v3((3)) --> v4((4))
        v4 --> v5((5))
        v5 --> v3
    end
    v2 --> v3
    v6 --> v5
```

**How to read this diagram.** The graph has ten edges, and the boxes are its three SCCs. The two edges between boxes, 2 → 3 and 6 → 5, form the condensation: components 0 and 1 both point into component 2, so component 2 is the sink and 0 and 1 are sources. The first pass started at 0 and finished 5, 4, 3, 2, 1, 0, then started again at 6 and finished 7, 6. Vertex 6 has the largest finishing time, and it lies in a source, as the lemma promises. The second pass starts there in the reversed graph, where the edge 6 → 5 points the other way, so the search stays inside {6, 7}. Then it starts at 0 and finds {0, 1, 2}, and finally at 3 and finds {3, 4, 5}. The thing to notice is that the component numbers come out in topological order of the condensation.

On the large random graph from section 3, Kosaraju found 2,751 SCCs. One giant component holds 197,250 of the 200,000 vertices, and the remaining 2,750 vertices are SCCs of a single vertex each.

Tarjan's algorithm finds the same components in one DFS, using low-link values like those of the next section, also in O(n + m). Kosaraju's is easier to prove and is the one Lab 6 asks for.

🔬 **Section Challenge — Orders and components**

**Challenge 7 (Explain):** In Kosaraju's second pass, what goes wrong if you search G instead of Gᴿ, still in decreasing finishing order? Use the example above.

<details><summary>Answer</summary>

The second pass would start at 6 and search G, reaching 6, 7, then 5 through the edge 6 → 5, then 3 and 4: it would report {3, 4, 5, 6, 7} as one component. Vertex 6 lies in a *source* component, and a search in G from a source reaches everything downstream. Reversing the edges turns that source into a sink of Gᴿ, from which a search cannot leave its own component.

</details>

## 7. Biconnectivity: single points of failure

**The question.** In an undirected connected graph (a network, a power grid), an **articulation point** is a vertex whose removal disconnects the graph, and a **bridge** is an edge whose removal disconnects it. These are the single points of failure. The brute-force method removes each vertex in turn and runs BFS: n searches, O(n(n + m)). DFS finds all of them in one O(n + m) pass.

**The DFS view.** Undirected DFS has only tree edges and back edges (Challenge 5). Consider a non-root vertex v and one of its children w in the DFS tree. Removing v cuts w's subtree from the rest of the graph unless some back edge leads from inside that subtree to a **proper ancestor** of v. So define

> low[w] = the smallest discovery time reachable from w by going down tree edges inside w's subtree and then following at most one back edge.

It is computed bottom-up during the same DFS: low[v] = min(d[v], d[x] for each back edge v – x, low[w] for each child w). Then:

- A **non-root** v is an articulation point exactly when some child w has **low[w] ≥ d[v]**: nothing in w's subtree climbs above v.
- The **root** is an articulation point exactly when it has **two or more DFS children**: with no cross edges, the subtrees of different children are joined only through the root.
- A tree edge v – w is a **bridge** exactly when **low[w] > d[v]**: the subtree of w cannot even reach v by any other edge.

```java
static void lowLink(int v, int parent) {
    disc[v] = low[v] = ++time; int children = 0;
    for (int w : ug.get(v)) {
        if (disc[w] == 0) {
            children++; lowLink(w, v);
            low[v] = Math.min(low[v], low[w]);
            if (parent != -1 && low[w] >= disc[v]) cut.add(v);
            if (low[w] > disc[v]) bridges.add(v + "-" + w);
        } else if (w != parent) low[v] = Math.min(low[v], disc[w]);
    }
    if (parent == -1 && children > 1) cut.add(v);
}
```

On two triangles {0, 1, 2} and {3, 4, 5} joined by the edge 1 – 3, with a pendant vertex 6 attached to 4:

```text
$ java DemoL11 cut
articulation points: [1, 3, 4]   bridges: [4-6, 1-3]
disc: [1, 2, 3, 4, 5, 6, 7]   low: [1, 1, 1, 4, 4, 4, 7]
```

```mermaid
flowchart TB
    v0(("0 · d1 low1")) --- v1(("1 · d2 low1"))
    v1 --- v2(("2 · d3 low1"))
    v2 -.- v0
    v1 === v3(("3 · d4 low4"))
    v3 --- v4(("4 · d5 low4"))
    v4 --- v5(("5 · d6 low4"))
    v5 -.- v3
    v4 === v6(("6 · d7 low7"))
```

**How to read this diagram.** Solid lines are DFS tree edges from 0 (thin) and the two bridges (thick); dotted lines are back edges. Each vertex shows its discovery time and low value. Read the tests at each tree edge, parent above child. At 1 – 3, low[3] = 4 is at least d[1] = 2, so 1 is an articulation point; it is also strictly greater, so the edge is a bridge. At 3 – 4, low[4] = 4 is at least d[3] = 4, so 3 is an articulation point, but it is not greater, so 3 – 4 is not a bridge: the back edge 5 – 3 offers a second route. At 4 – 6, low[6] = 7 > d[4] = 5, so 4 is an articulation point and 4 – 6 a bridge. The thing to notice is the root 0: its only DFS child is 1, so removing 0 leaves everything connected, and the root rule correctly leaves it out.

A **biconnected component** (block) is a maximal connected piece of the graph that has no articulation point of its own: removing any one of its vertices leaves the rest of the piece connected (a bridge with its two ends counts as a block). Neighbouring blocks share an articulation point. Here they are {0, 1, 2}, {1, 3}, {3, 4, 5} and {4, 6}; a vertex such as 1 belongs to several blocks. They are found in the same pass by pushing edges onto a stack and popping one block each time the test low[w] ≥ d[v] fires; Sheet 5 asks you to carry this out by hand.

One trap in the code above: `w != parent` skips **every** edge back to the parent. With two parallel edges between v and its parent the second is a genuine second route, and skipping it reports a false bridge; such graphs must skip only the *edge* they arrived by (store edge ids).

🔬 **Section Challenge — Low-links**

**Challenge 8 (Compute):** An undirected graph is a cycle 0 – 1 – 2 – 3 – 0 with an extra vertex 4 attached to 2. Run the low-link DFS from 0 with neighbours in increasing order. Give d and low for every vertex, the articulation points and the bridges.

<details><summary>Answer</summary>

Lists: 0: [1, 3]; 1: [0, 2]; 2: [1, 3, 4]; 3: [0, 2]; 4: [2]. DFS: 0 (d1) → 1 (d2) → 2 (d3) → 3 (d4); at 3, the edge to 0 is a back edge, so low[3] = 1. Back at 2, low[2] = min(3, low[3]) = 1; then 2 → 4 (d5), and 4 has only its parent, so low[4] = 5. At 2: low[4] = 5 ≥ d[2] = 3, so **2 is an articulation point**, and 5 > 3, so **2 – 4 is a bridge**. At 1: low[2] = 1 < d[1] = 2, so 1 is not an articulation point. Root 0 has one child, so it is not one either. Final values: d = [1, 2, 3, 4, 5], low = [1, 1, 1, 1, 5]. Articulation points {2}; bridges {2 – 4}.

</details>

## 8. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| `StackOverflowError` on large inputs only | Recursive DFS on a deep graph (a long chain, not a big star) | The stack trace repeats one frame thousands of times; reproduce with a path graph | Explicit stack of `{vertex, next edge index}`, or Kahn's algorithm for ordering |
| Topological order violates an edge or omits vertices | Cycle not detected | Check that the output has n vertices and that every edge goes forward | Report the leftover vertices (Kahn) or the back edge (DFS) as the cycle |
| BFS memory grows far beyond n | Vertices marked when removed instead of when appended | Log the queue's maximum size | Set the distance when appending |
| Traversal order changes after an unrelated change | Neighbours kept in a `HashSet`, whose order depends on capacity and hash codes ([the existing pitfall](../../../../03_Algorithms/05b_Graphs_Internals.md#1-hashmap-adjacency-list--non-deterministic-traversal-order)) | Print the order of one list before and after | Lists, or sorted sets if order matters |
| "Undirected" search reaches v from u but not u from v | Edge stored in one direction only ([the existing pitfall](../../../../03_Algorithms/05b_Graphs_Internals.md#2-directed-vs-undirected--adding-edge-only-once)) | Sum of list lengths is m instead of 2m | Add both directions |
| SCCs merged that are not strongly connected | Finishing order from the push-all-neighbours shortcut, or second pass on G instead of Gᴿ | Test on the single edge 2 → 1: it must give three components | Frames with an edge index; search the reversed graph |
| A doubled cable reported as a bridge | Low-link skips the parent *vertex* instead of the arrival *edge* | Test with two parallel edges | Track edge ids |
| Out of memory while building the graph | Matrix for a sparse graph, or millions of boxed `Integer`s | Compute n², or bytes per edge | Lists for sparse graphs; offset arrays for large static ones |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "Recursive DFS is O(n + m), so it is fine for big graphs." | The time is right, but the stack depth is the length of the current path. A path of 100,000 vertices overflowed after about 25,000 frames (section 4). |
| "Pushing all unmarked neighbours on a stack is DFS." | It visits the same vertices, but it has no finishing times. Used for components it was wrong on 12,762 of 20,000 small random graphs (section 4). |
| "A topological order is unique." | Usually it is not: Discrete may come before ProgI. Test the arrows, not one expected order (section 5). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Adjacency lists** | for each vertex, the list of its neighbours; Θ(n + m) memory |
| **Tree, back, forward, cross edge** | the four kinds of directed edge, told apart by the colour of the far end (white, gray, black) and the discovery times |
| **Topological order** | a listing of the vertices in which every edge goes from earlier to later |
| **Strongly connected component (SCC)** | a maximal set of vertices that all reach each other |
| **Condensation** | the graph of SCCs; it is always a DAG |
| **Articulation point, bridge** | a vertex or an edge whose removal disconnects an undirected graph |

## 9. The lecture on one page

- A graph algorithm asks "what are the neighbours of v?" once per vertex; with **adjacency lists** that costs Θ(n + m) in total, with a matrix Θ(n²). Offset arrays hold lists in two `int` arrays: 4.4 bytes per edge measured, against 24.2 for boxed lists.
- **BFS** with a FIFO queue labels vertices layer by layer; the queue invariant proves the labels are fewest-edge distances, and each vertex and edge is handled once.
- **DFS** gives nested discovery/finishing intervals and classifies edges; a **back edge** exists exactly when the directed graph has a cycle. Recursion depth equals path length, so deep graphs need an explicit stack that stores **the next edge index**, not just the vertex.
- A **topological order** exists exactly for DAGs. Kahn's algorithm repeatedly outputs an in-degree-0 vertex and detects cycles by what is left over; decreasing DFS finishing time gives an order too.
- **SCCs** form a DAG. Kosaraju's algorithm uses finishing times on G to find source components and searches the **reversed** graph, where they become sinks.
- **Low-links** find articulation points (low[w] ≥ d[v], or a root with two children) and bridges (low[w] > d[v]) in one DFS.

## Self-test

Close the lecture. Do each task on paper or explain it aloud, then open the answers. If one goes wrong, go back to the section in parentheses.

1. Run BFS from 0 on the undirected graph with edges {0,1}, {0,2}, {1,3}, {2,4}, {3,4}, {4,5}, {6,7}, neighbours in the order of the edge list. Give the distance of every vertex. (3)
2. Give the order that Kahn's algorithm outputs for the tasks A → C, B → C, C → D, B → E, E → D (queue filled in alphabetical order). Is A B E C D also a valid order? (5)
3. Run Kosaraju on the directed graph 0 → 1, 1 → 0, 1 → 2, 2 → 3, 3 → 2. Give the finishing order of the first pass and the components. (6)

<details><summary>Answers with reasons</summary>

1. The lists are 0: [1, 2], 1: [0, 3], 2: [0, 4], 3: [1, 4], 4: [2, 3, 5], 5: [4], 6: [7], 7: [6]. Vertices 1 and 2 are found from 0 (distance 1). Vertex 1 finds 3 and vertex 2 finds 4 (distance 2). Vertex 4 finds 5 (distance 3). Vertices 6 and 7 are not reachable. Distances: [0, 1, 1, 2, 2, 3, −1, −1].
2. A and B have in-degree 0 and enter the queue. A leaves and lowers C to 1; B leaves, lowers C to 0 and E to 0, so C and E enter. C leaves and lowers D to 1; E leaves and lowers D to 0. The order is A B C E D. A B E C D is valid too: a count of all orders of these five tasks finds 5 that respect the arrows, so the order is not unique.
3. First pass from 0: 0 → 1, 1 → (0 is gray), 1 → 2, 2 → 3, 3 → (2 is gray). Finishing order: 3, 2, 1, 0. Second pass in decreasing finishing time on the reversed graph: start at 0, reach 1 (the reverse of 1 → 0 is an edge 0 → 1): component {0, 1}. Then 2, which reaches 3: component {2, 3}. Two components, numbered [0, 0, 1, 1].

</details>

If all three are right, do [Lab 6](../labs/LAB6_Graph_Traversal.md).

**Next:** [L12](L12_Shortest_Paths_And_Minimum_Spanning_Trees.md) gives the edges weights. BFS's "nearest first" becomes Dijkstra's algorithm with a priority queue (L08), negative weights need Bellman–Ford, and connecting everything cheaply leads to minimum spanning trees and union–find.

## Reading

- algs4 §4.1 *Undirected Graphs* and §4.2 *Directed Graphs* (read before Lab 6).
- Erickson Ch 5 *Basic Graph Algorithms* and Ch 6 *Depth-First Search* (read before Sheet 5, Part B).
- Repository material used above: [the BFS correctness proof](../../../../03_Algorithms/05c_Graphs_Fundamentals.md#bfs-shortest-path-correctness-induction-on-distance-d), [the handshaking lemma](../../../../03_Algorithms/05b_Graphs_Internals.md#handshaking-lemma-the-founding-theorem-of-graph-theory), [the graph pitfalls](../../../../03_Algorithms/05b_Graphs_Internals.md#when-it-breaks----graph-internals). Practice after Sheet 5: [graph problems](../../../../05_Problem_Solving/10_Graphs.md) and [topological sort problems](../../../../05_Problem_Solving/29_Topological_Sort_Problems.md). Also in the repository: [graph theory foundations](../../../S01/CSE101_Discrete_Mathematics/11_Graph_Theory_Foundations.md) (definitions, DAGs, representations), [adjacency list against matrix: memory internals](../../../../03_Algorithms/05b_Graphs_Internals.md#adjacency-list-vs-matrix-memory-internals), [Tarjan's one-pass SCC algorithm](../../../S07/CSE704_Advanced_Algorithms/01_SCC_Tarjan_Johnsons_Shortest_Paths.md), and [another articulation-point program](../../../../03_Algorithms/05d_Graphs_Advanced_Algos.md#articulation-points-and-bridges).

Section and chapter titles were checked against each book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the books'.
