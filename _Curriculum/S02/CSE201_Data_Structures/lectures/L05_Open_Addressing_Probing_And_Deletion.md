> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 5 · Previous: [L04](L04_Hashing_Chaining_And_Universal_Hashing.md) · Lab: [Lab 2](../labs/LAB2_Hash_Tables.md) · Exercises: [Sheet 2](../exercises/SHEET2_Hashing.md) · Next: [L06](L06_Sorting_I_Merge_Sort_And_The_Lower_Bound.md)

# L05 — Hashing II: Open Addressing, Probing and Deletion

| | |
| --- | --- |
| **Why this matters** | Chaining pays for every key with a separate node. Open addressing keeps the entries in the array itself, and that is how many fast hash tables are built. It has two traps that this lecture measures: at load 0.8 linear probing needs 13 probes for a failed search where double hashing needs 5, and a delete done the obvious way makes other keys vanish. |
| **What you can do afterwards** | (1) draw an open-addressing table of 8 slots before and after every insert, and state the invariant that lets a lookup stop at an empty slot; (2) generate linear, quadratic and double-hashing probe sequences and say when each visits every slot; (3) watch a cluster grow insert by insert, and explain why linear probing falls behind double hashing; (4) derive the expected probe counts of idealised open addressing and compare them with counted and measured probes for each scheme; (5) show probe by probe why naive deletion breaks lookups, then repair it with a tombstone and with backward shifting; (6) draw a cuckoo insertion eviction by eviction and say at which load it stops working; (7) choose between chaining and probing for a stated workload |
| **You need** | L04 (hash functions, load factor, chaining, rehashing), L02 (amortised analysis) |
| **Reading** | algs4 §3.4 *Hash Tables*; ODS Ch 5 *Hash Tables* |
| **Time and route** | About 4.5 hours in three sittings of 90 minutes: Part 1 is sections 1–7 (probing), Part 2 is sections 8–11 (deletion), Part 3 is sections 12–16 (cuckoo hashing, choosing, summary). Core path: sections 1 to 6, 8, 9, 12 and 14. Deep dives: sections 7, 10, 11 and 13 (self-test tasks 7 and 8 need them). Practice: six challenges, the self-test, then [Lab 2](../labs/LAB2_Hash_Tables.md). |
| **Verified on** | Windows 11 Home (10.0.26200), JDK 1.8.0_211 (HotSpot 64-bit), Python 3.13.14. Every table and number below is printed by a program in [`../labs/lab2/`](../labs/lab2/): [`HashTrace.java`](../labs/lab2/HashTrace.java), [`ProbeSeq.java`](../labs/lab2/ProbeSeq.java), [`ProbeCurves.java`](../labs/lab2/ProbeCurves.java), [`TombstoneDemo.java`](../labs/lab2/TombstoneDemo.java), [`CuckooTrace.java`](../labs/lab2/CuckooTrace.java), [`CuckooDemo.java`](../labs/lab2/CuckooDemo.java), or by `check_lab2.py`. Compile once with `javac -d out *.java` from that folder, then run for example `java -cp out HashTrace probe8`; the command is named in each section. |

## Before you start

Four things from earlier are used all the time. Check that you can do the small example in each line.

- **Load factor (L04).** α = n/m keys per slot: 6 keys in 8 slots give α = 0.75. In open addressing α can never exceed 1.
- **A mask is a remainder.** For m = 8, k & 7 = k mod 8: 13 & 7 = 5.
- **Geometric series.** 1 + α + α² + … = 1/(1 − α) for α < 1: at α = 0.5 the sum is 2.
- **Common factors.** An odd step and a power of two have no common factor: 3 and 8 share none, 2 and 8 share 2.

## The big picture

```mermaid
flowchart LR
    A["Entries in the array itself"] --> B["Slot taken: follow a probe sequence"]
    B --> C["Lookup stops at the first empty slot"]
    C --> D{"Which sequence?"}
    D -->|"step 1"| E["Linear: clusters grow"]
    D -->|"odd step, or triangular"| F["Double hashing, quadratic: spread out"]
    C --> G["Delete: an empty slot would stop lookups"]
    G --> H["Tombstone, or shift keys back"]
    B --> I["Cuckoo: exactly two places per key"]
```

**How to read this diagram.** Start on the left. Everything rests on the box in the middle row: a lookup may stop at an empty slot. The question below it is Part 1 (which sequence, and what it costs). The lower branch is Part 2: deletion must not create an empty slot that a lookup would stop at. The last box is Part 3, a scheme in which every key has exactly two possible places.

**Three questions lead through the lecture.** Why may a lookup stop at the first empty slot, and what does that cost as the table fills? How do you delete without breaking that rule? When is it better to give each key exactly two places?

**The whole lecture in a few sentences.** Open addressing stores every entry in the array itself. When a key's own slot is taken, the key follows a fixed sequence of other slots (a probe sequence) and takes the first free one; a lookup follows the same sequence and stops at the first empty slot, which is correct only as long as nobody ever empties a slot that lies on someone's sequence. The cost depends on how full the table is, and on how the sequence spreads the collisions: linear probing builds clusters, double hashing does not. Deleting is where it gets dangerous: emptying a slot breaks the lookups behind it, so a deleted slot gets a tombstone (or the keys behind it are shifted back). Cuckoo hashing gives the opposite trade: a lookup touches two slots, always, and the price is that half of the table stays empty.

---

# Part 1 — Probing

## 1. Leave the lists: eight slots, keys inserted one by one

**The situation.** Chaining (L04) pays for every stored key with a node: an object header, a `next` pointer, and a trip through memory that the processor cannot predict. Could the keys live in the array itself?

**The idea.** Store every entry in the bucket array. A table of m slots then holds n ≤ m entries, so α = n/m ≤ 1 is a hard limit and no longer a knob. The new question is: what happens when two keys want the same slot?

**Before.** A table of 8 slots, h(k) = k mod 8, all empty. We insert the keys 3, 11, 19, 4 and 27, in this order. The rule to try first: *if the slot is taken, look at the next slot, and so on, round the end to slot 0.* `java -cp out HashTrace probe8`:

| step | start slot = key mod 8 | slots examined | probes | slots 0 to 7 (. empty, x tombstone) |
| --- | --- | --- | --- | --- |
| start |  |  | 0 | [. . . . . . . .] |
| insert 3 | 3 mod 8 = 3 | 3 | 1 | [. . . 3 . . . .] |
| insert 11 | 11 mod 8 = 3 | 3, 4 | 2 | [. . . 3 11 . . .] |
| insert 19 | 19 mod 8 = 3 | 3, 4, 5 | 3 | [. . . 3 11 19 . .] |
| insert 4 | 4 mod 8 = 4 | 4, 5, 6 | 3 | [. . . 3 11 19 4 .] |
| insert 27 | 27 mod 8 = 3 | 3, 4, 5, 6, 7 | 5 | [. . . 3 11 19 4 27] |

**What happened?**

- 3 found slot 3 empty: one probe.
- 11 also starts at slot 3, which is taken (a collision). It looks at slot 4, which is empty: two probes.
- 19 also starts at slot 3: it has to pass 3 and 11 and takes slot 5: three probes.
- 4 starts at slot 4, which has been taken by 11 (a key that does not even have the same start slot!). It passes 11 and 19 and takes slot 6.
- 27 starts at slot 3 and passes four taken slots before it finds slot 7.

**The names.** The list of slots that a key looks at, in order, is its **probe sequence** s(k, 0), s(k, 1), s(k, 2), …. Here s(k, i) = (k mod 8) + i, taken mod 8, which is called **linear probing**. The strategy of storing keys in the array itself, at the first free slot of the probe sequence, is **open addressing**. The two operations follow directly:

- **Insert k**: probe s(k, 0), s(k, 1), … until a slot is *empty*, and store the entry there.
- **Lookup k**: probe the same sequence; stop with success at a slot that holds k, or with failure at the first *empty* slot.

## 2. Looking up: why an empty slot means "not here"

**The situation.** With the table of section 1 (the last row), we look up three keys. `java -cp out HashTrace probelookup`:

| call | slots examined, in order | what each slot says | probes | answer |
| --- | --- | --- | --- | --- |
| get(19) | 3, 4, 5 | holds 3: go on, holds 11: go on, holds 19: found | 3 | found |
| get(4) | 4, 5, 6 | holds 11: go on, holds 19: go on, holds 4: found | 3 | found |
| get(35) | 3, 4, 5, 6, 7, 0 | holds 3: go on, holds 11: go on, holds 19: go on, holds 4: go on, holds 27: go on, empty: stop | 6 | absent |

**What happened?** A found key repeats the probes of its own insertion (compare get(19) with "insert 19" in section 1: slots 3, 4, 5). An absent key (35, also start slot 3) must walk the whole run of taken slots and is only sure at slot 0, the first *empty* slot: 6 probes. There are exactly two ways to stop: an **empty** slot (the key is absent) or a **match** (the key is present). A slot that holds another key never stops the search.

**Why is it correct to stop at an empty slot?** Because of one fact that the table maintains:

> **Invariant (reachability).** For every stored key k, every slot s(k, 0), …, s(k, j − 1) before the slot s(k, j) that holds k is non-empty.

When k was inserted, those earlier slots were taken (otherwise k would have used one of them), and as long as nothing ever empties a slot, they stay taken. So a lookup that meets an empty slot knows that k cannot be further along its sequence: if it were, the invariant would be violated. Section 8 is about what happens when something does empty a slot.

```mermaid
flowchart TD
    S["lookup k: i = 0"] --> P["look at slot s(k, i)"]
    P --> Q{"what is in the slot?"}
    Q -->|"empty"| F["stop: k is not in the table"]
    Q -->|"holds key k"| H["stop: found, return the value"]
    Q -->|"holds another key, or a tombstone"| N["i = i + 1"]
    N --> P
```

**How to read this diagram.** Follow the loop: look at the slot, decide, and either stop or step to the next slot of the sequence. There are exactly two ways to stop. The third answer, "another key or a tombstone", never stops the search. The word *tombstone* in the bottom box is explained in section 9, and it is the entire reason that deletion is the hard part of open addressing.

## 3. A cluster grows, one insert at a time

**The situation.** Look again at the table of section 1. The keys 3, 11, 19, 4, 27 occupy five slots in a row. Are they random? Not at all: the first key 3 made a *run* of full slots, and every later key that touched the run joined it. How fast does a run grow?

**Do it.** A new key makes a run longer if its start slot lies inside the run (it is stored at the end of the run), or is the empty slot just before the run (it is stored there), or is the empty slot just after the run (it is stored there, next to the run). So a run of L full slots is extended by a random key with probability (L + 2)/8; the last column of the table checks this by trying all 8 start slots. `java -cp out HashTrace cluster`:

| step | slots 0 to 7 (. empty, x tombstone) | longest run of full slots | start slots that would make the run longer (the slot before it, the run's slots, the slot after it) | chance that the next random key does so |
| --- | --- | --- | --- | --- |
| start | [. . . . . . . .] | 0 | - | - |
| insert 3 | [. . . 3 . . . .] | 1 | 2 (before), 3, 4 (after) | 3/8 (checked by trying all 8 start slots: 3/8) |
| insert 11 | [. . . 3 11 . . .] | 2 | 2 (before), 3, 4, 5 (after) | 4/8 (checked by trying all 8 start slots: 4/8) |
| insert 19 | [. . . 3 11 19 . .] | 3 | 2 (before), 3, 4, 5, 6 (after) | 5/8 (checked by trying all 8 start slots: 5/8) |
| insert 4 | [. . . 3 11 19 4 .] | 4 | 2 (before), 3, 4, 5, 6, 7 (after) | 6/8 (checked by trying all 8 start slots: 6/8) |
| insert 27 | [. . . 3 11 19 4 27] | 5 | 2 (before), 3, 4, 5, 6, 7, 0 (after) | 7/8 (checked by trying all 8 start slots: 7/8) |

**What happened?** Each insert made the run longer, and the longer the run, the bigger its chance to grow at the next insert: from 3/8 to 7/8. Big runs grow faster, and they also swallow the gaps between neighbouring runs. A key 4, whose start slot 4 was not even the start of anybody's collision, was caught by the run.

**The name.** This is **primary clustering**: collisions of keys with *different* start slots still pile up, because their probe sequences overlap. It is the weakness of linear probing, and the rest of this part measures it.

## 4. Three probe sequences, and which of them visit every slot

**The situation.** Let m = 2ᵏ be the number of slots (a power of two, so that "mod m" is a bit mask), and let h(k) be the key's hash value. Linear probing steps by 1. Can another step rule break the cluster? Three standard rules, all taken mod m:

| Scheme | s(k, i) | Needs |
| --- | --- | --- |
| **Linear probing** | h(k) + i | nothing |
| **Quadratic probing** | h(k) + i(i + 1)/2 | the triangular-number form, on a power-of-two table |
| **Double hashing** | h(k) + i · g(k) | a second hash g(k) that is **odd** |

The code is one line each ([`ProbeCurves.java`](../labs/lab2/ProbeCurves.java)); `fmix` is a 32-bit mixing function (the finalizer of MurmurHash3) that stands in for a good hash:

```java
static final Scheme LINEAR    = (k, i) -> (fmix(k) + i) & MASK;
static final Scheme QUADRATIC = (k, i) -> (fmix(k) + (i * (i + 1)) / 2) & MASK;
static final Scheme DOUBLE    = (k, i) -> (fmix(k) + i * (fmix(k ^ 0x9E3779B9) | 1)) & MASK;   // "| 1" makes the step odd
```

**A requirement.** A probe sequence is only useful if it can reach **every** slot, because otherwise an insert might fail while the table still has room. [`ProbeSeq.java`](../labs/lab2/ProbeSeq.java) prints the first 16 probes of each scheme in a table of 16 slots, starting from slot 3, including two variants that go wrong (`java -cp out ProbeSeq`):

| scheme | first 16 probes | distinct slots |
| --- | --- | --- |
| linear (+i) | 3 4 5 6 7 8 9 10 11 12 13 14 15 0 1 2 | 16 |
| quadratic i·i | 3 4 7 12 3 12 7 4 3 4 7 12 3 12 7 4 | 4 |
| quadratic i(i+1)/2 | 3 4 6 9 13 2 8 15 7 0 10 5 1 14 12 11 | 16 |
| double, step 5 (odd) | 3 8 13 2 7 12 1 6 11 0 5 10 15 4 9 14 | 16 |
| double, step 6 (even) | 3 9 15 5 11 1 7 13 3 9 15 5 11 1 7 13 | 8 |

The same program also prints: triangular numbers i(i+1)/2 reach all m slots for every m = 2ᵏ, k = 1 to 20: true; and plain squares i² with m = 2²⁰ reach only 174,764 of 1,048,576 slots.

**What happened?** The plain squares i² visit only 4 of 16 slots, and 174,764 of 1,048,576 for a million-slot table: each key can reach only one slot in six, so an insert can fail while most of the table is empty. The triangular form visits all slots, and so does double hashing with an odd step. An even step (6) halves the reachable slots, because gcd(6, 16) = 2.

**Proof 1: double hashing with an odd step reaches every slot of a table with m = 2ᵏ slots.** Suppose two probes of the first m land on the same slot: i · g ≡ j · g (mod 2ᵏ) for 0 ≤ i < j < 2ᵏ.

1. Then 2ᵏ divides (j − i) · g.
2. g is odd, so it has no factor 2; hence 2ᵏ divides j − i.
3. But 0 < j − i < 2ᵏ, so this is impossible.
4. So the first m probes are m distinct slots. ∎

**Proof 2: triangular numbers reach every slot.** Suppose i(i + 1)/2 ≡ j(j + 1)/2 (mod 2ᵏ) with 0 ≤ i < j < 2ᵏ.

1. Multiplying by 2 and factoring gives (j − i)(j + i + 1) ≡ 0 (mod 2ᵏ⁺¹).
2. The two factors sum to 2j + 1, which is odd, so one factor is odd and the other must be divisible by 2ᵏ⁺¹.
3. But 0 < j − i < 2ᵏ and 0 < j + i + 1 < 2ᵏ⁺¹, so neither can be.
4. So the first m probes have no repeats. ∎

The three schemes differ in how well they spread the *consequences* of a collision, which the next sections measure.

## 5. Keys per slot again: probes counted on the small table

**The situation.** The cost of a lookup is the number of slots examined, counting the last one (an empty slot for a failure, the key's slot for a success). We count it on our table of 8 slots with linear probing, at three fills. The keys come in the order 3, 11, 19, 4, 27, 12 (12 starts at slot 4 and wraps to slot 0). `java -cp out HashTrace three`:

| keys n | load = n / 8 | slots 0 to 7 | average probes, stored key (counted) | Knuth: 1/2 (1 + 1/(1−a)) | average probes, absent key, one lookup per start slot (counted) | Knuth: 1/2 (1 + 1/(1−a)²) |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | 0.25 | [. . . 3 11 . . .] | 1.50 | 1.17 | 1.38 | 1.39 |
| 4 | 0.5 | [. . . 3 11 19 4 .] | 2.25 | 1.50 | 2.25 | 2.50 |
| 6 | 0.75 | [12 . . 3 11 19 4 27] | 3.17 | 2.50 | 3.63 | 8.50 |

**What do you see?** The cost rises faster than the load: from 0.25 to 0.75 the load triples, the absent-key cost goes from 1.38 to 3.63. The formulas of Knuth (stated in section 6) are for large tables; our eight slots are too few for them to fit, and one particular order of keys is one sample. What the table shows is the shape: *a nearly empty table costs about one probe, and a crowded one costs many.*

**The load limit.** With chaining α could exceed 1. Here α ≤ 1 is a hard limit, and the cost explodes near 1. So the table has to be **rebuilt into a larger array well before it fills**, exactly as in L04 section 13, and every key must be re-placed with the new size: copying slots to the same positions in the bigger array is wrong, since each key's start slot depends on the capacity.

## 6. How many probes, theory and measurement

**The idealised scheme.** To derive a formula we need an assumption.

> **Uniform hashing (idealised).** The probe sequence of each key is a uniformly random permutation of the m slots, independent of other keys.

**Unsuccessful search** in a table with n keys. The first probe hits an occupied slot with probability n/m = α. Given that, the second probe (a different slot) is occupied with probability (n − 1)/(m − 1) ≤ α, and so on. So Pr[at least i probes are needed] ≤ α^(i−1), and

E[probes] = Σ_{i ≥ 1} Pr[≥ i probes] ≤ Σ_{i ≥ 1} α^(i−1) = **1 / (1 − α)**.

**Successful search.** The search for a key repeats the probes made when that key was inserted. If the key was inserted when the table held i keys, the cost was that of an unsuccessful search at that moment, at most m/(m − i). Averaging over the n keys:

(1/n) Σ_{i=0}^{n−1} m/(m − i) = (m/n)(H_m − H_{m−n}) ≤ (1/α) ln(1/(1 − α)),

where H_j = 1 + 1/2 + … + 1/j is the harmonic number, and the inequality compares the sum Σ 1/k with the integral of 1/x.

**Linear probing is worse.** For linear probing, Knuth (1963) derived different formulas, stated here without proof (not derived in this course; the measurement below checks them): a successful search costs about ½(1 + 1/(1 − α)) and an unsuccessful one about ½(1 + 1/(1 − α)²). The squared term is the signal that something is worse than uniform hashing.

**Measurement.** [`ProbeCurves.java`](../labs/lab2/ProbeCurves.java) fills a table of m = 65,536 slots to each load factor with random keys, averages 5 independent fills, and for each load counts the slots examined by 20,000 successful and 20,000 unsuccessful searches. `java -cp out ProbeCurves`. "rand" is an idealised scheme in which every probe uses an independent hash of the key, the closest we can build to uniform hashing.

*Unsuccessful search, average probes:*

| α | linear: measured | linear: Knuth | quadratic | double | rand | 1/(1 − α) |
| --- | --- | --- | --- | --- | --- | --- |
| 0.25 | 1.39 | 1.39 | 1.37 | 1.33 | 1.33 | 1.33 |
| 0.50 | 2.50 | 2.50 | 2.16 | 2.00 | 2.00 | 2.00 |
| 0.70 | 6.03 | 6.06 | 3.84 | 3.34 | 3.33 | 3.33 |
| 0.80 | 13.00 | 13.00 | 5.92 | 5.01 | 4.99 | 5.00 |
| 0.90 | 49.44 | 50.50 | 12.08 | 10.01 | 10.01 | 10.00 |
| 0.95 | 190.28 | 200.50 | 23.95 | 19.98 | 20.01 | 20.00 |

*Successful search, average probes:*

| α | linear: measured | linear: Knuth | quadratic | double | rand | (1/α) ln(1/(1 − α)) |
| --- | --- | --- | --- | --- | --- | --- |
| 0.25 | 1.17 | 1.17 | 1.16 | 1.15 | 1.15 | 1.15 |
| 0.50 | 1.50 | 1.50 | 1.44 | 1.39 | 1.38 | 1.39 |
| 0.70 | 2.14 | 2.17 | 1.83 | 1.71 | 1.71 | 1.72 |
| 0.80 | 2.97 | 3.00 | 2.19 | 2.02 | 2.01 | 2.01 |
| 0.90 | 5.46 | 5.50 | 2.86 | 2.57 | 2.55 | 2.56 |
| 0.95 | 10.28 | 10.50 | 3.59 | 3.15 | 3.17 | 3.15 |

**Read three things from the tables.**

1. **Double hashing matches the idealised formulas** to two digits at every load, even at α = 0.95, where an unsuccessful search needs 20 probes. The model is a good guide to the real scheme.
2. **Linear probing matches Knuth's formulas** (13.00 against 13.00 at α = 0.8) and deviates only where the finite table matters, at α ≥ 0.9. It is close to double hashing at small loads (1.39 against 1.33 at α = 0.25) and then falls behind steeply: at α = 0.9 an unsuccessful search needs 49 probes against 10, and at 0.95 it needs 190 against 20.
3. **Quadratic probing sits between the two.** It was not derived here because its exact analysis is harder; it is measured, and the measurement is all this course claims for it.

**Practical consequence.** With linear probing keep α **well below 1**, around 0.5 as in the lab; the choice of when to resize is the main performance parameter. Chaining at α = 0.5 costs 0.5 comparisons for a failed search (L04); linear probing costs 2.5 probes, five times more at the same load, though each probe is cheaper (an adjacent array slot instead of a pointer).

## 7. Clustering at scale, and the quality of the hash

**The mechanism.** Section 3 showed a run growing with probability (L + 2)/8 per insert. At scale: a run of length L grows with probability about (L + 2)/m on each insert, and bigger runs grow faster and merge with their neighbours. Quadratic probing breaks the overlap between keys with different start slots (two keys with different starts diverge after the first step), but keys with the **same** start slot still follow the same sequence: **secondary clustering**. Double hashing gives each key its own step, so even keys with the same start diverge.

**Measure the longest run** of consecutive occupied slots (maximum over the 5 fills of section 6; the second block of the `ProbeCurves` output):

| α | linear | double |
| --- | --- | --- |
| 0.25 | 14 | 12 |
| 0.50 | 40 | 17 |
| 0.70 | 113 | 31 |
| 0.80 | 299 | 56 |
| 0.90 | 926 | 98 |
| 0.95 | 3001 | 221 |

At α = 0.5 the longest linear-probing run is 40 slots against 17; at 0.95 it is 3,001 against 221 (the table has 65,536 slots). The average probe count tracks the runs: a search that starts in a run of length 3,000 may walk much of it. Double hashing's runs are not tiny at 0.95 either, but a double-hashing search leaves a stretch after one step, while a linear search must walk it.

**The price of double hashing** is a second hash computation per key and **jumping around memory**: each probe is a likely cache miss, while linear probing reads consecutive slots that share cache lines. Cache effects are real but are not counted by this course's labs, so they are **not verified here**; a lab that counts probes can say that linear probing needs more probes, and cannot by itself say it is slower.

**Hash quality matters more for probing than for chaining.** With chaining a poor hash lengthens some chains; with linear probing it also builds long runs for every key that lands near them. The lab makes this concrete. Its provided hash function is `key * 0x9E3779B1`, a multiplication by an odd constant, whose low bits depend only on the low bits of the key. Keys that are all multiples of 1,024 therefore agree in their low ten bits, and a table that reduces the hash by masking (`hash & (m - 1)`) sends them all to a handful of start slots. The Lab 2 checker shows it on 32,000 such keys at load 0.49 (`python check_lab2.py mutants/weak_hash.java` for the version that masks, and the reference solution of [Lab 2](../labs/LAB2_Hash_Tables.md) for the version that first folds the high half into the low half, `h ^ (h >>> 16)`, the step `java.util.HashMap` also takes):

| implementation | successful probes at load 0.49 |
| --- | --- |
| `weak_hash`: `hash & mask` with no high-bit fold | 250.50 (limit 3.0), unsuccessful 121.91 |
| reference solution: fold the high half in first | 1.92 (limit 3.0), unsuccessful 2.56 |

The structure and the load are identical; only the mixing differs.

---

🔬 **Section Challenge — Predicting probe counts**

**Challenge 1 (Calculation):** A linear-probing table holds 800 keys in 1,000 slots. Predict the average probes for (a) an unsuccessful and (b) a successful search with Knuth's formulas, then say what the table of section 6 shows for the same load, and what doubling the table to 2,000 slots does to (a).

<details><summary>Answer</summary>

α = 0.8. (a) ½(1 + 1/(1 − 0.8)²) = ½(1 + 25) = **13.0**. (b) ½(1 + 1/(1 − 0.8)) = ½(1 + 5) = **3.0**. The measured table gives 13.00 and 2.97 at α = 0.8. Doubling the table to 2,000 slots makes α = 0.4: ½(1 + 1/0.36) ≈ **1.89**, about seven times fewer probes for twice the memory. The cost curve is steep near 1 and flat near 0, so the first doubling buys far more than any later one.

</details>

**Challenge 2 (Reasoning):** Why does double hashing at α = 0.9 need 10 probes for an unsuccessful search but only 2.57 for a successful one?

<details><summary>Answer</summary>

An unsuccessful search must run until it meets an **empty** slot, and only 10% of the slots are empty, so on average it needs 1/(1 − α) = 10 probes. A successful search stops at the key's own slot. That key was inserted at some earlier time, when the table was emptier; the average over all insertion times is (1/α) ln(1/(1 − α)) = 2.56. So most stored keys sit close to their start: they were inserted when the table was not yet crowded.

</details>

---

# Part 2 — Deletion

## 8. Delete by emptying the slot: the search stops too early

**The situation.** Inserting and looking up were easy. **Removing** a key is where open addressing becomes treacherous, because the invariant of section 2 says what an empty slot *means*: "nothing beyond here". Emptying a slot in the middle of someone's probe sequence changes the meaning for every key behind it.

**Before.** The table of section 1 without the 27: keys 3, 11, 19 and 4 in slots 3, 4, 5, 6 (h(k) = k mod 8, linear probing). We remove 11, the key in slot 4, in the obvious way: set its slot back to empty.

**Do it, probe by probe.** `java -cp out HashTrace delete`, first block:

| step | slots 0 to 7 (. empty, x tombstone) | get(19): slots examined | get(4): slots examined | get(11): slots examined |
| --- | --- | --- | --- | --- |
| start | [. . . 3 11 19 4 .] | 3, 4, 5 -> found | 4, 5, 6 -> found | 3, 4 -> found |
| remove(11) | [. . . 3 . 19 4 .] | 3, 4 -> absent | 4 -> absent | 3, 4 -> absent |

**What happened?**

- `get(19)` starts at slot 3 (19 mod 8 = 3), holding 3: go on. Slot 4 is now **empty**: the lookup stops and says "absent". But 19 is in slot 5, one step further.
- `get(4)` starts at its own slot 4, finds it empty, and stops: "absent", although 4 sits in slot 6. (4 was pushed to slot 6 because 11 and 19 were in its way: it does not even share a start slot with 11.)
- `get(11)` is correctly "absent", but only by accident.

Two keys that were never removed have become invisible. The invariant is broken: the empty slot 4 is *before* keys that need to pass through it. This is the bug in the lab's `delete_empties` mutant.

**What people mix up.** The damage is not in the removed key but in the keys *behind* it. A test that inserts and looks up, and only then removes at the very end, never sees it: the failing pattern is **delete, then look up a key that was stored behind the deleted one**.

## 9. A tombstone: the same search again

**The idea.** Instead of emptying the slot, mark it **deleted**: a third state besides *empty* and *full*, written x. Lookups treat a tombstone as occupied (keep going, the loop in the diagram of section 2), so the invariant holds.

**Repeat the same experiment with the fix.** The second block of `java -cp out HashTrace delete`:

| step | slots 0 to 7 (. empty, x tombstone) | get(19): slots examined | get(4): slots examined | get(11): slots examined |
| --- | --- | --- | --- | --- |
| start | [. . . 3 11 19 4 .] | 3, 4, 5 -> found | 4, 5, 6 -> found | 3, 4 -> found |
| remove(11) | [. . . 3 x 19 4 .] | 3, 4, 5 -> found | 4, 5, 6 -> found | 3, 4, 5, 6, 7 -> absent |

**What happened?** `get(19)` passes the tombstone in slot 4 and finds 19 in slot 5. `get(4)` finds 4 in slot 6 after two more steps. `get(11)` walks the whole run (slots 3 to 6, all full or tombstone) until the empty slot 7 and answers "absent", correctly and with 5 probes.

**Each slot is in one of three states**, and the allowed changes are few:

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

**How to read this diagram.** Each arrow is an event that may happen to one slot. In the tombstone scheme a slot never goes back to *empty* by itself (backward shifting in section 11 is the other way), which is the rule that preserves the invariant; the only way to get empty slots back is to **rebuild** the table (the last two arrows), which re-inserts the live keys into a fresh array. The thing to notice is the label on the arrow from *Deleted* to *Full*: an insert may reuse a tombstone only **after** it has searched on to an empty slot and found that the key is not already stored further along.

**Why that condition? Show it.** The tombstone is still in slot 4, key 19 is in slot 5, and we call `put(19)` (an update). The last block of the same program:

| way to insert | slots 0 to 7 (. empty, x tombstone) | result |
| --- | --- | --- |
| write 19 into the first tombstone at once | [. . . 3 19 19 4 .] | key 19 is stored twice (slots 4 and 5): wrong |
| remember the tombstone (slot 4), keep searching: 19 found in slot 5 | [. . . 3 x 19 4 .] | update the value in slot 5, leave the tombstone alone: right |

Writing at once creates a second copy of 19; a later `remove(19)` would delete one and leave the other as a ghost. The correct insert **remembers** the first tombstone it saw and keeps searching, because the key may be stored behind it. If the search ends at an empty slot without finding the key, the key is new and may take the remembered tombstone. The program shows that case with `put(27)`: the slots examined are 3, 4, 5, 6, 7, the first empty slot is 7 (so 27 is absent), the first tombstone was slot 4, and after writing 27 there the table is `[. . . 3 27 19 4 .]`.

The reference solution of Lab 2 does this in its `put`:

```java
// OpenHashMap (reference solution to Lab 2), put(): the search part
byte s = table.state(i);
if (s == ProbeTable.EMPTY) break;                           // key absent
if (s == ProbeTable.DELETED) {
    if (firstTombstone < 0) firstTombstone = i;             // remember it, keep looking for the key
} else if (table.key(i) == key) { /* update in place and return the old value */ }
i = (i + 1) & mask;
```

## 10. The price of tombstones: they do not go away

**The situation.** A tombstone is still occupied for lookups. A table in which keys come and go slowly fills up with them. [`TombstoneDemo.java`](../labs/lab2/TombstoneDemo.java), part 2, keeps 4,915 keys alive in a table of 16,384 slots (α = 0.30) and repeats "remove a random live key, insert a fresh key". The live load never changes. `java -cp out TombstoneDemo`:

*Policy 1: tombstones are never cleaned.*

| steps | live | tombstones | (live + tombstones)/m | unsuccessful probes | successful probes |
| --- | --- | --- | --- | --- | --- |
| 0 | 4915 | 0 | 0.300 | 1.53 | 1.21 |
| 1000 | 4915 | 944 | 0.358 | 1.71 | 1.27 |
| 5000 | 4915 | 3985 | 0.543 | 2.55 | 1.40 |
| 10000 | 4915 | 6528 | 0.698 | 3.88 | 1.44 |
| 20000 | 4915 | 9361 | 0.871 | 8.84 | 1.50 |
| 40000 | 4915 | 11020 | 0.973 | 39.95 | 1.49 |
| 80000 | 4915 | 11448 | 0.999 | 608.87 | 1.47 |

*Policy 2: rebuild when live + tombstones > 0.5 m* (20 rebuilds performed):

| steps | live | tombstones | (live + tombstones)/m | unsuccessful probes | successful probes |
| --- | --- | --- | --- | --- | --- |
| 0 | 4915 | 0 | 0.300 | 1.53 | 1.21 |
| 1000 | 4915 | 944 | 0.358 | 1.71 | 1.27 |
| 5000 | 4915 | 1026 | 0.363 | 1.68 | 1.29 |
| 10000 | 4915 | 1905 | 0.416 | 1.90 | 1.34 |
| 20000 | 4915 | 348 | 0.321 | 1.59 | 1.22 |
| 40000 | 4915 | 498 | 0.330 | 1.60 | 1.23 |
| 80000 | 4915 | 1261 | 0.377 | 1.75 | 1.26 |

**What happened?** With no clean-up, after 80,000 steps there are 11,448 tombstones and **only 21 empty slots remain** (16,384 − 4,915 − 11,448 = 21; the table shows (live + tombstones)/m = 0.999). An unsuccessful search, which must reach an empty slot, now costs **609 probes** instead of 1.5, although only 30% of the table holds live keys. Successful searches rise only from 1.21 to about 1.5, because each stops at its key and never needs an empty slot: tombstones lengthen the stretch in front of a key, not the walk to an empty slot. A table that reaches *zero* empty slots makes an unsuccessful lookup loop forever; that is what the `never_cleans_tombstones` mutant does. The fix is a **rebuild policy**: count tombstones as occupied when deciding whether to rebuild (live + dead > m/2 above), and rebuild into a table sized for the live keys only. Twenty rebuilds over 80,000 steps held the probes at 1.6 to 1.9, close to the 1.52 predicted for α = 0.30.

## 11. Backward shifting: deletion without tombstones (linear probing only)

**The situation.** For linear probing there is a way to avoid tombstones altogether: after emptying a slot, scan the rest of the run and move back into the hole every key whose start slot allows it. The rule (Knuth's Algorithm R): with the hole at slot i, look at the next slot j. If the key in j has its start slot **not** in the stretch after the hole up to j (cyclically), it may move into the hole, and the hole moves to j. Stop at an empty slot.

**Do it.** The same table, `remove(11)`. `java -cp out HashTrace backshift`:

| step | slots 0 to 7 (. empty, x tombstone) | what is checked |
| --- | --- | --- |
| start | [. . . 3 11 19 4 .] |  |
| remove(11): slot 4 becomes a hole | [. . . 3 . 19 4 .] | hole = 4 |
| look at slot 5 (key 19, start slot 3) | [. . . 3 19 . 4 .] | start 3 is not after the hole 4: move the key into slot 4; the hole is now slot 5 |
| look at slot 6 (key 4, start slot 4) | [. . . 3 19 4 . .] | start 4 is not after the hole 5: move the key into slot 5; the hole is now slot 6 |
| slot 7 is empty: stop | [. . . 3 19 4 . .] |  |

The lookups afterwards, printed by the same program:

| call | slots examined | answer |
| --- | --- | --- |
| get(3) | 3 | found |
| get(19) | 3, 4 | found |
| get(4) | 4, 5 | found |
| get(11) | 3, 4, 5, 6 | absent |

**What happened?** Key 19 moved one slot to the left, then key 4 did; every key is again reachable from its start slot with no empty slot in between, and no tombstone was written. The lookups are even shorter than before (19 now takes 2 probes instead of 3). The run of full slots now ends at slot 5 instead of slot 6: the cluster shrank by one.

**The third policy of the churn experiment** is this one. The last block of `java -cp out TombstoneDemo`:

| steps | live | tombstones | unsuccessful probes | successful probes |
| --- | --- | --- | --- | --- |
| 0 | 4915 | 0 | 1.53 | 1.21 |
| 1000 | 4915 | 0 | 1.53 | 1.23 |
| 5000 | 4915 | 0 | 1.51 | 1.23 |
| 10000 | 4915 | 0 | 1.52 | 1.22 |
| 20000 | 4915 | 0 | 1.52 | 1.21 |
| 40000 | 4915 | 0 | 1.51 | 1.19 |
| 80000 | 4915 | 0 | 1.52 | 1.19 |

Live keys missing after all those deletions: 0 of 4,915. The formulas at α = 0.30 with no tombstones are 1.52 (unsuccessful) and 1.21 (successful), and the table is as cheap as one that has never seen a deletion. `java.util.IdentityHashMap` does exactly this: its source describes a linear-probe table and its `closeDeletion` method cites Knuth's Section 6.4 Algorithm R (read in the JDK's `src.zip`; not run here). The price is a more delicate algorithm, since the test "may this key move?" is cyclic and easy to get wrong, and it has no analogue for quadratic probing or double hashing, where a key's later slots are not adjacent.

---

🔬 **Section Challenge — Deleting from a probing table**

**Challenge 3 (Debug):** A student's `remove` empties the slot of the removed key. Their random test (inserts and lookups only, then a final check) passes. Name a short sequence of operations that shows the bug, using the table of section 1.

<details><summary>Answer</summary>

`put(3)`, `put(11)` (both start at slot 3, so 11 lands in slot 4), `remove(3)`, `get(11)`. Removing 3 empties slot 3, and `get(11)` starts at slot 3, sees an empty slot immediately and reports absent, though 11 is in slot 4. The student's test never *removed* a key before looking others up, so it could not see the problem; the failing pattern is **delete, then look up a key that was stored behind the deleted one** (section 8). This is how the Lab 2 grader finds it: it builds a cluster of colliding keys, deletes from the middle and the front, and looks up the keys behind them.

</details>

**Challenge 4 (Reasoning):** In the churn table with no clean-up, the successful search cost rises only from 1.21 to about 1.5 while the unsuccessful cost goes from 1.5 to 609. Explain, and say at which (live + tombstones)/m the unsuccessful cost would become infinite.

<details><summary>Answer</summary>

A successful search stops at its key's slot. Its cost depends only on the tombstones in front of the key, not on the empty slots, so it stays near 1.5. An unsuccessful search stops only at an **empty** slot, and the number of empty slots is m − live − tombstones, which shrinks as tombstones accumulate. Roughly, a failed search walks to the next empty slot. With 21 empty slots among 16,384, that walk is on the order of 16,384 / 21 ≈ 780 slots, the same order as the measured 609. If (live + tombstones)/m reaches **1**, there is no empty slot, and the search never terminates: a table must always keep at least one empty slot, and a good implementation keeps many.

</details>

---

# Part 3 — Cuckoo hashing, choosing, summary

## 12. Cuckoo hashing: evictions drawn one by one

**The situation.** Chaining and probing give *expected* constant lookups; the worst lookup can be long (L04's longest chain, or a run of 3,000 slots in section 7). **Cuckoo hashing** (Pagh and Rodler, 2001) is an optional topic that trades a more complicated insert for a lookup that touches **at most two slots, always**. The repository summarises it in [Study-Partner View — Cuckoo Hashing](../../../../02_Data_Structures/A4_Randomized_Data_Structures/04_cuckoo_hashing_worst_case_o_1.md#-study-partner-view--cuckoo-hashing); the code further down that page was not usable and is not linked, so the algorithm is derived here.

**The structure.** Two arrays T1 and T2 of r slots each, and two independent hash functions h1 and h2. **Invariant:** every key x is stored either at T1[h1(x)] or at T2[h2(x)]. Then:

- `get(x)` looks at exactly two slots.
- `remove(x)` empties the slot that holds it. No tombstones are needed: nothing is probed beyond those two slots, so an empty slot means nothing.

**Insert** is the interesting part:

1. Put x in T1[h1(x)]. If that slot was empty, done.
2. Otherwise the occupant y is **evicted** (the cuckoo's habit). Put y in T2[h2(y)].
3. If that slot was empty, done; otherwise evict *its* occupant z and put z in T1[h1(z)], and so on, alternating between the tables.
4. If the chain does not end after a bound (say 500 evictions), the table is in a state it cannot resolve: **rebuild** with fresh hash functions (and larger arrays if needed).

**Do it with chosen hash values.** [`CuckooTrace.java`](../labs/lab2/CuckooTrace.java) inserts the keys A, B, C, D, E into two tables of four slots. The pair after each key is its (h1, h2). `java -cp out CuckooTrace` (a dot is an empty slot):

| insert | step | T1 (slots 0 to 3) | T2 (slots 0 to 3) |
| --- | --- | --- | --- |
| insert A (h1 = 1, h2 = 2) | put A in T1[1] (empty): done | [.A..] | [....] |
| insert B (h1 = 3, h2 = 2) | put B in T1[3] (empty): done | [.A.B] | [....] |
| insert C (h1 = 0, h2 = 1) | put C in T1[0] (empty): done | [CA.B] | [....] |
| insert D (h1 = 1, h2 = 2) | put D in T1[1], evicting A | [CD.B] | [....] |
|  | put A in T2[2] (empty): done | [CD.B] | [..A.] |
| insert E (h1 = 1, h2 = 1) | put E in T1[1], evicting D | [CE.B] | [..A.] |
|  | put D in T2[2], evicting A | [CE.B] | [..D.] |
|  | put A in T1[1], evicting E | [CA.B] | [..D.] |
|  | put E in T2[1] (empty): done | [CA.B] | [.ED.] |

**What happened?**

- A, B and C found empty slots in T1 and stayed there.
- D wants T1[1], where A sits. D takes the slot, A is evicted and goes to *its other home* T2[2], which is empty: done after one eviction.
- E wants T1[1], now D's slot. E takes it, D is evicted and goes to T2[2], where A sits, so A is evicted in turn and goes back to T1[1] (its first home), evicting E. E goes to its other home T2[1], which is empty. Three evictions, and every key ends in one of its two homes.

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

## 13. When does the chain end? The load limit, and perfect hashing

**The situation.** How full can a cuckoo table get? [`CuckooDemo.java`](../labs/lab2/CuckooDemo.java) builds tables of two arrays of 16,384 slots from scratch at various loads (n over both tables), 20 times each, with a bound of 500 evictions per insert. `java -cp out CuckooDemo`:

| load n / 2r | n | builds that completed | evictions per insert |
| --- | --- | --- | --- |
| 0.30 | 9,830 | 20 of 20 | 0.298 |
| 0.40 | 13,107 | 20 of 20 | 0.446 |
| 0.45 | 14,745 | 20 of 20 | 0.556 |
| 0.48 | 15,728 | 19 of 20 | 0.647 |
| 0.50 | 16,384 | 18 of 20 | 0.736 |
| 0.52 | 17,039 | 10 of 20 | 0.859 |
| 0.55 | 18,022 | 0 of 20 | - |

At load 0.40 the program also checked: 13,107 of 13,107 inserted keys found, and every `contains()` examines exactly 2 slots (h1 in table 1, h2 in table 2).

**What happened?** Up to a load of 0.45 every build completes, with fewer than one eviction per insert on average. Around 0.5 builds start to fail, at 0.52 half fail and at 0.55 none completes. This is the known limit of the two-table scheme: the keys are the edges of a random graph whose vertices are the 2r slots, and insertion succeeds as long as no connected component has more edges than vertices, which random graphs guarantee with good probability only while n stays below r, that is, load 0.5 (a standard result about random graphs, stated here without proof and consistent with the measurement). The price of the worst-case lookup is therefore **memory**: half of the slots must stay empty. Variants with three hash functions, or with buckets of several slots, reach much higher loads; they are not run here. The repository page also quotes figures for a "stash" variant and a practical load of 0.98; those were not checked and should not be relied on.

**Perfect hashing**, the other route to worst-case constant lookups, applies to a **static** set of keys known in advance: draw h from a universal family into a table of m = n² slots. The expected number of colliding pairs is at most C(n, 2)/m < 1/2, so by Markov's inequality a random draw has *no* collision with probability above 1/2; redraw until it does. Two levels (a first table of n buckets, each bucket with its own n_i² table) cut the space to O(n) expected. The construction is derived in the books and is not implemented in this course.

## 14. Chaining or probing?

**The situation.** The measurements give the rules for choosing; the rest has to be stated carefully.

| | Chaining | Linear probing | Double hashing | Cuckoo |
| --- | --- | --- | --- | --- |
| Load factor allowed | any α (cost grows linearly) | α < 1; keep ≤ about 0.5 to 0.7 | α < 1; 10 probes for a failed search at 0.9 | ≤ 0.5 (two tables) |
| Expected failed-search cost | α | ½(1 + 1/(1 − α)²) | 1/(1 − α) | 2 probes |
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

Java itself uses both: `HashMap` chains (L04) and `IdentityHashMap` probes linearly (its source says so, as in section 11).

---

🔬 **Section Challenge — Choosing and cuckoo**

**Challenge 5 (Calculation):** A cuckoo table has two arrays of 1,024 slots. Using the measured limit, about how many keys can it hold before inserts begin to fail, and what is the worst-case number of slots a lookup examines at that size?

<details><summary>Answer</summary>

The measured transition is at a load of about 0.5 of the total 2,048 slots, that is about **1,024 keys**: builds were reliable up to 0.45 (about 920 keys) and failed in about half of the tries at 0.52 (about 1,065). In the run of section 13, the expected number of evictions per insert rose from 0.56 to 0.86 across that range. A lookup examines **at most two** slots (one per table), at any load. Both statements are for two tables and two hash functions; with more tables the threshold moves.

</details>

**Challenge 6 (Design):** You are asked to build a cache that holds at most 10,000 sessions, adding and removing thousands per second, with a tight memory budget. Choose between chaining and linear probing and state the one rule that keeps your choice from degrading.

<details><summary>Answer</summary>

Either works; the question is the rule. With **linear probing** (compact, no node per entry), allocate at least 2 × 10,000 slots (load at most about 0.5, where unsuccessful lookups cost 2.5 probes), delete with **backward shifting**, or tombstones with a rebuild when live + tombstones exceeds half the table. Section 10 shows what happens if you forget the rule: probes grow from 1.5 to over 600 at constant live load. With **chaining**, deletion is trivial and nothing accumulates, at the price of a node per session and pointer chasing. For a memory-constrained, high-churn cache, linear probing with the rebuild rule is the better fit; for a lower-effort, lower-risk choice, chaining.

</details>

---

## 15. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Keys that were stored are reported absent after unrelated deletes | Deletion emptied a slot inside a probe sequence (section 8) | Test: delete from the middle of a cluster, then look up keys behind it | Tombstones, or backward shift for linear probing |
| The same key appears twice, or `remove` leaves a ghost | `put` wrote into a tombstone without continuing to the first empty slot (section 9) | Update a key that lives behind a tombstone; check size and a second `remove` | Remember the first tombstone, keep searching to an empty slot |
| Failed lookups get slower and slower with constant live data | Tombstones accumulate and count as occupied (section 10) | Count live and dead slots; measure probes for absent keys | Rebuild when live + dead exceeds the threshold |
| Lookup or insert loops forever | No empty slot left, or a probe sequence that does not reach every slot (even step, plain i·i) | Count empty slots; test the sequence on a small table | Keep empty slots; odd steps; triangular numbers; power-of-two sizes |
| Probes explode at moderate load with linear probing | Clustering; keys with equal low bits start in the same run | Longest run; histogram of start slots | Mix bits before masking, lower the load, or use double hashing |
| Crash with a negative index | `hash % m` with a negative hash, or `Math.abs(Integer.MIN_VALUE)` | Test keys with a negative hash, including the minimum | Mask with `m - 1` on a power-of-two table, or clear the sign bit |
| Resize loses entries | Entries copied to the same slot numbers instead of being rehashed | Compare size and lookups before and after a resize | Re-place every key with the new capacity (L04 section 13) |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "To delete a key, empty its slot." | A lookup stops at an empty slot, so the keys behind it disappear from view (section 8). Use a tombstone or shift the keys back. |
| "Tombstones cost nothing." | They count as occupied for every failed search. Without a rebuild, failed searches degraded from 1.5 to 609 probes at constant live load (section 10). |
| "Any step works for double hashing." | The step must share no factor with m: on a power-of-two table it must be odd. Step 6 in 16 slots visits only 8 of them (section 4). |
| "Quadratic probing always visits every slot." | The triangular form i(i + 1)/2 does on a power-of-two table; other forms and sizes may not (section 4). |
| "Linear probing and double hashing cost the same at the same load." | At α = 0.8 a failed search costs 13.0 probes with linear probing and 5.0 with double hashing (section 6). |
| "An open-addressing table can be filled to the last slot." | The cost grows like 1/(1 − α). Keep α near 0.5 (section 6). |
| "Cuckoo hashing makes every operation constant time." | Lookups take at most two probes. Inserts can run into a cycle of evictions and then need a rebuild, and the load must stay below about 0.5 (sections 12, 13). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Open addressing** | every entry is stored in the table's array; no lists |
| **Probe, probe sequence** | one slot examined; the order s(k, 0), s(k, 1), … in which a key tries the slots |
| **Linear, quadratic probing, double hashing** | step 1; steps by triangular numbers; step g(k) from a second hash |
| **Cluster, primary clustering** | a run of full slots; the effect that long runs grow faster than short ones |
| **Reachability invariant** | no slot between a key's start slot and its actual slot is empty |
| **Tombstone** | a marker in a deleted slot: a lookup continues past it, an insert may reuse it |
| **Backward shifting** | deletion for linear probing that moves later keys of the run back into the hole |
| **Cuckoo hashing** | each key has exactly two possible slots; an insert evicts the current occupant to its other slot |
| **Perfect hashing** | a function without collisions, built for a fixed key set |

## 16. The lecture on one page

- **Open addressing** stores entries in the array itself. A key follows its probe sequence; a lookup stops at an **empty** slot (absent) or at the key (found). This is correct because of the **reachability invariant**: nothing between a key's start and its slot is ever empty.
- **Clusters.** In linear probing a run of L full slots grows with probability about (L + 2)/m per insert, so big runs get bigger (primary clustering). **Quadratic** probing (triangular numbers) and **double hashing** (odd step) visit every slot of a power-of-two table, as proved above, and spread the collisions.
- **Cost.** Idealised open addressing costs **1/(1 − α)** probes for a failed search and (1/α) ln(1/(1 − α)) for a successful one; double hashing matches these. Linear probing costs ½(1 + 1/(1 − α)²) and ½(1 + 1/(1 − α)): 13.0 against 5.0 probes at α = 0.8. Keep α near 0.5.
- **Deletion** must keep the invariant. Emptying the slot hides the keys behind it (probe by probe in section 8). A **tombstone** keeps the search going, but `put` must not write into one before the key is known to be absent, and a rebuild policy must count tombstones (without it, failed searches degrade from 1.5 to 609 probes at constant live load). **Backward shifting** removes the hole for linear probing.
- **Cuckoo hashing** gives lookups of at most two probes by evicting; it needs load at most about 0.5 (two tables). **Perfect hashing** does the same for static key sets.
- Choose chaining or probing from the **workload**, deletions and what must be guaranteed, and measure probes, not seconds.

## Self-test

Close the lecture. Do each task on paper or explain it aloud, then open the answers. If one goes wrong, go back to the section in brackets.

1. A table of 8 slots uses linear probing with h(k) = k mod 8. Insert 3, 11, 19 and 4. Where does each key land, and how many probes does each insert take? (1, 3)
2. In that table, how many probes does a lookup of the absent key 27 take? (2)
3. Delete 11 by emptying its slot, then look up 19. What goes wrong? Do the same lookup with a tombstone in slot 4. (8, 9)
4. On a table of 8 slots, list the slots that quadratic probing i(i + 1)/2 visits from slot 0, and those that double hashing with step 2 visits. Which one fails, and why? (4)
5. What do idealised open addressing and linear probing cost at α = 0.5, for a failed and for a successful search? (6)
6. Why must `put` not write a new key into the first tombstone it meets? (9)
7. Why does backward shifting work for linear probing but not for double hashing? (11)
8. Why does a cuckoo lookup take at most two probes, and what does that cost in memory? (12, 13)

<details><summary>Answers with reasons</summary>

1. 3 lands in slot 3 (1 probe). 11 starts at 3, which is taken, and lands in 4 (2 probes). 19 starts at 3 and lands in 5 (3 probes). 4 starts at 4, which is taken, and lands in 6 (3 probes).
2. 27 mod 8 = 3. The lookup reads slots 3, 4, 5 and 6, all full with other keys, and stops at the empty slot 7: 5 probes.
3. With slot 4 empty, the lookup of 19 reads slot 3 (3), then slot 4, finds it empty and answers "absent" after 2 probes, although 19 is in slot 5. With a tombstone it reads 3, passes the tombstone in 4 and finds 19 in slot 5: 3 probes.
4. Quadratic: 0, 1, 3, 6, 2, 7, 5, 4, every slot once. Step 2: 0, 2, 4, 6, 0, …, only four slots. The step 2 shares the factor 2 with m = 8; an odd step would visit all eight.
5. Idealised: 1/(1 − α) = 2 probes for a failed search and (1/α) ln(1/(1 − α)) = 2 ln 2 ≈ 1.39 for a successful one. Linear probing: ½(1 + 1/(1 − α)²) = 2.5 and ½(1 + 1/(1 − α)) = 1.5.
6. The same key may already be stored further along its probe sequence, behind the tombstone. Writing it into the tombstone would store it twice. `put` must first search up to an empty slot; only if the key is absent may it reuse the first tombstone.
7. In linear probing the slots a key tried are exactly the run from its start slot to its own slot. So a later key of the run may move into the hole when the hole lies between its start slot and its slot, and the hole moves on until the run ends. With double hashing the slots a key tried are scattered over the table, a hole can lie on the sequences of keys anywhere, and there is no run to shift.
8. Every key is in one of its two possible slots, so a lookup reads at most those two and is done. The price is that the load must stay below about 0.5, so about half of the slots are empty.

</details>

If all eight are right, do [Lab 2](../labs/LAB2_Hash_Tables.md).

**Next:** [L06](L06_Sorting_I_Merge_Sort_And_The_Lower_Bound.md) begins sorting: simple sorts, merge sort and the Ω(n log n) lower bound for comparison sorting.

## Reading

- algs4 §3.4 *Hash Tables* (read before Lab 2).
- ODS Ch 5 *Hash Tables* (read before Sheet 2).

Section numbers and titles were taken from each book's table of contents (see the [syllabus](../README.md)); the explanations in this lecture are this course's own, not the books'. For a chaining implementation to compare with the lab, see [the repository's Java version](../../../../02_Data_Structures/01e_HashTable/02_implementation_without_collections.md#-implementation-without-collections).
