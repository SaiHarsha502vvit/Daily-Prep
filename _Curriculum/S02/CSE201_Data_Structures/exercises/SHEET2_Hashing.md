> **Navigation**: [← B2-ADS syllabus](../README.md) · Weeks 4–5 · Lectures: [L04](../lectures/L04_Hashing_Chaining_And_Universal_Hashing.md), [L05](../lectures/L05_Open_Addressing_Probing_And_Deletion.md) · Lab: [Lab 2](../labs/LAB2_Hash_Tables.md)

# Exercise Sheet 2 — Hashing

**How to use this sheet.** Work on paper first, closed book, then compare. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md)) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Every number in the solutions was recomputed by running [`labs/lab2/sheet2_check.py`](../labs/lab2/sheet2_check.py) (Python 3, exercises 1 to 8) and [`labs/lab2/Sheet2Ex9.java`](../labs/lab2/Sheet2Ex9.java) (JDK 8, exercise 9) on Windows 11 with Python 3.13.14 and JDK 1.8.0_211.

---

## Exercise 1 ★ — Chaining arithmetic (outcome 3)

A chaining table has m = 500 buckets and holds n = 1,250 keys. Assume simple uniform hashing. Give (a) the load factor, (b) the expected number of key comparisons for an unsuccessful search, (c) for a successful search (use 1 + α/2 − α/(2n)), and (d) the expected fraction of empty buckets, using the Poisson approximation.

<details><summary>Solution</summary>

(a) α = 1,250 / 500 = **2.5**. (b) An absent key is compared with the whole chain of its bucket: **2.5** comparisons. (c) 1 + 1.25 − 2.5/2,500 = **2.249**. (d) The number of keys per bucket is approximately Poisson with mean α, so the empty fraction is e^(−2.5) ≈ **0.0821**: about 8% of the buckets are empty although the average load is 2.5.

**Grading.** Full: all four parts. Partial: (a) to (c) correct with (d) missing, or (c) given as 1 + α/2 = 2.25 (accepted, the difference is below 0.001 at this n). None: unsuccessful and successful costs swapped, or α computed as m/n.

</details>

## Exercise 2 ★ — Constructing colliding keys (outcome 3)

A table has m = 1,000 buckets and the fixed hash function h(x) = (31 x + 17) mod 1,000. (a) Give five different keys that all hash to bucket 0. (b) How many comparisons does it cost to insert n of them (lookup before each insert, one comparison per node examined), as a formula and for n = 2,000?

<details><summary>Solution</summary>

(a) Solve 31 x + 17 ≡ 0 (mod 1,000), i.e. 31 x ≡ 983. The inverse of 31 modulo 1,000 is 871 (31 · 871 = 27,001 ≡ 1), so x ≡ 983 · 871 ≡ 193 (mod 1,000). Every key of the form 193 + 1,000 j collides: **193, 1193, 2193, 3193, 4193** (confirmed by running the check script). (b) The i-th insert examines the i − 1 nodes already in the chain, so the total is 0 + 1 + … + (n − 1) = **n(n − 1)/2**, which is **1,999,000** for n = 2,000: the same cost as the multiples of 1,000 against x mod 1,000 in the lecture, because an affine function is only a relabelling of the buckets.

**Grading.** Full: five correct keys and the formula. Partial: correct keys with n² or n log n instead of n(n − 1)/2. None: keys that do not collide, or "a prime modulus would prevent this".

</details>

## Exercise 3 ★★ — Rehashing cost (outcomes 2, 3)

A chaining table starts with 4 buckets. Before inserting the (c + 1)-th key it is resized if (c + 1)/m > 0.75, where c is the current number of keys. Every resize rehashes (moves) all c keys. You insert 100 keys. (a) With doubling (m → 2m), list the sizes at which a resize happens and the total number of moves. (b) Prove that the total moves for n inserts with doubling is less than 2n. (c) If instead the table grows by 4 buckets each time, how many resizes and moves result for n = 100, and what does it show?

<details><summary>Solution</summary>

(a) Resizes happen when c = 3, 6, 12, 24, 48 and 96 keys are present (the table goes 4 → 8 → 16 → 32 → 64 → 128 → 256), and the moves are 3 + 6 + 12 + 24 + 48 + 96 = **189** (confirmed by the check script). (b) The resizes happen when the table holds 0.75 m keys for m = 4, 8, 16, …, so the numbers of moves are s, s/2, s/4, … where s ≤ n is the size at the last resize. The sum is s (1 + 1/2 + 1/4 + …) < 2s ≤ 2n. For n = 100 the bound is 200 and the measured value is 189. (c) Growing by a constant gives **33 resizes and 1,683 moves** (final m = 136): about 17 moves per insert already at n = 100, and the cost per insert grows linearly with n, so the total is Θ(n²). Doubling makes each resize pay for itself: the room it creates is as large as the whole table, so the next resize is twice as far away, which is the amortised argument for a dynamic array (L02) again.

**Grading.** Full: (a) with all six sizes and 189, the geometric argument in (b), and the quadratic behaviour in (c). Partial: correct numbers without the proof, or a proof that does not use the doubling of the interval between resizes. None: "doubling is cheaper because it resizes less often" with no count.

</details>

## Exercise 4 ★★ — A universal family by hand (outcome 3)

Let p = 7, m = 3 and H = { h_{a,b}(x) = ((a x + b) mod 7) mod 3 : a ∈ {1, …, 6}, b ∈ {0, …, 6} }, a family of 42 functions. (a) For the keys 0 and 3, for how many of the 42 functions is h(0) = h(3)? Give the probability and compare it with 1/m. (b) Use the proof from L04 to explain the count. (c) Why is the family H' with a = 0 allowed (49 functions) not universal?

<details><summary>Solution</summary>

(a) Enumerating all 42 pairs (a, b) gives **10** collisions, so the probability is 10/42 ≈ **0.238**, below 1/3 = 0.333. (The same count, 10 of 42, holds for every one of the 21 pairs of keys in {0, …, 6}, which the check script confirms.) (b) For x ≠ y, the map (a, b) ↦ (r, s) = ((a x + b) mod 7, (a y + b) mod 7) is a bijection from the 42 functions onto the 42 ordered pairs of *distinct* residues modulo 7. A collision means r ≡ s (mod 3). The residues 0 to 6 fall into classes mod 3 of sizes 3 ({0, 3, 6}), 2 ({1, 4}) and 2 ({2, 5}), so the ordered pairs r ≠ s in the same class number 3·2 + 2·1 + 2·1 = 10. Hence 10/42, and it is at most p(⌈p/m⌉ − 1)/(p(p − 1)) = 7 · 2/42 = 1/3, which is the bound in the proof. (c) With a = 0 the function is the constant (b mod 7) mod 3, which sends every key to the same bucket. Those 7 functions collide for **every** pair, and the other 42 behave as before, so Pr[collision] = (10 + 7)/49 = 17/49 ≈ **0.347 > 1/3** for every pair (confirmed by the check script for the pair 0, 3). The family is not universal, and the only change was allowing one more value of a.

**Grading.** Full: 10 of 42 with the bijection argument, and the failure for a = 0 with a number. Partial: the count without the argument, or the argument without the count. None: "it is universal because the functions look random".

</details>

## Exercise 5 ★★ — Linear probing and tombstones, by hand (outcome 3)

Table of m = 8 slots, h(k) = k mod 8, linear probing (step +1, wrap around), deletion by tombstone. Insert 5, 13, 21, 6, 14 in this order. Then remove 13. (a) Draw the 8 slots. (b) How many probes (slots examined, the last one included) does each of `get(21)`, `get(14)` and `get(22)` need? (c) Insert 29 (which starts at slot 5): where is it stored and after how many probes? (d) An implementation of `put` writes into the first tombstone it meets and stops. Starting again from the table of (a), what does `put(21)` do wrong?

<details><summary>Solution</summary>

(a) 5 goes to slot 5; 13 starts at slot 5 (taken) and goes to 6; 21 goes to 7; 6 starts at slot 6 (taken), 7 (taken) and goes to 0; 14 starts at 6, passes 6, 7, 0 (all taken) and goes to 1. After removing 13: slots 0 to 7 hold **6, 14, ., ., ., 5, x, 21** ('x' is the tombstone at slot 6). (b) `get(21)`: starts at slot 5 (key 5), slot 6 (tombstone: continue), slot 7 (key 21): **3 probes**. `get(14)`: starts at slot 6 (tombstone), 7 (21), 0 (6), 1 (14): **4 probes**. `get(22)`: starts at slot 6 (tombstone), 7, 0, 1, and slot 2 is empty: **5 probes**, key absent. (c) 29 starts at slot 5 (key 5), slot 6 (a tombstone: remember it), 7, 0, 1, and slot 2 is empty, so 29 is absent after **6 probes** and is stored in the remembered tombstone, **slot 6**. (d) `put(21)` starts at 5, meets the tombstone at slot 6 and writes there, **creating a second copy of 21** (slots 6 and 7 both hold it) without ever reaching the real one at slot 7. `size()` grows although the key was already present, and a later `remove(21)` leaves the other copy behind. This is the check named `cluster` in the lab's grader. All of these were reproduced by the check script.

**Grading.** Full: all four parts correct. Partial: (a) and (b) correct, (c) or (d) wrong. None: a table in which the removal emptied slot 6 (that is the naive deletion of L05).

</details>

## Exercise 6 ★★ — Probe sequences (outcome 3)

(a) A table of m = 16 slots uses double hashing with h1(k) = k mod 16 and step h2(k) = 1 + 2 (k mod 7). Give the probe sequence of key 37 and say how many distinct slots it reaches. (b) A second table uses the step h2(k) = k mod 8 instead. Give the sequence of key 36 and say what goes wrong. (c) Give the expected number of probes for an unsuccessful search at α = 0.75 with double hashing and with linear probing.

<details><summary>Solution</summary>

(a) h1(37) = 5 and h2(37) = 1 + 2 · 2 = 5, so the sequence is **5, 10, 15, 4, 9, 14, 3, 8, 13, 2, 7, 12, 1, 6, 11, 0**, all **16** slots, because the step is odd and gcd(5, 16) = 1 (a step of the form 1 + 2j is always odd). (b) h1(36) = 4 and h2(36) = 36 mod 8 = 4, so the sequence is **4, 8, 12, 0, 4, 8, 12, 0, …**, only **4** distinct slots. An insert of this key fails (or loops) as soon as those 4 slots are occupied, although the table may be mostly empty; the step must be odd (or coprime to m), and it must never be 0, which `k mod 8` also allows. (c) Double hashing: 1/(1 − 0.75) = **4.0**. Linear probing: ½ (1 + 1/(1 − 0.75)²) = ½ (1 + 16) = **8.5**.

**Grading.** Full: all three parts, with the reason in (b). Partial: sequences right, no reason. None: confusing the step with the start slot.

</details>

## Exercise 7 ★★★ — How many tombstones can we afford? (outcomes 3, 10)

A table has m = 1,024 slots and 256 live keys. Model it by idealised double hashing, where an unsuccessful search costs 1/(1 − β) probes with β = (live + tombstones)/m. (a) How many probes does an unsuccessful search cost with 0, 256 and 512 tombstones? (b) The service level requires at most 4 probes for an absent key. After how many tombstones must you rebuild? (c) A rebuild scans all 1,024 slots and re-inserts the 256 live keys. If every `remove` creates a tombstone and no insert reuses one, what is the amortised number of slot reads per `remove` caused by rebuilding, at the threshold of (b)? (d) For linear probing at the same three values, what do the probes become?

<details><summary>Solution</summary>

(a) β = 0.25, 0.50, 0.75, so **1.33, 2.00, 4.00** probes. (b) 1/(1 − β) ≤ 4 gives β ≤ 0.75, so live + tombstones ≤ 768, that is at most **512 tombstones**: rebuild when the 513th would appear (the rule of the lab: rebuild before live + dead exceeds a fixed fraction of the table). (c) A rebuild occurs once per 512 removals and reads 1,024 slots of the old table and writes 256 into the new one, about 1,024 + 256 = 1,280 slot touches, so **1,280/512 = 2.5** per `remove`, a constant: this is the amortised O(1) of the geometric/periodic argument, and it shrinks if the threshold is larger or the table is sparser. (d) With linear probing, ½ (1 + 1/(1 − β)²) gives **1.39, 2.50 and 8.50**: the same threshold, 512 tombstones, would cost twice as many probes, so linear probing needs a lower threshold to meet the same service level. For 4 probes it needs 1/(1 − β)² ≤ 7, so β ≤ 1 − 1/√7 ≈ 0.622: live + tombstones ≤ 636, i.e. at most **380 tombstones** (the check script prints the same number).

**Grading.** Full: all four parts, with the threshold from the formula. Partial: (a) and (b) correct with (c) or (d) missing. None: treating tombstones as free because they hold no key.

</details>

## Exercise 8 ★★★ — A cuckoo insert that cannot finish (outcome 3)

Two tables T1 and T2 with 4 slots each; each key has two hash values (h1, h2). Three keys A, B and C all have (h1, h2) = (1, 2). (a) Insert A, B, C in this order with the standard cuckoo insertion. What happens to C? (b) Explain why this is unavoidable, not bad luck. (c) What should the table do, and what is the probability that this happens for three random keys in tables of r slots?

<details><summary>Solution</summary>

(a) A goes to T1[1]. B takes T1[1] and evicts A, which goes to T2[2]: one eviction. C takes T1[1] and evicts B, which goes to T2[2] and evicts A, which goes to T1[1] and evicts C, which goes to T2[2] and evicts B, and so on: **the chain never ends**; with a bound of 16 evictions the key in hand is left homeless (the check script prints the state after the bound). (b) A key can live only at T1[h1] or at T2[h2]. Three keys with the same (h1, h2) have only **two** slots between them, T1[1] and T2[2], so no assignment exists (pigeonhole), whatever the insertion order. (c) Give up after the eviction bound and **rebuild** with new hash functions (and larger tables if the load is high). For three given keys, the probability that all three have the same pair (h1, h2) is (1/r²) · (1/r²) = 1/r⁴: the first key fixes the pair and each of the other two matches it with probability 1/r². For r = 4 that is 1/256, and it falls quickly as r grows. Bad cycles of other kinds (more keys than slots in a connected group) are what limit the load to about 0.5 in the lecture's measurement.

**Grading.** Full: the eviction trace showing a cycle, the pigeonhole reason, rebuild with new functions. Partial: the trace without the reason, or the reason without the trace. None: "increase maxLoop", which never helps for a pigeonhole conflict.

</details>

## Exercise 9 ★★★ — The cost of a bad `hashCode` in the JDK (outcomes 3, 10)

A program on JDK 8 stores n = 64,000 objects of a class `Key` in a `HashMap<Key, Integer>`. `Key.hashCode()` returns `id & 15`, so there are only 16 distinct hash codes and each of the 16 bins gets 4,000 keys. (a) If `Key` does **not** implement `Comparable`, about how many calls of `equals` does a `get` of an existing key need on average? (b) If `Key` implements `Comparable<Key>` (by `id`), about how many comparison calls (`equals` plus `compareTo`) does a `get` need? (c) Name the two JDK mechanisms that are working here and one that is not.

<details><summary>Solution</summary>

(a) The table is large enough for the bins to be trees (it has 131,072 buckets, read by reflection), but a tree bin needs an ordering of the keys to navigate; with equal hash codes and no `Comparable`, the lookup has to examine nodes of the bin one after another, so the average is about **half the bin, about 2,000 `equals` calls**. Measured: **2,020.6** per `get` over 1,000 gets. (b) With `Comparable` keys the tree is ordered, so a `get` follows one root-to-leaf path of a balanced tree, about log₂ 4,000 ≈ 12 levels. Measured: **12.4 `equals` + 11.4 `compareTo`** calls per `get`, about 24 calls in all: roughly **85 times fewer** than (a). (c) At work: the **bin growth to a tree** (a bin of at least 8 nodes in a table of at least 64 buckets becomes a red-black tree) and the **table doubling** to 131,072 buckets by load factor 0.75, which does not help because all keys sit in 16 bins. Not at work: any randomisation of the hash: JDK 8 has no hash seed, and `id & 15` is a fixed function with at most 16 distinct values, so the tree bin only limits the damage and the `Comparable` implementation is what turns it from Θ(n) into Θ(log n).

**Grading.** Full: about 2,000 for (a) (accepting 1,500 to 2,500 with reasoning of "half a bin"), about 12 to 25 for (b), and both mechanisms named. Partial: right order of magnitude with no mechanism. None: answering that both cost O(1).

</details>

---

**Self-check before the exam.** You should be able to do Exercises 1, 3, 5 and 7 in under 10 minutes each without looking at the solutions.
