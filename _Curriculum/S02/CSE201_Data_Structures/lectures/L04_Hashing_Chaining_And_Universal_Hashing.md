> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 4 · Lab: [Lab 2](../labs/LAB2_Hash_Tables.md) · Exercises: [Sheet 2](../exercises/SHEET2_Hashing.md)

# L04 — Hashing I: Chaining, Load Factor and Universal Hashing

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) state the dictionary problem and show why sorted arrays and lists cannot solve it in constant time; (2) derive the expected cost of a chaining lookup as a function of the load factor and check it against a measurement; (3) construct, for a given fixed hash function, a set of keys that all collide, and say what that costs; (4) prove that the Carter–Wegman family is universal and that universality gives expected constant time for every key set; (5) explain why resizing by doubling costs O(1) amortised per insert; (6) read the bin structure of a JDK 8 `HashMap` and explain what its design protects against. |
| **Prerequisites** | L01 (Landau notation), L02 (amortised analysis), B1-DISC (sums, expectation of indicator variables) |
| **Reading** | algs4 §3.4 *Hash Tables*; ODS Ch 5 *Hash Tables* |
| **Time** | 2 hours lecture, 4 hours reading and practice |
| **Verified on** | Every number below was produced on Windows 11 Home (10.0.26200), JDK 1.8.0_211 (HotSpot 64-bit). The grader of Lab 2 uses Python 3.13.14. The programs are in [`../labs/lab2/`](../labs/lab2/); compile and run each with `javac X.java` then `java X`. |

---

## 1. The problem: look things up by name

A **dictionary** (also called a map or associative array) stores pairs *(key, value)* and supports three operations: `put(key, value)`, `get(key)` and `remove(key)`. The keys come from a **universe** U, which is huge compared with the set S of keys actually stored: all 32-bit integers (about 4.3 billion values), all strings of up to 20 characters, all URLs. The number n of stored keys is small by comparison, thousands or millions.

How cheaply can we do it? Three obvious structures set the baseline.

| Structure | `get` | `put` | Why |
| --- | --- | --- | --- |
| Unsorted array or linked list | n comparisons | n comparisons (must check for a duplicate) | Scan everything |
| Sorted array | about log₂ n comparisons | n moves | Binary search finds a key fast, but an insert shifts elements |
| Balanced search tree (L09, L10) | O(log n) | O(log n) | Pay a logarithm for keeping the keys ordered |

The last two pay for something this problem does not ask for: **order**. A dictionary never asks which key comes next. If all we need is "is k stored, and where?", the question is whether a cheaper structure exists, one that spends nothing on order.

There is an extreme case where it does. If U is small, say the keys are the integers 0 to 999, allocate an array of 1,000 slots and store the value for key k in slot k. This is **direct addressing**: all three operations take one array access. It fails when U is huge, because the array would need |U| slots: 2³² slots (16 GiB for ints alone) to store ten thousand keys.

**Hashing** keeps the array but shrinks it. A **hash function** h maps the universe to the small range {0, 1, …, m − 1}, where m is the number of slots (we say **buckets**). Key k is kept in bucket h(k). Now we have a trade: the table is small, but because |U| > m, **two different keys must sometimes share a bucket**. This is the pigeonhole principle, and it is not a flaw of a particular function. It gives us the rest of the lecture in one fact:

> **Pigeonhole.** For any function h from U to m buckets, some bucket receives at least |U| / m keys of the universe.

For 32-bit integer keys and m = 1,024 buckets that is at least 2³² / 2¹⁰ = 4,194,304 keys that share a bucket under any function you can write. A **collision** is a pair of distinct keys with h(x) = h(y). The design question is: *how do we store the keys that collide, and how do we keep collisions rare for the keys we actually have?* Section 2 answers the first half; Sections 4 and 5 answer the second.

## 2. Chaining

The simplest answer to "where do colliding keys go" is **chaining**: each bucket holds a linked list of the entries whose keys hash to it.

```java
// ChainDemo.java (excerpt): int keys, nodes in parallel arrays, counts one comparison per node examined
boolean find(int x) {
    for (int p = head[h(x)]; p != -1; p = nxt[p]) { cmp++; if (key[p] == x) return true; }
    return false;
}
void insertNew(int x) { int b = h(x); key[n] = x; nxt[n] = head[b]; head[b] = n++; }   // new node goes to the front
```

`get(k)` computes h(k), walks the chain in that bucket and compares keys; `put(k, v)` does the same walk (to find an existing entry to update) and otherwise adds a node; `remove(k)` unlinks the node it finds. All three cost 1 (computing h and indexing) plus the number of nodes examined. **Everything depends on how long the chains are.**

```mermaid
flowchart LR
    K["key k"] --> H["compute h(k), an index in 0 to m-1"]
    H --> B["bucket h(k)"]
    B --> C1["node: key 41"]
    C1 --> C2["node: key 7"]
    C2 --> C3["node: key 93"]
    C3 --> N["end of chain"]
    C1 -. "equals k? stop" .-> R["found: return the value"]
    C3 -. "equals k? stop" .-> R
    N -. "reached the end" .-> A["not found"]
```

**How to read this diagram.** The key is turned into one bucket index by the hash function (top row); from the bucket we follow the chain left to right and compare each node's key with k. A match at any node ends the search (dotted arrows to "found"); falling off the end means the key is absent. The thing to notice is that **the hash function does only one job, choosing the bucket**. Correctness never depends on h: a terrible h still gives right answers, only slowly. A bad hash function is therefore a performance bug that no test of results will reveal.

## 3. The cost of chaining: the load factor

Let n keys be stored in m buckets. The **load factor** is α = n / m, the average number of keys per bucket. To say anything about cost we need an assumption about h, and we state it as clearly as we can:

> **Simple uniform hashing (SUH).** Every key is equally likely to go to each bucket, independently of every other key: Pr[h(k) = i] = 1/m.

Under SUH the cost follows by counting with **indicator variables**. Fix a key x that is *not* stored. Its search walks the whole chain of bucket h(x). For each stored key y define the indicator X_y = 1 if h(y) = h(x), and 0 otherwise. Then Pr[X_y = 1] = 1/m, and the chain length is the sum of the X_y over the n stored keys. By linearity of expectation (no independence needed):

E[comparisons, unsuccessful search] = Σ over stored y of Pr[h(y) = h(x)] = n · (1/m) = **α**.

For a stored key x the search stops at x. Suppose x was the i-th key inserted and new keys go to the *front* of the chain. Then the nodes examined are x itself and the keys inserted after x that landed in the same bucket. Each of the n − i later keys lands there with probability 1/m, so the expected number of comparisons is 1 + (n − i)/m. Averaging over i = 1, …, n:

E[comparisons, successful search] = 1 + (1/n) Σᵢ (n − i)/m = 1 + (n − 1)/(2m) = **1 + α/2 − α/(2n)**.

Both are O(1 + α), so a table kept at α ≤ 1 has constant expected search cost. Test the formulas. [`ChainDemo.java`](../labs/lab2/ChainDemo.java) fills a table with 100,000 random keys, varying m, and counts comparisons for 100,000 lookups of stored keys and 100,000 lookups of absent keys:

```text
1. random keys, m buckets, n = 100000 (comparisons per lookup, measured vs formula)
    alpha        m | unsuccessful: meas / alpha | successful: meas / 1+a/2  
     0.25   400000 |    0.246 / 0.250           |    1.126 / 1.125          
     0.50   200000 |    0.495 / 0.500           |    1.250 / 1.250          
     1.00   100000 |    0.996 / 1.000           |    1.501 / 1.500          
     2.00    50000 |    1.991 / 2.000           |    2.000 / 2.000          
     4.00    25000 |    3.988 / 4.000           |    2.992 / 3.000          
     8.00    12500 |    7.985 / 8.000           |    4.995 / 5.000          
```

The agreement is to three digits.

The average hides the spread. The same program prints the fraction of buckets with each chain length at α = 1 and compares it with the Poisson distribution with mean 1, the distribution you get when n → ∞ with α fixed:

```text
2. chain-length distribution at alpha = 1 (n = m = 100000): measured fraction of buckets vs Poisson(1)
   length 0: measured 0.3673   Poisson(1) 0.3679
   length 1: measured 0.3688   Poisson(1) 0.3679
   length 2: measured 0.1835   Poisson(1) 0.1839
   length 3: measured 0.0619   Poisson(1) 0.0613
   length 4: measured 0.0148   Poisson(1) 0.0153
   length 5: measured 0.0030   Poisson(1) 0.0031
   length 6: measured 0.0006   Poisson(1) 0.0005
   longest chain: 8  (about ln n / ln ln n = 4.7)
```

Two things to take from it. First, even with a perfectly random function **about 37% of the buckets are empty at α = 1** and about 8% hold three or more keys, so "one key per bucket" is not what a good hash function delivers. Second, the *longest* chain is not 1 but 8 for 100,000 keys. The typical lookup is cheap; the worst bucket is not. Its length grows like log n / log log n, which is why claims about hash tables need the word "expected" in front of them.

The table owner chooses m, and so chooses α; Section 6 shows how a table keeps α bounded as n grows. First we have to deal with the assumption that made this section work.

---

🔬 **Section Challenge — Chaining and load**

**Challenge 1 (Calculation):** A chaining table has m = 2,000 buckets and holds n = 3,000 keys, and hashing is simple uniform. Give the expected number of key comparisons for (a) an unsuccessful search and (b) a successful search. Then say how many buckets you would expect to be empty if n and m were both very large with the same α.

<details><summary>Answer</summary>

α = 3,000 / 2,000 = 1.5. (a) An unsuccessful search compares with the whole chain, expected α = **1.5** comparisons. (b) A successful search expects 1 + α/2 − α/(2n) = 1 + 0.75 − 1.5/6,000 = **1.74975**, which is about 1.75. For large tables the number of keys in a bucket is Poisson with mean α, so the fraction of empty buckets is e^(−α) = e^(−1.5) ≈ **0.223**: about 22% of the buckets are empty even though the table holds 1.5 keys per bucket on average. (The measurement above shows the same effect at α = 1: 0.3673 measured against e⁻¹ = 0.3679.)

</details>

**Challenge 2 (Reasoning):** Section 3 proved E[unsuccessful] = α using linearity of expectation. A classmate objects: "the keys are not independent, because inserting one key changes where the next one goes." Is the proof wrong?

<details><summary>Answer</summary>

No. Linearity of expectation holds for **any** random variables, dependent or not: E[ΣX_y] = ΣE[X_y]. The proof only needs Pr[h(y) = h(x)] = 1/m for each single pair, which is a statement about one key y and one key x. Insertion does not move earlier keys (a chain only gains nodes), so each indicator X_y depends only on where h sends y and x. Independence would matter for **variance** and for tail bounds on the chain length (it is what makes the Poisson shape in the measurement), not for the expectation. Remember this: the proof in Section 5 uses a much weaker assumption than SUH, and it works for exactly this reason.

</details>

---

## 4. Why a fixed hash function has a bad input

Section 3 assumed that h behaves like a random function. A real h is a fixed piece of code, and the pigeonhole principle of Section 1 says that for *any* such code, some keys collide. The question that decides whether a table is safe is whether the keys we will meet *happen to be* those keys. Often they are not, and the table works. But anyone who can choose the keys, such as a client of a web service or a program generating identifiers, can choose the bad ones on purpose. We now construct them.

**The simplest modular hash.** Take h(x) = x mod m with m = 1,000. A key is in bucket 0 exactly when it is a multiple of 1,000. So the keys 0, 1000, 2000, …, 1999000 (2,000 of them) all collide. [`Collide.java`](../labs/lab2/Collide.java) inserts 2,000 keys each way, doing a lookup before every insert and counting key comparisons:

```text
1. fixed hash h(x) = x mod m, m = 1000, n = 2000 keys
   random keys     : longest chain    7, total comparisons      2,065
   multiples of 1000: longest chain 2000, total comparisons  1,999,000  (n(n-1)/2 = 1,999,000)
```

Random keys cost about one comparison each (2,065 in total). Multiples of 1,000 cost n(n − 1)/2 = 1,999,000 comparisons: every insert walks the whole chain built so far, the sum 0 + 1 + … + (n − 1). That is a factor of **968** more work for the same number of keys, and the structure has degenerated into a linked list, so `get` costs Θ(n) and building the table Θ(n²).

**A power-of-two table.** Production tables often use a size that is a power of two, so that "mod m" becomes a cheap bit mask: h(x) = x & (m − 1) keeps the low bits. That makes the failure *easier* to trigger:

```text
2. fixed hash h(x) = x & (m-1), m = 1024 (a power-of-two table), n = 2000 keys
   random keys           : longest chain    8, total comparisons      1,949
   multiples of 1024     : longest chain 2000, total comparisons  1,999,000
   i*1024 + 37           : longest chain 2000, total comparisons  1,999,000
   even numbers 0,2,4,...: longest chain    4 (only half the buckets are ever used)
```

All keys that agree in their low ten bits collide, whatever the other bits are. Real data does that: addresses aligned to 1,024 bytes, identifiers with a type tag in the low bits. The last row is the quieter version of the same problem: the even numbers, a perfectly innocent key set, can use only half of the buckets, which doubles the effective load factor without any attacker.

**Is a fancier function safer?** Suppose we scramble: h(x) = ⌊(x · 2,654,435,761 mod 2³²) / 2²²⌋, a multiplicative hash that takes the top 10 bits of the product. It looks random, and on random keys it behaves like it. But an adversary who knows the code does not need to understand it. Run through x = 0, 1, 2, … and keep those with h(x) = 0. Each x qualifies with probability 1/m, so about m · n values must be tried to collect n keys:

```text
3. a scrambled function is no safer: h(x) = (x * 2654435761L mod 2^32) >>> 22  (10 bits, m = 1024)
   searching x = 0,1,2,... for keys with h(x) = 0: 2000 keys found after trying 2,047,047 values (about m * n = 2,048,000)
   random keys   : longest chain    9, total comparisons      1,944
   searched keys : longest chain 2000, total comparisons  1,999,000
   first five colliding keys: 0 610 1597 3194 4181
```

Two million evaluations of a one-line function is a trivial amount of work. **Changing m to a prime does not help either**: for h(x) = x mod 1,009 the multiples of 1,009 collide. The lesson is the one the pigeonhole principle announced: *for any fixed function there is a set of keys that is catastrophic, and finding it is cheap*. The defence cannot be "choose a cleverer fixed function". It has to remove the adversary's knowledge.

```mermaid
flowchart TD
    Q1{"Do you control or trust every key the table will see?"}
    Q1 -->|"yes: internal ids, own data"| Fixed["A well-mixed fixed hash is fine: keep alpha bounded and measure the longest chain"]
    Q1 -->|"no: client input, file contents"| Rand["Draw the function at random at start-up from a universal family"]
    Rand --> Q3{"Is a worst-case bound per bucket also needed?"}
    Q3 -->|"yes"| Tree["Cap each bin: a balanced tree instead of a list"]
    Q3 -->|"no"| Done["Expected O(1) is enough"]
```

**How to read this diagram.** Work down from the first question. If every key comes from code you control, a fixed hash is acceptable because nobody is hunting for its bad inputs, though you should still measure. If someone else chooses the keys, a fixed hash is a liability whether or not the code is public, because collisions can be found by the search above; the answer is to make the function random (Section 5). The last question is the second line of defence, which Section 7 shows in the JDK. The thing to notice is that **the choice depends on who picks the keys, not on how good the function looks.**

## 5. Universal hashing: randomise the function

The adversary's advantage is that the function is fixed before the keys are chosen, so the keys can be fitted to it. Reverse the order: fix a **family** H of hash functions that is public, and make the table pick its function **at random from H when it is created**, after the keys are decided. The adversary can choose any key set but cannot know which h will be used. The order of play matters.

```mermaid
sequenceDiagram
    participant Adv as Adversary
    participant Tab as Table owner
    Note over Adv,Tab: The family H is public. Only the draw below is secret
    Adv->>Tab: chooses and commits to the key set S of n keys
    Tab->>Tab: draws a function h from H uniformly at random
    Tab->>Tab: inserts the keys of S using h
    Note over Tab: the cost is now a random variable over the draw of h
    Note over Adv,Tab: The adversary can aim at one fixed h but not at a random one
```

**How to read this diagram.** Time runs downward. The adversary acts first and fixes the key set; only afterwards does the table owner draw h. The cost of the run therefore depends on a random choice that the adversary could not see when choosing the keys. The thing to notice is the order: the key set is fixed by someone who does not know the draw, which is why the guarantee we derive holds for *every* key set, not for an average over key sets.

What property must the family have? The proof of Section 3 used exactly one fact about h: for two keys, the probability of a collision is 1/m. Ask for that and nothing more.

> **Universal family.** A family H of functions U → {0, …, m − 1} is **universal** if for every pair of distinct keys x ≠ y, Pr over h drawn uniformly from H of [h(x) = h(y)] ≤ 1/m.

(A random function has probability exactly 1/m. Universality asks only for "no worse than random, for pairs".) Section 3's proof now goes through without SUH.

**Theorem (expected chain length).** Let h be drawn uniformly from a universal family, and let S be any set of n keys stored in m buckets. For any key x, the expected number of keys of S other than x that share x's bucket is at most n/m. Therefore the expected cost of `get(x)` is at most 1 + α for a stored x, and at most α for an absent x.

*Proof.* For each y in S with y ≠ x let X_y = 1 if h(y) = h(x). By universality E[X_y] = Pr[h(y) = h(x)] ≤ 1/m. There are at most n such y. Linearity of expectation gives E[ΣX_y] ≤ n/m = α. ∎

No assumption was made about S, so the bound holds for the worst key set, including the multiples of 1,000 that destroyed x mod m. All the randomness is in h.

**A universal family you can implement.** Pick a prime p larger than every key. For a ∈ {1, …, p − 1} and b ∈ {0, …, p − 1} let

h_{a,b}(x) = ((a · x + b) mod p) mod m.

The family has p(p − 1) members, and choosing one means drawing a and b at random. (The code is `((a * x + b) % p) % m` with `long` arithmetic; in [`UniversalDemo.java`](../labs/lab2/UniversalDemo.java) p = 2³¹ − 1.)

**Theorem.** This family is universal.

*Proof.* Let x ≠ y be keys in {0, …, p − 1}. Look first at the intermediate values r = (a x + b) mod p and s = (a y + b) mod p, before the final "mod m". (1) r ≠ s. Their difference is a (x − y) mod p, and this is non-zero because a ≠ 0, x − y ≠ 0 and p is prime (so a product of non-zero numbers is not a multiple of p). (2) The map (a, b) ↦ (r, s) is a bijection from the p(p − 1) choices of (a, b) onto the p(p − 1) ordered pairs (r, s) with r ≠ s. Given such a pair, solve the two equations: a = (r − s)(x − y)⁻¹ mod p, which is non-zero because r ≠ s, and then b = r − a x mod p. So drawing (a, b) uniformly is the same as drawing an ordered pair (r, s) of distinct residues uniformly. (3) A collision h(x) = h(y) means r ≡ s (mod m). Fix r. The values s in {0, …, p − 1}, s ≠ r, with s ≡ r (mod m) number at most ⌈p/m⌉ − 1 ≤ (p − 1)/m. Summing over the p values of r, at most p(p − 1)/m of the p(p − 1) pairs collide. So Pr[h(x) = h(y)] ≤ 1/m. ∎

Do not trust a proof you have not tested, especially one with a ceiling in it. The family is small enough to check exhaustively for p = 101: for every pair of keys, count how many of the 101 · 100 functions collide, and report the worst pair ([`UniversalDemo.java`](../labs/lab2/UniversalDemo.java), part 1):

```text
1. exhaustive check: p = 101, universe {0..100}, all (a,b) with a in 1..100, b in 0..100
   m =  4: worst pair (0,1) collides with probability 0.24257   bound 1/m = 0.25000   OK
   m = 10: worst pair (0,1) collides with probability 0.09109   bound 1/m = 0.10000   OK
   m = 17: worst pair (0,1) collides with probability 0.04950   bound 1/m = 0.05882   OK
   m = 50: worst pair (0,1) collides with probability 0.01030   bound 1/m = 0.02000   OK
```

Every pair stays under 1/m, and the worst pair is always the pair 0, 1, whose images are r = b and s = a + b. Note why we need a ≠ 0: with a = 0 the function is the constant b mod m and every pair collides with probability 1; excluding it is what makes the bijection in step (2) work.

Now the adversary game, with the key set that kills x mod m: the 2,000 multiples of 1,000, in a table of m = 1,000 buckets, p = 2³¹ − 1, against 2,000 independent random draws of (a, b):

```text
2. the keys i*1000 (n = 2000, m = 1000) that give x mod m one chain of 2000, against 2000 random (a,b), p = 2^31 - 1
   median total comparisons 1276   mean 2170   worst draw 399000   longest chain over all draws 400
   draws costing more than 10x the bound: 8 of 2000
   proved bound on the expected total: C(n,2)/m = 1999   (x mod m would cost 1,999,000)
```

The total number of comparisons for building the table equals the number of colliding pairs, whose expectation is at most C(n, 2) / m = 1,999 by the theorem applied to each pair. The measured median of 1,276 and mean of 2,170 sit at that bound (the mean is slightly above it only because of sampling noise: two thousand draws contain a few very bad ones). Compare 1,999,000 for x mod m.

But read the other numbers honestly. The worst of the 2,000 draws cost **399,000** comparisons, 200 times the bound, and 8 draws in 2,000 (0.4%) exceeded ten times the bound. Universality bounds the **expectation**, not each run. By Markov's inequality the probability of exceeding ten times the expected cost is at most 10%, and the real figure here is far smaller, but it is not zero. A guarantee in expectation says "on average over my coin flips, never on a particular unlucky draw"; if one slow run is unacceptable, the table can detect a long chain and **redraw** (a, b), which is cheap compared with the damage.

The last part of the demo shows what the randomness protects. An adversary who *knows* one particular function h_{a₀,b₀} can search for keys that collide under it, exactly as in Section 4:

```text
3. keys searched against ONE known (a0,b0): 2000 keys with h(x) = 0
   under (a0,b0): total comparisons 1,999,000, longest chain 2000
   under 2000 fresh random (a,b): mean total comparisons 1966, worst 17713
```

Under the function the adversary targeted, the table is destroyed. Under fresh draws the same keys are harmless (mean 1,966). **The security is entirely in the secrecy and freshness of (a, b):** a table that draws (a, b) once and then reveals it, or reuses one fixed pair in every process, is back to Section 4.

Two practical remarks. First, implementations often replace "mod p" by multiplication and a shift, which is faster; the resulting multiply-shift family is known to be 2/m-universal, a constant factor weaker than the bound proved here (a literature result, not verified here), which is why the proof above is about the prime version. Second, CPython randomises the seed of its string hash at start-up (`hash('Alice')` printed a different number in each run, checked on 3.13), which is the same idea applied to a different function. The repository's chapter states the mechanism in [Why universal hashing defeats the adversary](../../../../02_Data_Structures/01e_HashTable/01_complete_understanding_the_why_before_the.md#why-universal-hashing-defeats-the-adversary) and the general principle in [The randomization countermeasure](../../../../02_Data_Structures/A4_Randomized_Data_Structures/01_why_randomize_a_data_structure.md#the-randomization-countermeasure); both are worth a read after this section.

---

🔬 **Section Challenge — Fixed functions and universal hashing**

**Challenge 3 (Calculation):** You hash 32-bit integer keys into m = 1,024 buckets with a fixed function. (a) How many keys of the universe must share one bucket, at least? (b) An adversary wants 5,000 colliding keys against the scrambled function above and tries x = 0, 1, 2, … in order. About how many values will the search examine?

<details><summary>Answer</summary>

(a) By the pigeonhole principle, some bucket receives at least 2³² / 1,024 = **4,194,304** keys. (b) Each candidate falls into bucket 0 with probability 1/1,024, so about 1,024 × 5,000 = **5.12 million** values must be examined, which is a trivial amount of work. The measured run above needed 2,047,047 tries for 2,000 keys, against the prediction of 2,048,000.

</details>

**Challenge 4 (Debug):** After seeing collisions with m = 1,000, a developer changes the table size to the prime 1,009 and reports "fixed". Show the keys that break it.

<details><summary>Answer</summary>

Any multiple of 1,009: 0, 1009, 2018, 3027, … all satisfy x mod 1,009 = 0, so n of them give one chain of length n and n(n − 1)/2 comparisons, exactly as in the measurement for m = 1,000. A prime modulus helps against keys with a *regular* structure such as multiples of 1,024 (which, being a power of two, share no factor with 1,009), but it does not remove bad inputs; it moves them. The pigeonhole principle is independent of what m is.

</details>

**Challenge 5 (Calculation):** A table with m = 1,024 buckets holds n = 1,024 keys, hashed by a function drawn from a universal family. (a) Bound the expected cost of `get(x)` for a stored key x. (b) Use Markov's inequality to bound the probability that the chain at x's bucket (including x) has 21 or more nodes.

<details><summary>Answer</summary>

(a) At most 1 + α = 1 + 1,024/1,024 = **2** expected comparisons (precisely, 1 + (n − 1)/m = 1.999). (b) Let L be the number of *other* keys in x's bucket, so the chain length is 1 + L. The theorem gives E[L] ≤ (n − 1)/m < 1. A chain of 21 or more nodes means L ≥ 20, and Markov's inequality gives Pr[L ≥ 20] ≤ E[L]/20 < **1/20 = 5%**. This is a weak bound (the real probability is far smaller) because universality only controls pairs; it is nevertheless a bound that holds for every key set.

</details>

**Challenge 6 (Reasoning):** Why can the table owner not simply draw (a, b) at random once and publish the function so that clients can compute bucket numbers themselves?

<details><summary>Answer</summary>

The guarantee is a statement about a draw the adversary does not know. Once (a, b) is public, the adversary can run the search of Section 4 against that exact function and find colliding keys in time about m·n, and the demo's part 3 shows the cost: 1,999,000 comparisons for 2,000 keys. The family may be public; the **draw** must stay secret, which is also why a seed that is the same on every machine (or constant between restarts) defeats the purpose. A table that is rebuilt with a fresh draw when it grows, or when a chain looks suspicious, is even harder to aim at.

</details>

---

## 6. Keeping α bounded: rehashing

All the bounds above are in terms of α = n/m, and n grows as keys arrive. A table with a fixed m and growing n has α → ∞ and cost Θ(n/m). So the table must **grow**: when α passes a threshold (0.75 in Java's `HashMap`), allocate a larger bucket array and **rehash**: recompute h for every stored key, because h takes m as a parameter and every key may move. Using the old bucket numbers in the new array is wrong. A resize costs Θ(n), so the growth rule decides whether the total is acceptable. [`ResizeDemo.java`](../labs/lab2/ResizeDemo.java) implements a chaining table that rehashes when α would exceed 0.75, starts at 16 buckets, counts every entry it moves, and compares two growth rules:

```text
rehash cost while inserting n keys (resize when n/m would pass 0.75), start m = 16
growth rule                         n   resizes  entries moved  moved per n
double (m -> 2m)               10,000        10         12,276         1.23
double (m -> 2m)              100,000        14        196,596         1.97
double (m -> 2m)            1,000,000        17      1,572,852         1.57
add 1000 buckets (m + 1000)     10,000        14         68,418         6.84
add 1000 buckets (m + 1000)    100,000       134      6,684,858        66.85
add 1000 buckets (m + 1000)    400,000       534    106,739,658       266.85
```

With doubling, the entries moved per insert stay between 1 and 2 however large n gets. With a fixed increment the cost per insert **grows linearly with n** (266.85 moved per insert at n = 400,000), so the whole run is quadratic. This is the lesson of L02 again, and the proof is the same geometric sum. With doubling, the resizes happen when the table holds about 0.75·16, 0.75·32, 0.75·64, … entries and move that many entries each. The last resize happens at some size s ≤ n and moves s entries; the one before moves about s/2, the one before that s/4, and so on:

total moves ≤ s + s/2 + s/4 + … < 2s ≤ 2n.

So rehashing costs less than 2 moves per insert **in total**, which is O(1) amortised, and matches the measured 1.23 to 1.97. A single insert can still cost Θ(n), the one that triggers a resize. When the table owner uses a universal family, the resize is also a natural moment to draw a new (a, b).

```mermaid
flowchart TD
    P["put(k, v)"] --> F["search the chain of h(k) for k"]
    F -->|"found: replace the value, size unchanged"| End1["done"]
    F -->|"not found"| L{"does n + 1 exceed 0.75 * m?"}
    L -->|"no"| Add["add a node to the chain, n = n + 1"]
    L -->|"yes"| G["allocate 2m buckets, recompute h for every stored key, move each node"]
    G --> Add
    Add --> End2["done"]
```

**How to read this diagram.** An insert first looks for the key (the top branch is an update, which never changes the load). Only a genuinely new key reaches the load test. Most inserts take the "no" exit and cost O(1 + α). Occasionally the test fails and the table pays Θ(n) to double, after which α is back to about 0.375. The thing to notice is that **the expensive step is rare and doubles the room**, so the next expensive step is twice as far away; that is exactly why the sum of the costs is geometric.

## 7. Case study: Java's `HashMap` on JDK 8

`java.util.HashMap` is chaining with a power-of-two bucket array, a load factor of 0.75, doubling on resize, and two defences against bad inputs. Everything in this section was observed on JDK 1.8.0_211 by reading `HashMap.table` through reflection, in [`JdkCollisions.java`](../labs/lab2/JdkCollisions.java). Behaviour in other JDK versions may differ and is **not verified here**. The repository's [walkthrough of put and get](../../../../02_Data_Structures/01e_HashTable.md#4-walkthrough-putalice-25-then-getalice) follows one key through the same steps.

**The key's own hash code.** A `String`'s `hashCode()` is specified as s[0]·31ⁿ⁻¹ + s[1]·31ⁿ⁻² + … + s[n−1]. It has no random seed in JDK 8: the source of `HashMap`, `Hashtable` and `String` in the JDK's `src.zip` contains no hash seed, and the value for a given string is the same in every run. Colliding strings are therefore easy to build: "Aa" and "BB" have the same hash code, since 65·31 + 97 = 66·31 + 66 = 2112, and because the polynomial is linear, **any concatenation of the blocks "Aa" and "BB" has the same hash code as any other with the same number of blocks**.

```text
1. String.hashCode: s[0]*31^(n-1) + ... + s[n-1]
   "Aa".hashCode() = 2112   "BB".hashCode() = 2112   (65*31+97 = 2112, 66*31+66 = 2112)
   "AaAa" 2031744  "AaBB" 2031744  "BBAa" 2031744  "BBBB" 2031744
   "hello".hashCode() = 99162322   (same in every JVM run: no random seed in JDK 8)
   k = 1: 2 strings of length 2, distinct hashCodes: 1 (value 2112)
   k = 4: 16 strings of length 8, distinct hashCodes: 1 (value -540425984)
   k = 10: 1024 strings of length 20, distinct hashCodes: 1 (value -1253014912)
   k = 16: 65536 strings of length 32, distinct hashCodes: 1 (value 2067858432)
```

Sixteen pairs of characters give 65,536 distinct strings of 32 characters with one common hash code, and ten pairs give 1,024. This is Section 4's attack on the actual standard library. What does `HashMap` do with them?

```text
2. HashMap<String,Integer> holding 2^10 = 1024 colliding strings (reflection on HashMap.table)
   table length 2048, non-empty bins 1, longest bin 1024 (TreeNode)
```

All 1,024 strings share one bin, as predicted. But the bin is of class `TreeNode`: it is organised as a balanced search tree, not a list. This is the first defence (JDK 8): when a bin grows to a threshold of 8 nodes, the bin is **treeified**, provided the table is large enough. The second experiment inserts colliding keys one at a time into a default map and prints the table after every insert:

```text
3. when does a bin become a tree? insert colliding keys one at a time into a default HashMap (16 buckets)
   after  8 keys: table length 16, non-empty bins 1, longest bin 8 (Node)
   after  9 keys: table length 32, non-empty bins 1, longest bin 9 (Node)
   after 10 keys: table length 64, non-empty bins 1, longest bin 10 (Node)
   after 11 keys: table length 64, non-empty bins 1, longest bin 11 (TreeNode)
   after 12 keys: table length 64, non-empty bins 1, longest bin 12 (TreeNode)
```

(Rows 1 to 7 show the bin growing as a plain `Node` list in a 16-bucket table.) The ninth and tenth colliding keys do **not** create a tree: the table doubles instead, first to 32, then to 64 buckets, and only the eleventh insert, with a table of at least 64 buckets, produces a `TreeNode` bin. The source confirms the rule: `TREEIFY_THRESHOLD = 8` and `MIN_TREEIFY_CAPACITY = 64`. The reasoning is sound: a short list in a small table is more likely a symptom of a crowded table than of an attack, and doubling is the cheaper cure.

**Does the tree rescue the lookups?** Only if it can order the keys. A tree bin needs to compare keys; `HashMap` can do that when the key class implements `Comparable` (as `String` does), and otherwise it can order only by hash code, which is useless when all hash codes are equal. The fourth experiment uses a key class with constant `hashCode`, once with `Comparable` and once without, and counts the calls to `equals` and `compareTo` for a `get` of every one of n keys:

```text
4. counting equals()/compareTo() calls: get() of every one of n colliding keys (all hashCode 7)
   n =   256  Comparable key:     1,930 equals +     1,674 compareTo calls (14.1 per get)   non-Comparable key:     32,895 equals calls (128 per get)
   n =  1024  Comparable key:     9,742 equals +     8,718 compareTo calls (18.0 per get)   non-Comparable key:    524,799 equals calls (512 per get)
   n =  4096  Comparable key:    47,122 equals +    43,026 compareTo calls (22.0 per get)   non-Comparable key:  8,390,655 equals calls (2048 per get)
```

For Comparable keys the cost per `get` grows like log n: 14.1, 18.0, 22.0 calls for n = 256, 1,024, 4,096, which is 4 more per quadrupling. For keys that are not Comparable it is n/2 `equals` calls per `get`: 128, 512, 2,048, the same Θ(n) as a chain, so **the JDK 8 tree bin is a defence for Comparable keys only**. An application whose keys are, say, instances of its own class without `compareTo`, built from attacker-supplied data, has only the old defence, which is nothing.

**The second defence: the spread.** `HashMap` does not use `hashCode()` directly. It computes h ^ (h >>> 16) first and then masks with (table length − 1). The reason is the power-of-two case from Section 4: the mask keeps only the low bits, so keys that differ only in high bits (such as multiples of 1,024) would all collide. XOR-ing the high half into the low half lets high bits influence the bucket. The fifth experiment shows both the effect and its limit:

```text
5. HashMap.hash(h) = h ^ (h >>> 16) before the mask: Integer keys that are multiples of 1024
   keys i*1024, 4096 of them: table length 8192, non-empty bins 512, longest bin 8 (TreeNode)
   without the spread (index = key & 8191) they would use 8 bin(s)
   keys i*65537, 4096 of them: table length 8192, non-empty bins 1, longest bin 4096 (TreeNode)
```

Without the spread the 4,096 multiples of 1,024 would occupy 8 bins (the keys are i·2¹⁰, so only 3 of the 13 index bits vary); with it they use 512 bins, longest 8. That is the cheap, deterministic repair for accidental regularity. But the spread is **still a fixed function**, so Section 4 applies: for an integer key h = i · 65,537 (that is, i · 2¹⁶ + i, for i below 65,536) the high half equals the low half, the XOR cancels the low 16 bits, and the keys differ only above bit 15, so they all collide in every table of at most 65,536 buckets. The last line shows it: 4,096 keys in one bin. Neither the spread nor the tree bin changes the pigeonhole principle; they make the failure cheaper to survive.

What `HashMap` does *not* do in JDK 8 is randomise. Its defences are the spread (against accidental structure), the doubling rule (against crowding) and the tree bin (against collisions among `Comparable` keys). That is a reasonable design for a general-purpose library whose callers mostly hash their own data. It is not universal hashing, and a program that hashes hostile input should add the randomness itself, for example by hashing a secret salt together with the key.

---

🔬 **Section Challenge — The JDK as a case study**

**Challenge 7 (Calculation):** In a default `HashMap` (16 buckets) you insert keys that all have the same `hashCode`. Using the measured rule (threshold 8 per bin and table length at least 64), say after which insert the table first has 32 and then 64 buckets, and after which insert the first tree bin appears.

<details><summary>Answer</summary>

Inserts 1 to 8 build a plain list (the bin reaches 8 nodes). The 9th insert finds a bin that has reached the threshold, but the table has only 16 < 64 buckets, so it **doubles to 32** instead of treeifying. The 10th insert does the same and **doubles to 64**. The 11th insert finds a bin over the threshold in a table that now has at least 64 buckets, so the bin becomes a **tree**. The measured table above shows exactly 16, 32, 64 and `TreeNode` first at 11 keys.

</details>

**Challenge 8 (Scenario):** A service on JDK 8 stores request parameters in a `HashMap<String, String>` and an attacker sends 65,536 parameter names built from "Aa" and "BB" blocks. Another service has its own `Key` class without `compareTo` and uses it in a `HashMap<Key, Value>`; its `hashCode` is derived from user text in a way an attacker can invert. Which service is worse off, and what would you change?

<details><summary>Answer</summary>

The `String` service is in better shape: all 65,536 names share one bin, but `String` is `Comparable`, so the bin is a tree and each `get` or `put` costs on the order of log₂ 65,536 = 16 comparisons times a small constant (the measurement shows 22 calls per get at n = 4,096). The service is slower than normal but not quadratic. The `Key` service has no such protection: with Θ(n) `equals` calls per operation, 65,536 colliding keys cost about 65,536² / 2 ≈ 2 · 10⁹ comparisons to build. Changes, in order of strength: make `Key` implement `Comparable` so tree bins work; limit the number of parameters accepted from one request; and, for hostile input, mix a per-process random secret into `hashCode` so the colliding set cannot be precomputed. The third is the idea of Section 5.

</details>

---

## 8. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| CPU spike and slow requests under certain inputs only | Many keys share a bucket: a bad `hashCode`, regular keys in a power-of-two table, or an attacker | Print the longest chain or bin size (reflection in a test, or a counter in your own table); compare with ln n / ln ln n | Mix the bits, use a universal family for untrusted keys, bound per-request key counts |
| Lookups of existing keys return nothing | `equals` overridden without `hashCode`, or a key mutated after insertion | Check that equal objects have equal hash codes; log the bucket before and after mutation | Override both together; use immutable keys |
| Run time quadratic while loading n keys | Table grows by a constant, or never grows, so α is unbounded | Count rehash moves per insert (as in `ResizeDemo`); inspect capacity | Double the capacity; pre-size when n is known |
| Memory much higher than n entries suggest | Low α after a resize, plus a node object per entry | Compare capacity with size; measure heap | Choose the load threshold knowingly; open addressing (L05) avoids the nodes |
| Half the buckets unused | Keys share a factor with m (even keys in a power-of-two table) | Histogram of bucket occupancy | Mix the bits or use a prime or universal scheme |
| "O(1)" code that is O(n) in a profile | Expected cost confused with worst case, with an unlucky or hostile key set | Test with the adversarial sets of Section 4 | State the guarantee exactly: expected over the random draw, amortised over resizes |

## 9. Summary

- A dictionary needs no order, so we can beat O(log n): **hashing** maps keys to m buckets, and by pigeonhole some keys must collide.
- **Chaining** costs 1 + (chain length). Under simple uniform hashing the expected unsuccessful search costs α = n/m and the successful search 1 + α/2 − α/(2n); measurements match to three digits, but the longest chain is much longer than the average.
- **Any fixed hash function has a set of bad keys**, and an adversary finds it cheaply: multiples of m for x mod m, equal low bits for a mask, a search of about m·n values for a scrambled function.
- **Universal hashing** draws h at random from a family with Pr[h(x) = h(y)] ≤ 1/m. Then the expected chain length is at most n/m for every key set. ((a x + b mod p) mod m is universal, proved above and checked exhaustively.) The guarantee is **in expectation** and depends on a secret draw.
- **Rehashing by doubling** moves fewer than 2n entries in total; growing by a constant is quadratic.
- Java's `HashMap` (JDK 8) uses chaining, a spread step, doubling and tree bins (for `Comparable` keys, with table length at least 64). It does not randomise.

**Next:** L05 removes the linked lists: open addressing stores the entries in the array itself, which changes the cost formulas, makes deletion subtle, and opens up cuckoo hashing, a scheme with worst-case constant lookups.

## Reading

- algs4 §3.4 *Hash Tables* (read before Lab 2).
- ODS Ch 5 *Hash Tables* (read before Sheet 2).

Section numbers and titles were taken from each book's table of contents (see the [syllabus](../README.md)); the explanations in this lecture are this course's own, not the books'.

Existing repository material, checked against the measurements above: [The big picture: how HashMap works in Java](../../../../02_Data_Structures/01e_HashTable/01_complete_understanding_the_why_before_the.md#the-big-picture-how-hashmap-works-in-java), [Why O(1) is true, and the honest conditions](../../../../02_Data_Structures/01e_HashTable/01_complete_understanding_the_why_before_the.md#why-o1-is-true--and-the-honest-conditions-under-which-its-a-lie), [Why a fixed hash function is vulnerable](../../../../02_Data_Structures/01e_HashTable/01_complete_understanding_the_why_before_the.md#why-a-fixed-hash-function-is-vulnerable), and a complete [chaining implementation in Java](../../../../02_Data_Structures/01e_HashTable/02_implementation_without_collections.md#-implementation-without-collections) to compare with your own.
