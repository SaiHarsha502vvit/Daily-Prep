# Chapter 11 — Graph Theory Foundations

> [< Previous: 10 Recurrence Relations](10_Recurrence_Relations.md) | [Course Index](README.md) | [Next → 12 Boolean Algebra & Circuits](12_Boolean_Algebra_Circuits.md)

---

| | |
| --- | --- |
| **Why this matters** | Routes, dependencies, friendships and web links are all dots with lines between them. Whoever proves something about graphs has proved it for all of them. |
| **What you can do afterwards** | (1) model a situation as a graph and say what an edge means; (2) prove the handshaking lemma, the edge count of trees, and the bipartite, Euler and DAG theorems; (3) decide whether a build order exists, and find one; (4) prove that K₅ and K₃,₃ are not planar; (5) find a chromatic number with both halves of the argument |
| **You need** | [Chapter 03](03_Proof_Techniques.md): contradiction. [Chapter 04](04_Induction_Variants.md): induction. [Chapter 06](06_Relations_Properties.md): relations. [Chapter 09](09_Pigeonhole_Principle.md): pigeonhole. |
| **Time and route** | Four weeks in the plan: about 6 hours reading, 10 hours practice. Week 11 definitions and degree, week 12 connectivity and trees, week 13 bipartite graphs, Euler and Hamilton, week 14 planarity and colouring. |
| **Verified on** | Theorems checked on all graphs with up to 5 vertices with Python 3.13; the proofs are in the text. Graded practice: [Lab 5](labs/LAB5_Graphs_And_Boolean_Functions.md). |

## Before you start

- **Relation.** An arrow from u to v is a pair (u, v) ([Chapter 06](06_Relations_Properties.md)).
- **Extreme choice.** "Take a longest path" or "a shortest walk" is allowed because there are finitely many. Several proofs here start like that.
- **C(n, 2) = n(n−1)/2** is the number of pairs ([Chapter 08](08_Counting_Combinatorics.md)).

## The big picture

Keep only what is connected to what, and forget distances, names and shapes. Then ask: can I get from here to there? Can I use every line once? Can I list everything in a valid order? How many colours do I need? Each question has a property that decides it.

```mermaid
flowchart TD
    G["Situation as a graph"] -->|"how many ends?"| D["Degrees: handshaking lemma, Euler"]
    G -->|"can I get there?"| C["Connectivity, trees"]
    G -->|"in which order?"| T["DAG and topological order"]
    G -->|"who may share?"| K["Colouring, bipartite"]
    G -->|"can it be drawn flat?"| P["Planarity"]
```

**How to read this diagram.** Each arrow is a question you can ask about any graph, and the box is the tool that answers it. Start with degrees: they are quick to count and often rule something out.

---

## The Problem Graphs Solve

You're building a route planner. Cities are locations. Roads connect them. You need to:
- Find the shortest path from city A to city B.
- Check if a city is reachable at all (maybe roads were closed).
- Find out whether one-way streets can lead you around in a circle.
- Find the minimum set of roads that still keeps all cities connected.

Every one of these questions requires the same abstraction: **a graph**. Not the chart kind — the mathematical structure of **vertices connected by edges**.

Graphs model:
- **Cities + roads:** vertices = cities, edges = roads
- **Web pages + hyperlinks:** vertices = pages, directed edges = links
- **Packages + dependencies:** vertices = packages, directed edges = "A requires B"
- **People + friendships:** vertices = people, undirected edges = friendships
- **Git commits + parent pointers:** vertices = commits, directed edges = parent
- **State machine states + transitions:** vertices = states, directed edges = transitions

The same algorithm — BFS, DFS, Dijkstra, topological sort — works on ANY of these, because they're all graphs underneath.

---

## Definitions: Vertices and Edges

A **graph** G = (V, E) consists of:
- **V:** a set of **vertices** (also called nodes)
- **E:** a set of **edges** — connections between pairs of vertices

In this chapter graphs are finite and **simple** unless we say otherwise: no edge from a vertex to itself, and at most one edge between two vertices. (Where two parallel edges are allowed, we say *multigraph*. Königsberg's bridges need one.)

### Undirected Graph

Edges have no direction: {u, v} ∈ E means u connects to v AND v connects to u.

**Analogy:** Undirected = two-way street. If you can drive A→B, you can drive B→A.

```
V = {A, B, C, D}
E = {{A,B}, {B,C}, {C,D}, {A,D}}

A ── B
│   │
D ── C
```

### Directed Graph (Digraph)

Edges have direction: (u, v) ∈ E means there's a one-way connection u → v. (v, u) is a separate edge.

**Analogy:** Directed = one-way street. A Twitter "follows" is directed — you can follow someone who doesn't follow you back.

```
V = {A, B, C}
E = {(A,B), (B,C), (C,A)}   — a directed cycle

A → B → C → A
```

### Weighted Graph

Each edge has a numeric weight: w(u,v) = cost, distance, time, capacity.

Shortest-path algorithms (Dijkstra, Bellman-Ford) operate on weighted graphs.

---

## Degree: How Many Connections?

**In an undirected graph:**  
The **degree** of vertex v = number of edges incident to v.

**Handshaking Lemma:** The sum of all degrees = 2|E|.

**Proof by counting the same thing twice.** Count the pairs (v, e) where vertex v is an end of edge e. *Sorted by vertex:* vertex v is in deg(v) pairs, so there are Σ deg(v). *Sorted by edge:* every edge has two ends, so there are 2|E|. Both numbers count the same pairs, so they are equal. ∎

In the square A, B, C, D above: 2 + 2 + 2 + 2 = 8 = 2 · 4 edges.

**Corollary:** The number of odd-degree vertices is always even. *Proof:* the sum of all degrees is even. The even degrees add up to an even number, so the odd degrees do too. A sum of odd numbers is even only if there is an even number of them. ∎ So there is no party at which exactly 3 people shook an odd number of hands.

**In a directed graph:**
- **In-degree** of v: number of edges pointing INTO v
- **Out-degree** of v: number of edges pointing OUT OF v

A vertex with in-degree 0 is a **source** (no incoming edges — e.g., a root in a dependency tree).  
A vertex with out-degree 0 is a **sink** (no outgoing edges — e.g., a leaf).

**Sum of all in-degrees = Sum of all out-degrees = |E|** (each directed edge contributes 1 to one out-degree and 1 to one in-degree).

---

## Paths, Walks, and Cycles

| Term | Definition | Repeated elements? |
|------|------------|-------------------|
| **Walk** | A sequence of vertices v₀, v₁, ..., vₖ where each consecutive pair is connected by an edge | Vertices AND edges can repeat |
| **Trail** | A walk where no edge is repeated | Edges unique, vertices can repeat |
| **Path** | A walk where no vertex is repeated | Vertices (and edges) all unique |
| **Cycle** | A closed walk v₀, …, vₖ = v₀ with no other repeated vertex and no repeated edge (so k ≥ 3 in a simple undirected graph; k ≥ 2 in a directed one) | Only start = end |

**Why the distinction matters:**
- **Path:** used in shortest-path problems (revisiting a vertex would be inefficient).
- **Trail:** used in Eulerian path problems (traverse every EDGE exactly once — the Königsberg bridge problem).
- **Cycle:** fundamental for detecting loops (circular dependencies, deadlock detection).

```
Graph: A—B—C—D—A (a square)

Walk A→B→C→B→A: valid walk (vertex B repeated)
Trail A→B→C→D→A: valid trail (every edge used once, no edge repeated)
Path A→B→C→D: valid path (no vertex repeated)
Cycle A→B→C→D→A: valid cycle (closed, no intermediate repetition)
```

**What people mix up:** A→B→A is not a cycle in an undirected graph. It uses the edge {A, B} twice. If it counted as one, every graph with an edge would have a cycle, and there would be no trees.

**Length of a path/walk:** Number of edges traversed.

**A small fact we use all the time:** if there is a walk from u to v, there is a path from u to v. *Proof:* take a shortest walk from u to v. If it visited a vertex x twice, we could cut out the part between the two visits and get a shorter walk. So no vertex is repeated. ∎

---

## Connectivity

### Undirected Graphs

A graph is **connected** if there is a path between every pair of vertices.

A **connected component** is a maximal connected subgraph. An undirected graph with k connected components cannot have paths between components.

```
Disconnected graph:
  {A—B—C}  {D—E}   — two components

After adding edge C—D:
  {A—B—C—D—E}  — one component (now connected)
```

### Directed Graphs

**Weakly connected:** the underlying undirected graph (ignore directions) is connected.  
**Strongly connected:** there is a directed path from every vertex to every other vertex.

**Strongly connected component (SCC):** a maximal set of vertices where every vertex is reachable from every other via directed paths.

```
Directed graph:
  A → B → C
  ↑       ↓
  D ←─────┘

SCC 1: {A, B, C, D} — every vertex can reach every other ✓

Now add isolated vertex E (no edges):
SCC 1: {A, B, C, D}
SCC 2: {E}
```

**Kosaraju's and Tarjan's algorithms** find SCCs in O(V + E). Used in:
- Finding circular dependencies: an SCC with two or more vertices contains a directed cycle
- Identifying modules that depend on each other (should they be merged?)

---

## Special Graph Types

### Trees

A **tree** is a connected undirected graph with no cycles.

Equivalently: a connected graph on V vertices with exactly V-1 edges.

**Key property:** there is exactly ONE path between any two vertices.

**Why V − 1 edges? The proof.**

*Step 1: a tree with at least 2 vertices has a vertex of degree 1 (a leaf).* Take a longest path in the tree, and let v be its last vertex. v has a neighbour on the path: the vertex before it. Could v have another neighbour w? If w is on the path, the edge {v, w} closes a cycle, and trees have none. If w is not on the path, we could make the path longer. So v has degree 1. ∎

*Step 2: induction on V.* Base V = 1: one vertex, 0 edges. ✓ Step: let the claim hold for trees with k vertices, and take a tree with k + 1. Remove a leaf v and its one edge. What is left has no cycle (we only removed things) and is connected (a path between two other vertices never runs *through* v, because v has only one edge). So it is a tree with k vertices and has k − 1 edges. With the removed edge: k edges. ✓ ∎

**Why only ONE path?** If there were two different paths from u to v, follow them until they split for the first time, and then until they first meet again. These two pieces together are a cycle. Trees have none. ∎

**The other direction: connected and V − 1 edges ⇒ no cycle.** Suppose there were a cycle. Removing one edge of a cycle keeps the graph connected (go around the other way). Repeat until no cycle is left. Now it is a tree on V vertices with fewer than V − 1 edges, against step 2. ∎

**Why trees are everywhere:**
- File systems: directories form a tree (as long as you ignore links)
- Org charts: hierarchical management structure
- HTML DOM: nested elements form a tree
- Binary search trees, heaps, tries: all trees with extra structure

A **rooted tree** designates one vertex as the root; edges are implicitly directed away from the root.

A **spanning tree** of a connected graph G is a subgraph that includes all vertices and is a tree (minimum edges to keep connectivity).

### Complete Graph

K_n: every pair of vertices is connected by an edge.

|E| = C(n, 2) = n(n-1)/2.

K₅ (5 vertices): 10 edges. Every vertex connects to all 4 others.

### Bipartite Graph

Vertices can be split into two disjoint sets L and R such that all edges go between L and R (no edge within L or within R).

**Theorem:** A graph is bipartite iff it contains no odd-length cycle.

*⇒:* Walk around any cycle. Each step changes the side, L to R or R to L. After the whole round you are back on the side you started from, so the number of steps is even. ✓

*⇐:* Suppose there is no odd cycle. Handle each connected component separately. Choose a start vertex r and put a vertex into L if its distance from r is even, into R if it is odd. Suppose an edge {u, v} had both ends on the same side. The distances of two neighbours differ by at most 1, and here both are even or both are odd, so they are equal: d. Take a shortest path from r to u and one from r to v, and let x be the last vertex they have in common, at distance t from r. The two pieces from x to u and from x to v have d − t edges each and meet only in x. With the edge {u, v} they form a cycle of length 2(d − t) + 1. That is odd. Contradiction. ∎

The proof is also the algorithm: run BFS, colour by distance, and check every edge. If an edge has two ends of the same colour, you have found an odd cycle, which is a *proof* that the graph is not bipartite.

**Applications:** Matching problems (job candidates to positions), recommendation systems (users to items).

### DAG: Directed Acyclic Graph

A directed graph with no directed cycles.

**Applications:**
- Dependency graphs (here A→B means "A requires B"; no cycle means no circular dependency)
- Git commit history (commits point to parents, no way to be your own ancestor)
- Task scheduling (topological sort gives a valid execution order)
- Build systems (a target can only be built after what it needs)

A **topological order** is a list of all vertices in which every edge points from earlier to later.

**Theorem:** A finite directed graph has a topological order iff it is a DAG.

*⇒:* If there were a directed cycle v₁ → v₂ → … → v₁, then v₁ would have to come before v₂, v₂ before the next one, and the last one before v₁. So v₁ comes before itself. Impossible. ✓

*⇐:* First: a DAG with at least one vertex has a vertex without incoming edges. Start anywhere and walk backwards along incoming edges. If this never stopped, some vertex would come up twice, because there are finitely many (pigeonhole, Chapter 09), and the part in between would be a directed cycle. So it stops, at a vertex without incoming edges. Put this vertex first in the list, remove it, and repeat with the rest, which is a smaller DAG. (This is induction on the number of vertices.) ∎

**Watch the direction.** With edges "requires" (A→B means A requires B), a topological order lists A *before* B. To build, you need B first. So the build order is the **reverse** of a topological order of the "requires" graph, or a topological order of the graph with all arrows turned around.

---

## Graph Representations

### Adjacency Matrix

An n×n matrix where M[i][j] = 1 if edge (i,j) exists, 0 otherwise.

```
Graph: A—B—C, A—C

  A B C
A 0 1 1
B 1 0 1
C 1 1 0

Space: O(V²)
Check if edge (u,v) exists: O(1)
List all neighbors of v: O(V) — scan an entire row
```

**Good when:** graph is dense (many edges), need fast edge-existence checks.

### Adjacency List

Each vertex stores a list of its neighbors.

```java
Map<String, List<String>> graph = new HashMap<>();
graph.put("A", List.of("B", "C"));
graph.put("B", List.of("A", "C"));
graph.put("C", List.of("A", "B"));

// Space: O(V + E)
// Check if edge (u,v) exists: O(degree(u))
// List all neighbors of v: O(degree(v))
```

**Good when:** graph is sparse (few edges relative to V²), need to iterate over neighbors. In an undirected graph every edge {u, v} is stored twice: v in the list of u, and u in the list of v.

**Rule of thumb:** adjacency list for most real-world graphs (social networks, web graphs, road maps — all sparse). Adjacency matrix for dense graphs or when O(1) edge-existence checks are critical.

---

## Euler Paths and the Königsberg Bridge Problem

In 1736, Euler asked: can you walk through Königsberg crossing each of its 7 bridges exactly once? (Seven bridges connected 4 landmasses — a multigraph.)

**Euler's answer:** A connected undirected graph (or multigraph) has an **Eulerian path** (a trail that uses every edge exactly once) iff it has exactly 0 or 2 vertices of odd degree. The name is traditional; the trail may visit vertices several times.

- 0 odd-degree vertices: an **Eulerian circuit** exists (a closed trail using every edge).
- 2 odd-degree vertices: an **Eulerian path** exists (open path, start at one odd-degree vertex, end at the other).
- Any other number of odd-degree vertices: no Eulerian path.

**Königsberg had all 4 vertices of odd degree → no solution.** The four land masses had 5, 3, 3 and 3 bridges: 14 = 2 · 7 ✓. This is usually called the birth of graph theory.

**Proof that the condition is necessary.** Follow the trail. Every time it passes *through* a vertex, it uses two of its edges: one in, one out. All edges are used exactly once. So a vertex that is neither start nor end has even degree. If the trail is closed, the start is passed through as well, and all degrees are even. If it is open, exactly the start and the end are odd. ✓

**Proof that it is sufficient, all degrees even.** Take a longest trail T.

1. *T is closed.* Suppose T ended at v and did not start there. Then T has used an odd number of edges at v. deg(v) is even, so an unused edge is left at v, and T could go on. But T was longest.
2. *T uses every edge.* Suppose some edge is missing. The graph is connected, so there is a missing edge {x, y} with x on T. Start at y, go to x, then once around T back to x. That trail is longer than T. Contradiction.

**Two odd vertices a and b.** Add an extra edge {a, b}. Now all degrees are even, and there is a circuit. Remove the extra edge from it, and an open trail from a to b remains. ∎

**Where this appears:** drawing a figure in one stroke, and routes that must cover every street once (post, snow clearing).

### Hamiltonian paths: every VERTEX once

A **Hamiltonian cycle** visits every vertex exactly once and returns to the start. A **Hamiltonian path** does not have to return. It sounds like Euler's question, and it is a very different one:

| | Eulerian circuit | Hamiltonian cycle |
|---|---|---|
| uses once | every edge | every vertex |
| test | connected, all degrees even | no simple test known |
| cost of deciding | O(V + E) | NP-complete: no polynomial algorithm is known |

You can still prove "no" for a particular graph if you find a reason. Example: a bipartite graph with |L| ≠ |R| has no Hamiltonian cycle. *Proof:* the cycle changes sides with each step, so it visits equally many vertices on both sides, and it visits all of them. ∎ So K₂,₃ (two vertices on the left, three on the right, all 6 edges) has none. But it has an Eulerian path: the degrees are 3, 3, 2, 2, 2.

---

## Planar Graphs

A graph is **planar** if you can draw it on paper without crossing edges. Such a drawing cuts the paper into **faces**; the area outside counts as a face too.

**Euler's formula:** for every connected plane drawing, **V − E + F = 2**.

*Check:* a square has V = 4, E = 4, F = 2 (inside and outside): 4 − 4 + 2 = 2 ✓. Add one diagonal: V = 4, E = 5, F = 3: 4 − 5 + 3 = 2 ✓.

*Proof by induction on the number of edges beyond a tree.* Base: a tree has E = V − 1 and encloses nothing, so F = 1 and V − (V − 1) + 1 = 2. ✓ Step: if the graph is not a tree, it has a cycle. Remove one edge of it. The graph stays connected, and the two different faces on the two sides of this edge become one. E and F both go down by 1, so V − E + F does not change. ✓ ∎ (That a closed curve separates inside from outside is the Jordan curve theorem, which we use without proof.)

**Consequence:** a simple planar graph with V ≥ 3 has at most **3V − 6** edges. *Proof:* add edges until it is connected, if needed. Walk around each face and count its edges: at least 3 per face. Each edge is counted twice in total, once from each side. So 3F ≤ 2E. Put F = 2 − V + E into it: 6 − 3V + 3E ≤ 2E, so E ≤ 3V − 6. ∎ If a connected planar graph has no triangles, every face has at least 4 edges, and the same calculation gives E ≤ **2V − 4**.

**K₅ is not planar:** V = 5, E = 10, but 3 · 5 − 6 = 9. **K₃,₃ is not planar:** V = 6, E = 9. It is bipartite, so it has no triangles, and 2 · 6 − 4 = 8. ∎ So three houses cannot be connected to water, gas and electricity without crossing pipes.

**What people mix up:** E ≤ 3V − 6 does not prove that a graph is planar. K₃,₃ satisfies it (9 ≤ 12) and is not planar.

---

## Graph Coloring

**Coloring:** assign a color to each vertex such that no two adjacent vertices share a color.

**Chromatic number χ(G):** the minimum number of colors needed.

**Key results:**
- χ(G) = 1 iff G has at least one vertex and no edges.
- χ(G) = 2 iff G is bipartite and has at least one edge.
- Trees with at least 2 vertices: χ = 2 (colour by depth: even or odd).
- A cycle of odd length has χ = 3.
- K_n has χ = n: all vertices are neighbours of each other.
- **Greedy bound:** χ(G) ≤ Δ + 1, where Δ is the largest degree. *Proof:* colour the vertices one after another with the first colour that no neighbour has yet. A vertex has at most Δ neighbours, so at most Δ of the Δ + 1 colours are forbidden, and one is free. ∎
- Planar graphs: χ(G) ≤ 4 (Four Colour Theorem, Appel and Haken 1976, with a large computer calculation).

**To prove χ(G) = 3 you need two things:** a colouring with 3 colours (so χ ≤ 3), and a reason why 2 are not enough, such as an odd cycle (so χ ≥ 3). An example gives only the first half.

**Applications:** Register allocation in compilers (variables are vertices, edges connect variables live at the same time; colors are registers; a colouring with at most as many colours as there are registers means nothing has to be moved to memory). Scheduling (vertices = tasks, edges = conflicts; χ = minimum number of time slots).

---

## Section Challenge

> ### Dependency Graph Analysis
>
> Your project has packages with the following dependencies (A requires B means A→B):
>
> ```
> A requires: B, C
> B requires: D
> C requires: D, E
> D requires: (nothing)
> E requires: (nothing)
> F requires: A, G
> G requires: F
> ```
>
> **Question 1:** Draw the dependency graph. What are the vertices and edges?
>
> **Question 2:** Is this graph a DAG? If not, identify all cycles.
>
> **Question 3:** Which packages are in the same Strongly Connected Component (SCC)?
>
> **Question 4:** If you need to build these packages in a valid order (dependencies before dependents), which packages can you build in the first round, second round, and so on? (Topological order)
>
> **Question 5:** If you remove the cycle by merging F and G into a single package "FG", what is the new valid build order?

<details>
<summary>Full derivation + answers</summary>

```
QUESTION 1: Graph structure

Vertices: {A, B, C, D, E, F, G}
Directed edges (requires = depends on → points to):
  A→B, A→C
  B→D
  C→D, C→E
  F→A, F→G
  G→F

Drawn:
  F ⇌ G    (bidirectional — a cycle)
  ↓
  A
 / \
B   C
|  / \
D    E

D and E are sinks (no outgoing edges).
F and G form a cycle.

──────────────────────────────────────────────────────────

QUESTION 2: Is this a DAG?

NO. F→G and G→F form a directed cycle: F→G→F.
A DAG has NO directed cycles. This graph is not a DAG.

──────────────────────────────────────────────────────────

QUESTION 3: Strongly Connected Components

An SCC is a maximal set where every vertex is reachable from every other.

{F, G}: F→G and G→F, so both can reach each other. Maximal: {F,G}. ✓
{A}: A→B and A→C, but no path back to A from B or C. {A} alone.
{B}: no outgoing path back to B. {B} alone.
{C}: no outgoing path back to C. {C} alone.
{D}: no outgoing edges. {D} alone.
{E}: no outgoing edges. {E} alone.

SCCs: {F,G}, {A}, {B}, {C}, {D}, {E}

The SCC {F,G} indicates a circular dependency — F and G are mutually dependent.
A build tool must either report an error or handle the two as one unit.

──────────────────────────────────────────────────────────

QUESTION 4: Topological order with the cycle

PROBLEM: a topological order only exists for DAGs. The cycle {F,G} prevents a
valid topological sort for the FULL graph.

For the acyclic portion {A, B, C, D, E}: 
  Sinks (no outgoing edges): D, E — these build first.
  After D and E: B can build (its dependency D is done), C can build.
  After B and C: A can build (both B and C done).

Rounds, if several packages may build at the same time: round 1 {D, E}, round 2 {B, C}, round 3 {A}.

Valid build order for {A, B, C, D, E}: D, E, B, C, A. Others are possible: D, B, E, C, A.
Check an order by looking at each edge X→Y ("X requires Y"): Y must come first.

Turned around, A, C, B, E, D is a topological order of the "requires" graph itself.

F and G have no valid position: F would have to come after G and G after F.

──────────────────────────────────────────────────────────

QUESTION 5: Merged package FG (F and G combined)

New graph:
  Vertices: {A, B, C, D, E, FG}
  Edges: FG→A, A→B, A→C, B→D, C→D, C→E
  (F→G and G→F are now inside FG and disappear)

This is now a DAG.

Topological build order (layer by layer):
  Round 1: {D, E}           (sinks — no dependencies)
  Round 2: {B, C}           (B needs D; C needs D and E: all done)
  Round 3: {A}              (depends on B, C — both done)
  Round 4: {FG}             (depends on A — done)

Build order: D, E → B, C → A → FG

WHY MERGING ALWAYS WORKS:
  Replace every strongly connected component by one vertex, and keep the edges
  between different components. The result (the "condensation") is always a DAG.
  Proof: suppose it had a directed cycle through two different components X and Y.
  Then you can get from X to Y and from Y back to X. So every vertex of X reaches
  every vertex of Y and the other way round, and X and Y together would be strongly
  connected. But components are maximal. Contradiction. ∎

  The other cure is to break the cycle: remove one of the two dependencies.
```

</details>

---

## Common mistakes and misconceptions

**Mistake 1: Confusing path and walk**
- A path requires no repeated vertices. If you say "there's a path from A to B" and your "path" visits A twice, it's a walk, not a path. BFS finds shortest paths (no repeated vertices). With edge weights that are not negative, a shortest walk can always be shortened to a path, so both questions have the same answer. With a cycle of *negative* total weight they differ: each round makes the walk cheaper, so a cheapest walk does not exist.

**Mistake 2: Thinking "connected" and "strongly connected" are the same**
- For undirected graphs, "connected" is the standard term.
- For directed graphs, "connected" is ambiguous — always specify "weakly" or "strongly."

**Mistake 3: Forgetting that trees have exactly V-1 edges**
- A connected graph with V vertices and fewer than V-1 edges is impossible.
- A connected graph with exactly V-1 edges is a tree.
- A connected graph with more than V-1 edges has at least one cycle.

**Mistake 4: Assuming adjacency matrix is more "efficient" because O(1) lookup**
- O(1) edge lookup costs O(V²) space. For a graph with 10 million vertices and 50 million edges (sparse!), an adjacency matrix would need 10¹⁴ entries — impossibly large. Adjacency lists (undirected): 10 million lists with 100 million entries together, because each edge is stored twice.

**Mistake 5: Topological sort on cyclic graphs**
- Topological sort only works on DAGs. If you run Kahn's algorithm (BFS-based) on a cyclic graph, some vertices never get added to the result: those on a cycle and those that can only be reached after one. If the result is shorter than V, there is a cycle.

**Mistake 6: Drawing the arrow the wrong way round**
- "A requires B" and "A must be done before B" give opposite arrows. Write the meaning of an arrow next to the drawing.

---

## Practice problems

Try each one before you open the answer. Each answer names the step that earns the credit.

**Problem 11.1** **Predict first:** how many edges must a simple graph with 10 vertices have, so that it is certainly connected?

<details>
<summary>Worked answer</summary>

**37.** With 36 it can fail: K₉ has 36 edges, and the tenth vertex is alone. *Why 37 is enough:* suppose the graph is not connected. Cut the vertices into two groups with a and 10 − a members and no edge between them. At least a · (10 − a) ≥ 9 edges are missing from the possible 45, so there are at most 36. ∎ *Credit:* the bound and the example with 36.

</details>

**Problem 11.2** Tasks: A before C, B before C, C before D, B before D. List all valid orders. **Then add: D before B.**

<details>
<summary>Worked answer</summary>

A, B, C, D and B, A, C, D. No others: C needs A and B first, D needs C. *With D → B:* the cycle B → C → D → B. No order exists, and no algorithm can find one. *Credit:* naming the cycle as the reason.

</details>

**Problem 11.3** Prove: a tree with a vertex of degree 3 or more has at least 3 leaves.

<details>
<summary>Worked answer</summary>

Let the tree have V vertices and L leaves. The degree sum is 2(V − 1). Each leaf counts 1, one vertex counts at least 3, the other V − L − 1 count at least 2. So L + 3 + 2(V − L − 1) ≤ 2V − 2, that is 2V − L + 1 ≤ 2V − 2, so L ≥ 3. ∎ *Credit:* combining the handshaking lemma with E = V − 1.

</details>

**Problem 11.4** Five exams; a student conflict exists between 1–2, 2–3, 3–4, 4–5 and 5–1. How many time slots are needed? **Then exam 5 is cancelled.**

<details>
<summary>Worked answer</summary>

The conflicts form a cycle of length 5. Two slots fail, because the cycle is odd. Three work: 1, 2, 1, 2, 3. So 3. *Without exam 5:* 1–2–3–4 is a path, so bipartite: 2 slots. *Credit:* both halves, "3 are enough" and "2 are not".

</details>

---

## More common misconceptions

| Tempting idea | What is true |
| --- | --- |
| Euler and Hamilton ask the same thing. | Edges once, or vertices once. The first is easy to decide, the second is hard in general. |
| A drawing with crossings shows that a graph is not planar. | Another drawing may have none. K₄ can be drawn both ways. |
| If 3 colours work, the chromatic number is 3. | It is at most 3. You also need a reason why 2 fail. |
| A topological order is unique. | Usually there are several. A DAG has exactly one if and only if it contains a path through all vertices. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Degree** | number of edges at a vertex |
| **Path** | walk without repeated vertices |
| **Tree** | connected and without cycles; V − 1 edges |
| **Bipartite** | two sides, all edges between them; no odd cycle |
| **DAG** | directed graph without directed cycles; exactly these have a topological order |
| **Chromatic number χ** | smallest number of colours with no edge inside a colour |

## Self-test

Answer first, then open the answers.

1. Can 7 people each shake hands with exactly 3 others?
2. A forest has 10 vertices and 3 trees. How many edges?
3. A graph has degrees 2, 2, 3, 3, 4 and is connected. Eulerian path? Circuit?
4. Which graphs are both a tree and complete?
5. Is the cycle with 6 vertices bipartite? With 7?
6. Prove that a connected graph with V = 8, E = 19 is not planar.

<details>
<summary>Answers with reasons</summary>

1. No: 7 · 3 = 21 is odd, but the sum of degrees is 2|E|.
2. 10 − 3 = 7: each tree has one edge fewer than vertices.
3. Path yes (exactly two odd vertices), circuit no.
4. K₁ and K₂. K₃ already has a cycle.
5. 6 yes: alternate the sides. 7 no: it is itself an odd cycle.
6. 3 · 8 − 6 = 18 < 19.

</details>

**The chapter on one page.**

- Say what a vertex and an edge mean, and which way arrows point.
- Count degrees.
- Order exists ⇔ no directed cycle.
- χ = k: a colouring with k, and a reason against k − 1.

---

## Connections

- **Chapter 06 — Relations:** A graph IS a relation. A directed graph corresponds to a binary relation R on V; an undirected graph corresponds to a symmetric relation. Reflexive means a loop at every vertex. Transitive means: whenever there is a path with at least one edge from a to c, there is also a direct edge.
- **Chapter 07 — Functions:** Graph coloring is a function f : V → Colors such that f(u) ≠ f(v) for all edges (u,v). The chromatic number is the smallest number of colours for which such a function exists.
- **Chapter 10 — Recurrences:** BFS handles every vertex once and looks at every list entry once, so it takes O(V + E) with adjacency lists. The handshaking lemma is the reason: the lists have 2|E| entries together.
- `03_Algorithms/05c_Graphs_Fundamentals.md` — BFS, DFS, Dijkstra, Bellman-Ford, topological sort, MST (Prim's, Kruskal's) are all algorithms on the structures defined in this chapter.
- `08_SQL/` — A query plan is a tree of operators: rows flow from the table scans at the leaves to the result at the root.

**Next:** [Chapter 12 Boolean Algebra & Circuits](12_Boolean_Algebra_Circuits.md)

---

> [< Previous: 10 Recurrence Relations](10_Recurrence_Relations.md) | [Course Index](README.md) | [Next → 12 Boolean Algebra & Circuits](12_Boolean_Algebra_Circuits.md)
