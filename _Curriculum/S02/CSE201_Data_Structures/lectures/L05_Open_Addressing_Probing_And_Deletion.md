> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 5 · Lab: [Lab 2](../labs/LAB2_Hash_Tables.md) · Exercises: [Sheet 2](../exercises/SHEET2_Hashing.md)

# L05 — Hashing II: Open Addressing, Probing and Deletion

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) state the invariant of open addressing and show how a lookup uses it; (2) generate linear, quadratic and double-hashing probe sequences and say when each visits every slot; (3) derive the expected probe counts of idealised open addressing and compare them with measured counts for each scheme; (4) explain clustering from the measurements; (5) show with a concrete table why naive deletion breaks lookups, and use tombstones or backward shifting correctly; (6) describe cuckoo hashing and say at which load it stops working; (7) choose between chaining and probing for a stated workload. |
| **Prerequisites** | L04 (hash functions, load factor, chaining, rehashing), L02 (amortised analysis) |
| **Reading** | algs4 §3.4 *Hash Tables*; ODS Ch 5 *Hash Tables* |
| **Time** | 2 hours lecture, 4 hours reading and lab |
| **Verified on** | Every number below was produced on Windows 11 Home (10.0.26200), JDK 1.8.0_211 (HotSpot 64-bit). The graded part of Lab 2 uses Python 3.13.14. The programs are in [`../labs/lab2/`](../labs/lab2/); compile and run each with `javac X.java` then `java X`. |

---

## 1. Why leave the linked lists

Chaining (L04) pays for every stored key with a node: an object header, a `next` pointer, and a trip through memory that the processor cannot predict. The load factor can exceed 1, which is convenient, but each lookup chases pointers. **Open addressing** removes the lists and stores every entry in the bucket array itself. A table of m slots holds n ≤ m entries, so α = n/m ≤ 1 is now a hard limit, not a knob.

When two keys want the same slot, the second one needs somewhere else to go. Open addressing defines, for every key k, a **probe sequence** s(k, 0), s(k, 1), s(k, 2), … of slot numbers; we try them in order and take the first suitable slot. Two operations follow directly.

- **Insert k**: probe s(k, 0), s(k, 1), … until a slot is *empty*, and store the entry there.
- **Lookup k**: probe the same sequence; stop with success at a slot that holds k, or with failure at the first *empty* slot.

The failure rule carries the whole structure. It is correct because of one invariant:

> **Invariant (reachability).** For every stored key k, every slot s(k, 0), …, s(k, j − 1) before the slot s(k, j) that holds k is non-empty.

When k was inserted, those earlier slots were occupied (otherwise k would have taken one of them), and as long as nothing ever empties a slot, they stay occupied. So a lookup that meets an empty slot knows that k cannot be further along its sequence: if it were, the invariant would be violated. Section 5 is about what happens when something does empty a slot.

```mermaid
flowchart TD
    S["lookup k: i = 0"] --> P["look at slot s(k, i)"]
    P --> Q{"what is in the slot?"}
    Q -->|"empty"| F["stop: k is not in the table"]
    Q -->|"holds key k"| H["stop: found, return the value"]
    Q -->|"holds another key, or a tombstone"| N["i = i + 1"]
    N --> P
```

**How to read this diagram.** Follow the loop: look at the slot, decide, and either stop or step to the next slot of the sequence. There are exactly two ways to stop: an **empty** slot (the key is absent) or a **match** (the key is present). The third answer, "another key or a tombstone", never stops the search. The thing to notice is the word *tombstone* in the bottom box; it is explained in Section 5, and it is the entire reason that deletion is the hard part of open addressing.

## 2. Three probe sequences

Let m = 2ᵏ be the number of slots (a power of two, so that "mod m" is a bit mask), and let h(k) be the key's hash value. The three standard sequences differ only in how they step.

| Scheme | s(k, i) | Needs |
| --- | --- | --- |
| **Linear probing** | h(k) + i | nothing |
| **Quadratic probing** | h(k) + i(i + 1)/2 | the triangular-number form, on a power-of-two table |
| **Double hashing** | h(k) + i · g(k) | a second hash g(k) that is **odd** |

(all taken mod m). The code is one line each ([`ProbeCurves.java`](../labs/lab2/ProbeCurves.java)):

```java
static final Scheme LINEAR    = (k, i) -> (fmix(k) + i) & MASK;
static final Scheme QUADRATIC = (k, i) -> (fmix(k) + (i * (i + 1)) / 2) & MASK;
static final Scheme DOUBLE    = (k, i) -> (fmix(k) + i * (fmix(k ^ 0x9E3779B9) | 1)) & MASK;   // "| 1" makes the step odd
```

Here `fmix` is a 32-bit mixing function (the finalizer of MurmurHash3), standing in for a good hash. A probe sequence is only useful if it can reach **every** slot, because otherwise an insert might fail while the table still has room. [`ProbeSeq.java`](../labs/lab2/ProbeSeq.java) prints the first 16 probes of each scheme in a table of 16 slots, starting from slot 3, including two variants that go wrong:

```text
m = 16, start slot 3, first 16 probes:
  linear (+i)            3 4 5 6 7 8 9 10 11 12 13 14 15 0 1 2   -> 16 distinct slots
  quadratic i*i          3 4 7 12 3 12 7 4 3 4 7 12 3 12 7 4   -> 4 distinct slots
  quadratic i(i+1)/2     3 4 6 9 13 2 8 15 7 0 10 5 1 14 12 11   -> 16 distinct slots
  double, step 5 (odd)   3 8 13 2 7 12 1 6 11 0 5 10 15 4 9 14   -> 16 distinct slots
  double, step 6 (even)  3 9 15 5 11 1 7 13 3 9 15 5 11 1 7 13   -> 8 distinct slots

triangular numbers i(i+1)/2 reach all m slots for every m = 2^k, k = 1..20: true
i*i with m = 2^20 reaches 174764 of 1048576 slots
```

The plain squares i² visit only 4 of 16 slots, and 174,764 of 1,048,576 for a million-slot table: an insert would fail with 99% of the table empty. The triangular form visits all slots, and so does double hashing with an odd step, but an even step (6) halves the reachable slots, because gcd(6, 16) = 2.

Both facts can be proved in a few lines.

*Double hashing with an odd step reaches every slot of a table with m = 2ᵏ slots.* If i · g ≡ j · g (mod 2ᵏ) for 0 ≤ i < j < 2ᵏ, then 2ᵏ divides (j − i) · g. Since g is odd, 2ᵏ divides j − i, which is impossible because 0 < j − i < 2ᵏ. So the first m probes are m distinct slots.

*Triangular numbers reach every slot.* Suppose i(i + 1)/2 ≡ j(j + 1)/2 (mod 2ᵏ) with 0 ≤ i < j < 2ᵏ. Multiplying by 2 and factoring gives (j − i)(j + i + 1) ≡ 0 (mod 2ᵏ⁺¹). The two factors sum to 2j + 1, which is odd, so one factor is odd and the other must be divisible by 2ᵏ⁺¹. But 0 < j − i < 2ᵏ and 0 < j + i + 1 < 2ᵏ⁺¹, so neither can be. The sequence has no repeats among its first m probes, hence covers the table.

The three schemes differ in how well they spread the *consequences* of a collision, which is what the next two sections measure.

## 3. How many probes? Theory first

The cost of a lookup is the number of slots examined, counting the last one (an empty slot for a failure, the key's slot for a success). We derive it for an idealised scheme and then ask which real scheme comes close.

> **Uniform hashing (idealised).** The probe sequence of each key is a uniformly random permutation of the m slots, independent of other keys.

**Unsuccessful search** in a table with n keys. The first probe hits an occupied slot with probability n/m = α. Given that, the second probe (a different slot) is occupied with probability (n − 1)/(m − 1) ≤ α, and so on. So Pr[at least i probes are needed] ≤ α^(i−1), and

E[probes] = Σ_{i ≥ 1} Pr[≥ i probes] ≤ Σ_{i ≥ 1} α^(i−1) = **1 / (1 − α)**.

**Successful search.** The search for a key repeats the probes made when that key was inserted. If the key was inserted when the table held i keys, the cost was that of an unsuccessful search at that moment, at most m / (m − i). Averaging over the n keys:

(1/n) Σ_{i=0}^{n−1} m / (m − i) = (m/n)(H_m − H_{m−n}) ≤ (1/α) ln (1 / (1 − α)),

where H_j = 1 + 1/2 + … + 1/j is the harmonic number, and the inequality compares the sum Σ 1/k with the integral of 1/x.

These are predictions for the *idealised* scheme. For linear probing, Knuth (1963) derived different formulas, which are stated here without proof (not derived in this course; the measurement below checks them): a successful search costs about ½ (1 + 1/(1 − α)) and an unsuccessful one about ½ (1 + 1/(1 − α)²). The squared term is the signal that something is worse than uniform hashing.

[`ProbeCurves.java`](../labs/lab2/ProbeCurves.java) fills a table of m = 65,536 slots to each load factor with random keys, averages 5 independent fills, and for each load counts the slots examined by 20,000 successful and 20,000 unsuccessful searches:

```text
table of m = 65536 slots, 5 fills averaged, 20000 successful and 20000 unsuccessful searches per load

UNSUCCESSFUL search: average probes (slots examined)
 alpha |  lin meas lin theory |      quad    double      rand   1/(1-a)
  0.25 |      1.39      1.39 |      1.37      1.33      1.33      1.33
  0.50 |      2.50      2.50 |      2.16      2.00      2.00      2.00
  0.70 |      6.03      6.06 |      3.84      3.34      3.33      3.33
  0.80 |     13.00     13.00 |      5.92      5.01      4.99      5.00
  0.90 |     49.44     50.50 |     12.08     10.01     10.01     10.00
  0.95 |    190.28    200.50 |     23.95     19.98     20.01     20.00

SUCCESSFUL search: average probes
 alpha |  lin meas lin theory |      quad    double      rand   ln-formula
  0.25 |      1.17      1.17 |      1.16      1.15      1.15      1.15
  0.50 |      1.50      1.50 |      1.44      1.39      1.38      1.39
  0.70 |      2.14      2.17 |      1.83      1.71      1.71      1.72
  0.80 |      2.97      3.00 |      2.19      2.02      2.01      2.01
  0.90 |      5.46      5.50 |      2.86      2.57      2.55      2.56
  0.95 |     10.28     10.50 |      3.59      3.15      3.17      3.15
```

("rand" is an idealised scheme in which every probe uses an independent hash of the key; it is the closest we can build to uniform hashing.) Read three things from the table.

1. **Double hashing matches the idealised formulas** to two digits at every load, even at α = 0.95, where an unsuccessful search needs 20 probes. The model is a good guide to the real scheme.
2. **Linear probing matches Knuth's formulas** (13.00 against 13.00 at α = 0.8) and deviates from them only where the finite table matters, at α ≥ 0.9. It is as good as double hashing up to α = 0.5 (2.50 against 2.00 probes) and then falls behind steeply: at α = 0.9 an unsuccessful search needs 49 probes against 10, and at 0.95 it needs 190 against 20.
3. **Quadratic probing sits between the two**. It was not derived here because its exact analysis is harder; it is measured, and the measurement is all this course claims for it.

Practical consequence: with linear probing you must keep α **well below 1**, around 0.5 as in the lab, and the choice of when to resize is not a detail but the main performance parameter. Chaining at α = 0.5 costs 0.5 comparisons for a failed search (L04); linear probing costs 2.5 probes, five times more at the same load, though each probe is cheaper (an adjacent array slot instead of a pointer).

---

🔬 **Section Challenge — Predicting probe counts**

**Challenge 1 (Calculation):** A linear-probing table holds 800 keys in 1,000 slots. Predict the average probes for (a) an unsuccessful and (b) a successful search with Knuth's formulas, then say what the table in this section shows for the same load, and what doubling the table to 2,000 slots does to (a).

<details><summary>Answer</summary>

α = 0.8. (a) ½ (1 + 1/(1 − 0.8)²) = ½ (1 + 25) = **13.0**. (b) ½ (1 + 1/(1 − 0.8)) = ½ (1 + 5) = **3.0**. The measured table gives 13.00 and 2.97 at α = 0.8. Doubling the table to 2,000 slots makes α = 0.4: ½ (1 + 1/0.36) ≈ **1.89**, about seven times fewer probes for twice the memory. The cost curve is steep near 1 and flat near 0, so the first doubling buys far more than any later one.

</details>

**Challenge 2 (Reasoning):** Why does double hashing at α = 0.9 need 10 probes for an unsuccessful search but only 2.57 for a successful one?

<details><summary>Answer</summary>

An unsuccessful search must run until it meets an **empty** slot, and only 10% of the slots are empty, so on average it needs 1/(1 − α) = 10 probes. A successful search stops at the key's own slot. That key was inserted at some earlier time, when the table was emptier; the average over all insertion times is (1/α) ln(1/(1 − α)) = 2.56. So most stored keys sit close to their start: they were inserted when the table was not yet crowded.

</details>

---

## 4. Clustering: why linear probing falls behind

The gap between linear probing and double hashing has a mechanism. In linear probing every collision extends a **run** of consecutive occupied slots (a cluster). A new key whose start slot lies inside a run of length L is stored at the *end* of the run, making it L + 1 slots long; a key whose start is the slot just before the run also joins it. So a run of length L grows with probability about (L + 1)/m on each insert, and bigger runs grow faster and merge with their neighbours. This is **primary clustering**: collisions of keys with *different* start slots still pile up, because their sequences overlap.

Quadratic probing breaks the overlap (two keys with different starts diverge after the first step) but keys with the **same** start slot still follow the same sequence: **secondary clustering**. Double hashing gives each key its own step, so even keys with the same start diverge.

The measurement of the longest run (maximum over the 5 fills of Section 3):

```text
longest run of consecutive occupied slots (max over fills)
 alpha |   linear   double
  0.25 |       14       12
  0.50 |       40       17
  0.70 |      113       31
  0.80 |      299       56
  0.90 |      926       98
  0.95 |     3001      221
```

At α = 0.5 the longest linear-probing run is 40 slots against 17; at 0.95 it is 3,001 against 221 (the table has 65,536 slots). The average probe count tracks the runs: a search that starts in a run of length 3,000 may walk much of it. Notice also that double hashing's runs are not tiny: at 0.95 even random placement makes long stretches of occupied slots, but a double-hashing search leaves a stretch after one step, while a linear search must walk it.

The price of double hashing is a second hash computation per key and, above all, **jumping around memory**: each probe is a likely cache miss. Linear probing reads consecutive slots, which share cache lines. Cache effects are real but are not counted by this course's labs (they would require wall-clock or hardware measurements, so they are **not verified here**); a lab that counts probes can say that linear probing needs more probes, and cannot by itself say it is slower.

**Hash quality matters more for probing than for chaining.** With chaining a poor hash lengthens some chains; with linear probing it also builds long runs for *every* key that lands near them. The lab makes this concrete. Its provided hash function is `key * 0x9E3779B1`, a multiplication by an odd constant, whose low bits depend only on the low bits of the key. Keys that are all multiples of 1,024 therefore agree in their low ten bits, and a table that reduces the hash by masking the low bits (`hash & (m - 1)`) sends them all to a handful of start slots. Measured with the lab's checker on 32,000 such keys at load 0.49, that implementation needs 250.50 probes per successful search against 1.92 for an implementation that first folds the high half of the hash into the low half (`h ^ (h >>> 16)`, the step `java.util.HashMap` also takes). The structure and the load are identical; only the mixing differs.

**Open addressing must also grow.** Because α ≤ 1 is a hard limit and the cost explodes near 1, the table has to be rebuilt into a larger array well before it fills, exactly as in L04 Section 6, and every key must be re-placed with the new size: copying slots to the same positions in the bigger array is wrong, since each key's start slot depends on the capacity. With a load limit of 1/2 and doubling, the amortised cost argument of L04 applies unchanged.

## 5. Deletion

Insertion and lookup were easy. **Removing** a key is where open addressing becomes treacherous, because the reachability invariant of Section 1 says what an empty slot *means*: "nothing beyond here". Emptying a slot that sits in the middle of someone's probe sequence changes the meaning for every key behind it.

Take a table of 8 slots with h(k) = k mod 8 and linear probing. Insert 3, 11 and 19 (all start at slot 3) and 4:

```text
1. table of 8 slots, h(k) = k mod 8, linear probing. Insert 3, 11, 19 (all hash to slot 3) and 4.
   naive deletion:   start      0:.  1:.  2:.  3:3  4:11  5:19  6:4  7:.  
                     remove(11) 0:.  1:.  2:.  3:3  4:.  5:19  6:4  7:.  
                     get(19) -> false   get(4) -> false   get(11) -> false
   tombstone:       start      0:.  1:.  2:.  3:3  4:11  5:19  6:4  7:.  
                     remove(11) 0:.  1:.  2:.  3:3  4:x  5:19  6:4  7:.  
                     get(19) -> true   get(4) -> true   get(11) -> false
   ('.' empty, 'x' tombstone)
```

The keys 19 and 4 are not related to 11 by value, but 19 was stored behind 11 in the run, and 4, whose start is slot 4, was pushed to slot 6 by the run. After the naive removal slot 4 is empty, and the lookup of 19 stops there and says "absent" even though 19 is two slots away. Even `get(4)` fails, since it starts at the now-empty slot 4. The invariant is broken: the empty slot is *before* keys that need to pass through it. This is the bug in the lab's `delete_empties` mutant.

**Tombstones.** Instead of emptying the slot, mark it **deleted**: a third state, besides *empty* and *full*. Lookups treat a tombstone as occupied (keep going, the loop in Section 1's diagram), so the invariant holds. Each slot is therefore in one of three states, and the allowed changes are few:

```mermaid
stateDiagram-v2
    [*] --> Empty
    Empty --> Full: insert at an empty slot
    Full --> Full: update the value of the same key
    Full --> Deleted: remove (leave a tombstone)
    Deleted --> Full: insert reuses a tombstone, after the key is known to be absent
    Deleted --> Empty: only by rebuilding the whole table
    Full --> Empty: only by rebuilding the whole table
```

**How to read this diagram.** Each arrow is an event that may happen to one slot. A slot never goes back to *empty* by itself, which is the rule that preserves the invariant; the only way to get empty slots back is to **rebuild** the table (the last two arrows), which re-inserts the live keys into a fresh array. The thing to notice is the label on the arrow from *Deleted* to *Full*: the insert may reuse a tombstone only **after** it has searched on to an empty slot and found that the key is not already stored further along. Writing the key into the first tombstone it meets, without that check, can store a second copy of a key that already lives behind the tombstone. The reference solution to the lab keeps the position of the first tombstone it saw and keeps walking:

```java
// OpenHashMap (reference solution to Lab 2), put(): the search part
byte s = table.state(i);
if (s == ProbeTable.EMPTY) break;                           // key absent
if (s == ProbeTable.DELETED) {
    if (firstTombstone < 0) firstTombstone = i;             // remember it, keep looking for the key
} else if (table.key(i) == key) { /* update in place and return the old value */ }
i = (i + 1) & mask;
```

**The price: tombstones do not go away.** A tombstone is still occupied for lookups. A table in which keys come and go slowly fills up with them. [`TombstoneDemo.java`](../labs/lab2/TombstoneDemo.java), part 2, keeps 4,915 keys alive in a table of 16,384 slots (α = 0.30) and repeats "remove a random live key, insert a fresh key". The live load never changes. The table at three policies:

```text
2. churn: m = 16384 slots, 4915 live keys (alpha = 0.30) held constant; each step removes a random live key and inserts a new one
   policy: tombstones never cleaned
        steps     live    tombs    (l+t)/m  unsucc probes    succ probes
            0     4915        0      0.300           1.53           1.21
         1000     4915      944      0.358           1.71           1.27
         5000     4915     3985      0.543           2.55           1.40
        10000     4915     6528      0.698           3.88           1.44
        20000     4915     9361      0.871           8.84           1.50
        40000     4915    11020      0.973          39.95           1.49
        80000     4915    11448      0.999         608.87           1.47
   policy: rebuild when live + tombstones > 0.5 m
        steps     live    tombs    (l+t)/m  unsucc probes    succ probes
            0     4915        0      0.300           1.53           1.21
         1000     4915      944      0.358           1.71           1.27
         5000     4915     1026      0.363           1.68           1.29
        10000     4915     1905      0.416           1.90           1.34
        20000     4915      348      0.321           1.59           1.22
        40000     4915      498      0.330           1.60           1.23
        80000     4915     1261      0.377           1.75           1.26
   rebuilds performed: 20
   policy: backward-shift deletion (no tombstones at all)
        steps     live    tombs    (l+t)/m  unsucc probes    succ probes
            0     4915        0      0.300           1.53           1.21
         1000     4915        0      0.300           1.53           1.23
         5000     4915        0      0.300           1.51           1.23
        10000     4915        0      0.300           1.52           1.22
        20000     4915        0      0.300           1.52           1.21
        40000     4915        0      0.300           1.51           1.19
        80000     4915        0      0.300           1.52           1.19
   live keys missing after all those deletions: 0 of 4915
   formulas at alpha = 0.30 with no tombstones: unsuccessful 1.52, successful 1.21
```

With no clean-up, the tombstones multiply: after 80,000 steps there are 11,448 of them and **only 16 empty slots remain** ((l + t)/m = 0.999). An unsuccessful search, which must reach an empty slot, now costs **609 probes** instead of 1.5, although only 30% of the table holds live keys. Successful searches stay at 1.5 because each ends at its key, never needing an empty slot. This is also why a table that reaches *zero* empty slots makes an unsuccessful lookup loop forever, which is what the `never_cleans_tombstones` mutant does. The fix is a **rebuild policy**: count tombstones as occupied when deciding whether to rebuild (live + dead > m/2 above), and rebuild into a table sized for the live keys only. Twenty rebuilds over 80,000 steps held the probes at 1.6 to 1.9, close to the 1.52 predicted for α = 0.30.

**Backward shifting.** For *linear probing only* there is a way to avoid tombstones altogether: after emptying a slot, scan the rest of the run and move back into the hole every key whose start slot allows it, which restores the invariant for all of them (Knuth's Algorithm R). The third policy above does that and keeps the table identical in cost to a table that has never seen a deletion (1.51 to 1.53 unsuccessful probes), with every live key still found. `java.util.IdentityHashMap` does exactly this: its source describes a linear-probe table and its `closeDeletion` method cites Knuth's Section 6.4 Algorithm R (read in the JDK's `src.zip`; it was not run here). The price is a more delicate algorithm, since the test of "may this key move?" is cyclic and easy to get wrong, and it has no analogue for quadratic probing or double hashing, where a key's later slots are not adjacent.

---

🔬 **Section Challenge — Deleting from a probing table**

**Challenge 3 (Debug):** A student's `remove` empties the slot of the removed key. Their random test (inserts and lookups only, then a final check) passes. Name a sequence of three operations that shows the bug, using the table of this section.

<details><summary>Answer</summary>

`put(3)`, `put(11)` (both start at slot 3, so 11 lands in slot 4), `remove(3)`, `get(11)`. Removing 3 empties slot 3, and `get(11)` starts at slot 3, sees an empty slot immediately and reports absent, though 11 is in slot 4. The student's test never *removed* a key before looking others up, so it could not see the problem; the failing pattern is **delete, then look up a key that was stored behind the deleted one**. This is how the Lab 2 grader finds it: it builds a cluster of colliding keys, deletes from the middle and the front, and looks up the keys behind them.

</details>

**Challenge 4 (Reasoning):** In the churn table with no clean-up, the successful search cost stays at about 1.5 while the unsuccessful cost goes from 1.5 to 609. Explain, and say at which (l + t)/m the unsuccessful cost would become infinite.

<details><summary>Answer</summary>

A successful search stops at its key's slot, which does not depend on how many tombstones surround it, so its cost stays near 1.5. An unsuccessful search stops only at an **empty** slot, and the number of empty slots is m − live − tombstones, which shrinks as tombstones accumulate (down to 16 of 16,384 above). With the idealised formula, probes ≈ 1/(1 − (l + t)/m) = 1/(1 − 0.999) = 1,000, and the measured 609 is of that order. If (l + t)/m reaches **1**, there is no empty slot, and the search never terminates: a table must always keep at least one empty slot, and a good implementation keeps many.

</details>

---

## 6. Optional topic: cuckoo hashing, worst-case constant lookups

Chaining and probing give *expected* constant lookups; the worst lookup can be long (Section 3's longest chain, or a run of 3,000 slots). **Cuckoo hashing** (Pagh and Rodler, 2001) trades a more complicated insert for a lookup that touches **at most two slots, always**. The repository summarises it in [Study-Partner View — Cuckoo Hashing](../../../../02_Data_Structures/A4_Randomized_Data_Structures/04_cuckoo_hashing_worst_case_o_1.md#-study-partner-view--cuckoo-hashing); the code further down that page was not usable and is not linked, so the algorithm is derived here.

Use two arrays T1 and T2 of r slots each and two independent hash functions h1, h2. **Invariant:** every key x is stored either at T1[h1(x)] or at T2[h2(x)]. Then `get(x)` looks at exactly two slots and `remove(x)` empties the slot that holds it (no tombstones: nothing is probed beyond those two slots, so an empty slot means nothing). Insert is the interesting part:

1. Put x in T1[h1(x)]. If that slot was empty, done.
2. Otherwise the occupant y is **evicted** (the cuckoo's habit). Put y in T2[h2(y)].
3. If that slot was empty, done; otherwise evict *its* occupant z and put z in T1[h1(z)], and so on, alternating between the tables.
4. If the chain does not end after a bound (say 500 evictions), the table is in a state it cannot resolve: **rebuild** with fresh hash functions (and larger arrays if needed).

[`CuckooTrace.java`](../labs/lab2/CuckooTrace.java) runs one insert by hand with chosen hash values (two tables of four slots; the pair after each key is its (h1, h2)):

```text
insert D   (h1 = 1, h2 = 2)
  put D in T1[1], evicting A     T1 [CD.B]  T2 [....]
  put A in T2[2] (empty): done     T1 [CD.B]  T2 [..A.]
insert E   (h1 = 1, h2 = 1)
  put E in T1[1], evicting D     T1 [CE.B]  T2 [..A.]
  put D in T2[2], evicting A     T1 [CE.B]  T2 [..D.]
  put A in T1[1], evicting E     T1 [CA.B]  T2 [..D.]
  put E in T2[1] (empty): done     T1 [CA.B]  T2 [.ED.]
```

```mermaid
sequenceDiagram
    participant X as New key E
    participant S1 as T1 slot 1
    participant S2 as T2 slot 2
    participant S3 as T2 slot 1
    X->>S1: take the slot, evicting D
    S1->>S2: D goes to its other slot, evicting A
    S2->>S1: A goes back to T1 slot 1, evicting E
    S1->>S3: E goes to its other slot, which is empty
    Note over X,S3: lookup of any key looks at one slot in each table, two probes at most
```

**How to read this diagram.** The new key E takes its T1 slot and pushes out the occupant D; D must go to *its other* slot in T2, pushing out A; A returns to T1, pushing out E, which moves to its alternative position in T2, where there is a free slot, and the chain ends. Each arrow is one eviction, and every key always sits in one of its two homes. The thing to notice is that the chain **returned to slot 1 of T1 and carried on**: the same slot can be revisited, and if the chain never found an empty slot it would cycle forever, which is why step 4 needs a bound.

When does the chain end? [`CuckooDemo.java`](../labs/lab2/CuckooDemo.java) builds tables of two arrays of 16,384 slots from scratch at various loads (n over both tables), 20 times each, with a bound of 500 evictions per insert:

```text
two tables of 16384 slots each (2r = 32768), n keys, load = n / 2r, maxLoop = 500 evictions, 20 fresh tables per row
  load         n    builds that completed   evictions per insert
  0.30     9,830             20 of 20                  0.298
  0.40    13,107             20 of 20                  0.446
  0.45    14,745             20 of 20                  0.556
  0.48    15,728             19 of 20                  0.647
  0.50    16,384             18 of 20                  0.736
  0.52    17,039             10 of 20                  0.859
  0.55    18,022              0 of 20                      -

at load 0.40: 13107 of 13107 inserted keys found; every contains() examines exactly 2 slots (h1 in table 1, h2 in table 2)
```

Up to a load of 0.45 every build completes, with fewer than one eviction per insert on average. Around 0.5 builds start to fail, at 0.52 half fail and at 0.55 none completes. This is the known limit of the two-table scheme: the keys are the edges of a random graph whose vertices are the 2r slots, and insertion succeeds as long as no connected component has more edges than vertices, which random graphs guarantee with good probability only while n stays below r, that is, load 0.5 (a standard result about random graphs, stated here without proof and consistent with the measurement). The price of the worst-case lookup is therefore **memory**: half of the slots must stay empty. Variants with three hash functions, or with buckets of several slots, reach much higher loads; they are not run here. The repository page also quotes figures for a "stash" variant and a practical load of 0.98; those were not checked and should not be relied on.

**Perfect hashing**, the other route to worst-case constant lookups, applies to a **static** set of keys known in advance: draw h from a universal family into a table of m = n² slots. The expected number of colliding pairs is at most C(n, 2)/m < 1/2, so by Markov's inequality a random draw has *no* collision with probability above 1/2; redraw until it does. Two levels (a first table of n buckets, each bucket with its own n_i² table) cut the space to O(n) expected. The construction is derived in the books and is not implemented in this course.

## 7. Chaining or probing?

The measurements give the rules for choosing, and the rest has to be stated carefully.

| | Chaining | Linear probing | Double hashing | Cuckoo |
| --- | --- | --- | --- | --- |
| Load factor allowed | any α (cost grows linearly) | α < 1; keep ≤ about 0.5 to 0.7 | α < 1; 10 probes for a failed search at 0.9 | ≤ 0.5 (two tables) |
| Expected failed-search cost | α | ½ (1 + 1/(1 − α)²) | 1/(1 − α) | 2 probes |
| Worst lookup | the longest chain | the longest run | long probe sequence | 2 probes, always |
| Deletion | unlink a node, easy | tombstones or backward shift | tombstones | clear the slot, easy |
| Memory per entry | a node (header + pointer) | none beyond the slot, but empty slots | same | empty slots (half the table) |
| Cache behaviour | pointer chasing | adjacent slots, friendly | scattered, unfriendly | two scattered slots |
| Needs | `equals`, `hashCode` | same, plus a good low-bit hash | a second hash, an odd step | two independent hashes, rebuilds |

(The cache row is the standard argument, not something this course measured; it is **not verified here**.)

```mermaid
flowchart TD
    Q1{"Does the data change a lot: many deletes?"}
    Q1 -->|"yes"| Q2{"Can you rebuild now and then, or use backward-shift deletion?"}
    Q1 -->|"no, build once then query"| Q4{"Is a worst-case lookup bound needed?"}
    Q2 -->|"yes"| Probe["Linear probing, alpha at most about 0.5, tombstones plus rebuild"]
    Q2 -->|"no"| Chain["Chaining: deletion is trivial and nothing degrades over time"]
    Q4 -->|"yes, and half the memory is acceptable"| Cuckoo["Cuckoo hashing, or perfect hashing if the keys are fixed"]
    Q4 -->|"no"| Q5{"Is the load hard to control or the entry large?"}
    Q5 -->|"yes"| Chain
    Q5 -->|"no: small keys and values, memory tight"| Probe
```

**How to read this diagram.** The first question separates workloads with many removals, where tombstones need care, from build-once, query-many workloads. For removals, a rebuild policy or backward shifting makes probing safe, and without those chaining is the safe default. For static data, a bound on the worst lookup points to cuckoo or perfect hashing, and otherwise the choice is about memory and load control. The thing to notice is that **no branch is "probing is faster" or "chaining is faster"**: the answer follows from how the data changes and what must be guaranteed, which is why Lab 2 asks you to measure probe counts rather than seconds.

Java itself uses both: `HashMap` chains (L04) and `IdentityHashMap` probes linearly (its source says so, as above).

---

🔬 **Section Challenge — Choosing and cuckoo**

**Challenge 5 (Calculation):** A cuckoo table has two arrays of 1,024 slots. Using the measured limit, about how many keys can it hold before inserts begin to fail, and what is the worst-case number of slots a lookup examines at that size?

<details><summary>Answer</summary>

The measured transition is at a load of about 0.5 of the total 2,048 slots, that is about **1,024 keys**: builds were reliable up to 0.45 (about 920 keys) and failed in about half of the tries at 0.52 (about 1,065). In the run above, the expected number of evictions per insert rose from 0.30 to 0.74 across that range. A lookup examines **exactly two** slots (one per table), at any load. Both statements are for two tables and two hash functions; with more tables the threshold moves.

</details>

**Challenge 6 (Design):** You are asked to build a cache that holds at most 10,000 sessions, adding and removing thousands per second, with a tight memory budget. Choose between chaining and linear probing and state the one rule that keeps your choice from degrading.

<details><summary>Answer</summary>

Either works; the question is the rule. With **linear probing** (compact, no node per entry), allocate at least 2 × 10,000 slots (load at most about 0.5, where unsuccessful lookups cost 2.5 probes), delete with **backward shifting**, or tombstones with a rebuild when live + tombstones exceeds half the table. The measurement shows what happens if you forget the rule: probes grow from 1.5 to over 600 at constant live load. With **chaining**, deletion is trivial and nothing accumulates, at the price of a node per session and pointer chasing. For a memory-constrained, high-churn cache, linear probing with the rebuild rule is the better fit; for a lower-effort, lower-risk choice, chaining.

</details>

---

## 8. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Keys that were stored are reported absent after unrelated deletes | Deletion emptied a slot inside a probe sequence | Test: delete from the middle of a cluster, then look up keys behind it | Tombstones, or backward shift for linear probing |
| The same key appears twice, or `remove` leaves a ghost | `put` wrote into a tombstone without continuing to the first empty slot | Update a key that lives behind a tombstone; check size and a second `remove` | Remember the first tombstone, keep searching to an empty slot |
| Failed lookups get slower and slower with constant live data | Tombstones accumulate and count as occupied | Count live and dead slots; measure probes for absent keys | Rebuild when live + dead exceeds the threshold |
| Lookup or insert loops forever | No empty slot left, or a probe sequence that does not reach every slot (even step, plain `i*i`) | Count empty slots; test the sequence on a small table | Keep empty slots; odd steps; triangular numbers; power-of-two sizes |
| Probes explode at moderate load with linear probing | Clustering; keys with equal low bits start in the same run | Longest run; histogram of start slots | Mix bits before masking, lower the load, or use double hashing |
| Crash with a negative index | `hash % m` with a negative hash, or `Math.abs(Integer.MIN_VALUE)` | Test keys with a negative hash, including the minimum | Mask with `m - 1` on a power-of-two table, or clear the sign bit |
| Resize loses entries | Entries copied to the same slot numbers instead of being rehashed | Compare size and lookups before and after a resize | Re-place every key with the new capacity |

## 9. Summary

- **Open addressing** stores entries in the array itself. A lookup follows the key's probe sequence and stops at an **empty** slot (absent) or at the key (found); this is correct because of the **reachability invariant**.
- **Linear** probing is cache-friendly but forms **clusters**; **quadratic** probing (triangular numbers) and **double hashing** (odd step) visit every slot of a power-of-two table, as proved above.
- Idealised open addressing costs **1/(1 − α)** probes for a failed search and (1/α) ln(1/(1 − α)) for a successful one; double hashing matches these, linear probing costs ½(1 + 1/(1 − α)²) and ½(1 + 1/(1 − α)), measured to the digit: 13.0 against 5.0 probes at α = 0.8.
- **Deletion** must keep the invariant: **tombstones** (never write into one before the key is known to be absent) with a rebuild policy that counts them, or **backward shifting** for linear probing. Without clean-up, failed searches degrade from 1.5 to 609 probes at constant live load.
- **Cuckoo hashing** gives lookups of exactly two probes by evicting; it needs load at most about 0.5 (two tables). **Perfect hashing** does the same for static key sets.
- Choose chaining or probing from the **workload**, deletions and what must be guaranteed, and measure probes, not seconds.

**Next:** L06 begins sorting: simple sorts, merge sort and the Ω(n log n) lower bound for comparison sorting.

## Reading

- algs4 §3.4 *Hash Tables* (read before Lab 2).
- ODS Ch 5 *Hash Tables* (read before Sheet 2).

Section numbers and titles were taken from each book's table of contents (see the [syllabus](../README.md)); the explanations in this lecture are this course's own, not the books'. For a chaining implementation to compare with the lab, see [the repository's Java version](../../../../02_Data_Structures/01e_HashTable/02_implementation_without_collections.md#-implementation-without-collections).
