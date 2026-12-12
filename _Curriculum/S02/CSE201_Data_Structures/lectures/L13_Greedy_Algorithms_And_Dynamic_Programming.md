> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 13 · Exercises: [Sheet 7](../exercises/SHEET7_Greedy_And_Dynamic_Programming.md) · No graded lab this week; the demo code is in [`../labs/l13/`](../labs/l13/DemoL13.java)

# L13 — Design Methods: Greedy Algorithms and Dynamic Programming

| | |
| --- | --- |
| **Why this matters** | Route planners, compression, `diff` and schedulers all rest on these two design methods. Greedy is a sort and a scan, but it needs a proof: earliest-start-first failed on 2,099 of 5,000 random instances. Dynamic programming never guesses, but you must count its table: the plain recursion made 80,233,199 calls where 225 table cells suffice. |
| **Learning outcomes** | After this lecture you can (1) find a counterexample to a greedy rule by comparing it with an optimum computed another way; (2) prove a greedy choice correct with an exchange argument, and say which step of the argument breaks when the rule is wrong; (3) explain why greedy is optimal for fractional but not for 0/1 knapsack; (4) build a Huffman code and defend its optimality; (5) turn an exponential recursion into a memoised recursion and a bottom-up table, and count calls and cells; (6) design a dynamic program with the recipe subproblem, recurrence, base cases, order, answer, reconstruction, cost; (7) explain why O(nW) for 0/1 knapsack is not polynomial in the input size; (8) choose between greedy and dynamic programming for a new problem. |
| **Prerequisites** | L01 (counting operations, recurrences); L06 (merge sort as divide and conquer); L08 (heaps, used by Huffman); L11 (graphs as subproblem structure); B1-DISC (proof by induction) |
| **Reading** | Erickson Ch 3 *Dynamic Programming*, Ch 4 *Greedy Algorithms* |
| **Time and route** | 2 hours of lecture and 4 hours of reading, in three sittings: Part 1 is sections 1 to 5 (greedy), Part 2 is sections 6 to 10 (dynamic programming), Part 3 is sections 11 and 12 (choosing, and what goes wrong). Core path: sections 1 to 4, 6 to 9 and 11. Deep dives: sections 5, 10 and 12 (self-test task 5 needs section 10). Practice: seven challenges, the self-test, then [Sheet 7](../exercises/SHEET7_Greedy_And_Dynamic_Programming.md). |
| **Verified on** | Every output below was produced on Windows 11 with Oracle JDK 1.8.0_211 (HotSpot 64-Bit Server VM 25.211-b12). The program is [`../labs/l13/DemoL13.java`](../labs/l13/DemoL13.java); compile it with `javac DemoL13.java` and run `java DemoL13 <command>`, where the command is named above each output. All random instances use `new Random(13)`. Counts are operations (calls, table cells, probes), never time. |

## Before you start

Five things from earlier are used all the time. Check that you can do the small example in each line.

- **Induction (B1-DISC).** To show 1 + 2 + … + n = n(n + 1)/2, check n = 1, then assume it for n and add n + 1. For n = 4 the sum is 10 = 4 · 5 / 2.
- **A recurrence (L01).** F(n) = F(n − 1) + F(n − 2) with F(0) = 0 and F(1) = 1 gives 0, 1, 1, 2, 3, 5.
- **A heap (L08).** Removing the minimum from {5, 2, 8} gives 2 and costs O(log n).
- **Dependency order (L11).** If A needs B and C, and B needs C, a valid order is C, B, A.
- **Bits of a number.** W = 1,000 needs 10 bits, because 2¹⁰ = 1,024 > 1,000.

## The big picture

```mermaid
flowchart LR
    A["Best answer among 2^n candidates"] --> B["Greedy: commit to one choice"]
    A --> C["DP: try every choice, store each answer"]
    B --> D{"Exchange argument holds?"}
    D -->|"yes"| E["Sort and scan, O(n log n)"]
    D -->|"no"| C
    C --> F["Cost = subproblems x work each"]
```

**How to read this diagram.** Start at the left. The upper branch is Part 1 (sections 1 to 5, greedy). The lower branch is Part 2 (sections 6 to 10, dynamic programming). Section 11 expands the diamond into a full decision diagram.

**Three questions lead through the lecture.** When is a local choice safe, and how is that proved? Why does a recursion repeat itself, and how is each answer computed once? When is a table too large to be useful?

**The whole lecture in a few sentences.** Many problems ask for the best of exponentially many answers. A greedy algorithm commits to the locally best choice and is fast, but it is correct only when an exchange argument shows the choice is safe; interval scheduling passes, 0/1 knapsack and some coin sets fail. Dynamic programming tries every choice and solves each distinct subproblem once, so its cost is the number of subproblems times the work per subproblem. For knapsack that cost depends on the value of W, not its bit length.

---

## 1. The problem: building an optimum out of choices

Every problem in this lecture asks for the **best** among exponentially many candidate answers: the fewest coins that make an amount, the most meetings that fit in a room, the most valuable load for a truck, the shortest bit string that encodes a text. Trying all candidates is hopeless: n items give 2ⁿ subsets. Two design methods avoid it, and both start from the same observation: an optimal answer is made of a *choice* plus an optimal answer to a *smaller* problem. They differ in how the choice is made.

- A **greedy algorithm** makes the choice that looks best right now, commits to it, and never looks back. It is fast, usually a sort and a scan, but it is correct only when a proof says that the locally best choice can be extended to a global optimum.
- **Dynamic programming** (DP) does not guess. It tries every choice, solves each smaller problem exactly once, stores the result, and combines the stored results. It is correct whenever the problem has the substructure property, and its cost is the number of distinct smaller problems.

The first lesson is that greedy is tempting and often wrong. Make change for 6 units with coins of value 1, 3 and 4. The obvious rule is "take the largest coin that still fits":

```text
$ java DemoL13 coin
denominations {1,3,4}, amount 6: greedy uses 3 coins [4, 1, 1], optimum 2
amount     1  2  3  4  5  6  7  8  9 10 11 12
greedy     1  2  1  1  2  3  2  2  3  4  3  3
optimum    1  2  1  1  2  2  2  2  3  3  3  3
```

The "optimum" row is computed by a table over the amounts (Section 6 gives the recurrence), not by the greedy rule. Greedy pays 4 + 1 + 1 for 6 where 3 + 3 uses two coins; it is also wrong for 10 (4 + 4 + 1 + 1 against 4 + 3 + 3). Taking the 4 was a commitment that destroyed the pair of 3s. Whether the rule fails depends on the denominations, not on the rule alone:

```text
denominations [1, 3, 4]: amounts 1..1000 where greedy is not optimal: 249 (first: 6)
denominations [1, 5, 10, 25]: amounts 1..1000 where greedy is not optimal: 0
denominations [1, 5, 12]: amounts 1..1000 where greedy is not optimal: 330 (first: 15)
denominations [1, 2, 5, 10, 20, 50]: amounts 1..1000 where greedy is not optimal: 0
denominations [1, 5, 10, 20, 25]: amounts 1..1000 where greedy is not optimal: 195 (first: 40)
```

For the coins in everyday use, no amount up to 1000 breaks greedy; a single extra coin of 20 beside the 25 does (40 = 25 + 10 + 5 against 20 + 20). The measurement for 1..1000 is evidence, not a proof that greedy is optimal for the first set. A proof needs an argument about the structure of the denominations. The point of this lecture is that "it passed my tests" is not enough, and that two tools replace it: a **proof** that the greedy choice is safe (Sections 3 to 5) and a **table** that never guesses (Sections 6 to 10). The repository already has a short statement of the failing pattern in [the greedy chapter](../../../../03_Algorithms/12_Greedy_Algorithms_Complete.md#when-greedy-fails-counterexample-pattern) and a catalogue of traps in [the greedy-versus-DP mental model](../../../../14_Mental_Models/11_Greedy_vs_DP_Decision.md#when-greedy-fails--classic-traps); this lecture supplies the proofs and the counts.

## 2. A greedy rule that works: interval scheduling

**The problem.** A room is requested by n activities, activity k occupying the half-open interval [s_k, f_k). Two activities are **compatible** if their intervals are disjoint. Choose a compatible set of maximum size.

Three greedy rules suggest themselves: repeatedly pick the compatible activity that **starts earliest**, that is **shortest**, or that **finishes earliest**. Run all three on random instances and compare each with brute force over all subsets (feasible for 12 intervals, 4,096 subsets):

```text
$ java DemoL13 interval
earliest START on {[0,10),[1,3),[4,6)}: [0,10) (size 1), optimum 2
SHORTEST first on {[0,5),[4,7),[6,11)}: [4,7) (size 1), optimum 2
5000 random instances of 12 intervals (starts 0..49, lengths 1..15), compared with brute force over all 4096 subsets:
  earliest finish first: not optimal in 0 instances
  earliest start first:  not optimal in 2099 instances
  shortest first:        not optimal in 309 instances
```

The first two rules have two-line counterexamples: an early start can be a long activity that blocks everything, and a short activity can sit in the middle of two long ones that would otherwise fit together. Earliest-finish-first never failed in 5,000 trials. A test can only reveal failure; it cannot prove the absence of failure. The proof is the next section. First the rule as an algorithm: sort by finish time, keep the first interval, then keep each later interval whose start is at least the finish of the last kept one.

```java
/** Interval scheduling: returns the number of intervals kept. iv[k] = {start, finish}. O(n log n). */
static int schedule(int[][] iv) {
    int[][] s = iv.clone();
    Arrays.sort(s, (a, b) -> a[1] != b[1] ? a[1] - b[1] : a[0] - b[0]);   // by finish time
    int kept = 0, lastFinish = Integer.MIN_VALUE;
    for (int[] x : s) if (x[0] >= lastFinish) { kept++; lastFinish = x[1]; }
    return kept;
}
```

The scan needs only the finish time of the last kept interval, because everything kept so far finishes no later than that. On the eight intervals {[0,6), [1,4), [3,5), [3,8), [4,7), [5,9), [6,10), [8,11)} the algorithm keeps [1,4), [4,7), [8,11), and brute force confirms that 3 is the maximum. The cost is the sort, O(n log n) (L06), plus an O(n) scan.

## 3. The exchange argument

An **exchange argument** proves a greedy algorithm correct by taking an arbitrary optimal solution and *transforming it, step by step, into the greedy solution without ever making it worse*. It has two parts, and both must be shown.

**Part 1: the greedy-choice property.** Let g be the interval with the smallest finish time. *Claim: some optimal solution contains g.*

*Proof.* Let O be any optimal solution, and let o₁ be the interval of O with the smallest finish time. If o₁ = g we are done. Otherwise define O′ = (O − {o₁}) + {g}. Since g has the smallest finish time of all intervals, f(g) ≤ f(o₁). Every other interval o of O is compatible with o₁ and finishes after it, so it starts at or after f(o₁) ≥ f(g); hence g is compatible with every interval of O − {o₁}. So O′ is a compatible set, and |O′| = |O|, so O′ is optimal and contains g. ∎

**Part 2: optimal substructure.** After choosing g, what remains is the same problem on the intervals that start at or after f(g); call it P′. *Claim: opt(P) = 1 + opt(P′).* By Part 1 there is an optimal solution O′ containing g, and O′ − {g} is a compatible set inside P′, so opt(P) − 1 ≤ opt(P′). Conversely any compatible set of P′ plus g is compatible in P, so opt(P) ≥ 1 + opt(P′). ∎

**Conclusion by induction on n.** For n = 0 the empty solution is optimal. For n > 0, greedy takes g and then runs on P′, which has fewer intervals; by the induction hypothesis it returns an optimal solution of P′, of size opt(P′), so greedy returns 1 + opt(P′) = opt(P). ∎

```mermaid
flowchart LR
    O["Optimal solution O: o1, o2, o3, ..."] --> X["Swap: remove o1, insert g (g finishes first, so f(g) <= f(o1))"]
    X --> O2["O' = g, o2, o3, ...: still pairwise compatible, same size, so still optimal"]
    O2 --> R["Repeat on the intervals that start at or after f(g)"]
    R --> G["After the last swap, O has become the greedy solution"]
```

**How to read this diagram.** The boxes are the proof steps, left to right. Start from any optimal solution O and replace its first interval by the greedy choice g. The replacement is legal because g finishes no later than the interval it replaces, so it leaves at least as much room. The result is again optimal and agrees with greedy on the first choice; repeat on the remaining problem until O and greedy coincide. The thing to notice is the single inequality f(g) ≤ f(o₁), the only place where the greedy rule is used.

That sentence is the practical test for any greedy rule: **write the swap, then find the inequality that makes the swapped solution still valid and no worse; if no such inequality follows from the rule, the rule is suspect.** Earliest-start fails exactly there: the interval with the earliest start may finish *after* o₁, so replacing o₁ by it can collide with o₂. Shortest-first fails likewise: g is short, but nothing says g finishes before o₁.

The exchange step can be run: in each of the 5,000 instances take a brute-force optimum, replace its earliest-finishing interval by greedy's first choice, and check that the result is still compatible and of the same size:

```text
exchange step (replace the optimum's first interval by greedy's first choice): needed in 1279 instances, result still a valid optimum in 1279
```

In 1,279 instances the optimum started with a different interval, and every swap produced a valid optimum, as Part 1 says it must. This tests the lemma; it does not replace the proof. The repository's [exchange-argument summary](../../../../03_Algorithms/12_Greedy_Algorithms_Complete.md#correctness-the-exchange-argument) states the method in four steps; its worked example uses a "stays ahead" induction, which compares the i-th greedy interval with the i-th optimal one.

🔬 **Section Challenge — Greedy rules and exchange arguments**

**Challenge 1 (Compute):** From the table in Section 1, the denominations {1, 3, 4} and the amount 10: how many coins does greedy use, how many does the optimum use, and which coins form the optimum?

<details><summary>Answer</summary>

The table shows greedy 4 and optimum 3 for the amount 10. Greedy takes 4 + 4 and is left with 2, which needs 1 + 1: four coins. The optimum is 4 + 3 + 3 = 10, three coins. Taking the second 4 is the same mistake as taking the first 4 for the amount 6.

</details>

**Challenge 2 (Explain):** On {[0,5), [4,7), [6,11)} the shortest-first rule keeps only [4,7). State the exchange step for this rule and say where it fails.

<details><summary>Answer</summary>

Shortest-first picks g = [4,7). The optimum is {[0,5), [6,11)}, with first interval o₁ = [0,5). The exchange would remove o₁ and insert g, giving {[4,7), [6,11)}, which overlaps ([4,7) and [6,11) share [6,7)). The step in the proof needs f(g) ≤ f(o₁), that is 7 ≤ 5, and it is false: the rule chose by length, not by finish time, so nothing guarantees that g leaves room for the rest of O.

</details>

## 4. A greedy that is wrong for a subtle reason: knapsack

You have items with weights wᵢ and values vᵢ and a truck of capacity W. Rank the items by **ratio** vᵢ/wᵢ and load them best first. For the **fractional** knapsack, where any fraction of an item may be taken, this is optimal. For the **0/1** knapsack, where an item is taken whole or not at all, it is not, although the rule is the same:

```text
$ java DemoL13 knapsack
items (w,v) = (10,60) (20,100) (30,120), capacity 50; ratios 6.0 5.0 4.0
  greedy by ratio, whole items: value 160
  fractional knapsack, greedy by ratio: value 240.0
  0/1 optimum (DP): value 220
5000 random instances (6 items, w 1..20, v 1..30, capacity = half the total weight): ratio-greedy not optimal in 1170; worst value ratio greedy/optimum 0.627; fractional value below the 0/1 optimum in 0
items (1,2) and (100,100), capacity 100: greedy 2, optimum 100
```

**Why the proof works for fractions.** Suppose a solution takes less than it could of an item i while carrying some of an item j with a lower ratio. Move a small weight δ from j to i. The weight carried is unchanged; the value changes by δ(vᵢ/wᵢ − vⱼ/wⱼ) ≥ 0. Repeating this transforms any solution into the ratio-greedy one without losing value: an exchange argument, and the exchange is legal because weight can be moved in any amount.

**Why it breaks for whole items.** The exchange needs to move an arbitrary amount of weight. With whole items the only exchanges are "swap item j for item i", which changes the total weight, and the new total may exceed W. In the example, greedy takes the items of weight 10 and 20 and has 20 units of capacity left, which the item of weight 30 cannot use, while the optimum drops the weight-10 item and fills the truck exactly (100 + 120 = 220). The failure is not a rare corner: 1,170 of 5,000 random instances, down to 62.7% of the optimum. It can be arbitrarily bad: with the items (1, 2) and (100, 100) and capacity 100, the ratio rule takes the first item and then cannot fit the second, earning 2 against 100. The fractional value 240 is an upper bound on every 0/1 value, because each whole-item solution is also a fractional one; in the random runs the fractional greedy value was never below the 0/1 optimum.

The lesson generalises. **A greedy algorithm is correct when the choices are "divisible" or "exchangeable" enough that a local swap stays feasible.** Interval scheduling is exchangeable (one interval for one interval). Whole items are not. When the swap cannot be repaired, the problem needs the method of the second half of this lecture; Section 8 solves 0/1 knapsack exactly.

## 5. Huffman coding: greedy with a proof you can defend

**The problem.** A text over n symbols with frequencies fᵢ is to be stored as bits. A fixed-length code spends ⌈lg n⌉ bits per symbol; a **variable-length** code gives frequent symbols short codewords. To decode without separators, use a **prefix code**, in which no codeword begins another. A prefix code is a **binary tree** with the symbols at the leaves (left edge 0, right edge 1), and the cost to minimise is Σ fᵢ · depth(i).

**Deriving the rule.** Two facts about an optimal tree T give the algorithm.

1. *T is full*: every internal node has two children. A node with one child could be contracted, making every leaf below it one level shallower.
2. *The two least frequent symbols a and b can be sibling leaves at the deepest level.* Let x and y be sibling leaves at maximum depth. Exchange a with x: the cost terms fₐdₐ + fₓdₓ become fₐdₓ + fₓdₐ, and the difference (before minus after) is (fₐ − fₓ)(dₐ − dₓ). Both factors are at most 0, so the product is at least 0: the exchange does not increase the cost. Do the same for b and y.

Fact 2 is the greedy choice. Now merge a and b into one symbol z of frequency fₐ + f_b. In any tree where a and b are sibling leaves, their parent plays the role of the leaf z one level higher, so the cost equals the cost of the smaller tree plus fₐ + f_b, an amount that is the same for every tree. Hence **a tree for the n symbols with a and b at the bottom is optimal exactly when the tree for the n − 1 symbols is optimal**, and induction on n gives the algorithm: *repeatedly remove the two least frequent symbols, join them under a node whose frequency is their sum, and insert it again.* On six symbols with frequencies 35, 20, 15, 12, 10, 8 per 100:

```text
$ java DemoL13 huffman
frequencies per 100 symbols, Huffman code lengths: a:35->2 bits  b:20->2 bits  c:15->3 bits  d:12->3 bits  e:10->3 bits  f:8->3 bits
Huffman cost 245 bits per 100 symbols; fixed-length (3 bits) 300; entropy bound 239.58 bits per 100 symbols
merges 5, heap operations (2 removals + 1 insertion per merge) 15
frequencies 1,1,2,2: Huffman lengths [2, 2, 2, 2] cost 12; the length vector 2,2,2,2 also costs 12, and 3,3,1,2 costs 12 (a different tree, same cost)
length vectors for n=7 satisfying sum 2^-length = 1 (every symbol a leaf of a full binary tree): 4347
2000 random frequency vectors with n=7: Huffman cost differs from the best over all full binary trees in 0 cases
```

The code costs 245 bits per 100 symbols against 300 for a 3-bit code; the entropy line Σ pᵢ lg(1/pᵢ) × 100 is quoted for orientation only. With a binary heap (L08) each of the n − 1 merges costs O(log n), so the algorithm runs in O(n log n). **The optimum is not unique**: for frequencies 1, 1, 2, 2 two different trees both cost 12. The claim can also be **checked by brute force**: for n = 7 there are 4,347 length vectors with Σ 2^(−length) = 1 (exactly the leaf depths of full binary trees), and on 2,000 random frequency vectors Huffman never differed from the best of them.

**What is not proved.** Proved: among prefix codes, Huffman's tree has minimum cost. *Not proved here*: that restricting to prefix codes loses nothing among all uniquely decodable codes; the relation of the cost to the entropy bound; and anything about non-symbol-by-symbol codes, since arithmetic and adaptive coding can beat Huffman, and a tree built for one distribution is not optimal for another.

🔬 **Section Challenge — Knapsack and Huffman**

**Challenge 3 (Compute):** Apply Huffman's algorithm by hand to the frequencies 1, 1, 2, 2 and give the cost, then a second tree of the same cost.

<details><summary>Answer</summary>

Merge the two 1s into 2; the nodes are 2, 2, 2. If the two original 2s are merged first and then joined to the merged node, all four symbols are at depth 2 and the cost is 2 + 2 + 4 + 4 = 12. If the merged node joins one original 2 first, the lengths are 3, 3, 2, 1 and the cost is 3 + 3 + 4 + 2 = 12. The heap's tie-break decides which tree is built; both are optimal.

</details>

**Challenge 4 (Explain):** Why does the exchange argument for fractional knapsack not prove the ratio rule for 0/1 knapsack?

<details><summary>Answer</summary>

It moves a small weight δ between items, keeping the total weight and not losing value. With whole items the smallest move is a full item. The optimum {20, 30} for the items (10,60), (20,100), (30,120) and W = 50 is full; to bring in the weight-10 item, one item must leave. Removing the weight-30 item gives value 160, removing the weight-20 item gives 180, both below 220. A whole item takes away more weight than the 10 units added, and the lost capacity cannot be refilled.

</details>

## 6. Dynamic programming, step one: the recursion that repeats itself

The greedy method failed on 0/1 knapsack and coin change because a single early choice cannot be judged without knowing what it leaves behind. DP answers by *not* choosing early: it tries every choice and relies on recursion to solve what remains. For this to be correct the problem needs **optimal substructure**: an optimal solution contains optimal solutions of the subproblems it leaves. For coin change with a set of denominations D, the fewest coins for amount a is one coin c of D plus the fewest coins for a − c, minimised over c:

opt(0) = 0, opt(a) = 1 + min over coins c ≤ a of opt(a − c).

This recursion is correct for every denomination set that can make the amount (an amount it cannot make gets ∞), and it is the program that produced the "optimum" row in Section 1. Written as a plain recursion it also has a cost problem, which is easiest to see on the simplest case, the Fibonacci recurrence F(n) = F(n − 1) + F(n − 2). Count the calls:

```text
$ java DemoL13 recursion
Fibonacci F(n) by the recursion F(n)=F(n-1)+F(n-2):
      n   naive calls   memoised calls   table additions
     10           177               19                 9   F(n)=55 
     20         21891               39                19   F(n)=6765 
     30       2692537               59                29   F(n)=832040 
     35      29860703               69                34   F(n)=9227465 
     40     331160281               79                39   F(n)=102334155 
```

The naive call count obeys C(n) = 1 + C(n − 1) + C(n − 2), which solves to 2F(n + 1) − 1 (check: F(11) = 89 and 2 · 89 − 1 = 177). It multiplies by about 1.618 per step; from n = 35 to n = 40 it grows by the factor 11.09 = 1.618⁵. The number of *different* subproblems is only n + 1, so almost all the work is repeated.

```mermaid
flowchart TD
    A["F(5)"] --> B["F(4)"]
    A --> C["F(3)"]
    B --> D["F(3)"]
    B --> E["F(2)"]
    C --> F["F(2)"]
    C --> G["F(1)"]
    D --> H["F(2)"]
    D --> I["F(1)"]
    E --> J["F(1)"]
    E --> K["F(0)"]
    F --> L["F(1)"]
    F --> M["F(0)"]
    H --> N["F(1)"]
    H --> O["F(0)"]
```

**How to read this diagram.** Each node is a call to the recursion for F(5), each arrow a recursive call it makes; read from the root downward. The same labels recur: F(3) twice, F(2) three times, F(1) five times. Fifteen calls solve six different problems. The thing to notice is that the repeats are structural: the two children of every call overlap, so the tree's size is exponential in n while the distinct labels grow linearly. These are the **overlapping subproblems**, the second property (with optimal substructure) that makes DP pay off. Merge sort has optimal substructure but no overlap, which is why memoising it gains nothing; the repository states both conditions in [its DP derivation chapter](../../../../03_Algorithms/04a_DP_Internals.md#how-to-derive-a-dp-from-scratch--the-part-nobody-teaches).

**Memoisation** repairs this with one idea: *store each answer under the name of its subproblem; before computing, look it up.* The recursion is unchanged; only a cache is added (`memo` in the demo). The "memoised calls" column shows 2n − 1 calls for F(n): n − 1 real computations, each making two calls, plus the first call. For n = 40 that is 79 calls instead of 331,160,281.

**Bottom-up tabulation** removes the recursion too. The dependencies of the subproblems form a DAG (L11); compute the subproblems in a topological order. For Fibonacci that is F(0), F(1), F(2), …, a loop of n − 1 additions. Tabulation has no call overhead and no recursion depth limit; memoisation computes only the subproblems actually reached. They are the same algorithm seen from two directions.

The same counts on a real two-argument problem, the longest common subsequence of Section 9, on two strings of length n that share no letter (so every call splits into two):

```text
LCS recursion on two strings with no common letter (worst case), length n each:
      n   naive calls   memoised calls   distinct subproblems (n+1)^2
      4           139               33                          25
      6          1847               73                          49
      8         25739              129                          81
     10        369511              201                         121
     12       5408311              289                         169
     14      80233199              393                         225
```

For n = 14 the naive recursion makes 80,233,199 calls to compute 225 distinct values. The memoised version makes 393 = 2 · 14² + 1 calls: each of the 14² cells with both indices positive is computed once and makes two calls. **The cost of a DP is the number of distinct subproblems times the work done per subproblem**: here 225 subproblems at O(1) each.

## 7. The recipe

Every dynamic program in this lecture is built by answering the same questions in the same order. The repository has an [equivalent five-question derivation](../../../../03_Algorithms/04a_DP_Internals.md#how-to-derive-a-dp-from-scratch--the-part-nobody-teaches) worked on the house-robber problem; this is the form used in this course.

1. **Subproblem.** Define, in one sentence and in words, what the table entry means: "f(i, c) is the largest value obtainable from the first i items with capacity c". If you cannot say it in a sentence, you do not have a subproblem yet. The definition must be rich enough that the final answer is one of the entries.
2. **Recurrence.** Express an entry by entries of smaller subproblems, one term per choice, and take the best. This is where optimal substructure is used, and where the proof goes: why is the best answer for the entry made from best answers of smaller entries?
3. **Base cases.** The entries that the recurrence cannot reduce.
4. **Order.** A sequence in which every entry comes after the entries it depends on. Draw the dependency arrows; if they have a cycle, the subproblems are wrongly defined.
5. **Answer.** Which entry holds the answer.
6. **Reconstruction.** The table gives the *value* of an optimum. To get the optimum itself, walk back from the answer, at each entry finding which term of the recurrence produced its value. This needs no extra storage: recompute the comparison instead of storing a pointer, as [the repository's traceback section](../../../../03_Algorithms/04a_DP_Internals.md#-reconstructing-the-solution-traceback) explains.
7. **Cost.** Number of entries times work per entry; and memory, which often can be reduced because the order lets you forget old entries.

## 8. Worked example I: 0/1 knapsack and the meaning of "pseudo-polynomial"

**Subproblem.** f(i, c) = the largest total value of a subset of items 1..i whose total weight is at most c.

**Recurrence.** Item i is either left out or taken. If it is left out, the best is f(i − 1, c). If it is taken (possible only if wᵢ ≤ c), we gain vᵢ and have capacity c − wᵢ for the first i − 1 items. Hence f(i, c) = max(f(i − 1, c), f(i − 1, c − wᵢ) + vᵢ), with the second term present only when wᵢ ≤ c. **Base:** f(0, c) = 0. **Order:** rows i = 1, 2, …, n, each row in any column order (an entry uses only the previous row). **Answer:** f(n, W). On the truck example:

```text
$ java DemoL13 knapdp
items (10,60) (20,100) (30,120), W=50: rows 1..3, columns 0..50, cells computed 153, optimum 220
row 3 at capacities 0,10,...,50: 0 60 100 160 180 220
traceback by re-evaluating the recurrence picks items [3, 2]
```

The table has n(W + 1) = 3 · 51 = 153 computed cells (row 0 is the base case). **Reconstruction:** start at (n, W) = (3, 50). If f(3, 50) = f(2, 50) the item 3 was not needed, go to row 2; otherwise item 3 was taken: record it and move to (2, 50 − 30). Here f(3, 50) = 220 is larger than f(2, 50) = 160, so item 3 is taken; at (2, 20) the value 100 differs from f(1, 20) = 60, so item 2 is taken. The result, items 3 and 2 of weight 30 + 20 = 50 and value 220, is what the traceback code in the repository prints (the program runs that logic unchanged).

**Space.** Row i uses only row i − 1, so one array of W + 1 entries suffices *if the columns are processed from high capacity to low*: the entry f(c − wᵢ) must still hold the old row when f(c) reads it. In the other direction the same item can be counted twice:

```text
one item (w=2,v=10), capacity 6: backward inner loop gives 10 (0/1), forward inner loop gives 30 (unbounded)
```

The forward loop solves a different problem, "unlimited copies of each item". With one row the traceback is gone, because the earlier rows have been overwritten; to reconstruct, keep the full table (or use a divide-and-conquer refinement not covered here).

**The running time is O(nW), and that is not polynomial.** A polynomial-time algorithm has a running time bounded by a polynomial in the **input size**, the number of bits needed to write the input down. The numbers wᵢ, vᵢ and W are written in binary: W takes ⌈lg(W + 1)⌉ bits, so the whole input is about n · log W bits, and W itself is *exponential* in the number of bits it occupies. Doubling W adds one bit to the input and doubles the work:

```text
pseudo-polynomial growth: 20 items with weights 1..W/4, values 1..1000, 1-D table, counting inner-loop iterations
  bits of W   W          iterations   iterations / previous row
         11       1024        17617   -
         13       4096        72929   4.14
         15      16384       286987   3.94
         17      65536      1122302   3.91
         19     262144      4414107   3.93
         21    1048576     18381557   4.16
```

Each row adds two bits to W, and the count grows by about 4 = 2². The input grows linearly in bits while the work grows exponentially in bits. An algorithm whose time is polynomial in the *numeric value* of the input, as here, is called **pseudo-polynomial**. It is a good algorithm when W is modest (a few million) and useless when W is a 64-bit number, where the table would have 10¹⁹ columns. Knapsack is known to be NP-hard in its decision form, so no polynomial algorithm is expected; the proof is not part of this course (it belongs to M1-AALG, see the [syllabus](../README.md)). Contrast interval scheduling, where the input numbers do not appear in the running time at all.

## 9. Worked example II: longest common subsequence, with reconstruction

A **subsequence** keeps some characters in order, not necessarily adjacent. Given strings A (length n) and B (length m), find a longest string that is a subsequence of both: the core of `diff` and of sequence alignment.

**Subproblem.** L(i, j) = the length of a longest common subsequence of the first i characters of A and the first j characters of B.

**Recurrence.** Look at the last characters A[i] and B[j]. If equal, some longest common subsequence matches them with each other: L(i, j) = L(i − 1, j − 1) + 1. If they differ, the answer ignores A[i] or ignores B[j]: L(i, j) = max(L(i − 1, j), L(i, j − 1)). **Base:** L(i, 0) = L(0, j) = 0. **Answer:** L(n, m). The repository proves the two cases in [its LCS proof corner](../../../../03_Algorithms/04a_DP_Internals.md#proof-corner----optimal-substructure-for-lcs). Each entry depends on three neighbours:

```mermaid
flowchart LR
    D["L(i-1, j-1)"] --> T["L(i, j)"]
    U["L(i-1, j)"] --> T
    Lf["L(i, j-1)"] --> T
    subgraph ORDER["Fill order"]
        R1["row 1: j = 1..m"] --> R2["row 2: j = 1..m"] --> R3["... row n"]
    end
```

**How to read this diagram.** The left part shows one entry and the three entries it needs: diagonal, above, left. The right part shows an order that respects those arrows: row by row, left to right. When L(i, j) is reached, its three inputs are in the previous row or to its left in the current row, so they exist already. The thing to notice is that all arrows point forward in this order, so there is no cycle; that is the check of step 4 of the recipe.

For A = BANANAS and B = ANTENNA:

```text
$ java DemoL13 lcs
LCS of BANANAS and ANTENNA: table (rows = prefixes of the first string)
    _  A  N  T  E  N  N  A
 _   0  0  0  0  0  0  0  0
 B   0  0  0  0  0  0  0  0
 A   0  1  1  1  1  1  1  1
 N   0  1  2  2  2  2  2  2
 A   0  1  2  2  2  2  2  3
 N   0  1  2  2  2  3  3  3
 A   0  1  2  2  2  3  3  4
 S   0  1  2  2  2  3  3  4
length 4, reconstructed subsequence "ANNA"; cells computed (n+1)(m+1) = 64
```

**Reconstruction.** Start at (7, 7) and repeat: if the last characters match, record the character and move diagonally; otherwise move to the larger of the entry above and the entry to the left (above on a tie). The walk is (7,7) up, (6,7) match A, (5,6) match N, (4,5) up, (3,5) match N, (2,4) left, left, left, (2,1) match A, then row 1, column 0 ends it. Read backward, the recorded characters spell ANNA, a subsequence of BANANAS (positions 2, 3, 5, 6) and of ANTENNA (positions 1, 5, 6, 7). The loop is `lcsBuild` and takes at most n + m steps. At a tie either direction is optimal, so several different answers of length 4 may exist.

**Space.** Row i needs only row i − 1, so the table can shrink to two rows of m + 1 entries (or one row plus a variable). The number of cells computed does not change, only the memory:

```text
n = m = 2000 random strings over 4 letters: full table 4004001 ints, length 1289; two rows 4002 ints, length 1289, cells computed 4000000 (the same count; only the memory changes)
```

At four bytes per `int` that is about 16 MB against 16 kB. As with knapsack, two rows give the length but not the subsequence; Hirschberg's divide-and-conquer algorithm recovers it in linear space (mentioned without proof, not verified here). Edit distance has the same shape with three costed choices (insert, delete, replace); Sheet 7 asks for it.

🔬 **Section Challenge — Counting calls, cells and bits**

**Challenge 5 (Compute):** How many calls does the *memoised* Fibonacci make for n = 50, and how many does the naive recursion make for n = 10, given F(11) = 89?

<details><summary>Answer</summary>

The memoised version made 2n − 1 calls in every row of the table (19, 39, 59, 69, 79 for n = 10, 20, 30, 35, 40), so n = 50 gives **99**. The naive count is 2F(n + 1) − 1 = 2 · 89 − 1 = **177**, matching the first row of the table.

</details>

**Challenge 6 (Compute):** A 0/1 knapsack instance has n = 40 items and W = 1,000,000. How many cells does the table have, and how many does it have if W is written with 20 more bits?

<details><summary>Answer</summary>

n(W + 1) = 40 · 1,000,001 = 40,000,040 cells. Twenty more bits multiplies the largest representable W by 2²⁰ = 1,048,576, so W becomes about 10¹² and the table about 4 · 10¹³ cells: the input grew by 20 bits out of roughly 40 · 20 = 800 for the weights alone, while the work grew by a factor of a million. That is the meaning of pseudo-polynomial.

</details>

**Challenge 7 (Explain):** Why does the LCS table of 2,000 × 2,000 fit into two rows when only the length is wanted, but not when the subsequence is wanted?

<details><summary>Answer</summary>

The recurrence reads only row i − 1 and the current row, so older rows can be overwritten and the last row holds L(n, m). The walk back needs the neighbours of each entry on its way through rows n, n − 1, …, 1, and those rows are gone. Keeping them means keeping the table (4,004,001 entries) or recomputing parts of it, as Hirschberg's algorithm does.

</details>

## 10. Worked example III: weighted interval scheduling, where greedy fails and DP fixes it

Give each interval of Section 2 a weight w_k (a fee, a profit) and ask for a compatible set of **maximum total weight**. Earliest-finish-first ignores weights and fails at once:

```text
$ java DemoL13 wis
jobs [0,6) w=10, [0,3) w=1, [3,6) w=1: earliest finish first gets weight 2, the DP gets 10
```

Where does the exchange argument break? The swap of Part 1 replaces o₁ by g, which is still legal, but the *size* is preserved while the *weight* is not: g may be worth far less than o₁. The greedy-choice property is false, so the exact method is DP.

**Subproblem.** Sort the jobs by finish time: f₁ ≤ f₂ ≤ … ≤ fₙ. Let OPT(j) be the maximum weight of a compatible set among jobs 1..j. For each j let p(j) be the largest index i < j with fᵢ ≤ sⱼ, or 0 if there is none; jobs 1..p(j) all finish by the time j starts (the sort order puts their finish times at or before fₚ₍ⱼ₎ ≤ sⱼ), so they are compatible with j, while the jobs p(j) + 1 .. j − 1 finish after j starts and overlap it. **Recurrence.** Job j is skipped, or taken: OPT(j) = max(OPT(j − 1), wⱼ + OPT(p(j))), **base** OPT(0) = 0, **answer** OPT(n), **order** j = 1, …, n. **Reconstruction:** from j = n, if OPT(j) = OPT(j − 1) skip j, else take j and continue at p(j). **Cost:** n + 1 table entries, p(j) by binary search (L01) at O(log n) each, plus the sort: O(n log n) in all.

```text
7 jobs (start, finish, weight): optimum weight 10 with [0,3) w=2  [3,8) w=7  [8,11) w=1
earliest finish first (ignoring weights) gets weight 9; brute force over 128 subsets gives 10
5000 random instances of 12 weighted intervals: earliest-finish greedy not optimal in 4262; the DP differs from brute force in 0
n = 100000 random jobs: table cells 100001, binary-search probes 1541271 (n lg n = 1660964), optimum weight 2188230
```

The DP agreed with brute force in all 5,000 instances; earliest-finish greedy lost in 4,262 of them (85%). For n = 100,000 the table has 100,001 entries and the binary searches made 1,541,271 probes, close to n lg n. When all weights are 1 the problem is Section 2's problem and the DP gives the same size as greedy; the greedy algorithm is then the cheaper way to compute it (a scan instead of a table), which illustrates the trade: **greedy is faster when it is correct, DP is correct on a larger class of problems.**

## 11. Choosing between greedy and DP

Both methods need **optimal substructure**. Greedy additionally needs the **greedy-choice property** (some optimal solution contains the locally best choice) and is proved by an exchange argument (Section 3); it costs a sort plus a scan, O(n log n). DP additionally needs **overlapping subproblems**, a polynomial number of distinct ones, for speed; it is proved by induction on the recurrence, and costs subproblems × work per subproblem, often O(n²) or O(nW).

```mermaid
flowchart TD
    Q["New optimisation problem"] --> S{"Optimal solution contains optimal solutions of smaller problems?"}
    S -- "no" --> OTHER["Redefine the subproblem, or use another method (search, approximation)"]
    S -- "yes" --> G{"Does a local choice have an exchange argument?"}
    G -- "yes" --> GR["Greedy: sort and scan, prove by exchange"]
    G -- "no or unsure" --> D{"Polynomially many distinct subproblems?"}
    D -- "yes" --> DP["Dynamic programming: the recipe of Section 7"]
    D -- "no" --> OTHER
```

**How to read this diagram.** Start at the top and follow the answers downward. The first test is common to both methods: without optimal substructure neither works. The second asks whether a safe local choice exists; "unsure" is treated as "no", because an unproved greedy rule is a guess (249 failing amounts for {1, 3, 4}). The last decides whether DP is affordable: the number of distinct subproblems must be polynomial (with the pseudo-polynomial caveat of Section 8). The thing to notice is that the greedy branch is narrower: interval scheduling is also solved by the DP of section 10, only more slowly, but a greedy proof does not hand you a DP: none of this lecture's tables solves the spanning trees of L12.

The pairs in this lecture mark the dividing line: interval scheduling (greedy) against weighted interval scheduling (DP); fractional against 0/1 knapsack; coin change for {1, 5, 10, 25} (greedy happens to be right) against {1, 3, 4}. Graph algorithms show both roles. In [L12](L12_Shortest_Paths_And_Minimum_Spanning_Trees.md) Kruskal's and Prim's algorithms are greedy, justified by an exchange argument on cuts, while Bellman–Ford is a dynamic program over the number of edges on a path. The repository's [decision checklist](../../../../14_Mental_Models/11_Greedy_vs_DP_Decision.md#the-decision-checklist) and [table of classic problems](../../../../14_Mental_Models/11_Greedy_vs_DP_Decision.md#the-quick-decision-table) are a useful memory aid; verify any entry you rely on with the method of this lecture, and note that its third question ("no future dependency") is informal where the greedy-choice property is exact.

A working procedure for a new problem: (1) write the brute force; (2) test the natural greedy rule against it on thousands of small random instances, as the demo does; (3) a counterexample kills the rule and becomes the first test of the DP; (4) if none appears, try to write the exchange argument, because absence of counterexamples is not a proof; (5) otherwise write the recurrence and check it against the same brute force.

## 12. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Greedy output is plausible but too costly for some inputs only | The rule has no exchange argument; it was tested on friendly cases | Compare with brute force on thousands of small random inputs; keep the smallest failing input | Prove the rule or use the DP; keep the counterexample as a regression test |
| DP is right but runs for minutes | Plain recursion without a cache: exponential calls | Count calls against distinct states (80,233,199 against 225) | Memoise by the full state, or fill a table in dependency order |
| 0/1 knapsack returns the unbounded answer (10 becomes 30 above) | One-dimensional table scanned from low capacity to high | One item, capacity 3 times its weight | Inner loop from W down to wᵢ |
| `StackOverflowError` or endless recursion in a memoised DP | Recursion depth equals the longest dependency chain; or a cyclic definition | Largest n; look for a cycle among the dependency arrows | Bottom-up order; redefine the subproblem so dependencies point to smaller states |
| `OutOfMemoryError` on the table | Pseudo-polynomial size (n·W, n·m) | Compute the entry count first (2000 × 2000 ints is 16 MB; W = 10¹² is not feasible) | Two rows if only the value is needed |
| Reconstructed solution is wrong or missing items | Table rolled to one or two rows, or ties resolved differently in fill and walk back | Compare the reconstructed value with the table's answer | Keep the full table; use the same comparison in both |
| Off-by-one in a string DP on some pairs only | Table indexed by prefix length (n + 1) but characters read as `A[i]` instead of `A[i - 1]` | Empty and one-character strings against brute force | Entries by prefix length; read `A[i - 1]` |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A rule that never failed in thousands of random trials is correct." | A test can show failure but never its absence. Earliest finish survived 5,000 trials and is trusted because of the proof (sections 2 and 3). |
| "Greedy coin change is right or wrong as a rule." | It depends on the denominations: for {1, 5, 10, 25} no amount up to 1,000 fails; for {1, 5, 10, 20, 25}, 195 amounts fail, the first at 40 (section 1). |
| "Memoising speeds up any recursion." | Only a recursion that asks for the same subproblem again gains. Merge sort has no overlap, so a cache gains nothing (section 6). |
| "Huffman gives the shortest possible encoding of a text." | It is optimal among prefix codes that code one symbol at a time; arithmetic coding can beat it (section 5). |
| "In the one-array knapsack the loop direction does not matter." | Scanning capacities upward lets an item be counted again and solves the unbounded problem (sections 8 and 12). |

## Key terms

| Term | Meaning |
| --- | --- |
| Optimal substructure | An optimal solution contains optimal solutions of the subproblems it leaves (section 6). |
| Overlapping subproblems | The recursion asks for the same subproblem many times (section 6). |
| Greedy-choice property | Some optimal solution contains the locally best choice (section 3). |
| Exchange argument | A proof that turns any optimal solution into the greedy one without making it worse (section 3). |
| Memoisation | Recursion with a cache keyed by the subproblem (section 6). |
| Tabulation | Filling the table bottom-up, in dependency order (section 6). |
| Pseudo-polynomial | Time polynomial in the numeric value of the input but exponential in its bit length (section 8). |
| Prefix code | A code in which no codeword begins another, so it is a binary tree with the symbols at the leaves (section 5). |

## 13. The lecture on one page

- **Greedy is a sort and a scan** and is trusted only with an exchange argument. Its one inequality for intervals, f(g) ≤ f(o₁), is the test: earliest start failed in 2,099 of 5,000 trials, shortest first in 309, earliest finish in none, and it is proved.
- **Divisibility decides.** Ratio-greedy is optimal for fractional knapsack and wrong in 1,170 of 5,000 trials for 0/1 knapsack. Huffman's merge of the two rarest symbols is proved optimal among prefix codes, within the limits of section 5.
- **Dynamic programming needs overlap to pay.** The naive recursion made 29,860,703 calls for F(35) where 36 subproblems exist, and 80,233,199 for LCS at n = 14 where 225 exist; the cost becomes subproblems times work each.
- **The recipe** is subproblem, recurrence, base cases, order, answer, reconstruction, cost. Reconstruction re-evaluates the recurrence, so one or two rows keep the value but lose the walk back.
- **O(nW) grows with the value of W:** two more bits multiplied the measured work by about 4.
- **To choose,** test the natural greedy rule against brute force; a failure is the first test of the DP.

## Self-test

1. Someone proposes scheduling from the right: repeatedly keep the compatible interval with the latest start. Is it optimal? Argue with the inequality of section 3. (2, 3)
2. Items (w, v) = (3, 4), (4, 5), (2, 3), capacity 6. Compute the table f(i, c) row by row, name the items by traceback, and give the ratio-greedy value. (4, 8)
3. If W = n², is O(nW) polynomial in the input size? What if W = 2ⁿ? (8)
4. Fill the LCS table for ABCBDAB and BDCABA: give the length, the number of cells, and two different longest subsequences. (9)
5. Jobs (start, finish, weight): (0,4,3), (3,6,5), (5,9,4), (6,10,6), (9,12,3). Compute p(j) and OPT(j), the optimum set, and the weight earliest-finish greedy gets. (10)

<details><summary>Answers with reasons</summary>

1. Yes, it is the mirror of earliest finish. Let g have the latest start and o be the interval of an optimal O with the latest start. Then s(g) ≥ s(o), and every other interval of O finishes by s(o) ≤ s(g), so replacing o by g keeps O compatible and the same size. The same induction follows.
2. Row 1 (item 3,4): 0 0 0 4 4 4 4. Row 2 adds (4,5): 0 0 0 4 5 5 5. Row 3 adds (2,3): 0 0 3 4 5 7 8. So f(3,6) = max(f(2,6), f(2,4) + 3) = max(5, 8) = 8. Traceback: 8 ≠ 5, take item 3, move to (2,4); 5 ≠ 4, take item 2, move to (1,0); done. Items 2 and 3. Ratio-greedy takes the ratio 1.5 item (2,3), then (3,4), cannot fit (4,5), and gets 7.
3. W = n²: the table has n · (n² + 1) cells, a polynomial in n, and the input holds at least n numbers, so yes. W = 2ⁿ: W needs about n bits, but the table has about n · 2ⁿ cells, which no polynomial in the input size bounds.
4. The table has 8 · 7 = 56 cells and L(7,6) = 4. BCBA and BDAB are both common subsequences of length 4, so at a tie either answer is optimal.
5. Sorted by finish, p(1..5) = 0, 0, 1, 2, 3 and OPT(0..5) = 0, 3, 5, 7, 11, 11. Walking back: OPT(5) = OPT(4), so skip job 5; take job 4 (6,10), continue at p(4) = 2, take job 2 (3,6). The optimum is 11. Earliest finish takes jobs 1, 3, 5 and gets 10.

</details>

If all five are right, do [Sheet 7](../exercises/SHEET7_Greedy_And_Dynamic_Programming.md).

**Next:** [Week 14: review, project and exam](../README.md).

## Reading

- Erickson Ch 3 *Dynamic Programming* and Ch 4 *Greedy Algorithms* (read before Sheet 7).
- Repository material used above: [exchange argument](../../../../03_Algorithms/12_Greedy_Algorithms_Complete.md#correctness-the-exchange-argument), [five-question DP derivation](../../../../03_Algorithms/04a_DP_Internals.md#how-to-derive-a-dp-from-scratch--the-part-nobody-teaches), [traceback](../../../../03_Algorithms/04a_DP_Internals.md#-reconstructing-the-solution-traceback), [LCS proof](../../../../03_Algorithms/04a_DP_Internals.md#proof-corner----optimal-substructure-for-lcs), [greedy traps](../../../../14_Mental_Models/11_Greedy_vs_DP_Decision.md#when-greedy-fails--classic-traps).

Chapter titles were checked against the book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the book's.
