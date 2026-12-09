> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 12 · Lecture: [L12 Graphs II](../lectures/L12_Shortest_Paths_And_Minimum_Spanning_Trees.md) · Lab: [Lab 7](../labs/LAB7_Shortest_Paths_And_Spanning_Trees.md)

# Exercise Sheet 6 — Shortest Paths and Minimum Spanning Trees

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md): outcome 8 is computing shortest paths and minimum spanning trees and saying when each is correct and how fast, outcome 7 is graph traversal, outcome 1 is analysis) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Every computed answer is reproduced by [`../labs/lab7/Sheet6Check.java`](../labs/lab7/Sheet6Check.java) (`javac Sheet6Check.java && java Sheet6Check`). Heap entries are written (key, vertex); ties in the heap are broken by vertex name.

---

### Exercise 1 ★ — Dijkstra with a heap of duplicates (outcome 8; L12 §2)

A directed graph has vertices s, a, b, c, d, e and edges s→a (6), s→b (2), b→a (3), b→c (7), a→c (1), a→d (5), c→d (1), c→e (6), d→e (2). Run Dijkstra from s with lazy deletion. After each settled vertex, write down the heap. Mark every stale entry when it is popped. Give the final distances and the number of stale pops.

<details><summary>Solution</summary>

| Step | Heap after the step |
| --- | --- |
| settle s at 0 | (2,b) (6,a) |
| settle b at 2 | (5,a) (6,a) (9,c) |
| settle a at 5 | (6,a) (6,c) (9,c) (10,d) |
| pop (6,a): stale | — |
| settle c at 6 | (7,d) (9,c) (10,d) (12,e) |
| settle d at 7 | (9,c) (9,e) (10,d) (12,e) |
| pop (9,c): stale | — |
| settle e at 9 | (10,d) (12,e) |
| pop (10,d), pop (12,e): stale | empty |

**Distances: s 0, a 5, b 2, c 6, d 7, e 9. Four stale pops.** Each stale entry is a superseded estimate: a was first 6 (from s), then 5 (via b); c went 9 → 6; d went 10 → 7; e went 12 → 9. Each was discarded without reading its vertex's edges.

</details>

**Grading.** Full: all heap states, the four stale pops identified, correct distances. Partial: correct distances with a trace that updates keys in place (a decrease-key heap) — acceptable only if stated. None: settling vertices in BFS order.

---

### Exercise 2 ★ — Bellman–Ford round by round (outcome 8; L12 §4)

Vertices 0 … 4, source 0, edges in this order: 3→4 (2), 2→3 (−3), 1→2 (4), 0→1 (3), 0→2 (8), 1→3 (6). Run Bellman–Ford with early stopping; give d after every round. Why does it need so many rounds, and in which order should the edges have been listed to finish in one?

<details><summary>Solution</summary>

| After round | d[0..4] |
| --- | --- |
| 1 | [0, 3, 8, 9, ∞] |
| 2 | [0, 3, 7, 5, 11] |
| 3 | [0, 3, 7, 4, 7] |
| 4 | [0, 3, 7, 4, 6] |
| 5 | [0, 3, 7, 4, 6] (no change: stop) |

The shortest path to 4 is 0 → 1 → 2 → 3 → 4 (3 + 4 − 3 + 2 = 6), with four edges, and the list puts them in *reverse* order, so each round extends it by only one edge. Listed in path order (0→1, 1→2, 2→3, 3→4, then the rest), round 1 finds every distance and round 2 confirms. Rounds 4 and 5 here are n − 1 and n: no negative cycle exists because round 5 changes nothing.

</details>

**Grading.** Full: all five rows and both explanations. Partial: final distances right, one intermediate row wrong. None: applying Dijkstra (the negative edge 2→3 makes that invalid).

---

### Exercise 3 ★ — The smallest failure (outcome 8; L12 §3)

Construct a graph with three vertices and one negative edge on which Dijkstra (settling each vertex once) returns a wrong distance. Give both its answer and the true distances, and say which step of the correctness proof fails.

<details><summary>Solution</summary>

Vertices s, a, b; edges s→a (1), s→b (2), b→a (−2). Dijkstra settles s, then a at 1 (smallest key), then b at 2; the edge b→a would give 0 but a is settled. **Dijkstra: [0, 1, 2]; true: [0, 0, 2]** (Bellman–Ford). The proof argues that the unsettled vertex y on a shortest path to u satisfies δ(s, y) ≤ δ(s, u) because the rest of the path is non-negative. Here u = a, y = b: δ(s, b) = 2 > δ(s, a) = 0, so the step "the rest of the path cannot decrease the length" is exactly what breaks.

</details>

**Grading.** Full: a valid graph, both answers, and the failing proof step. Partial: valid graph without the proof step. None: a graph with a negative *cycle* (then no correct answer exists at all, which is a different failure).

---

### Exercise 4 ★★ — Finding the cycle, not only detecting it (outcome 8; L12 §4)

Extend Bellman–Ford so that, when a negative cycle is reachable, it **returns the vertices of one such cycle**, in O(nm) total. Prove that your method returns a cycle and that it is negative.

<details><summary>Solution</summary>

Keep a predecessor pred[v] = u whenever relaxation sets d[v] = d[u] + w(u, v). If round n still relaxes some edge into a vertex x, walk x ← pred[x] n times; this lands on a vertex y that lies on a cycle of the predecessor graph (n steps among n vertices must repeat, and once on a cycle you stay on it). Then follow pred from y until y repeats, collecting the cycle.

*Why the predecessor graph has a cycle and it is negative.* Whenever pred[v] = u, the invariant d[v] ≥ d[u] + w(u, v) holds (d[u] may have dropped after the assignment, which only strengthens it). For a cycle v₀ → v₁ → … → v_k = v₀ in the predecessor graph, consider the moment its last pred pointer was set, say on edge (v_{k−1}, v_k): just before, d[v_k] > d[v_{k−1}] + w(v_{k−1}, v_k), and the other edges satisfy ≥. Summing around the cycle, the d terms cancel and leave 0 > w(C). So every predecessor cycle is negative, and the walk from x finds one. The extra work is O(n), so the total remains O(nm).

</details>

**Grading.** Full: predecessors, the n-step walk with its justification, and the sum argument for negativity. Partial: correct method, argument that the cycle is negative missing. None: "report the vertex x that changed in round n" — x need not lie on the cycle, only downstream of it.

---

### Exercise 5 ★★ — Kruskal, Prim, and ties (outcome 8; L12 §5)

Undirected graph on vertices 0 … 4 with edges 0–1 (2), 0–2 (3), 1–2 (2), 1–3 (4), 2–3 (4), 2–4 (5), 3–4 (1). (a) Run Kruskal; when weights tie, take the edges in the order listed. Show every skipped edge. (b) How many different minimum spanning trees does the graph have? (c) Which edge, with its weight changed by 1, would make the MST unique?

<details><summary>Solution</summary>

(a) Sorted: 3–4 (1), 0–1 (2), 1–2 (2), 0–2 (3), 1–3 (4), 2–3 (4), 2–4 (5). Kruskal takes **3–4, 0–1, 1–2**, skips **0–2** (0 and 2 already joined through 1), takes **1–3**, skips **2–3** and **2–4**. Total **9**.

(b) **Two** MSTs of weight 9: {0–1, 1–2, 1–3, 3–4} and {0–1, 1–2, 2–3, 3–4}. The checker found them by trying all C(7, 4) = 35 four-edge subsets. They differ only in which weight-4 edge joins {0, 1, 2} to {3, 4}: both are lightest across that cut.

(c) Change 1–3 to 5 (or 2–3 to 3): then only one edge is lightest across the cut {0, 1, 2} | {3, 4}, and every other choice was already forced. With all weights distinct the MST is unique (L12 Challenge 6); here breaking the one relevant tie suffices.

</details>

**Grading.** Full: the edge sequence with skips, the two trees, a correct tie-break. Partial: (a) right, (b) answered "one". None: a spanning tree that is not minimum.

---

### Exercise 6 ★★ — The cycle property (outcome 8; L12 §5)

Prove: if an edge e is the **unique heaviest** edge on some cycle of a connected graph, then e is in **no** minimum spanning tree. Then explain how this justifies every edge Kruskal skips.

<details><summary>Solution</summary>

Suppose an MST T contains e = {u, v}. Removing e splits T into two parts, with u and v on different sides. The cycle containing e leaves u's side and returns to v's side along the rest of the cycle, so some other cycle edge f crosses between the two parts. T − e + f is a spanning tree, and w(f) < w(e) because e is the unique heaviest edge on the cycle, so it is lighter than T: a contradiction. ∎

Kruskal skips an edge when its endpoints are already connected by chosen edges, all of which are no heavier (they were taken earlier in sorted order). So the skipped edge is a heaviest edge on the cycle it would close; with distinct weights it is the unique heaviest, and the property says it belongs to no MST. With ties, it is "a" heaviest edge, and skipping it still leaves some MST (the exchange gives an MST of equal weight).

</details>

**Grading.** Full: the exchange with the crossing edge f, and the link to Kruskal's skip rule. Partial: the proof without the Kruskal link, or the link with a hand-waved proof. None: confusing the cycle property with the cut property ("the heaviest edge crossing a cut is never in the MST").

---

### Exercise 7 ★ — Union–find by hand (outcome 8; L12 §6)

Elements 0 … 7, all roots, ranks 0. Perform union(0,1), union(2,3), union(0,2), union(4,5), union(6,7), union(4,6), union(0,4) with **union by rank**; on equal ranks, the root of the *first* argument becomes the parent and its rank grows. Give the parent and rank arrays. Then perform find(7) with **path compression** and give the parent array afterwards.

<details><summary>Solution</summary>

After the unions: **parent = [0, 0, 0, 2, 0, 4, 4, 6], rank = [3, 0, 1, 0, 2, 0, 1, 0]**. Step by step: union(0,1) → 1 under 0 (rank 0 → 1); union(2,3) → 3 under 2 (rank 2 = 1); union(0,2) → equal ranks 1, 2 under 0 (rank 0 = 2); union(4,5), union(6,7), union(4,6) build the same shape on 4 … 7 (rank 4 = 2); union(0,4) → equal ranks 2, 4 under 0 (rank 0 = 3). Rank 3 at the root of 8 = 2³ elements, as the rank bound allows at most.

find(7) walks **7 → 6 → 4 → 0** (three steps, the maximum height log₂ 8 = 3) and re-points 7 and 6 at 0: **parent = [0, 0, 0, 2, 0, 4, 0, 0]**. 4 already pointed at 0.

</details>

**Grading.** Full: both arrays, the path and the compressed array. Partial: one link reversed but consistent afterwards. None: compressing the whole forest instead of the find path.

---

### Exercise 8 ★★★ — Bottleneck paths (outcome 8; L12 §5)

In an undirected graph, the **bottleneck** of a path is its heaviest edge. Prove that for any two vertices u and v, the path between them **in a minimum spanning tree** has the smallest possible bottleneck among all u–v paths. Check it on vertices 0 … 4 with edges 0–1 (4), 0–2 (9), 1–2 (7), 1–3 (8), 2–3 (3), 2–4 (6), 3–4 (5), for u = 0, v = 4.

<details><summary>Solution</summary>

*Proof.* Let P be the u–v path in the MST T, and let e be its heaviest edge. Removing e splits T into two components, one containing u and one containing v. Any u–v path Q in the graph crosses this cut at some edge f. By the cut property's exchange argument, e is a lightest edge across this cut: if w(f) < w(e), then T − e + f would be a lighter spanning tree. So w(f) ≥ w(e), hence the bottleneck of Q is at least w(e), the bottleneck of P. ∎

*Check.* Kruskal gives the MST {2–3 (3), 0–1 (4), 3–4 (5), 1–2 (7)}. Its 0–4 path is 0–1–2–3–4 with bottleneck **7**. Enumerating all **7 simple paths** from 0 to 4 confirms that 7 is the smallest maximum edge, attained by 0–1–2–3–4. Note that the bottleneck path need not be a shortest path: 0–2–4 has length 15 against 19 but bottleneck 9.

</details>

**Grading.** Full: the cut argument applied to the heaviest edge of the tree path, and the numeric check. Partial: the check by enumeration with an incomplete proof. None: "the MST minimises total weight, so it minimises every path" (false: MST paths are not shortest paths).

---

### Exercise 9 ★★★ — Shortest paths in a DAG with negative weights (outcomes 7 and 8; L11 §5, L12 §1)

A DAG has vertices s, a, b, c, d, t (a topological order as listed) and edges s→a (5), s→b (3), a→b (2), a→c (6), b→c (7), b→d (4), b→t (2), c→d (−1), c→t (1), d→t (−2). (a) Relax the outgoing edges of each vertex once, in topological order, and give the distances from s. (b) Prove that one pass suffices for every DAG, negative weights included, and give the running time. (c) Why does this not contradict L12's warning about negative weights?

<details><summary>Solution</summary>

(a) **d = s 0, a 5, b 3, c 10, d 7, t 5** (Bellman–Ford gives the same). For example, t: min(b + 2 = 5, c + 1 = 11, d − 2 = 5) = 5.

(b) Induction along the topological order: when vertex v is processed, every edge into v comes from a vertex earlier in the order, which was already processed with its final distance, so every possible last edge u → v of a shortest path has been relaxed with the correct d[u]. Hence d[v] = δ(s, v) when v's own edges are relaxed. Total: topological sort O(n + m) plus one relaxation per edge: **O(n + m)**.

(c) The problem with negative weights is the *order*: Dijkstra decides the order by distance, which negative edges can invalidate. In a DAG the order is fixed by the structure (no cycles, so no vertex can be improved after all its predecessors are done), and negative cycles cannot exist. This is the basis of critical-path scheduling, where "longest path" is "shortest path with negated weights".

</details>

**Grading.** Full: all six distances, the induction along the order, O(n + m), and (c). Partial: distances right, proof missing the "all predecessors are earlier" step. None: running Dijkstra and reporting its answer.

---

### Exercise 10 ★★★ — Arbitrage as a negative cycle (outcome 8; L12 §3–4)

Four currencies with the following *illustrative* exchange rates (row → column, 1 unit of the row currency buys this much of the column currency; these are invented numbers, not market data):

| | USD | EUR | GBP | JPY |
| --- | --- | --- | --- | --- |
| USD | 1 | 0.90 | 0.80 | 150 |
| EUR | 1.12 | 1 | 0.88 | 166 |
| GBP | 1.25 | 1.13 | 1 | 190 |
| JPY | 0.0066 | 0.0060 | 0.0052 | 1 |

(a) Show that a cycle of exchanges multiplying money by more than 1 is exactly a negative cycle when each edge gets weight −ln(rate). (b) Find the best cycle of at most three exchanges and its gain. (c) How would you detect such a cycle among 150 currencies, and how long does it take?

<details><summary>Solution</summary>

(a) A cycle multiplies money by r₁·r₂·…·r_k. This exceeds 1 exactly when ln(r₁) + … + ln(r_k) > 0, that is when (−ln r₁) + … + (−ln r_k) < 0: a negative cycle under weights −ln(rate).

(b) **USD → GBP → EUR → USD multiplies by 0.80 × 1.13 × 1.12 = 1.0125**, a 1.25% gain. USD → EUR → USD also gains (0.90 × 1.12 = 1.0080); EUR → GBP → USD → EUR loses (0.9900), and USD → JPY → USD loses (0.9900). Bellman–Ford on the −ln weights from USD reports a negative cycle. All values are from the checker.

(c) Run Bellman–Ford (with Exercise 4's cycle extraction) on the complete graph: n = 150, m = n(n − 1) = 22,350 edges, O(nm) ≈ 3.4 × 10⁶ relaxations per check. Two practical cautions: floating-point rounding can create or hide cycles whose gain is within rounding error, so compare against a tolerance; and real rates include fees and bid/ask spreads, which this model leaves out.

</details>

**Grading.** Full: the logarithm argument, the best cycle with its product, the algorithm with its cost and the rounding caution. Partial: (b) found by enumeration without (a). None: running Dijkstra on −ln weights (they are negative).
