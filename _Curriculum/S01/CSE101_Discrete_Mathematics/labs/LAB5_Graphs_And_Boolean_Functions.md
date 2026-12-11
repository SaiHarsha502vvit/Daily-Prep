# Lab 5: Graphs and Boolean functions, with certificates

> [Course Index](../README.md) | [Chapter 11](../11_Graph_Theory_Foundations.md) | [Chapter 12](../12_Boolean_Algebra_Circuits.md) | [Proof portfolio](../portfolio/README.md)

| | |
| --- | --- |
| **Goal** | Write functions that return a reason together with the answer, so that somebody else can check it without reading your code. |
| **Outcomes tested** | Connectivity, trees, bipartite graphs and odd cycles, Euler, topological order and directed cycles, colouring, sum of products, bit masks |
| **Time** | 3.5 hours |
| **You need** | Python 3 with dicts and sets. Chapters 11 and 12. |
| **Files** | [`lab5/lab5_student.py`](lab5/lab5_student.py) (you edit this), [`lab5/check_lab5.py`](lab5/check_lab5.py) |
| **Graded by** | `python check_lab5.py`, which must end with `RESULT: ALL PASS` |
| **Verified on** | Python 3.13, Windows 11 |

## The situation

A build tool prints "dependency error". A better one prints "F requires G, and G requires F". The second message is a **certificate**: you can look at the two lines and see that it is true.

Theorems of the form "A holds if and only if there is no B" give you certificates for both answers:

| Question | Certificate for yes | Certificate for no |
| --- | --- | --- |
| Is the graph bipartite? | a colouring with two colours | an odd cycle |
| Is there a valid order? | the order | a directed cycle |

## Step 1: Connected, tree, two colours

Run all commands of this lab in the folder `labs/lab5`.

Write `is_connected`, `is_tree` and `two_colour`. **Predict** the answers for a square, and for a square with one diagonal.

```powershell
python -c "from lab5_student import *; sq = {0: {1, 3}, 1: {0, 2}, 2: {1, 3}, 3: {2, 0}}; di = {0: {1, 2, 3}, 1: {0, 2}, 2: {0, 1, 3}, 3: {0, 2}}; print(two_colour(sq)); print(two_colour(di)); print(is_tree(sq), is_tree({0: {1}, 1: {0}}), is_tree({}))"
```

Expected output (your cycle may be another triangle or start elsewhere):

```text
('bipartite', {0: 0, 1: 1, 3: 1, 2: 0})
('odd cycle', [1, 0, 2])
False True False
```

How do you get the cycle? Do what the proof in Chapter 11 does. When BFS finds an edge {u, v} with equal colours, go from u and from v back towards the start until the two ways meet.

**Do not forget:** a graph may have several pieces. If you start only once, the other pieces stay without a colour.

## Step 2: Euler

Write `euler_kind`. The rule: all edges in one piece, and 0 or 2 vertices of odd degree. **Predict** for the "house": a square with a roof, and for the house with both diagonals.

```powershell
python -c "from lab5_student import *; h = lambda es: {v: {b for a, b in es if a == v} | {a for a, b in es if b == v} for v in range(5)}; house = [(0,1),(1,2),(2,3),(3,0),(2,4),(3,4)]; print(euler_kind(h(house)), euler_kind(h(house + [(0,2),(1,3)])), euler_kind(h([(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)])))"
```

Expected output:

```text
path path none
```

The second one is the drawing that children do in one stroke. You must start at one of the two lower corners: they have degree 3, and all others have even degree.

## Step 3: Orders and cycles

Write `topological_order`. An arrow here means "comes before". The certificate for "no order" is a cycle.

```powershell
python -c "from lab5_student import *; print(topological_order({'shirt': {'tie'}, 'tie': {'jacket'}, 'trousers': {'shoes', 'jacket'}, 'shoes': set(), 'jacket': set()})); print(topological_order({'F': {'G'}, 'G': {'F'}, 'A': {'F'}}))"
```

Expected output (another valid order or rotation is fine):

```text
('order', ['shirt', 'trousers', 'tie', 'shoes', 'jacket'])
('cycle', ['G', 'F'])
```

A is not on the cycle, so it does not belong in the certificate.

## Step 4: Colours, products, masks

Write the other five functions. `chromatic_number` may try everything, because the graphs are small. **Predict:** does `has_any(0b110, 0)` return True? And `has_all(0b110, 0)`?

```powershell
python -c "from lab5_student import *; print(has_any(0b110, 0), has_all(0b110, 0), has_any(0b110, 0b101), has_all(0b110, 0b101)); m = minterms(lambda a, b, c: a + b + c >= 2, 3); print(m, [evaluate_sop(m, r) for r in [(0,0,1), (1,0,1)]])"
python check_lab5.py
```

Expected output before the grader's lines:

```text
False True True False
[(0, 1, 1), (1, 0, 1), (1, 1, 0), (1, 1, 1)] [0, 1]
```

"All of no bits are set" is true, and "some of no bits is set" is false: ∀ and ∃ over the empty set, as in Chapter 02.

## Questions for your notes

1. The grader tries all 1,100 graphs with up to 5 vertices. Why is this no proof that your `two_colour` works for 6 vertices?
2. Suppose a program says ('bipartite', …) together with a valid colouring. Do you have to trust the program?
3. `chromatic_number` tries up to kⁿ colourings. Why does nobody do it like this for 100 vertices? And why does `two_colour` not have this problem?

<details>
<summary>Answers</summary>

1. The graphs with 6 vertices were not examined. A bug that needs a cycle of length 7 to appear would stay hidden. That is why the grader also has some larger graphs, such as a 7-cycle, a 9-cycle and a graph with an odd cycle far away from the start. The proof for all graphs is in Chapter 11.
2. No. Check each edge: two different colours. That takes one look per edge. The same holds for the odd cycle.
3. 3¹⁰⁰ is about 5 · 10⁴⁷. For three or more colours no fast method for all graphs is known (the question is NP-complete). With two colours you have no choice: after the first vertex, every neighbour's colour is forced. So one pass through the graph is enough.

</details>

## How this lab was tested

`python ../verify_course.py labs` checks the empty starter (fails), the reference below (passes) and the wrong versions in `lab5/mutants/` (each fails): a two-colouring that starts only once, "V − 1 edges" without the connection test, a cycle certificate with vertices that are not on the cycle, `has_all` written as `!= 0`, and others.

## Reference solution

<details>
<summary>Open it only after your own attempt</summary>

```python
# reference solution
from itertools import product


def reachable(graph, start):
    seen, stack = {start}, [start]
    while stack:
        for w in graph[stack.pop()]:
            if w not in seen:
                seen.add(w)
                stack.append(w)
    return seen


def is_connected(graph):
    return not graph or len(reachable(graph, next(iter(graph)))) == len(graph)


def is_tree(graph):
    edge_ends = sum(len(neighbours) for neighbours in graph.values())
    return len(graph) > 0 and is_connected(graph) and edge_ends == 2 * (len(graph) - 1)


def two_colour(graph):
    colour, parent = {}, {}
    for start in graph:                                # one round per piece of the graph
        if start in colour:
            continue
        colour[start], parent[start], queue = 0, None, [start]
        for u in queue:                                # the list grows while we walk through it: BFS
            for v in sorted(graph[u], key=str):
                if v not in colour:
                    colour[v], parent[v] = 1 - colour[u], u
                    queue.append(v)
                elif colour[v] == colour[u]:
                    return ("odd cycle", odd_cycle(u, v, parent))
    return ("bipartite", colour)


def odd_cycle(u, v, parent):
    way_u, way_v = [u], [v]
    while way_u[-1] != way_v[-1]:                      # u and v have the same distance, so both go back in step
        way_u.append(parent[way_u[-1]])
        way_v.append(parent[way_v[-1]])
    return way_u + way_v[-2::-1]                       # the meeting point only once


def euler_kind(graph):
    used = [v for v in graph if graph[v]]
    if not used:
        return "circuit"
    if len(reachable(graph, used[0])) < len(used):
        return "none"
    odd = sum(len(graph[v]) % 2 for v in used)
    return {0: "circuit", 2: "path"}.get(odd, "none")


def topological_order(digraph):
    incoming = {v: 0 for v in digraph}
    for v in digraph:
        for w in digraph[v]:
            incoming[w] += 1
    order = [v for v in digraph if incoming[v] == 0]
    for v in order:
        for w in sorted(digraph[v], key=str):
            incoming[w] -= 1
            if incoming[w] == 0:
                order.append(w)
    if len(order) == len(digraph):
        return ("order", order)
    left = {v for v in digraph if incoming[v] > 0}     # every vertex here has a predecessor that is also here
    before = {w: v for v in left for w in digraph[v]}
    v, walk = min(left, key=str), []                   # any vertex of left would do; min gives the same one in every run
    while v not in walk:                               # finitely many vertices: one must repeat
        walk.append(v)
        v = before[v]
    cycle = walk[walk.index(v):]                       # drop the part before the first repeated vertex
    return ("cycle", cycle[::-1])                      # we walked against the arrows


def chromatic_number(graph):
    vertices = list(graph)
    for k in range(len(vertices) + 1):
        for colours in product(range(k), repeat=len(vertices)):
            c = dict(zip(vertices, colours))
            if all(c[u] != c[v] for u in graph for v in graph[u]):
                return k


def minterms(f, n):
    return [row for row in product((0, 1), repeat=n) if f(*row)]


def evaluate_sop(terms, row):
    total = 0
    for term in terms:
        factor = 1
        for wanted, value in zip(term, row):
            factor &= value if wanted else 1 - value   # the letter itself, or its negation
        total |= factor
    return total


def has_all(permissions, needed):
    return permissions & needed == needed


def has_any(permissions, needed):
    return permissions & needed != 0
```

**Why the walk for the cycle is right.** A vertex stays in `left` because not all of its predecessors were placed. So it has a predecessor in `left`, and we can always go one step back. After at most |left| steps a vertex repeats. The part between the two visits is a directed cycle. The vertices before the first visit (such as a task that only *depends* on the cycle) are cut off.

**Why BFS distances make `odd_cycle` simple.** Two neighbours with the same colour have distances of the same parity that differ by at most 1, so they are equal. Both ways back have the same length, and the first common vertex is reached at the same time.

</details>
