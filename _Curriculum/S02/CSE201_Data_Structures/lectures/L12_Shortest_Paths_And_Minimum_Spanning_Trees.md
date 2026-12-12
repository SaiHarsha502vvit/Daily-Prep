> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 12 · Lab: [Lab 7](../labs/LAB7_Shortest_Paths_And_Spanning_Trees.md) · Exercises: [Sheet 6](../exercises/SHEET6_Shortest_Paths_And_Spanning_Trees.md)

# L12 — Graphs II: Shortest Paths and Minimum Spanning Trees

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) derive Dijkstra's algorithm from BFS and prove it correct for non-negative weights; (2) count its heap operations and explain lazy deletion of stale entries; (3) show by example why a negative edge breaks it, and compute shortest paths with Bellman–Ford, including detection of negative cycles; (4) prove the cut property and derive Prim's and Kruskal's algorithms from it; (5) implement union–find with union by rank and path compression, prove the rank bound, and explain the difference between amortised and worst-case cost of a find. |
| **Prerequisites** | L11 (BFS, DFS, graph representations), L08 (binary heaps), L06 (sorting) |
| **Reading** | algs4 §1.5 *Case Study: Union-Find*, §4.3 *Minimum Spanning Trees*, §4.4 *Shortest Paths*; Erickson Ch 7 *Minimum Spanning Trees*, Ch 8 *Shortest Paths* |
| **Why this matters** | A map app, a network router and a cable planner all ask one of two questions: what is the cheapest route, and what is the cheapest way to connect everything? Section 3 shows one negative edge making Dijkstra wrong, and section 6 shows 4,294,836,225 pointer steps against 65,535 for the same unions. This lecture gives the algorithms, the reason each works, and the failure each one hides. |
| **Time and route** | 2 hours lecture, 4 hours reading. Core path: sections 1 to 6. Deep dives: the proofs in sections 4 and 6. Practice: eight challenges, the self-test, then [Lab 7](../labs/LAB7_Shortest_Paths_And_Spanning_Trees.md). |
| **Verified on** | Every output below was produced on Windows 11 with Oracle JDK 1.8.0_211 (HotSpot 64-Bit Server VM 25.211-b12). The program is [`../labs/lab7/DemoL12.java`](../labs/lab7/DemoL12.java); run it with `javac DemoL12.java` and `java DemoL12 <command>`, where the command is named above each output. |

---

## Before you start

Three things from earlier are used all the time.

- **Priority queue (L08).** `poll` returns the smallest key: from keys 5, 2 and 8 it returns 2.
- **BFS (L11).** It reaches vertices in layers of edge count and remembers one parent per vertex.
- **Trees.** A tree on 4 vertices has 3 edges, and one more edge closes exactly one cycle.

## The big picture

```mermaid
flowchart LR
    A["Edges have costs"] --> B["Relax: lower estimates d[v]"]
    B --> C["Dijkstra: weights at least 0"]
    B --> D["Bellman-Ford: any weights"]
    A --> E["Cut property: lightest crossing edge is safe"]
    E --> F["Prim and Kruskal"]
    F --> G["Union-find answers: already connected?"]
```

**How to read this diagram.** Start at the left box. The top branch is shortest paths (sections 1 to 4), the lower branch is spanning trees and union-find (sections 5 and 6).

**Three questions lead through the lecture.** Which edges does a shortest-path algorithm relax, and in what order? Why does one negative edge break Dijkstra but not Bellman-Ford? Why is a lightest crossing edge always safe, and how is the cycle test made nearly free?

**The whole lecture in a few sentences.** With costs on edges, BFS no longer finds the cheapest path. Every shortest-path algorithm lowers estimates by relaxing edges; Dijkstra picks the smallest estimate next and its proof needs non-negative weights, while Bellman-Ford relaxes everything n - 1 times and also finds negative cycles. For a cheapest connecting tree, the cut property makes greedy choices safe, and Kruskal's cycle test is a union-find structure.

---

## 1. The problem: edges with costs

L11's BFS answers "how few edges?". Real questions usually carry a cost per edge: travel time on a road, latency on a network link, price of a flight, risk of a step. Then the path with the fewest edges is often not the cheapest. Give each directed edge u → v a **weight** w(u, v). The length of a path is the sum of its weights, and the **distance** δ(s, v) is the smallest length of any path from s to v (∞ if there is none).

A five-vertex example, used throughout this section, with edges 0→1 (4), 0→2 (1), 2→1 (2), 1→3 (1), 2→3 (5), 3→4 (3). BFS would reach vertex 1 by the single edge 0 → 1 at cost 4; the two-edge path 0 → 2 → 1 costs 1 + 2 = 3. Fewest edges and cheapest are different questions.

Two facts hold for every shortest-path algorithm in this lecture:

- **Subpaths of shortest paths are shortest paths.** If s ⇝ u → v is a shortest path to v, then its part s ⇝ u is a shortest path to u; otherwise replacing it by a shorter one would give a shorter path to v. So every vertex needs to remember only its *last* edge, and these last edges form a **shortest-path tree**, just as BFS formed a BFS tree.
- **Relaxation.** Every algorithm keeps an estimate d[v], starting with d[s] = 0 and ∞ elsewhere, and improves it with one operation:

```text
relax(u, v):  if d[u] + w(u, v) < d[v]  then  d[v] = d[u] + w(u, v)
```

  Every estimate is always the length of some real path (by induction: it is 0 for s, or d[u] plus an edge), so d[v] ≥ δ(s, v) at all times. Relaxation only ever lowers estimates towards the truth. The algorithms differ only in **which edges they relax, and in what order**.

## 2. Dijkstra's algorithm: BFS with a priority queue

**Deriving it.** BFS settles vertices in order of distance because a FIFO queue releases them layer by layer. With weights, "the next layer" becomes "the unsettled vertex with the smallest estimate". So replace the FIFO queue by a **priority queue** keyed by d (L08), and settle the vertex with the smallest d next:

```java
/** Dijkstra with java.util.PriorityQueue (a binary heap) and lazy deletion of stale entries. */
static long[] dijkstra(int n, int[][] edges, int s, boolean skipStale) {
    List<List<int[]>> g = adj(n, edges);
    long[] d = new long[n]; Arrays.fill(d, INF); d[s] = 0;
    boolean[] done = new boolean[n];
    PriorityQueue<long[]> pq = new PriorityQueue<>((a, b) -> Long.compare(a[0], b[0]));
    pq.add(new long[]{0, s}); pushes++;
    while (!pq.isEmpty()) {
        long[] top = pq.poll(); pops++; int v = (int) top[1];
        if (skipStale && top[0] > d[v]) continue;          // stale: v was settled with a smaller distance
        done[v] = true;
        for (int[] e : g.get(v)) {
            scans++;
            int w = e[0];
            if (!done[w] && d[v] + e[1] < d[w]) { d[w] = d[v] + e[1]; pq.add(new long[]{d[w], w}); pushes++; }
        }
    }
    return d;
}
```

```text
$ java DemoL12 dijkstra
Dijkstra from 0:      [0, 3, 1, 4, 7]  pushes 7, pops 7, edge scans 6
Bellman-Ford from 0:  [0, 3, 1, 4, 7]  rounds used 2
```

```mermaid
flowchart LR
    v0(("0 · settled 1st · d=0")) -->|"4"| v1(("1 · settled 3rd · d=3"))
    v0 ==>|"1"| v2(("2 · settled 2nd · d=1"))
    v2 ==>|"2"| v1
    v1 ==>|"1"| v3(("3 · settled 4th · d=4"))
    v2 -->|"5"| v3
    v3 ==>|"3"| v4(("4 · settled 5th · d=7"))
```

**How to read this diagram.** Each vertex shows the order in which Dijkstra settled it and its final distance. Thick arrows are the shortest-path tree: the edge that gave each vertex its final estimate. Follow the settling order: 0 first (d = 0); relaxing its edges gives 1 the estimate 4 and 2 the estimate 1, so 2 comes next. From 2, the edge 2 → 1 lowers 1 from 4 to 3 and gives 3 the estimate 6; then 1 is settled at 3 and lowers 3 to 4; then 3 at 4, and 4 at 7. The thing to notice is the thin edge 0 → 1: it was the first estimate for 1 but not the last, because a cheaper two-edge route was found before 1 was settled.

**Why it is correct.** *Claim: when a vertex u is settled, d[u] = δ(s, u).* Suppose u is the first vertex settled with d[u] > δ(s, u). Take a shortest path from s to u, and let y be the first vertex on it that is not yet settled, with x the settled vertex just before it. When x was settled, d[x] = δ(s, x) (u is the first wrong one), and relaxing x → y set d[y] ≤ δ(s, x) + w(x, y) = δ(s, y). The rest of the path from y to u has **non-negative** weights, so δ(s, y) ≤ δ(s, u) < d[u]. So d[y] < d[u], and the priority queue would have released y before u: a contradiction. The repository writes out the same proof in [Dijkstra correctness](../../../../03_Algorithms/05c_Graphs_Fundamentals.md#dijkstra-correctness-greedy--induction). Notice exactly where the proof uses that weights are non-negative; section 3 breaks that step.

**Stale entries and lazy deletion.** `java.util.PriorityQueue` has no operation "lower the key of an element already in the heap" (L08's decrease-key). The code above therefore inserts a *new* entry each time an estimate drops and leaves the old one in the heap. When an old entry comes out later, its key is larger than the current d[v]: it is **stale**, and the line `if (top[0] > d[v]) continue;` throws it away. Each push follows a successful relaxation, so there are at most m + 1 pushes and the heap never holds more than m + 1 entries.

**What it costs.** Every vertex is settled once and its list scanned once (m edge scans); every push and pop costs O(log m) = O(log n), because m ≤ n². Total: **O((n + m) log n)**. Measured on a random graph with weights 1–100:

```text
$ java DemoL12 stale
random n=100,000 m=500,000: 99,205 vertices reached, 495,940 edges leave them; edge scans 495,940, pushes 143,489, pops 143,489; (m+n)log2 n = 9,965,784
same graph, stale entries NOT skipped: edge scans 717,574, pushes 143,489, pops 143,489; distances equal: true
```

The edge scans equal the edges leaving reached vertices exactly. Only 143,488 of the 495,940 relaxations lowered an estimate (the 143,489 pushes include the start vertex), so the heap did 286,978 operations against a worst-case bound of about 10 million. The second line is the classic mistake: forget the stale check and every stale entry rescans its vertex's list. The answers stay right, because a stale entry pops after its vertex's estimate is final, so rescanning repeats relaxations that change nothing; but the edge scans rise by 45%, and on graphs with many improvements far more. Lab 7 counts edge reads to catch exactly this.

With a heap that supports decrease-key directly (L08), the heap holds at most n entries and the bound becomes O((n + m) log n) with smaller constants. With a Fibonacci heap it is O(m + n log n); that bound is a stated result here, not derived or measured.

🔬 **Section Challenge — Dijkstra**

**Challenge 1 (Trace):** Run Dijkstra from 0 on the edges 0→1 (7), 0→2 (2), 2→1 (3), 2→3 (8), 1→3 (1), 3→4 (2), 1→4 (6). Give the settling order and the final distances.

<details><summary>Answer</summary>

Settle 0 (d = 0): estimates 1 → 7, 2 → 2. Settle 2 (2): 1 → min(7, 2 + 3) = 5, 3 → 10. Settle 1 (5): 3 → min(10, 5 + 1) = 6, 4 → 11. Settle 3 (6): 4 → min(11, 6 + 2) = 8. Settle 4 (8). **Order 0, 2, 1, 3, 4; distances [0, 5, 2, 6, 8].** (`java DemoL12 challenges` prints the distances.)

</details>

**Challenge 2 (Prove):** Show that the proof of correctness still holds when some edges have weight 0, and explain which single word of the proof would fail if one edge had weight −1.

<details><summary>Answer</summary>

The proof needs δ(s, y) ≤ δ(s, u) for a vertex y that lies before u on a shortest path, which holds when the remaining edges have weights ≥ 0: adding them cannot decrease the length. Zero weights satisfy this, so the proof holds (ties in the heap are broken arbitrarily, and either order is correct). With a −1 edge after y, the rest of the path can be *shorter* than nothing, δ(s, u) < δ(s, y) becomes possible, and the step "**non-negative**" fails: y may correctly have a larger estimate than u, so settling u first is no longer safe.

</details>

**Challenge 3 (Explain):** In the measured run, 143,489 pushes happened for 99,205 reached vertices. What does each of the other 44,284 pushes correspond to, and why does none of them cost an extra edge scan in the correct version?

<details><summary>Answer</summary>

A vertex is pushed once when it is first reached and once more each time its estimate drops before it is settled; 143,489 − 99,205 = 44,284 is the number of such later improvements. Each of them leaves an older entry in the heap that becomes stale. In the correct version a stale entry is popped and discarded before its list is scanned, so the edge scans stay at one per edge of a reached vertex; only the 286,978 heap operations grow.

</details>

## 3. When weights are negative

Negative weights are not exotic: a currency exchange modelled with −log(rate) per edge, a refund on a route, or a "gain" in a game all produce them. Dijkstra on a four-vertex graph with one negative edge, 0→1 (2), 0→2 (5), 2→1 (−4), 1→3 (1):

**Predict before you read on.** Dijkstra settles vertex 1 at estimate 2, before it looks at the edge 2 → 1 of weight −4. What distance will it report for vertex 3?

```text
$ java DemoL12 negative
negative edge, Dijkstra:     [0, 2, 5, 3]   (vertices 1 and 3 are wrong)
negative edge, Bellman-Ford: [0, 1, 5, 2]   rounds used 2
negative cycle 1->2->1 (weight -1) reachable from 0: Bellman-Ford returns null
negative cycle 2->3->2 NOT reachable from 0:        Bellman-Ford returns [0, 1, inf, inf]
```

```mermaid
flowchart LR
    v0(("0 · d=0")) -->|"2"| v1(("1 · settled at 2 · true 1"))
    v0 -->|"5"| v2(("2 · settled at 5"))
    v2 -->|"-4 (refused: 1 is settled)"| v1
    v1 -->|"1"| v3(("3 · settled at 3 · true 2"))
```

**How to read this diagram.** Dijkstra settles 0, then 1 at estimate 2 (the cheapest entry in the heap), then 3 at 3, and only then 2 at 5. When 2 is finally settled, the edge 2 → 1 offers 5 − 4 = 1 for vertex 1, but 1 was settled long ago and the `!done[w]` test refuses the update. The thing to notice is that the error propagates: vertex 3 was computed from the wrong value of 1, so it is wrong as well (3 instead of 2). The true shortest path 0 → 2 → 1 → 3 has length 5 − 4 + 1 = 2.

The failure is exactly the step of the proof that needed non-negative weights. Two tempting repairs do not work:

- **Let settled vertices be updated and re-inserted.** On this graph that would give the right answer, because 1 and 3 would be processed again. In general it can force the same vertex to be re-settled many times; on graphs built for the purpose the number of re-settlements grows exponentially in n. (This is a known result, not demonstrated here.) The algorithm is no longer Dijkstra's and loses its bound.
- **Add a constant to every weight so that all become non-negative.** This changes which path is shortest, because a path with more edges receives the constant more often. Challenge 4 gives a counterexample.

## 4. Bellman–Ford

**Deriving it.** If we cannot know which vertex is final, relax *everything*, repeatedly. One **round** relaxes every edge once, in any fixed order.

*Lemma.* After k rounds, d[v] ≤ the length of the shortest path from s to v that uses at most k edges.

*Proof by induction on k.* For k = 0 only s has a path of 0 edges, and d[s] = 0. Let P be a shortest path to v with at most k + 1 edges and last edge u → v; its first part is a path to u with at most k edges, so after k rounds d[u] is at most that part's length. In round k + 1 the edge u → v is relaxed, so d[v] ≤ d[u] + w(u, v) ≤ length(P). ∎

If no negative cycle is reachable from s, every shortest path can be taken to be simple, with at most n − 1 edges, so **n − 1 rounds suffice**, and since estimates never go below the true distance, they are then exact. Cost: **O(nm)**, far more than Dijkstra, but correct for any weights.

**Stopping early.** If a whole round changes nothing, no later round can change anything either (every round sees the same estimates), so the loop can stop. That is the meaning of "rounds used 2" above: in the five-vertex example the edges happened to be listed so that round 1 already found every distance, and round 2 only confirmed that nothing changed. Listed in the worst order, a path of n vertices needs all n − 1 rounds (Challenge 5).

**Detecting negative cycles.** If a negative cycle is reachable from s, distances are undefined (walk the cycle again and again). Bellman–Ford detects this with one extra pass after the n − 1 rounds: **if any edge can still be relaxed, a negative cycle is reachable.** *Proof.* If no negative cycle is reachable, the estimates are already exact and no edge can improve them. Conversely, let C = v₀ → v₁ → … → v_k = v₀ be a reachable negative cycle; its vertices have finite estimates after n − 1 rounds. If no edge of C could be relaxed, then d[vᵢ] ≤ d[vᵢ₋₁] + w(vᵢ₋₁, vᵢ) for every i; adding these k inequalities, the d-terms cancel around the cycle and leave 0 ≤ w(C), contradicting w(C) < 0. ∎ The output above shows both cases: the reachable cycle 1 → 2 → 1 is reported, and a negative cycle that s cannot reach is correctly ignored.

**The infinity trap.** Implementations store ∞ as the largest number of the type. Then ∞ + w is either a wrap-around or a value just below ∞, and both are wrong:

```text
$ java DemoL12 overflow
with the guard:    [0, 3, inf, inf]
without the guard: [0, 3, inf, -9223372036854775802]   (inf + 7 wraps around to -9223372036854775802; inf - 5 is below inf)
```

The graph has edges 0→1 (3), 2→1 (−5) and 2→3 (7), and vertex 2 is unreachable. Without the guard `if (d[u] == INF) continue;`, the edge 2 → 3 computes `Long.MAX_VALUE + 7`, which wraps around to a huge negative number, and vertex 3 receives a "distance" although nothing reaches it. Had vertex 1 been unreachable too, the edge 2 → 1 would have set it to `MAX_VALUE − 5`, a finite-looking distance. The repository's [Bellman–Ford code](../../../../03_Algorithms/05d_Graphs_Advanced_Algos/02_bellman_ford_algorithm_negative_weights.md) contains the guard (`dist[u] != Integer.MAX_VALUE`); keep it.

Bellman–Ford is also the first example of **dynamic programming** in this course: the table "best length using at most k edges" is filled for k = 1, 2, …, each value from the previous column. L13 makes that method explicit.

🔬 **Section Challenge — Negative weights**

**Challenge 4 (Counterexample):** Edges 0→3 (1), 0→1 (−1), 1→2 (−1), 2→3 (2). Find the shortest path from 0 to 3. Then add 1 to every weight so that all are non-negative and find the shortest path again.

<details><summary>Answer</summary>

Originally: the direct edge costs 1, the path 0 → 1 → 2 → 3 costs −1 − 1 + 2 = **0**, so the three-edge path is shortest (Bellman–Ford gives d[3] = 0). After adding 1: the direct edge costs 2, the path costs 0 + 0 + 3 = 3, so now the **direct edge** is shortest (Dijkstra gives d[3] = 2; both runs are in `java DemoL12 challenges`). The three-edge path received the constant three times, the direct edge once. Shifting weights changes the answer.

</details>

**Challenge 5 (Count):** Bellman–Ford with early stopping runs on the path 0 → 1 → 2 → 3 → 4 (every weight 1). How many rounds does it use if the edges are listed in path order, and how many if they are listed in reverse order? Explain.

<details><summary>Answer</summary>

In path order, round 1 relaxes 0→1, then 1→2 using the fresh d[1], and so on: all distances are final after one round, and round 2 changes nothing: **2 rounds**. In reverse order, round 1 relaxes 3→4, 2→3, 1→2 while their sources are still ∞, and only 0→1 succeeds; each round extends the known prefix by one edge, so rounds 1 to 4 each change something and the loop ends at its limit n − 1 = **4 rounds** (`java DemoL12 challenges` prints `path order 2, reverse order 4`). The worst case n − 1 is real, and the order of the edge list decides how close a run gets to it.

</details>

## 5. Minimum spanning trees

**The problem.** An undirected connected graph with weighted edges: sites and the cost of laying a cable between them, or points and their distances. Choose a set of edges that connects all vertices at minimum total weight. With non-negative weights some cheapest such set contains no cycle (removing a cycle edge keeps everything connected and does not increase the cost), so it is a tree with n − 1 edges: a **minimum spanning tree** (MST).

**The cut property.** Split the vertices into two non-empty groups S and V \ S (a **cut**). *A lightest edge crossing the cut belongs to some MST.*

*Proof (exchange).* Let e = {u, v} be a lightest crossing edge and T an MST that does not contain e. Adding e to T closes a cycle, and since u and v lie on different sides of the cut, the cycle crosses it at least once more, at some edge f of T. Remove f: T − f + e is again a spanning tree, and its weight is w(T) − w(f) + w(e) ≤ w(T), because e is lightest among crossing edges. So it is an MST that contains e. ∎ (If all weights are distinct, the inequality is strict whenever e ≠ f, which shows the MST is unique; see Sheet 6.) The repository explains the same argument in [the cut property section](../../../../03_Algorithms/05d_Graphs_Advanced_Algos/02_bellman_ford_algorithm_negative_weights.md#the-cut-property--the-entire-reason-mst-greedy-is-safe).

Both classic algorithms apply the cut property again and again; they differ in *which* cut they use:

- **Prim** grows one tree from a start vertex. The cut is {tree} versus {rest}; add the lightest edge leaving the tree. With a binary heap of candidate edges (lazily, as in Dijkstra): O(m log n).
- **Kruskal** looks at all edges in increasing weight order and adds an edge if it joins two different components of the edges chosen so far. The cut is {the component of one endpoint} versus {the rest}: since all lighter edges were already considered, the edge is the lightest one crossing that cut. Cost: sorting O(m log m), plus one "same component?" test per edge — section 6 makes that test nearly free.

On a six-vertex example with edges 0–1 (4), 0–2 (3), 1–2 (1), 1–3 (2), 2–3 (4), 3–4 (2), 4–5 (6), 3–5 (7):

```text
$ java DemoL12 mst
Kruskal adds, in order: 1-2(1) 1-3(2) 3-4(2) 0-2(3) 4-5(6)   total 14
Prim from 0 adds:       0-2(3) 2-1(1) 1-3(2) 3-4(2) 4-5(6)   total 14
```

```mermaid
flowchart LR
    v0((0)) ===|"3"| v2((2))
    v0 -.-|"4"| v1((1))
    v1 ===|"1"| v2
    v1 ===|"2"| v3((3))
    v2 -.-|"4"| v3
    v3 ===|"2"| v4((4))
    v4 ===|"6"| v5((5))
    v3 -.-|"7"| v5
```

**How to read this diagram.** Thick lines are the five MST edges, dotted lines the three edges left out. Kruskal takes the edges by weight: 1–2 (1), then the two edges of weight 2, then 0–2 (3); at 0–1 (4) and 2–3 (4) both ends are already connected, so they are skipped; 4–5 (6) connects the last vertex, and 3–5 (7) is skipped. Prim grows from 0 and takes the same five edges in a different order, always the lightest edge leaving its current tree. The thing to notice is that each skipped edge is the heaviest edge on a cycle it would close: 0–1 closes 0–1–2, 2–3 closes 1–2–3, and 3–5 closes 3–4–5. Both algorithms reach the same tree here because no two edges that compete for the same place have equal weight; with ties, they may return different trees of the same total weight.

## 6. Union–find: "are these two already connected?"

Kruskal needs a structure for a partition of {0, …, n − 1} into sets with two operations: **find(x)**, the name of x's set, and **union(a, b)**, merge the sets of a and b. Kruskal calls find twice per edge and union n − 1 times.

**The forest representation.** Each set is a tree of parent pointers; the root names the set. find(x) follows parent pointers to the root; union(a, b) makes one root the child of the other. The cost of find is the depth of x, so everything depends on keeping the trees flat.

**Naive linking fails.** Always hang a's root under b's root, and the sequence union(0, 1), union(0, 2), …, union(0, n − 1) builds a chain. Two repairs exist, and they do different things:

- **Union by rank.** Keep for each root a **rank** (an upper bound on its height) and hang the root of smaller rank under the other; on equal ranks, pick either and increase its rank by one.
- **Path compression.** After find(x) has located the root, point every vertex on the path directly at the root.

The four combinations on three operation sequences, n = 65,536, counting parent-pointer steps:

```text
$ java DemoL12 uf
sequence A: union(0,k) for k = 1..n-1, then find(v) for every v
  naive linking            height after unions  65535   total pointer steps  4,294,836,225   worst single find  65,535
  union by rank only       height after unions      1   total pointer steps         65,535   worst single find       1
  path compression only    height after unions  65534   total pointer steps        262,136   worst single find  65,534
  rank + path compression  height after unions      1   total pointer steps         65,535   worst single find       1
sequence B: union(k,k+1) for k = 0..n-2, then find(v) for every v
  naive linking            height after unions  65535   total pointer steps  2,147,450,880   worst single find  65,535
  union by rank only       height after unions      1   total pointer steps        131,069   worst single find       1
  path compression only    height after unions  65535   total pointer steps        131,069   worst single find  65,535
  rank + path compression  height after unions      1   total pointer steps        131,069   worst single find       1
sequence C: 2n random operations, half unions, half finds (seed 5)
  naive linking            height after unions   6619   total pointer steps    144,020,813   worst single find   6,587
  union by rank only       height after unions      7   total pointer steps        187,977   worst single find       7
  path compression only    height after unions     10   total pointer steps        327,289   worst single find      15
  rank + path compression  height after unions      4   total pointer steps        127,195   worst single find       5
n = 65,536, so log2 n = 16
```

Read the table by row:

- **Naive linking** builds trees of height 65,535 and costs billions of steps: Θ(n²).
- **Path compression alone** has a small *total* (262,136 steps for sequence A) but leaves a chain of height 65,534 after the unions, so one single find costs 65,534 steps before it flattens everything. Its guarantee is **amortised**: cheap on average over a sequence, not per operation.
- **Union by rank alone** keeps every tree flat at all times; its worst single find was 7 on the random sequence, and it can never exceed log₂ n = 16.
- **Both together** had the smallest total on the random sequence: 127,195 steps for 131,072 operations, fewer than one step per operation.

**Theorem (rank bound).** With union by rank, a root of rank r has at least 2^r elements in its tree; hence every rank, and every tree height, is at most log₂ n.

*Proof by induction on r.* A rank-0 root has itself. A root reaches rank r + 1 only when two roots of rank r are linked, so its tree then holds at least 2^r + 2^r = 2^(r+1) elements; linking a smaller-rank tree under it adds elements without changing its rank. Since a tree has at most n elements, 2^r ≤ n. Without compression the rank equals the height; path compression only shortens paths, so heights stay at most the rank. ∎

So union by rank alone makes every find O(log n) in the worst case. With path compression as well, Tarjan proved in 1975 that a sequence of m operations costs O(m · α(n)), where α is an inverse of the Ackermann function. It grows so slowly that it is at most 4 for any input that fits in any computer. That theorem is stated here, not proved; the measured 127,195 steps for 131,072 operations are consistent with it. The repository has [a complete implementation](../../../../03_Algorithms/14_Union_Find_DSU_Complete/02_optimized_implementation.md#complete-implementation-copy-paste-ready) with both techniques; its recursive `find` is safe precisely because union by rank keeps the recursion depth at most log₂ n.

```mermaid
flowchart TB
    subgraph BEFORE["before find(x)"]
        r1(("root")) --> a1((a))
        a1 --> b1((b))
        b1 --> x1((x))
    end
    subgraph AFTER["after find(x) with path compression"]
        r2(("root")) --> a2((a))
        r2 --> b2((b))
        r2 --> x2((x))
    end
```

**How to read this diagram.** The arrows point from parent to child (the pointers in memory go the other way, from child to parent). On the left, find(x) walks x → b → a → root: three steps. On the right, the same find has re-pointed every vertex it passed directly at the root, so the next find of x or b costs one step. The thing to notice is that compression does its work as a side effect of a find that was already paying for the long walk; it never makes a single operation cheaper than the walk itself, which is why its guarantee is amortised.

**Kruskal's total cost** is therefore O(m log m) for sorting plus O(m α(n)) for the union–find work: sorting dominates.

🔬 **Section Challenge — Spanning trees and union–find**

**Challenge 6 (Prove):** Show that if all edge weights are distinct, the MST is unique.

<details><summary>Answer</summary>

Suppose T and T' are different MSTs, and let e be the lightest edge that is in one of them but not the other, say e ∈ T, e ∉ T'. Adding e to T' closes a cycle; that cycle contains an edge f ∉ T (otherwise T would contain the whole cycle). f is in T' but not in T, so by the choice of e, w(f) > w(e) (weights are distinct). Then T' + e − f is a spanning tree lighter than T', contradicting that T' is minimum. ∎

</details>

**Challenge 7 (Explain):** Sequence A with path compression alone has a total of 262,136 steps but a single find of 65,534 steps. Sequence C with union by rank alone has a worst find of 7. A web server answers one request per find and must respond within a fixed time. Which guarantee matters, and which variant do you choose?

<details><summary>Answer</summary>

A per-request deadline needs a **worst-case** bound on a single operation, not a good average over a long sequence. Path compression alone can make one request walk 65,534 pointers. Union by rank bounds every find by log₂ n (16 here) regardless of the sequence, and adding compression keeps that bound while lowering the total. Choose union by rank, with or without compression; never compression alone.

</details>

**Challenge 8 (Count):** Kruskal runs on a graph with n = 10⁶ vertices and m = 5 × 10⁶ edges using union by rank and path compression. Estimate the comparisons for sorting (about m log₂ m) and the union–find steps (a small constant per find, two finds per edge). Which part dominates?

<details><summary>Answer</summary>

Sorting: m log₂ m ≈ 5 × 10⁶ × 22.3 ≈ 1.1 × 10⁸ comparisons. Union–find: 2m = 10⁷ finds at a small constant each (measured: under one step per operation on random input), about 10⁷ steps. **Sorting dominates by an order of magnitude.** That is why Kruskal is described as O(m log m) and why, when edges arrive already sorted, it is nearly linear.

</details>

## 7. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Distances too large on graphs with refunds or gains | Dijkstra on negative weights | Check min weight before running; compare with Bellman–Ford on small cases | Bellman–Ford, or remove negative weights by a valid reweighting (not by adding a constant) |
| A vertex nobody can reach gets a huge negative or near-∞ distance | ∞ + w overflow in relaxation | Look for distances near `Long.MIN_VALUE` / `MAX_VALUE` | Skip edges out of vertices with d = ∞ |
| "Negative cycle" reported although the source cannot reach one | Cycle check without the ∞ guard, or run on all vertices | Check whether the cycle's vertices have finite d | Guard the final pass exactly like the rounds |
| Dijkstra correct but slow on dense updates | Stale heap entries not skipped, lists rescanned | Count edge scans against m | `if (key > d[v]) continue;` before scanning |
| Dijkstra wrong on a correct graph | Vertex marked settled when *pushed*, not when *popped* | Trace a vertex whose estimate improves twice | Settle on pop only |
| Comparator throws or orders wrongly with large weights | `(a, b) -> a[1] - b[1]` overflows for big values | Test weights near `Integer.MAX_VALUE` | `Integer.compare` / `Long.compare` |
| A test of the MST fails although the weight is right | Several MSTs exist when weights tie | Compare total weight and spanning-ness, not edge lists | Assert weight, n − 1 edges, no cycle |
| One request in a thousand is very slow | Union–find with path compression but without union by rank | Record the longest find | Add union by rank (or size) |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "The path with the fewest edges is the cheapest." | With weights the two differ: 0 → 1 costs 4, the two-edge route costs 3 (section 1). |
| "Without a negative cycle, Dijkstra is safe." | The graph in section 3 has no cycle at all, and Dijkstra is still wrong on it. |
| "A stale heap entry makes Dijkstra return wrong distances." | With non-negative weights its rescan finds nothing to improve: only the cost rises, and the `done` test saves that cost (section 2). |
| "Prim and Kruskal always return the same tree." | Only the total weight is guaranteed to be the same; with ties the trees can differ (section 5). |
| "Rank is the height of the tree." | Rank is an upper bound; path compression can make the tree lower than its rank (section 6). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Distance δ(s, v)** | the smallest total weight of any path from s to v |
| **Shortest-path tree** | each vertex's last edge on a shortest path, together |
| **Settled** | a vertex whose estimate Dijkstra treats as final |
| **Stale entry** | a heap entry whose key is larger than the vertex's current estimate |
| **Cut** | a split of the vertices into two non-empty groups |
| **Minimum spanning tree** | n − 1 edges connecting all vertices at the least total weight |

## 8. The lecture on one page

- Shortest-path algorithms keep upper bounds d[v] and **relax** edges; they differ only in the order. Subpaths of shortest paths are shortest, so the last edges form a tree.
- **Dijkstra** settles the unsettled vertex with the smallest estimate, using a priority queue; its proof needs non-negative weights, and one negative edge can break it; O((n + m) log n). With `java.util.PriorityQueue`, insert duplicates and **skip stale entries**: measured 495,940 edge scans with the check, 717,574 without.
- One **negative edge** can make Dijkstra settle a vertex too early (measured: [0, 2, 5, 3] instead of [0, 1, 5, 2]). **Bellman–Ford** relaxes all edges for n − 1 rounds, O(nm), and an extra pass that still relaxes proves a reachable **negative cycle**. Guard against ∞ + w.
- The **cut property** says a lightest crossing edge is safe; **Prim** (grow one tree) and **Kruskal** (edges by weight, skip cycles) are two ways of applying it. Both found weight 14 on the example.
- **Union–find**: union by rank bounds every find by log₂ n (rank r ⇒ ≥ 2^r elements); path compression lowers the amortised cost; together they are nearly constant per operation. Compression alone left a single find of 65,534 steps.

## Self-test

Close the lecture. Do each task on paper, then open the answers. If one goes wrong, go back to the section in brackets.

1. An edge u → v has weight 3 and d[u] = 5. What does relax(u, v) do when d[v] is 9, 8 or ∞? (1)
2. Bellman–Ford starts at 0 on 0→1 (2), 1→2 (−3), 2→1 (2). Then the weight of 2→1 becomes 3. Does the extra pass still relax an edge in each case? (4)
3. Kruskal runs on edges a–b (5), b–c (1), c–d (2), a–d (3), a–c (4). Which edges does it add, and which cut makes the third one safe? (5)
4. Six elements, union by rank: union(0,1), union(2,3), union(0,2), union(4,5), union(0,4). What are the rank and the height of the final root? (6)

<details><summary>Answers with reasons</summary>

1. 5 + 3 = 8. For d[v] = 9 the estimate drops to 8. For 8 nothing changes, since 8 < 8 is false. For ∞ it becomes 8 (the guard on d[u] = ∞ matters only when u itself is unreached).
2. With 2→1 (2) the cycle 1 → 2 → 1 weighs −1: after two rounds d = [0, 0, −2] and the extra pass still relaxes, so a negative cycle is reachable. With 2→1 (3) the cycle weighs 0, d = [0, 2, −1] and the extra pass relaxes nothing.
3. Sorted: b–c (1), c–d (2), a–d (3) are added; a–c (4) and a–b (5) would close cycles. For a–d the cut is {a} against {b, c, d}: the crossing edges weigh 3, 4 and 5, and 3 is the lightest. Total 6.
4. Two rank-1 trees of 2 are linked into rank 2 (4 elements). The rank-1 tree {4, 5} goes under it and the rank stays 2. Rank 2 and height 2, and 6 ≥ 2² as the rank bound requires.

</details>

If all four are right, do [Lab 7](../labs/LAB7_Shortest_Paths_And_Spanning_Trees.md).

**Next:** L13 names the two design methods behind this lecture: Kruskal and Prim are **greedy** algorithms with an exchange-argument proof, and Bellman–Ford is **dynamic programming** over the number of edges.

## Reading

- algs4 §4.4 *Shortest Paths* (read before Lab 7, Part A) and §4.3 *Minimum Spanning Trees* (before Part B).
- algs4 §1.5 *Case Study: Union-Find* (before Part B).
- Erickson Ch 8 *Shortest Paths* and Ch 7 *Minimum Spanning Trees* (before Sheet 6).
- Repository material used above: [Dijkstra correctness](../../../../03_Algorithms/05c_Graphs_Fundamentals.md#dijkstra-correctness-greedy--induction), [Bellman–Ford code](../../../../03_Algorithms/05d_Graphs_Advanced_Algos/02_bellman_ford_algorithm_negative_weights.md), [the cut property](../../../../03_Algorithms/05d_Graphs_Advanced_Algos/02_bellman_ford_algorithm_negative_weights.md#the-cut-property--the-entire-reason-mst-greedy-is-safe), [union–find implementation](../../../../03_Algorithms/14_Union_Find_DSU_Complete/02_optimized_implementation.md#complete-implementation-copy-paste-ready). Practice after Sheet 6: [graph problems](../../../../05_Problem_Solving/10_Graphs.md).

Section and chapter titles were checked against each book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the books'.
