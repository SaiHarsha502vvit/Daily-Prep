> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 13 · Lecture: [L13 Greedy algorithms and dynamic programming](../lectures/L13_Greedy_Algorithms_And_Dynamic_Programming.md)

# Exercise Sheet 7 — Greedy Algorithms and Dynamic Programming

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md): outcome 9 is "design algorithms with greedy choice and dynamic programming, and prove a greedy choice correct or show why it fails", outcome 1 is analysis in the RAM model, outcome 10 is comparing by counted operations) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Every number in a solution was reproduced by running [`../labs/l13/sheet7_check.py`](../labs/l13/sheet7_check.py) (run `python sheet7_check.py`; it prints the computed answers of each exercise, cross-checks every optimum by brute force, and ends with `all sheet 7 answers reproduced`). Verified on Windows 11 with Python 3.13.

---

## Exercise 1 ★ — Finding a greedy counterexample (outcome 9; L13 §1)

A country issues coins of value 1, 6 and 10. (a) Find the smallest amount for which "largest coin first" is not optimal, and give both solutions. (b) Compute the table opt(a) = fewest coins for a, for a = 0, …, 12, with the recurrence opt(a) = 1 + min over coins c ≤ a of opt(a − c). (c) A colleague tests the coins 1, 2, 5, 10, 20, 50 on every amount from 1 to 1000 and finds no failure. What does this show, and what does it not show?

<details><summary>Solution</summary>

(a) Test the amounts in increasing order. For 1 to 5 only the coin 1 exists; 6 to 9 are 6 + (1s) and cannot be done better; 10 and 11 are 10 (+ 1). For **12** greedy takes 10 + 1 + 1 (**3 coins**) while 6 + 6 uses **2 coins**. The same pattern recurs (greedy fails for 54 of the amounts 1..100).

(b) opt(0..12) = 0, 1, 2, 3, 4, 5, 1, 2, 3, 4, 1, 2, 2. Example: opt(12) = 1 + min(opt(11), opt(6), opt(2)) = 1 + min(2, 1, 2) = 2, and the minimum comes from the coin 6.

(c) It shows that greedy was optimal on 1000 amounts, which is evidence. It does not show optimality for all amounts, since a counterexample may be larger than the tested range, and the set of amounts is infinite. A proof needs an argument about the structure of the denominations (for example an exchange argument for each coin); without one, the safe implementation is the DP of (b).

**Grading.** Full: 12 with both solutions, the table of (b), and the distinction between evidence and proof in (c). Partial: 12 found but the table has one or two wrong entries, or (c) only says "probably fine". None: a counterexample that is not a counterexample (an amount for which greedy is optimal) or an answer to (c) claiming that 1000 tests prove the claim.

</details>

## Exercise 2 ★ — Interval scheduling by hand (outcome 9; L13 §2)

Eight activities (half-open intervals): [0,2), [1,7), [2,8), [3,5), [3,9), [5,8), [7,9), [8,10). Run the three greedy rules "earliest finish first", "earliest start first" and "shortest first" (ties broken by earlier start) and list what each keeps. What is the maximum number of compatible activities? Which rule is optimal here, and is that enough to trust it?

<details><summary>Solution</summary>

*Earliest finish.* Order by finish: [0,2), [3,5), [1,7), [2,8), [5,8), [7,9), [3,9), [8,10). Keep [0,2); [3,5) starts at 3 ≥ 2, keep; [1,7) and [2,8) start before 5, skip; [5,8) starts at 5 ≥ 5, keep; [7,9) and [3,9) start before 8, skip; [8,10) starts at 8 ≥ 8, keep. **Four activities: [0,2), [3,5), [5,8), [8,10).**

*Earliest start.* Order by start: [0,2), [1,7), [2,8), [3,5), [3,9), [5,8), [7,9), [8,10). Keep [0,2); [1,7) overlaps; [2,8) starts at 2, keep; everything starting before 8 overlaps it; [8,10) keep. **Three: [0,2), [2,8), [8,10).** The long activity [2,8) blocks [3,5) and [5,8).

*Shortest first.* The four activities of length 2 come first: [0,2), [3,5), [7,9), [8,10) in start order; then [5,8) of length 3. Keep [0,2), [3,5), [7,9); [8,10) overlaps [7,9); [5,8) overlaps [7,9). **Three: [0,2), [3,5), [7,9).**

The maximum is **4** (brute force over all 256 subsets). Earliest finish is optimal here, but one instance proves nothing: the other two rules are also correct on many instances, and only an exchange argument (L13 §3) shows that earliest finish is correct on all of them.

**Grading.** Full: all three runs with the tie handling visible, the optimum 4, and the remark that the proof is the exchange argument. Partial: two of the three runs correct; or all correct but no statement about proof. None: a run that does not check compatibility against the last kept interval, or keeping overlapping intervals.

</details>

## Exercise 3 ★★ — An exchange argument: shortest processing time first (outcome 9; L13 §3)

A single machine must run n jobs one after another, job j taking time pⱼ. If the jobs are run in some order, the **completion time** of a job is the moment it ends, and the cost of the order is the sum of the completion times. (a) For p = (4, 2, 7, 1, 3) compute the cost of running the jobs shortest first, and of longest first. (b) Prove that shortest first is optimal, using an exchange argument. (c) Now each job also has a weight wⱼ, and the cost is Σ wⱼ · (completion time of j). Show that shortest-first is *not* optimal, with a counterexample of two jobs, and say which rule the exchange argument suggests instead. Check it on the jobs (p, w) = (3,1), (2,4), (4,2), (1,1).

<details><summary>Solution</summary>

(a) Shortest first runs 1, 2, 3, 4, 7 with completion times 1, 3, 6, 10, 17: cost **37**. Longest first runs 7, 4, 3, 2, 1 with completion times 7, 11, 14, 16, 17: cost **65**. (Brute force over all 120 orders confirms that 37 is the minimum.)

(b) Take any optimal order and suppose it is not sorted by pⱼ. Then it contains two *adjacent* jobs i, j, with i directly before j, and pᵢ > pⱼ (otherwise the order would be non-decreasing). Let t be the time at which i starts. Before the swap the two completion times are (t + pᵢ) and (t + pᵢ + pⱼ), total 2t + 2pᵢ + pⱼ. After swapping i and j they are (t + pⱼ) and (t + pⱼ + pᵢ), total 2t + 2pⱼ + pᵢ. Every other job finishes at the same time as before: jobs before the pair are untouched, and jobs after it start at t + pᵢ + pⱼ either way. The cost changes by (2pⱼ + pᵢ) − (2pᵢ + pⱼ) = **pⱼ − pᵢ < 0**, so the swapped order is strictly cheaper, contradicting optimality. Hence an optimal order has no adjacent pair with pᵢ > pⱼ, so it is sorted by pⱼ (a sequence with no adjacent inversion is non-decreasing). Orders sorted by p differ only in the placement of equal times, which does not change the cost. So shortest first is optimal. ∎

(c) Two jobs (p, w) = (1, 1) and (2, 10). Shortest first: completion times 1 and 3, cost 1·1 + 10·3 = **31**. The other order: completion times 2 and 3, cost 10·2 + 1·3 = **23**. In the weighted swap, the change from placing i before j to j before i is wⱼ·pᵢ − wᵢ·pⱼ: i before j is better exactly when pᵢ/wᵢ < pⱼ/wⱼ. So the right rule is to **sort by the ratio p/w, smallest first** (the exchange argument again, with the new inequality). On (3,1), (2,4), (4,2), (1,1): the ratios are 3, 0.5, 2, 1, giving the order (2,4), (1,1), (4,2), (3,1) with completion times 2, 3, 7, 10 and cost 8 + 3 + 14 + 10 = **35**; shortest first gives the order (1,1), (2,4), (3,1), (4,2) with cost 1 + 12 + 6 + 20 = **39**; brute force over all 24 orders confirms that 35 is the minimum.

**Grading.** Full: the adjacent-swap computation showing that the cost changes by pⱼ − pᵢ, the conclusion that an optimal order has no adjacent inversion, the two-job counterexample, and the ratio rule with its numbers. Partial: correct swap computation but no argument that every non-sorted order contains an adjacent inversion; or counterexample without the corrected rule. None: "shorter jobs should go first because that is intuitive", or a proof that only shows shortest-first is better than longest-first.

</details>

## Exercise 4 ★★ — Huffman coding by hand (outcome 9; L13 §5)

Symbols a, b, c, d, e, f have frequencies 30, 25, 20, 10, 8, 7 (per 100 symbols). (a) Run Huffman's algorithm and list each merge. (b) Give the codeword lengths and the cost in bits per 100 symbols, and compare with a fixed-length code. (c) For the frequencies 1, 1, 2, 2 find two different optimal trees. (d) State one thing about Huffman coding that the proof of L13 §5 does not establish.

<details><summary>Solution</summary>

(a) Merges, always taking the two smallest: 7 + 8 = 15; then the smallest two of {30, 25, 20, 10, 15} are 10 and 15: 10 + 15 = 25; the nodes are {30, 25, 20, 25}, so merge 20 + 25 = 45 (one of the 25s; the tie is broken by age here); the nodes are {30, 25, 45}: 25 + 30 = 55; finally 45 + 55 = 100. That is n − 1 = **5 merges**.

(b) Code lengths: a, b, c at depth 2, d at depth 3, e and f at depth 4: lengths **2, 2, 2, 3, 4, 4**. Cost = 30·2 + 25·2 + 20·2 + 10·3 + 8·4 + 7·4 = 60 + 50 + 40 + 30 + 32 + 28 = **240 bits per 100 symbols**, against 3 · 100 = **300** for a fixed 3-bit code (a saving of 20%). A search over every length vector that forms a full binary tree with six leaves finds no cost below 240.

(c) Merge 1 + 1 = 2, leaving 2, 2, 2. If the two original 2s are merged, then the result 4 with the node 2 gives all four symbols depth 2: lengths 2, 2, 2, 2, cost 2 + 2 + 4 + 4 = **12**. If the merged node joins one original 2, the lengths are 3, 3, 2, 1 for the symbols (1, 1, 2, 2) and the cost is 3 + 3 + 4 + 2 = **12**. The two trees are different (their depths differ) and have the same cost.

(d) Any one of: that no uniquely decodable code, not just prefix code, can beat it; its relation to the entropy bound; that it is optimal for a distribution other than the one counted; that it beats codes that are not symbol by symbol (arithmetic coding). The proof only covers prefix codes built symbol by symbol for the given frequencies.

**Grading.** Full: all five merges, the lengths and the cost 240 with the comparison, two trees of equal cost in (c), and a correct limitation in (d). Partial: tree built correctly but cost miscounted (frequencies times depths, not leaves times depths), or (c) giving two trees with different costs. None: always merging the two *largest* nodes, or reporting the code lengths without the cost.

</details>

## Exercise 5 ★★ — Designing a DP: edit distance with reconstruction (outcome 9; L13 §7, §9)

The **edit distance** between two strings is the fewest operations (insert a character, delete a character, replace a character by another) that turn the first into the second. Design a dynamic program for the strings GARDEN and HARVEST: (a) define the subproblem in a sentence; (b) give the recurrence and base cases; (c) give an order of evaluation; (d) fill the table and read the answer; (e) reconstruct one optimal edit script; (f) how many table entries are there, and how many rows of the table are needed if only the distance is wanted?

<details><summary>Solution</summary>

(a) D(i, j) = the edit distance between the first i characters of GARDEN and the first j characters of HARVEST.

(b) The last operation that ends the transformation of A[1..i] into B[1..j] is one of: delete A[i] (then D(i − 1, j) + 1); insert B[j] (D(i, j − 1) + 1); or match/replace A[i] with B[j] (D(i − 1, j − 1), plus 1 if A[i] ≠ B[j]). So D(i, j) = min(D(i − 1, j) + 1, D(i, j − 1) + 1, D(i − 1, j − 1) + [A[i] ≠ B[j]]). **Base:** D(i, 0) = i (delete everything), D(0, j) = j (insert everything).

(c) Row by row from i = 1, and left to right inside the row: every entry then comes after its three inputs (above, left, diagonal).

(d) The table (rows: empty, G, A, R, D, E, N; columns: empty, H, A, R, V, E, S, T):

```text
 0  1  2  3  4  5  6  7
 1  1  2  3  4  5  6  7
 2  2  1  2  3  4  5  6
 3  3  2  1  2  3  4  5
 4  4  3  2  2  3  4  5
 5  5  4  3  3  2  3  4
 6  6  5  4  4  3  3  4
```

The distance is the bottom-right entry, **4**.

(e) Walk back from (6, 7). Prefer the diagonal when D(i, j) = D(i − 1, j − 1) + [A[i] ≠ B[j]], else delete or insert. (6, 7): N against T, 4 = D(5, 6) + 1 = 3 + 1, so replace N by T; (5, 6): E against S: D(5,6) = 3, diagonal would be D(4,5) + 1 = 4, not equal; the entry above plus 1 is D(4,6) + 1 = 5, not equal; the entry to the left plus 1 is D(5,5) + 1 = 2 + 1 = 3, so insert S; (5, 5): E and E match, keep; (4, 4): D against V, replace; (3, 3) and (2, 2): R and A match, keep; (1, 1): G against H, replace. Read forward: **replace G by H, keep A, keep R, replace D by V, keep E, insert S, replace N by T**, four operations, giving HARVEST. Other optimal scripts may exist; a script is correct if it has four operations and turns GARDEN into HARVEST.

(f) The table has (n + 1)(m + 1) = 7 · 8 = **56** entries, of which n · m = 42 are computed by the recurrence. Each entry reads only the row above and the current row, so **two rows** (m + 1 = 8 entries each) suffice for the distance alone; the script of (e) needs the full table.

**Grading.** Full: a subproblem stated in words, all three transitions with base cases, a valid order, the correct table and distance 4, a script of four operations that really transforms GARDEN into HARVEST, and the 56 / two-row answer. Partial: correct recurrence and distance but no reconstruction, or a script whose operations do not add up to the distance. None: a recurrence that lacks one of the three operations, or computing the longest common subsequence instead.

</details>

## Exercise 6 ★★ — Pseudo-polynomial time (outcome 9; L13 §8)

(a) Solve the 0/1 knapsack instance with items (weight, value) = (5, 10), (4, 40), (6, 30), (3, 50) and W = 10 by the table f(i, c) of L13 §8; give the optimum and the chosen items. (b) A warehouse has n = 50 items and W = 10⁹. How many table cells does the DP compute, and how many bytes does one row of `int` entries need? (c) How many bits does it take to write W = 10⁹ in binary, and what does writing W with one more bit do to the work? (d) Explain why O(nW) is not a polynomial-time algorithm, and name a condition on the instance under which the same algorithm is polynomial.

<details><summary>Solution</summary>

(a) Rows f(i, 0..10):

```text
row 0  0 0 0 0  0  0  0  0  0  0  0
row 1  0 0 0 0  0 10 10 10 10 10 10
row 2  0 0 0 0 40 40 40 40 40 50 50
row 3  0 0 0 0 40 40 40 40 40 50 70
row 4  0 0 0 50 50 50 50 90 90 90 90
```

The optimum is f(4, 10) = **90**. Traceback: f(4, 10) = 90 differs from f(3, 10) = 70, so item 4 is taken and the capacity drops to 10 − 3 = 7; f(3, 7) = 40 equals f(2, 7) = 40, so item 3 is not taken; f(2, 7) = 40 differs from f(1, 7) = 10, so item 2 is taken, capacity 3; f(1, 3) = f(0, 3) = 0, so item 1 is not taken. The items are **2 and 4** (weight 4 + 3 = 7, value 40 + 50 = 90).

(b) n(W + 1) = 50 · 1,000,000,001 = **50,000,000,050** cells (row 0 is the base case). One row of W + 1 `int` entries needs 4 · 1,000,000,001 = **4,000,000,004 bytes**, about 4 GB, so even the space-saving version needs a machine with several gigabytes, and the full table would be 50 times larger.

(c) 10⁹ lies between 2²⁹ = 536,870,912 and 2³⁰, so it needs **30 bits**. Writing W with one more bit, that is doubling it, adds one bit to the input and **doubles** the number of cells.

(d) A running time is polynomial if it is bounded by a polynomial in the **number of bits of the input**. W is stored in about log₂ W bits, so W = 2^(bits) is *exponential* in the input size, and O(nW) = O(n · 2^bits) is exponential in the number of bits; it is called pseudo-polynomial because it is polynomial in the *value* W. The same algorithm is polynomial when W is bounded by a polynomial in n, for example W ≤ n²: for n = 20 that is at most 20 · 401 = **8,020** cells. (Equivalently if the numbers were written in unary.)

**Grading.** Full: the table and 90 with items 2 and 4, the cell and memory counts, 30 bits, and an explanation that distinguishes value from bit length. Partial: correct optimum without the traceback, or the explanation saying only "W can be large". None: calling O(nW) polynomial because it is a product, or a claim that the DP "solves knapsack in polynomial time".

</details>

## Exercise 7 ★★★ — Exam-level: weighted interval scheduling (outcome 9; L13 §2, §10)

Jobs (start, finish, weight): (0,4,5), (1,3,3), (2,6,12), (4,7,4), (5,9,6), (6,10,8), (8,11,3), (9,12,7). Intervals are half-open; choose pairwise disjoint jobs of maximum total weight. (a) Show that "earliest finish first" is not optimal here. (b) Sort the jobs by finish time and compute p(j) for each. (c) Compute OPT(0..8) with the recurrence OPT(j) = max(OPT(j − 1), wⱼ + OPT(p(j))). (d) Reconstruct an optimal set. (e) State the running time and the space; what changes if all weights are 1? (f) Prove that the recurrence is correct (both inequalities).

<details><summary>Solution</summary>

(a) Earliest finish first keeps (1,3,3), (4,7,4), (8,11,3): total weight **10**. The set {(2,6,12), (6,10,8)} has weight 20, so the rule is far from optimal: the exchange argument of L13 §3 preserves the *number* of jobs, not the weight.

(b) Sorted by finish (ties by start): (1,3,3), (0,4,5), (2,6,12), (4,7,4), (5,9,6), (6,10,8), (8,11,3), (9,12,7), numbered 1 to 8. p(j) is the largest index i < j whose finish is at most the start of j: **p(1..8) = 0, 0, 0, 2, 2, 3, 4, 5.** For example job 4 starts at 4, jobs 1 and 2 finish by 3 and 4, job 3 finishes at 6, so p(4) = 2.

(c) **OPT(0..8) = 0, 3, 5, 12, 12, 12, 20, 20, 20.** For instance OPT(3) = max(OPT(2), 12 + OPT(0)) = max(5, 12) = 12; OPT(6) = max(OPT(5), 8 + OPT(3)) = max(12, 20) = 20; OPT(8) = max(OPT(7), 7 + OPT(5)) = max(20, 19) = 20.

(d) From j = 8: OPT(8) = OPT(7), skip job 8; OPT(7) = OPT(6), skip 7; OPT(6) = 20 ≠ OPT(5) = 12, take job 6 = (6,10,8) and continue at p(6) = 3; OPT(3) = 12 ≠ OPT(2) = 5, take job 3 = (2,6,12) and continue at p(3) = 0. The optimal set is **{(2,6,12), (6,10,8)}** with weight **20** (brute force over all 256 subsets agrees).

(e) Sorting takes O(n log n); each p(j) is found by binary search in O(log n); the table has n + 1 entries filled in O(1) each: **O(n log n) time, O(n) space** (the p array and the table). With all weights 1 the problem is plain interval scheduling and the DP returns the same size as earliest-finish greedy, but the greedy algorithm needs only the sort and a scan, with O(1) extra space.

(f) *≤:* an optimal set S for jobs 1..j either avoids job j, then it is a feasible set for 1..j − 1, so its weight is at most OPT(j − 1); or contains j, then the other jobs of S are compatible with j and belong to 1..j − 1, hence to 1..p(j) (jobs p(j) + 1 .. j − 1 overlap j), so S − {j} has weight at most OPT(p(j)), and S has weight at most wⱼ + OPT(p(j)). *≥:* an optimal set for 1..j − 1 is feasible for 1..j, giving OPT(j) ≥ OPT(j − 1); an optimal set for 1..p(j) plus job j is feasible, since all of 1..p(j) finish by the start of j, giving OPT(j) ≥ wⱼ + OPT(p(j)). Therefore OPT(j) equals the maximum. ∎

**Grading.** Full: counterexample with both weights, correct p and OPT lists, an optimal set that is feasible and has weight 20, the complexity with the binary search, and both directions of the proof. Partial: all numbers right but (f) proves only one inequality or does not use p(j); or a correct table with a reconstruction that does not follow p(j). None: sorting by weight and scanning greedily, or a recurrence that does not skip jobs overlapping j.

</details>

## Exercise 8 ★★★ — Exam-level: fractional versus 0/1 knapsack, greedy and DP together (outcome 9; L13 §4, §8)

Items (weight, value): (5, 14), (4, 10), (3, 8), (6, 15); capacity W = 10. (a) Prove by an exchange argument that for the *fractional* knapsack, taking items in order of decreasing ratio value/weight is optimal. (b) Compute the greedy value for whole items, the fractional optimum, and the 0/1 optimum for this instance. (c) Fill the DP table for the 0/1 problem and reconstruct the optimal set. (d) For n = 100 items and W = 10⁶, how many cells does the table have, and how much memory do the full table and a single row need, at four bytes per entry? (e) A bakery sells flour by the kilogram and ovens by the unit: which algorithm is right for each, and why?

<details><summary>Solution</summary>

(a) Number the items in order of decreasing ratio. Let g be the greedy solution (fill items in this order, the last one possibly partially) and let x be an optimal solution, with xᵢ ∈ [0, 1] the fraction of item i taken. If the items together weigh at most W, both take everything. Otherwise we may assume x fills the capacity exactly (adding more of any item never lowers the value). Suppose x ≠ g and let i be the first index with xᵢ ≠ gᵢ; since greedy takes as much as possible of the earlier items, gᵢ > xᵢ. Because x fills the truck and agrees with g before i, x must carry some weight of a later item j > i (otherwise it would weigh less than g, which fills the truck). Move a weight δ = min(wⱼxⱼ, wᵢ(gᵢ − xᵢ)) from item j to item i. The total weight is unchanged and the value changes by δ · (vᵢ/wᵢ − vⱼ/wⱼ) ≥ 0, since i comes before j in the ratio order. The new solution is still optimal and agrees with g on a longer prefix (xᵢ = gᵢ, or xⱼ has been emptied). Repeating, x becomes g without loss, so g is optimal. ∎

(b) Ratios: 14/5 = 2.8, 8/3 ≈ 2.67, 10/4 = 2.5, 15/6 = 2.5. Whole items in ratio order: take (5,14) (weight 5), take (3,8) (weight 8), (4,10) does not fit (12 > 10), (6,15) does not fit: **value 22**. Fractional: the same two items, then 2 of the 4 units of weight of the item (4,10): 22 + 5 = **27**. The 0/1 optimum is **25**, the items (4,10) and (6,15) of total weight 10. So 22 < 25 ≤ 27: ratio greedy is not optimal for whole items, and the fractional value is an upper bound.

(c) f(i, c) for c = 0..10:

```text
row 0  0 0 0 0  0  0  0  0  0  0  0
row 1  0 0 0 0  0 14 14 14 14 14 14
row 2  0 0 0 0 10 14 14 14 14 24 24
row 3  0 0 0 8 10 14 14 18 22 24 24
row 4  0 0 0 8 10 14 15 18 22 24 25
```

Traceback from (4, 10): 25 ≠ f(3, 10) = 24, so item 4 (6, 15) is taken, capacity 4; f(3, 4) = 10 = f(2, 4), so item 3 is skipped; f(2, 4) = 10 ≠ f(1, 4) = 0, so item 2 (4, 10) is taken, capacity 0. The set is **items 2 and 4**, value 25.

(d) n(W + 1) = 100 · 1,000,001 = **100,000,100** cells. The full table has (n + 1)(W + 1) = 101 · 1,000,001 entries, which at four bytes is **404,000,404 bytes** (about 404 MB); one row needs 4 · 1,000,001 = **4,000,004 bytes** (about 4 MB), but the single row cannot give the traceback of (c).

(e) Flour is divisible, so the exchange argument of (a) applies: the ratio-greedy algorithm, O(n log n), is optimal. Ovens are indivisible, so (b) shows greedy can lose; use the DP, O(nW), which is pseudo-polynomial but fine for W = 10⁶. The deciding property is whether weight can be moved between items in arbitrary amounts.

**Grading.** Full: a complete exchange argument in (a) that shows the swap keeps the weight and does not lose value, the three numbers 22, 27 and 25, the table and traceback, the counts in (d), and the divisibility explanation in (e). Partial: (a) as an informal "best ratio first" without the swap, or a correct table with a traceback that does not agree with it. None: using the ratio rule for the 0/1 problem and reporting 22 as the optimum, or a proof by one example.

</details>
