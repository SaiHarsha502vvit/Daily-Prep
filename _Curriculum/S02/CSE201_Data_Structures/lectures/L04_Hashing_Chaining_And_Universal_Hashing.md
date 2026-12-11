> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 4 · Previous: [L03](L03_Linked_Lists_Stacks_Queues_Deques.md) · Lab: [Lab 2](../labs/LAB2_Hash_Tables.md) · Exercises: [Sheet 2](../exercises/SHEET2_Hashing.md) · Next: [L05](L05_Open_Addressing_Probing_And_Deletion.md)

# L04 — Hashing I: Chaining, Load Factor and Universal Hashing

| | |
| --- | --- |
| **Why this matters** | Every program looks things up by name: a cache, a symbol table, a set of visited nodes, the `HashMap` in your code. Hashing makes that cost a few comparisons whatever the size. In section 7, 2,000 keys chosen against one fixed function cost 1,999,000 comparisons instead of 2,065, and in 2011 the same trick slowed web servers in several languages to a crawl ([the hashing chapter tells that story](../../../../02_Data_Structures/01e_HashTable/02_implementation_without_collections.md#failure-1-hash-collision-dos-attack-2011)). This lecture shows when hashing is fast, when it is not, and the random choice that repairs it. |
| **What you can do afterwards** | (1) state the dictionary problem and show why sorted arrays and lists cannot solve it in constant time; (2) draw a hash table of 8 slots before and after every insert, with the hash computed by hand, and say what a collision is; (3) derive the expected cost of a chaining lookup as a function of the load factor and check it against counted comparisons; (4) construct, for a given fixed hash function, a set of keys that all collide, and say what that costs; (5) prove that the Carter–Wegman family is universal, first with p = 7 and real numbers and then in general, and say what universality guarantees; (6) explain slot by slot how a resize moves the keys and why doubling costs O(1) amortised per insert; (7) read the bin structure of a JDK 8 `HashMap` and explain what its design protects against |
| **You need** | L01 (Landau notation), L02 (amortised analysis), B1-DISC (sums, expectation of indicator variables) |
| **Reading** | algs4 §3.4 *Hash Tables*; ODS Ch 5 *Hash Tables* |
| **Time and route** | About 4.5 hours in three sittings of 90 minutes: Part 1 is sections 1–6 (hashing and chaining), Part 2 is sections 7–12 (the attacker and universal hashing), Part 3 is sections 13–17 (resizing, the JDK, summary). Core path: sections 1 to 7, 9 to 11 and 13. Deep dives: sections 8, 12, 14 and 15 (self-test tasks 5, 8 and 9 need them). Practice: eight challenges, the self-test, then [Lab 2](../labs/LAB2_Hash_Tables.md). |
| **Verified on** | Windows 11 Home (10.0.26200), JDK 1.8.0_211 (HotSpot 64-bit), Python 3.13.14. Every table and number below is printed by a program in [`../labs/lab2/`](../labs/lab2/): [`HashTrace.java`](../labs/lab2/HashTrace.java), [`ChainDemo.java`](../labs/lab2/ChainDemo.java), [`Collide.java`](../labs/lab2/Collide.java), [`UniversalDemo.java`](../labs/lab2/UniversalDemo.java), [`ResizeDemo.java`](../labs/lab2/ResizeDemo.java) or [`JdkCollisions.java`](../labs/lab2/JdkCollisions.java). Compile once with `javac -d out *.java` from that folder, then run for example `java -cp out HashTrace chain8`; the command is named in each section. `python check_tables.py L04` in [`../labs/`](../labs/) compares the tables on this page with a fresh run. Nothing checks the proofs but a reader. |

## Before you start

Four things from earlier are used all the time. Check that you can do the small example in each line.

- **Remainder.** 20 mod 8 = 4, and (3 · 5 + 2) mod 7 = 17 mod 7 = 3.
- **Expected value of a sum (B1-DISC).** The expected value of a sum is the sum of the expected values, even when the terms depend on each other. If each of 10 coins shows heads with probability 1/2, the expected number of heads is 10 · 1/2 = 5.
- **Θ and amortised cost (L01, L02).** A table that doubles when it is full copies fewer than 2n elements for n inserts: 4 + 8 + 16 = 28 < 2 · 20 for 20 inserts.
- **A Java object has `equals` and `hashCode`.** Two objects that are `equals` must return the same `hashCode`. The reverse need not hold.

## The big picture

```mermaid
flowchart LR
    A["Find a key fast, no order needed"] --> B["Array of m slots, h(key) picks the slot"]
    B --> C["Two keys, one slot: chaining keeps a list"]
    C --> D["Cost = length of one list: about n/m"]
    D --> E{"Who chooses the keys?"}
    E -->|"ordinary data"| F["A fixed function is usually fine"]
    E -->|"an attacker"| G["Draw the function at random: universal hashing"]
    D --> H["Too many keys per slot: double m and rehash"]
```

**How to read this diagram.** Follow the arrows from the left. The first four boxes are Part 1: the problem, a slot number from a function, a list per slot, and the cost of one list. The question in the middle is Part 2: a fixed function works for ordinary data but loses against someone who chooses the keys, and a random draw from a good family repairs that. The lower branch is Part 3: when the lists get long, the table grows.

**Three questions lead through the lecture.** What does a lookup cost, counted in comparisons? Why can one fixed function always be beaten, and what does a random function promise instead? How does the table grow without losing keys?

**The whole lecture in a few sentences.** A dictionary has to find a key without paying for keeping the keys in order. Hashing does it with a short array: a function turns each key into a slot number, and because there are far more possible keys than slots, two keys sometimes get the same slot (a collision). Chaining keeps a list in each slot, and the cost of a lookup is the length of one list, which depends on the number of keys per slot (the load factor). But any one fixed function has a set of keys that all collide, and anyone who can choose the keys can find it; the cure is to draw the function at random, from a family in which two keys collide with probability at most 1/m (a universal family). Finally the table must grow as keys arrive, and growing by doubling is what keeps the total cost linear.

---

# Part 1 — Hashing and chaining

## 1. Look things up by name

**The situation.** A phone book gives you a name and wants a number. A dictionary (also called a map or associative array) stores pairs *(key, value)* and supports three operations: `put(key, value)`, `get(key)` and `remove(key)`. The keys come from a **universe** U that is huge compared with the set of keys actually stored: all 32-bit integers (about 4.3 billion values), all strings of up to 20 characters, all URLs. The number n of stored keys is small by comparison, thousands or millions.

**Before.** What do the structures you already know charge? Three baselines:

| Structure | `get` | `put` | Why |
| --- | --- | --- | --- |
| Unsorted array or linked list | n comparisons | n comparisons (must check for a duplicate) | Scan everything |
| Sorted array | about log₂ n comparisons | n moves | Binary search finds a key fast, but an insert shifts elements |
| Balanced search tree (L09, L10) | O(log n) | O(log n) | Pay a logarithm for keeping the keys ordered |

**What is wrong with this?** The last two pay for something this problem does not ask for: **order**. A dictionary never asks which key comes next. If all we need is "is k stored, and where?", the question is whether a cheaper structure exists, one that spends nothing on order.

**An extreme case where it does exist.** If the universe is small, say the keys are the integers 0 to 999, allocate an array of 1,000 slots and keep the value of key k in slot k. This is **direct addressing**: `put`, `get` and `remove` take one array access each. It fails when the universe is huge: with all 32-bit integers the array needs 2³² slots, which is 16 GiB (4 bytes each) to store ten thousand keys.

**The idea.** Keep the array, but make it short, and use a function to decide the slot. The function is the next section's subject.

## 2. A short array and a function: eight slots, keys inserted one by one

**The situation.** We want to store the keys 12, 5, 20, 13, 7 and 28 in a table of 8 slots, numbered 0 to 7. A key is a number up to a billion, so it cannot be its own slot number. We need a rule that turns a key into a slot number between 0 and 7.

**The rule.** The remainder after division by 8: **h(k) = k mod 8**. For example 20 = 2 · 8 + 4, so 20 mod 8 = 4, and 12 = 1 · 8 + 4, so 12 mod 8 = 4 as well. This is a **hash function**: it maps the universe to the range {0, 1, …, m − 1}, where m = 8 is the number of slots (also called **buckets**). Key k is kept in slot h(k).

**Do it.** We insert the keys one at a time and compute the slot by hand. A slot can hold more than one key (each slot of the picture shows a list, newest key first). `java -cp out HashTrace chain8`:

| step | hash computed by hand | slot 0 | slot 1 | slot 2 | slot 3 | slot 4 | slot 5 | slot 6 | slot 7 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| start |  | - | - | - | - | - | - | - | - |
| insert 12 | 12 mod 8 = 4 | - | - | - | - | 12 | - | - | - |
| insert 5 | 5 mod 8 = 5 | - | - | - | - | 12 | 5 | - | - |
| insert 20 | 20 mod 8 = 4 (slot already used: collision) | - | - | - | - | 20, 12 | 5 | - | - |
| insert 13 | 13 mod 8 = 5 (slot already used: collision) | - | - | - | - | 20, 12 | 13, 5 | - | - |
| insert 7 | 7 mod 8 = 7 | - | - | - | - | 20, 12 | 13, 5 | - | 7 |
| insert 28 | 28 mod 8 = 4 (slot already used: collision) | - | - | - | - | 28, 20, 12 | 13, 5 | - | 7 |

**What happened?** Look at the third row. Key 20 has remainder 4, and slot 4 already holds 12. Two different keys want the same slot. One could put 20 into some other slot, but then a lookup of 20 would have to search for it; that is the idea of the next lecture (open addressing). Here we keep the rule "key k lives in slot h(k)" and let slot 4 hold both keys.

**The name.** Two different keys with the same hash value, h(x) = h(y), are a **collision**.

**Why collisions cannot be avoided.** There are more possible keys than slots. This is the **pigeonhole principle**: for any function from U to m buckets, some bucket receives at least |U|/m keys of the universe. For 32-bit integer keys and m = 1,024 buckets that is at least 2³²/2¹⁰ = 4,194,304 keys that share a bucket under *any* function you can write. So the design question is not "how do we avoid collisions?" but: **how do we store the keys that collide, and how do we keep collisions rare for the keys we actually have?** Sections 3 to 6 answer the first half; sections 7 to 12 answer the second.

## 3. Chaining: a list in every slot

**The idea.** The simplest answer to "where does the second key go" is: into the *same* slot, in a linked list. Each slot holds a list of the entries whose keys hash to it. This is **chaining**; a slot is called a **bucket** and its list a **chain**. The table above is a chaining table: slot 4 is the chain 28, 20, 12.

The code is short ([`ChainDemo.java`](../labs/lab2/ChainDemo.java), int keys, nodes in parallel arrays, counting one comparison per node examined):

```java
boolean find(int x) {
    for (int p = head[h(x)]; p != -1; p = nxt[p]) { cmp++; if (key[p] == x) return true; }
    return false;
}
void insertNew(int x) { int b = h(x); key[n] = x; nxt[n] = head[b]; head[b] = n++; }   // new node goes to the front
```

`get(k)` computes h(k), walks the chain in that bucket and compares keys. `put(k, v)` does the same walk (to find an existing entry to update) and otherwise adds a node at the front. `remove(k)` unlinks the node it finds (L03). All three cost 1 (computing h and indexing) plus the number of nodes examined. **Everything depends on how long the chains are.**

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

**How to read this diagram.** The key is turned into one bucket index by the hash function (top row); from the bucket we follow the chain left to right and compare each node's key with k. A match at any node ends the search (dotted arrows to "found"); falling off the end means the key is absent. The thing to notice is that **the hash function does only one job, choosing the bucket**. Correctness needs only that h is a fixed function of the key that returns a slot from 0 to m − 1 and gives equal keys the same slot; how well h spreads the keys changes only the speed. A terrible h that meets those rules still gives right answers, only slowly. A bad hash function is therefore a performance bug that no test of results will reveal.

## 4. Looking a key up: counting the comparisons

**The situation.** The table of section 2 is finished (the last row). We look up five keys and count how many keys of a chain are compared with the search key. `java -cp out HashTrace lookup`:

| call | bucket = key mod 8 | chain in that bucket (front first) | keys compared with the search key | answer |
| --- | --- | --- | --- | --- |
| get(20) | 20 mod 8 = 4 | 28, 20, 12 | 28, 20: 2 | found |
| get(12) | 12 mod 8 = 4 | 28, 20, 12 | 28, 20, 12: 3 | found |
| get(36) | 36 mod 8 = 4 | 28, 20, 12 | 28, 20, 12: 3 | absent |
| get(3) | 3 mod 8 = 3 | - | none (bucket empty): 0 | absent |
| get(21) | 21 mod 8 = 5 | 13, 5 | 13, 5: 2 | absent |

**What happened?**

- A **successful** search stops at the key, so it compares only the nodes in front of it and the key itself: 2 for 20, 3 for 12.
- An **unsuccessful** search must walk the whole chain, because the only way to know that a key is absent is to see every node of its bucket: 3 for 36, 2 for 21, and 0 for 3, whose bucket is empty.
- The same table gives costs from 0 to 3. Which cost you pay depends on **how long the chain of that key's bucket is**.

## 5. Keys per slot: the load factor

**The situation.** The same eight slots, but more and more keys. When the table is crowded the chains are long; when it is nearly empty they are short. We need one number that says how crowded it is.

**The name.** With n keys in m slots the **load factor** is α = n/m: the average number of keys per slot. (For the table of section 2, α = 6/8 = 0.75.)

**Do it.** The same eight slots filled with 4, then 8, then 16 keys (the first keys of the list 10, 23, 37, 41, 58, 62, 79, 85, 96, 101, 114, 127, 133, 148, 152, 169, each reduced by mod 8). For each fill the program counts the comparisons of a lookup for every stored key, and of one lookup of an absent key for each slot. `java -cp out HashTrace load`:

| keys n | load = n / 8 | chain lengths of slots 0 to 7 | average comparisons, stored key (counted) | formula 1 + a/2 − a/(2n) | average comparisons, absent key (counted, one lookup per slot) | formula a |
| --- | --- | --- | --- | --- | --- | --- |
| 4 | 0.5 | 0 1 1 0 0 1 0 1 | 1.00 | 1.19 | 0.50 | 0.50 |
| 8 | 1.0 | 0 1 2 0 0 2 1 2 | 1.38 | 1.44 | 1.00 | 1.00 |
| 16 | 2.0 | 2 2 3 0 1 4 1 3 | 1.88 | 1.94 | 2.00 | 2.00 |

**What do you see?**

- The counted cost of an *absent* key equals the load factor exactly (0.50, 1.00, 2.00): the average chain length is n/m by definition.
- The cost of a *stored* key is about 1 + α/2: you always compare the key itself, and on average half of the other keys in its chain stand in front of it.
- At α = 2 each lookup of a stored key needs 1.88 comparisons, even though the table has two keys per slot. The long chains (4 keys in slot 5 in the last row) make only the lookups of their own keys slow; the many short chains keep the average low.
- The counts are close to the formulas but not equal for the stored keys, since this is one table of a few keys. Section 6 explains the formulas and checks them on 100,000 keys.

**Remember:** a table is cheap when keys per slot is small, so a table must be kept at a small load factor. The table owner chooses m, and so chooses α (section 13 shows how a table keeps α bounded as n grows).

## 6. Why 1 + α/2: the expected cost, and a measurement

**The situation.** The table above had a few keys. For a table with a million keys we want a formula, and an assumption that makes the formula true.

**The assumption.** To say anything we have to say how h behaves. The cleanest assumption:

> **Simple uniform hashing (SUH).** Every key is equally likely to go to each bucket, independently of every other key: Pr[h(k) = i] = 1/m.

**Unsuccessful search.** Fix a key x that is *not* stored. Its search walks the whole chain of bucket h(x). For each stored key y define the **indicator** X_y = 1 if h(y) = h(x), and 0 otherwise. Then Pr[X_y = 1] = 1/m, and the chain length is the sum of the X_y over the n stored keys. By linearity of expectation (it needs no independence):

E[comparisons, unsuccessful search] = Σ over stored y of Pr[h(y) = h(x)] = n · (1/m) = **α**.

(In the table of section 5 this is why the "absent" column equals the load factor.)

**Successful search.** For a stored key x the search stops at x. Suppose x was the i-th key inserted and new keys go to the *front* of the chain. Then the nodes examined are x itself and the keys inserted after x that landed in the same bucket. Each of the n − i later keys lands there with probability 1/m, so the expected number of comparisons is 1 + (n − i)/m. Averaging over i = 1, …, n:

E[comparisons, successful search] = 1 + (1/n) Σᵢ (n − i)/m = 1 + (n − 1)/(2m) = **1 + α/2 − α/(2n)**,

because Σᵢ (n − i) = n(n − 1)/2.

Both are O(1 + α), so a table kept at α ≤ 1 has constant expected search cost.

**Test the formulas.** [`ChainDemo.java`](../labs/lab2/ChainDemo.java) fills a table with 100,000 random keys, varying m, and counts comparisons for 100,000 lookups of stored keys and 100,000 lookups of absent keys (`java -cp out ChainDemo`):

| α | m | unsuccessful: measured | unsuccessful: α | successful: measured | successful: 1 + α/2 |
| --- | --- | --- | --- | --- | --- |
| 0.25 | 400000 | 0.246 | 0.250 | 1.126 | 1.125 |
| 0.50 | 200000 | 0.495 | 0.500 | 1.250 | 1.250 |
| 1.00 | 100000 | 0.996 | 1.000 | 1.501 | 1.500 |
| 2.00 | 50000 | 1.991 | 2.000 | 2.000 | 2.000 |
| 4.00 | 25000 | 3.988 | 4.000 | 2.992 | 3.000 |
| 8.00 | 12500 | 7.985 | 8.000 | 4.995 | 5.000 |

Measurement and formula differ by less than 0.4%.

**The average hides the spread.** The same program prints the fraction of buckets with each chain length at α = 1 and compares it with the Poisson distribution with mean 1, which is the distribution of chain lengths when n → ∞ with α fixed:

| chain length | measured fraction of buckets | Poisson(1) |
| --- | --- | --- |
| 0 | 0.3673 | 0.3679 |
| 1 | 0.3688 | 0.3679 |
| 2 | 0.1835 | 0.1839 |
| 3 | 0.0619 | 0.0613 |
| 4 | 0.0148 | 0.0153 |
| 5 | 0.0030 | 0.0031 |
| 6 | 0.0006 | 0.0005 |

The longest chain is 8 (ln n / ln ln n is 4.7 for n = 100,000).

Two things to take from it. First, even with a perfectly random function **about 37% of the buckets are empty at α = 1**, and about 8% hold three or more keys (0.0619 + 0.0148 + 0.0030 + 0.0006 = 0.0803), so "one key per slot" is not what a good hash function delivers. Second, the *longest* chain is not 1 but 8 for 100,000 keys: the typical lookup is cheap, the worst bucket is not. Its length grows like log n / log log n, which is why claims about hash tables need the word "expected" in front of them.

**In short:** with m slots and n keys, a lookup costs about α (absent) or 1 + α/2 (stored) comparisons, if the function spreads the keys evenly. The next part asks when it does not.

---

🔬 **Section Challenge — Chaining and load**

**Challenge 1 (Calculation):** A chaining table has m = 2,000 buckets and holds n = 3,000 keys, and hashing is simple uniform. Give the expected number of key comparisons for (a) an unsuccessful search and (b) a successful search. Then say how many buckets you would expect to be empty if n and m were both very large with the same α.

<details><summary>Answer</summary>

α = 3,000 / 2,000 = 1.5. (a) An unsuccessful search compares with the whole chain, expected α = **1.5** comparisons. (b) A successful search expects 1 + α/2 − α/(2n) = 1 + 0.75 − 1.5/6,000 = **1.74975**, about 1.75. For large tables the number of keys in a bucket is Poisson with mean α, so the fraction of empty buckets is e^(−α) = e^(−1.5) ≈ **0.223**: about 22% of the buckets are empty although the table holds 1.5 keys per bucket on average. (The measurement above shows the same effect at α = 1: 0.3673 measured against e⁻¹ = 0.3679.)

</details>

**Challenge 2 (Reasoning):** Section 6 proved E[unsuccessful] = α using linearity of expectation. A classmate objects: "the keys are not independent, because inserting one key changes where the next one goes." Is the proof wrong?

<details><summary>Answer</summary>

No. Linearity of expectation holds for **any** random variables, dependent or not: E[ΣX_y] = ΣE[X_y]. The proof only needs Pr[h(y) = h(x)] = 1/m for each single pair, which is a statement about one key y and one key x. Insertion does not move earlier keys (a chain only gains nodes), so each indicator X_y depends only on where h sends y and x. Independence would matter for **variance** and for tail bounds on the chain length (it is what makes the Poisson shape in the measurement), not for the expectation. Remember this: the proof in section 10 uses a much weaker assumption than SUH, and it works for exactly this reason.

</details>

---

# Part 2 — The attacker, and the random function

## 7. One fixed function has a set of keys that all collide

**The situation.** Section 6 assumed that h spreads the keys evenly. A real h is a fixed piece of code, such as "k mod 8", and the pigeonhole principle of section 2 says that for *any* such code, some keys collide. The question that decides whether a table is safe is whether the keys we will meet *happen to be* those keys. Often they are not, and the table works. But anyone who can choose the keys, such as a client of a web service or a program generating identifiers, can choose the bad ones on purpose.

**Before.** The table of section 2 with h(k) = k mod 8. Which keys all go to slot 0? Exactly the multiples of 8.

**Do it.** Take the 13 keys 0, 8, 16, …, 96 and put them into the same 8 slots. The first row of `java -cp out HashTrace attack` counts how many keys land in each slot:

| function | slot 0 | slot 1 | slot 2 | slot 3 | slot 4 | slot 5 | slot 6 | slot 7 | longest chain |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed: x mod 8 | 13 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 13 |

(The other rows of this table are used in section 9.)

**What happened?** All 13 keys landed in slot 0. The "table" is one linked list with seven useless slots, and `get` costs Θ(n) comparisons. The same happens at any scale.

**At scale.** [`Collide.java`](../labs/lab2/Collide.java) inserts 2,000 keys into a table with m = 1,000 and h(x) = x mod m, doing a lookup before every insert and counting key comparisons. A key is in bucket 0 exactly when it is a multiple of 1,000, so the 2,000 multiples 0, 1000, …, 1999000 all collide. `java -cp out Collide`, part 1:

| keys | longest chain | total comparisons |
| --- | --- | --- |
| random keys | 7 | 2,065 |
| multiples of 1000 | 2000 | 1,999,000 (n(n − 1)/2 = 1,999,000) |

Random keys cost about one comparison each. The multiples cost n(n − 1)/2: every insert walks the whole chain built so far, the sum 0 + 1 + … + (n − 1). That is a factor of 1,999,000 / 2,065 ≈ **968** more work for the same number of keys, and building the table has become Θ(n²).

**A power-of-two table makes it easier.** Production tables often use a size that is a power of two, so that "mod m" becomes a cheap bit mask: h(x) = x & (m − 1) keeps the low bits. Part 2 of the same program, with m = 1,024 and 2,000 keys:

| keys | longest chain | total comparisons |
| --- | --- | --- |
| random keys | 8 | 1,949 |
| multiples of 1024 | 2000 | 1,999,000 |
| i × 1024 + 37 | 2000 | 1,999,000 |
| even numbers 0, 2, 4, … | 4 | - |

All keys that agree in their low ten bits collide, whatever the other bits are. Real data does that: addresses aligned to 1,024 bytes, identifiers with a type tag in the low bits. The last row is the quiet version of the same problem: the even numbers, a perfectly innocent key set, can use only half of the buckets, which doubles the effective load factor without any attacker.

## 8. A scrambled function is no safer, and a prime does not help

**The situation.** "Use a cleverer function." Suppose we scramble: h(x) = ⌊(x · 2,654,435,761 mod 2³²) / 2²²⌋, a multiplicative hash that takes the top 10 bits of the product (m = 1,024). It looks random, and on random keys it behaves like it.

**What the adversary does.** An adversary who knows the code does not need to understand it. Run through x = 0, 1, 2, … and keep those with h(x) = 0. Each x qualifies with probability 1/m, so about m · n values must be tried to collect n keys. Part 3 of `java -cp out Collide`:

| | result |
| --- | --- |
| search for 2,000 keys with h(x) = 0 | found after trying 2,047,047 values (about m · n = 2,048,000) |
| random keys | longest chain 9, total comparisons 1,944 |
| the searched keys | longest chain 2000, total comparisons 1,999,000 |
| the first five colliding keys | 0, 610, 1597, 3194, 4181 |

Two million evaluations of a one-line function is a trivial amount of work. **Changing m to a prime does not help either**: for h(x) = x mod 1,009 the multiples of 1,009 collide.

**The lesson** is the one the pigeonhole principle announced: *for any fixed function there is a set of keys that is catastrophic, and finding it is cheap.* The defence cannot be "choose a cleverer fixed function". It has to remove the adversary's knowledge.

```mermaid
flowchart TD
    Q1{"Do you control or trust every key the table will see?"}
    Q1 -->|"yes: internal ids, own data"| Fixed["A well-mixed fixed hash is fine: keep alpha bounded and measure the longest chain"]
    Q1 -->|"no: client input, file contents"| Rand["Draw the function at random at start-up from a universal family"]
    Rand --> Q3{"Is a worst-case bound per bucket also needed?"}
    Q3 -->|"yes"| Tree["Cap each bin: a balanced tree instead of a list"]
    Q3 -->|"no"| Done["Expected O(1) is enough"]
```

**How to read this diagram.** Work down from the first question. If every key comes from code you control, a fixed hash is acceptable because nobody is hunting for its bad inputs, though you should still measure. If someone else chooses the keys, a fixed hash is a liability as soon as the attacker can evaluate it, and public code, a leaked binary or a service that answers fast or slow all allow that; then collisions can be found by the search above. The last question is the second line of defence, which section 15 shows in the JDK. The choice depends on who picks the keys, not on how good the function looks.

## 9. The same keys against a randomly drawn function

**The situation.** The adversary's advantage is that the function is fixed before the keys are chosen, so the keys can be fitted to it. Reverse the order: make the function public as a *family*, but let the table pick one member **at random when it is created**, after the keys are decided. The adversary can choose any key set but cannot know which function will be used.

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

**How to read this diagram.** Time runs downward. The adversary acts first and fixes the key set; only afterwards does the table owner draw h. The cost of the run therefore depends on a random choice the adversary could not see when choosing the keys. The thing to notice is the order: this is why the guarantee we derive holds for *every* key set, not for an average over key sets.

**Do it.** The same 13 keys 0, 8, …, 96 and the same 8 slots, but the function is now h(x) = ((a·x + b) mod 101) mod 8 with a and b drawn at random (the family is defined in section 11; its keys must be smaller than the prime p = 101, and ours are at most 96). The other rows of `java -cp out HashTrace attack`:

| function | slot 0 | slot 1 | slot 2 | slot 3 | slot 4 | slot 5 | slot 6 | slot 7 | longest chain |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed: x mod 8 | 13 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 13 |
| random draw 1: a = 39, b = 76 | 1 | 1 | 2 | 2 | 2 | 2 | 2 | 1 | 2 |
| random draw 2: a = 12, b = 87 | 2 | 1 | 2 | 2 | 1 | 2 | 1 | 2 | 2 |
| random draw 3: a = 34, b = 64 | 5 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 5 |
| random draw 4: a = 41, b = 59 | 3 | 2 | 2 | 2 | 1 | 0 | 1 | 2 | 3 |
| random draw 5: a = 94, b = 60 | 2 | 1 | 1 | 2 | 2 | 2 | 2 | 1 | 2 |

**What happened?** The keys that all collided under x mod 8 are spread over the slots under four of the five random draws (longest chain 2 or 3 instead of 13). Draw 3 is a bad draw: 5 keys in slot 0 and 4 in slots 1 and 2, with nothing in slots 3 to 7. That is not a mistake in the table. It is what "random" means: a good guarantee is about the *average* over draws, never about one particular draw. Section 12 measures how often bad draws occur.

## 10. What property must the family have?

**The situation.** We want to prove a bound on the cost for any key set, after a random draw. What does the proof of section 6 actually use? Exactly one fact about h: for two keys the probability of a collision is 1/m. Ask for that, and for nothing more.

> **Universal family.** A family H of functions U → {0, …, m − 1} is **universal** if for every pair of distinct keys x ≠ y, the probability, over h drawn uniformly from H, that h(x) = h(y) is at most 1/m.

A random function has probability exactly 1/m. Universality asks only for "no worse than random, for pairs". Section 6's proof now goes through without simple uniform hashing.

**Theorem (expected chain length).** Let h be drawn uniformly from a universal family, and let S be any set of n keys stored in m buckets. For any key x, the expected number of keys of S other than x that share x's bucket is at most n/m. Therefore the expected cost of `get(x)` is at most 1 + α for a stored x, and at most α for an absent x.

*Proof, one step per line.*

1. For each y in S with y ≠ x let X_y = 1 if h(y) = h(x), and 0 otherwise.
2. By universality, E[X_y] = Pr[h(y) = h(x)] ≤ 1/m.
3. There are at most n such keys y.
4. Linearity of expectation: E[ΣX_y] = ΣE[X_y] ≤ n · (1/m) = α. ∎

No assumption was made about S, so the bound holds for the worst key set, including the multiples of 1,000 that destroyed x mod m. All the randomness is in h.

## 11. A universal family you can implement, proved with p = 7 first

**The family.** Pick a prime p larger than every key. For a ∈ {1, …, p − 1} and b ∈ {0, …, p − 1} let

h_{a,b}(x) = ((a · x + b) mod p) mod m.

The family has p(p − 1) members, and choosing one means drawing a and b at random. The code is `((a * x + b) % p) % m` with `long` arithmetic; in [`UniversalDemo.java`](../labs/lab2/UniversalDemo.java) p = 2³¹ − 1.

**Do it with small numbers: p = 7, m = 3, two keys x = 1 and y = 2.** There are 7 · 6 = 42 functions. For each (a, b) we compute the two intermediate values r = (a·1 + b) mod 7 and s = (a·2 + b) mod 7. A collision means that r and s are equal after the final "mod 3". Each cell of the table shows "r, s", and marks the collisions. `java -cp out HashTrace p7`:

| a \ b | b = 0 | b = 1 | b = 2 | b = 3 | b = 4 | b = 5 | b = 6 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| a = 1 | 1, 2 | 2, 3 | 3, 4 | 4, 5 | 5, 6 | 6, 0 **collide** | 0, 1 |
| a = 2 | 2, 4 | 3, 5 | 4, 6 | 5, 0 | 6, 1 | 0, 2 | 1, 3 |
| a = 3 | 3, 6 **collide** | 4, 0 | 5, 1 | 6, 2 | 0, 3 **collide** | 1, 4 **collide** | 2, 5 **collide** |
| a = 4 | 4, 1 **collide** | 5, 2 **collide** | 6, 3 **collide** | 0, 4 | 1, 5 | 2, 6 | 3, 0 **collide** |
| a = 5 | 5, 3 | 6, 4 | 0, 5 | 1, 6 | 2, 0 | 3, 1 | 4, 2 |
| a = 6 | 6, 5 | 0, 6 **collide** | 1, 0 | 2, 1 | 3, 2 | 4, 3 | 5, 4 |

(Check one cell by hand: a = 3, b = 4: r = (3 + 4) mod 7 = 0 and s = (6 + 4) mod 7 = 3; 0 mod 3 = 3 mod 3 = 0, so they collide.)

**What do you see?** Three things, and they are the three steps of the proof.

1. **No cell has r = s.** In every cell the two numbers differ. (Their difference is a · (x − y) mod 7, and a product of non-zero numbers is not a multiple of a prime.)
2. **Every ordered pair (r, s) with r ≠ s occurs exactly once in the table.** There are 42 cells and 7 · 6 = 42 such pairs; the program confirms that no pair repeats. So choosing (a, b) at random is the same as choosing a pair (r, s) of different residues at random.
3. **Collisions are counted among the pairs, by r.** `java -cp out HashTrace p7r` lists for each r the values s ≠ r with s ≡ r (mod 3):

| r (the first intermediate value) | values s with s ≠ r and s mod 3 = r mod 3 | how many |
| --- | --- | --- |
| 0 | 3, 6 | 2 |
| 1 | 4 | 1 |
| 2 | 5 | 1 |
| 3 | 0, 6 | 2 |
| 4 | 1 | 1 |
| 5 | 2 | 1 |
| 6 | 0, 3 | 2 |

The total is 10 of the 42 pairs: probability 10/42 = 0.238, and the universal bound is 1/m = 1/3 = 0.333 (14 of 42). Why can the count per r never be more than 2? Among the 7 residues 0 to 6 at most ⌈7/3⌉ = 3 have the same remainder mod 3 as r, and one of them is r itself, which s must avoid: at most ⌈7/3⌉ − 1 = 2.

**Is this a special pair?** `java -cp out HashTrace pairs7` counts the same for each of the 21 pairs of keys in {0, …, 6}:

| pair x, y | functions with h(x) = h(y), out of 42 | probability |
| --- | --- | --- |
| each of the 21 pairs | 10 | 0.2381 |

All 21 rows are 10, which is below 14. For comparison, the fixed function x mod 3 makes 5 of the 21 pairs collide with probability 1.

**The general proof.**

**Theorem.** The family {h_{a,b}} is universal.

*Proof.* Let x ≠ y be keys in {0, …, p − 1}. Look first at r = (a·x + b) mod p and s = (a·y + b) mod p, before the final "mod m".

1. **r ≠ s.** Their difference is a(x − y) mod p. It is non-zero because a ≠ 0, x − y ≠ 0 and p is prime (a product of non-zero numbers is not a multiple of p).
2. **The map (a, b) ↦ (r, s) is a bijection** from the p(p − 1) choices of (a, b) onto the p(p − 1) ordered pairs with r ≠ s. Given such a pair, solve the two equations: a = (r − s)(x − y)⁻¹ mod p, which is non-zero because r ≠ s, and then b = r − a·x mod p. So drawing (a, b) uniformly is the same as drawing an ordered pair (r, s) of distinct residues uniformly.
3. **Count the collisions.** A collision h(x) = h(y) means r ≡ s (mod m). Fix r. The values s in {0, …, p − 1} with s ≠ r and s ≡ r (mod m) number at most ⌈p/m⌉ − 1 ≤ (p − 1)/m. Summing over the p values of r, at most p(p − 1)/m of the p(p − 1) pairs collide.
4. So Pr[h(x) = h(y)] ≤ 1/m. ∎

**Why a must not be 0.** With a = 0 the function is the constant b mod m, and every pair collides with probability 1. Excluding a = 0 is what makes the bijection in step 2 work (the inverse of x − y is used together with a ≠ 0).

## 12. Checked exhaustively, then against the adversary

**Exhaustive check.** Do not trust a proof you have not tested, especially one with a ceiling in it. For p = 101 and keys {0, …, 100}, count for every pair how many of the 101 · 100 functions collide, and report the worst pair (`java -cp out UniversalDemo`, part 1):

| m | worst pair | probability of collision | bound 1/m | verdict |
| --- | --- | --- | --- | --- |
| 4 | (0, 1) | 0.24257 | 0.25000 | OK |
| 10 | (0, 1) | 0.09109 | 0.10000 | OK |
| 17 | (0, 1) | 0.04950 | 0.05882 | OK |
| 50 | (0, 1) | 0.01030 | 0.02000 | OK |

Every pair stays under 1/m. All pairs tie: by the bijection of section 11 the number of colliding functions does not depend on the pair, and the program prints the first pair it tried, 0 and 1.

**The adversary game, at scale.** Take the key set that kills x mod m: the 2,000 multiples of 1,000, in a table of m = 1,000 buckets, p = 2³¹ − 1, against 2,000 independent random draws of (a, b) (part 2 of the same program):

| measure | value |
| --- | --- |
| median total comparisons | 1,276 |
| mean total comparisons | 2,170 |
| worst of the 2,000 draws | 399,000 |
| longest chain over all draws | 400 |
| draws costing more than 10 times the bound | 8 of 2,000 |
| proved bound on the expected total, C(n, 2)/m | 1,999 |
| for comparison, x mod m | 1,999,000 |

The total number of comparisons for building the table equals the number of colliding pairs, whose expectation is at most C(n, 2)/m = 1,999 by the theorem applied to each pair. The measured median 1,276 and mean 2,170 sit at that bound (the mean is a little above it because two thousand draws contain a few very bad ones). Compare 1,999,000 for x mod m.

**Read the other numbers honestly.** The worst of the 2,000 draws cost **399,000** comparisons, 200 times the bound, and 8 draws in 2,000 (0.4%) exceeded ten times the bound. Universality bounds the **expectation**, not each run. By Markov's inequality the probability of exceeding ten times the expected cost is at most 10%, and the real figure here is far smaller, but it is not zero. A guarantee in expectation says "on average over my coin flips, never on a particular unlucky draw" (draw 3 of section 9 was one). If one slow run is unacceptable, the table can detect a long chain and **redraw** (a, b), which is cheap compared with the damage.

**What the randomness protects.** An adversary who *knows* one particular function h_{a₀,b₀} can search for keys that collide under it, exactly as in section 8 (part 3 of the same program):

| | total comparisons | longest chain |
| --- | --- | --- |
| 2,000 keys with h(x) = 0 under the known (a₀, b₀) | 1,999,000 | 2000 |
| the same keys under 2,000 fresh random (a, b) | mean 1,966, worst 17,713 | not printed |

Under the function the adversary targeted, the table is destroyed. Under fresh draws the same keys are harmless. **The security is entirely in the secrecy and freshness of (a, b):** a table that draws (a, b) once and then reveals it, or reuses one fixed pair in every process, is back to section 8.

**Two practical remarks.** First, implementations often replace "mod p" by multiplication and a shift, which is faster; the resulting multiply-shift family is known to be 2/m-universal, a constant factor weaker than the bound proved here (a literature result, **not verified here**), which is why the proof above is about the prime version. Second, CPython randomises the seed of its string hash at start-up (`hash('Alice')` printed a different number in each run, checked on 3.13), which is the same idea applied to a different function. The repository's chapter states the mechanism in [Why universal hashing defeats the adversary](../../../../02_Data_Structures/01e_HashTable/01_complete_understanding_the_why_before_the.md#why-universal-hashing-defeats-the-adversary) and the general principle in [The randomization countermeasure](../../../../02_Data_Structures/A4_Randomized_Data_Structures/01_why_randomize_a_data_structure.md#the-randomization-countermeasure); both are worth a read after this part.

---

🔬 **Section Challenge — Fixed functions and universal hashing**

**Challenge 3 (Calculation):** You hash 32-bit integer keys into m = 1,024 buckets with a fixed function. (a) How many keys of the universe must share one bucket, at least? (b) An adversary wants 5,000 colliding keys against the scrambled function above and tries x = 0, 1, 2, … in order. About how many values will the search examine?

<details><summary>Answer</summary>

(a) By the pigeonhole principle, some bucket receives at least 2³² / 1,024 = **4,194,304** keys. (b) Each candidate falls into bucket 0 with probability 1/1,024, so about 1,024 × 5,000 = **5.12 million** values must be examined, a trivial amount of work. The measured run in section 8 needed 2,047,047 tries for 2,000 keys, against the prediction of 2,048,000.

</details>

**Challenge 4 (Debug):** After seeing collisions with m = 1,000, a developer changes the table size to the prime 1,009 and reports "fixed". Show the keys that break it.

<details><summary>Answer</summary>

Any multiple of 1,009: 0, 1009, 2018, 3027, … all satisfy x mod 1,009 = 0, so n of them give one chain of length n and n(n − 1)/2 comparisons, exactly as in the measurement for m = 1,000. A prime modulus helps against keys with a *regular* structure such as multiples of 1,024 (a power of two shares no factor with 1,009), but it does not remove bad inputs; it moves them. The pigeonhole principle is independent of what m is.

</details>

**Challenge 5 (Calculation):** A table with m = 1,024 buckets holds n = 1,024 keys, hashed by a function drawn from a universal family. (a) Bound the expected cost of `get(x)` for a stored key x. (b) Use Markov's inequality to bound the probability that the chain at x's bucket (including x) has 21 or more nodes.

<details><summary>Answer</summary>

(a) At most 1 + α = 1 + 1,024/1,024 = **2** expected comparisons (precisely, 1 + (n − 1)/m = 1.999). (b) Let L be the number of *other* keys in x's bucket, so the chain length is 1 + L. The theorem gives E[L] ≤ (n − 1)/m < 1. A chain of 21 or more nodes means L ≥ 20, and Markov's inequality gives Pr[L ≥ 20] ≤ E[L]/20 < **1/20 = 5%**. This is a weak bound (the real probability is far smaller) because universality only controls pairs; it is nevertheless a bound that holds for every key set.

</details>

**Challenge 6 (Reasoning):** Why can the table owner not draw (a, b) at random once and publish the function so that clients can compute bucket numbers themselves?

<details><summary>Answer</summary>

The guarantee is a statement about a draw the adversary does not know. Once (a, b) is public, the adversary can run the search of section 8 against that exact function and find colliding keys in time about m·n, and the last table of section 12 shows the cost: 1,999,000 comparisons for 2,000 keys. The family may be public; the **draw** must stay secret, which is also why a seed that is the same on every machine (or constant between restarts) defeats the purpose. A table that is rebuilt with a fresh draw when it grows, or when a chain looks suspicious, is even harder to aim at.

</details>

---

# Part 3 — Growing the table, and the JDK

## 13. Resizing, slot by slot: where does each key go?

**The situation.** All the bounds above are in terms of α = n/m, and n grows as keys arrive. A table with a fixed m and growing n has α → ∞ and costs Θ(n/m) per lookup. So the table must **grow**: when α would pass a threshold (0.75 in Java's `HashMap`), allocate a larger bucket array and move the keys.

**Before.** A table with m = 4 slots, h(k) = k mod 4, holding the keys 8, 5 and 14. That is n = 3 keys, α = 0.75. Now `put(9)`: n + 1 = 4 would be more than 0.75 · 4 = 3, so the table grows to m = 8 first.

**Do it, key by key.** The function takes m as a parameter, so every key must be hashed again with the new m. `java -cp out HashTrace rehash`:

| key | slot before: k mod 4 | slot after: k mod 8 | moved? | kept in the old slot number (the wrong way): found by get? |
| --- | --- | --- | --- | --- |
| 8 | 8 mod 4 = 0 | 8 mod 8 = 0 | no | yes |
| 5 | 5 mod 4 = 1 | 5 mod 8 = 5 | yes | no: get looks in slot 5 and finds nothing |
| 14 | 14 mod 4 = 2 | 14 mod 8 = 6 | yes | no: get looks in slot 6 and finds nothing |

**After.** The table, then `9` is inserted (9 mod 8 = 1):

| table | slot 0 | slot 1 | slot 2 | slot 3 | slot 4 | slot 5 | slot 6 | slot 7 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| before (m = 4), keys 8, 5, 14 | 8 | 5 | 14 | - |  |  |  |  |
| after the right rehash, then 9 (9 mod 8 = 1) | 8 | 9 | - | - | - | 5 | 14 | - |
| after the wrong copy (old slot numbers), then 9 | 8 | 9, 5 | 14 | - | - | - | - | - |

**What happened?** Doing it right, 8 stayed and 5 and 14 moved to slots 5 and 6. In the wrong table, `get(5)` computes 5 mod 8 = 5, looks into slot 5, finds it empty and says "absent" while 5 sits in slot 1. A resize that copies keys to the same slot numbers loses them, without any error.

**The name.** Recomputing h for every stored key in the new array is called **rehashing**. A resize costs Θ(n), so the growth rule decides whether the total is acceptable. When the table owner uses a universal family, the resize is also a natural moment to draw a new (a, b).

## 14. Doubling or adding? Counting the moves

**The situation.** How much does the rehashing cost over many inserts? Two growth rules: double the number of buckets, or add 1,000 buckets. [`ResizeDemo.java`](../labs/lab2/ResizeDemo.java) implements a chaining table that rehashes when α would exceed 0.75, starts at 16 buckets, counts every entry it moves, and compares them. `java -cp out ResizeDemo`:

| growth rule | n | resizes | entries moved | moved per n |
| --- | --- | --- | --- | --- |
| double (m → 2m) | 10,000 | 10 | 12,276 | 1.23 |
| double (m → 2m) | 100,000 | 14 | 196,596 | 1.97 |
| double (m → 2m) | 1,000,000 | 17 | 1,572,852 | 1.57 |
| add 1000 buckets (m + 1000) | 10,000 | 14 | 68,418 | 6.84 |
| add 1000 buckets (m + 1000) | 100,000 | 134 | 6,684,858 | 66.85 |
| add 1000 buckets (m + 1000) | 400,000 | 534 | 106,739,658 | 266.85 |

**What do you see?** With doubling, the entries moved per insert stay between 1 and 2, however large n gets. With a fixed increment the cost per insert **grows linearly with n** (266.85 moved per insert at n = 400,000), so the whole run is quadratic. This is the lesson of L02 again, and the proof is the same geometric sum.

**The proof for doubling.** The resizes happen when the table holds about 0.75 · 16, 0.75 · 32, 0.75 · 64, … entries and move that many entries each. The last resize happens at some size s ≤ n and moves s entries; the one before moves about s/2, the one before that s/4, and so on:

total moves ≤ s + s/2 + s/4 + … < 2s ≤ 2n.

So rehashing costs less than 2 moves per insert **in total**, which is O(1) amortised, and matches the measured 1.23 to 1.97. A single insert can still cost Θ(n): the one that triggers a resize.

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

**How to read this diagram.** An insert first looks for the key (the top branch is an update, which never changes the load). Only a genuinely new key reaches the load test. Most inserts take the "no" exit and cost O(1 + α). Occasionally the test fails and the table pays Θ(n) to double, after which α is back to about 0.375. The expensive step is rare and doubles the room, so the next expensive step is twice as far away; that is why the sum of the costs is geometric.

## 15. Case study: Java's `HashMap` on JDK 8

**The situation.** `java.util.HashMap` is chaining with a power-of-two bucket array, a load factor of 0.75, doubling on resize, and two defences against bad inputs. Everything in this section was observed on JDK 1.8.0_211 by reading `HashMap.table` through reflection, in [`JdkCollisions.java`](../labs/lab2/JdkCollisions.java) (`java -cp out JdkCollisions`). Behaviour in other JDK versions may differ and is **not verified here**. The repository's [walkthrough of put and get](../../../../02_Data_Structures/01e_HashTable.md#4-walkthrough-putalice-25-then-getalice) follows one key through the same steps.

**The key's own hash code.** A `String`'s `hashCode()` is specified as s[0]·31ⁿ⁻¹ + s[1]·31ⁿ⁻² + … + s[n−1]. It has no random seed in JDK 8: the source of `HashMap`, `Hashtable` and `String` in the JDK's `src.zip` contains no hash seed, and the value for a given string is the same in every run. Colliding strings are therefore easy to build: "Aa" and "BB" have the same hash code, since 65·31 + 97 = 66·31 + 66 = 2112, and because the polynomial is linear, **any concatenation of the blocks "Aa" and "BB" has the same hash code as any other with the same number of blocks**. Experiment 1:

| strings | hashCode |
| --- | --- |
| "Aa", "BB" | 2112, 2112 |
| "AaAa", "AaBB", "BBAa", "BBBB" | 2031744 for all four |
| "hello" | 99162322 (the same in every JVM run) |
| k = 1 pair: 2 strings of length 2 | 1 distinct value (2112) |
| k = 4 pairs: 16 strings of length 8 | 1 distinct value (−540425984) |
| k = 10 pairs: 1,024 strings of length 20 | 1 distinct value (−1253014912) |
| k = 16 pairs: 65,536 strings of length 32 | 1 distinct value (2067858432) |

Sixteen pairs of characters give 65,536 distinct strings of 32 characters with one common hash code. This is section 8's attack on the actual standard library. What does `HashMap` do with them?

**Experiment 2.** A `HashMap<String, Integer>` with 2¹⁰ = 1,024 of these strings: table length 2048, non-empty bins 1, longest bin 1024, of class `TreeNode`. All 1,024 strings share one bin, as predicted, but the bin is a `TreeNode`: it is organised as a balanced search tree, not a list. This is the first defence: when a 9th node is added to a bin (more than the threshold of 8), the bin is **treeified**, provided the table is large enough.

**Experiment 3: when does a bin become a tree?** Insert colliding keys one at a time into a default `HashMap` (16 buckets):

| keys inserted | table length | non-empty bins | longest bin | class of the bin |
| --- | --- | --- | --- | --- |
| 1 to 8 | 16 | 1 | 1 to 8 | Node |
| 9 | 32 | 1 | 9 | Node |
| 10 | 64 | 1 | 10 | Node |
| 11 | 64 | 1 | 11 | TreeNode |
| 12 | 64 | 1 | 12 | TreeNode |

The ninth and tenth colliding keys do **not** create a tree: the table doubles instead, first to 32, then to 64 buckets, and only the eleventh insert, with a table of at least 64 buckets, produces a `TreeNode` bin. The source confirms the rule: `TREEIFY_THRESHOLD = 8` and `MIN_TREEIFY_CAPACITY = 64`. The reasoning is sound: a short list in a small table is more likely a symptom of a crowded table than of an attack, and doubling is the cheaper cure.

**Does the tree rescue the lookups?** Only if it can order the keys. A tree bin needs to compare keys; `HashMap` can do that when the key class K implements `Comparable<K>` for its own class (as `String` does), and otherwise it can order only by hash code, which is useless when all hash codes are equal. Experiment 4 uses a key class with constant `hashCode` (7), once with `Comparable` and once without, and counts the calls of `equals` and `compareTo` for a `get` of every one of n keys:

| n | Comparable key: equals + compareTo calls | per get | non-Comparable key: equals calls | per get |
| --- | --- | --- | --- | --- |
| 256 | 1,930 + 1,674 | 14.1 | 32,895 | 128 |
| 1,024 | 9,742 + 8,718 | 18.0 | 524,799 | 512 |
| 4,096 | 47,122 + 43,026 | 22.0 | 8,390,655 | 2048 |

For Comparable keys the cost per `get` grows like log n: 14.1, 18.0, 22.0, which is 4 more per quadrupling. For keys that are not Comparable it is n/2 `equals` calls per `get`: 128, 512, 2,048, the same Θ(n) as a chain. So **for keys with equal hash codes, the JDK 8 tree bin is a defence only if they are Comparable**. (Keys whose hash codes differ but share a bin are ordered by hash code and need no `compareTo`.) An application whose keys are, say, instances of its own class without `compareTo`, built from attacker-supplied data, has only the old defence, which is nothing.

**The second defence: the spread.** `HashMap` does not use `hashCode()` directly. It computes h ^ (h >>> 16) first and then masks with (table length − 1). The reason is the power-of-two case of section 7: the mask keeps only the low bits, so keys that differ only in high bits (such as multiples of 1,024) would all collide. XOR-ing the high half into the low half lets high bits influence the bucket. Experiment 5 shows both the effect and its limit:

| integer keys | table length | non-empty bins | longest bin |
| --- | --- | --- | --- |
| i × 1024, 4,096 keys | 8192 | 512 | 8 (TreeNode) |
| the same keys without the spread (index = key & 8191) | 8192 | 8 bins would be used | not printed |
| i × 65537, 4,096 keys | 8192 | 1 | 4096 (TreeNode) |

Without the spread the 4,096 multiples of 1,024 would occupy 8 bins (the keys are i·2¹⁰, so only 3 of the 13 index bits vary); with it they use 512 bins, longest 8. That is the cheap, deterministic repair for accidental regularity. But the spread is **still a fixed function**, so section 8 applies: for an integer key h = i · 65,537 (that is, i · 2¹⁶ + i, for i below 65,536) the high half equals the low half, the XOR cancels the low 16 bits, and the keys differ only above bit 15, so they all collide in every table of at most 65,536 buckets. The last row shows it: 4,096 keys in one bin. Neither the spread nor the tree bin changes the pigeonhole principle; they make the failure cheaper to survive.

**What `HashMap` does not do.** In JDK 8 it does not randomise. Its defences are the spread (against accidental structure), the doubling rule (against crowding) and the tree bin (against long bins; for keys with equal hash codes it helps only if they are `Comparable`). That is a reasonable design for a general-purpose library whose callers mostly hash their own data. It is not universal hashing, and a program that hashes hostile input should add the randomness itself, for example by hashing a secret salt together with the key.

---

🔬 **Section Challenge — The JDK as a case study**

**Challenge 7 (Calculation):** In a default `HashMap` (16 buckets) you insert keys that all have the same `hashCode`. Using the measured rule (threshold 8 per bin and table length at least 64), say after which insert the table first has 32 and then 64 buckets, and after which insert the first tree bin appears.

<details><summary>Answer</summary>

Inserts 1 to 8 build a plain list (the bin reaches 8 nodes). The 9th insert finds a bin that has reached the threshold, but the table has only 16 < 64 buckets, so it **doubles to 32** instead of treeifying. The 10th insert does the same and **doubles to 64**. The 11th insert finds a bin over the threshold in a table that now has at least 64 buckets, so the bin becomes a **tree**. The table of experiment 3 shows exactly 16, 32, 64 and `TreeNode` first at 11 keys.

</details>

**Challenge 8 (Scenario):** A service on JDK 8 stores request parameters in a `HashMap<String, String>` and an attacker sends 65,536 parameter names built from "Aa" and "BB" blocks. Another service has its own `Key` class without `compareTo` and uses it in a `HashMap<Key, Value>`; its `hashCode` is derived from user text in a way an attacker can invert. Which service is worse off, and what would you change?

<details><summary>Answer</summary>

The `String` service is in better shape: all 65,536 names share one bin, but `String` is `Comparable`, so the bin is a tree and each `get` or `put` costs on the order of log₂ 65,536 = 16 comparisons times a small constant (experiment 4 shows 22 calls per get at n = 4,096). The service is slower than normal but not quadratic. The `Key` service has no such protection: with Θ(n) `equals` calls per operation, 65,536 colliding keys cost about 65,536² / 2 ≈ 2 · 10⁹ comparisons to build. Changes, in order of strength: make `Key` implement `Comparable` so tree bins work; limit the number of parameters accepted from one request; and, for hostile input, mix a per-process random secret into `hashCode` so the colliding set cannot be precomputed. The third is the idea of sections 9 to 12.

</details>

---

## 16. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| CPU spike and slow requests under certain inputs only | Many keys share a bucket: a bad `hashCode`, regular keys in a power-of-two table, or an attacker | Print the longest chain or bin size (reflection in a test, or a counter in your own table); compare with ln n / ln ln n | Mix the bits, use a universal family for untrusted keys, bound per-request key counts |
| Lookups of existing keys return nothing | `equals` overridden without `hashCode`, or a key mutated after insertion | Check that equal objects have equal hash codes; log the bucket before and after mutation | Override both together; use immutable keys |
| Lookups fail right after the table grew | The resize copied keys to the same slot numbers instead of rehashing (section 13) | Compare size and lookups before and after a resize | Re-place every key with the new capacity |
| Run time quadratic while loading n keys | Table grows by a constant, or never grows, so α is unbounded | Count rehash moves per insert (as in `ResizeDemo`); inspect capacity | Double the capacity; pre-size when n is known |
| Memory much higher than n entries suggest | Low α after a resize, plus a node object per entry | Compare capacity with size; measure heap | Choose the load threshold knowingly; open addressing (L05) avoids the nodes |
| Half the buckets unused | Keys share a factor with m (even keys in a power-of-two table) | Histogram of bucket occupancy | Mix the bits or use a prime or universal scheme |
| "O(1)" code that is O(n) in a profile | Expected cost confused with worst case, with an unlucky or hostile key set | Test with the adversarial sets of section 7 | State the guarantee exactly: expected over the random draw, amortised over resizes |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A good hash function avoids collisions." | With more possible keys than slots, some keys must share a slot (pigeonhole). A good function only spreads ordinary keys evenly (section 2). |
| "A lookup costs O(1), always." | It costs about 1 + α/2 comparisons on average when the keys are spread evenly. A chosen key set can put every key in one list (section 7). |
| "A small average chain means no long chain." | At α = 1 with 100,000 keys the longest chain was 8 (section 6). |
| "A prime table size, or a scrambling multiplier, stops an attacker." | Anyone who knows the function can search for colliding keys: about m · n tries found 2,000 of them (section 8). |
| "With universal hashing every draw is good." | The promise is about the *expected* chain length over the random draw. A few draws are bad for a given key set (section 12). |
| "To grow the table, copy the array." | Every key must be placed again with the new m, or lookups miss (section 13). |
| "`HashMap` tree bins need `Comparable` keys." | A tree bin orders by hash code first. `Comparable` matters only for keys with equal hash codes (section 15). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Dictionary** | a set of (key, value) pairs with insert, lookup and delete by key; no order is needed |
| **Hash function h** | a function from keys to slot numbers 0 to m − 1 |
| **Slot, bucket** | one cell of the table's array |
| **Collision** | two different keys with the same slot |
| **Chaining** | each slot holds a list of the entries that hash to it |
| **Load factor α** | n/m: keys per slot on average |
| **Simple uniform hashing** | the assumption that each key goes to each slot with probability 1/m, independently of the others |
| **Universal family** | a set of hash functions such that, for every two different keys, at most a fraction 1/m of the functions make them collide |
| **Rehash** | place every key again after the number of slots changed |
| **Tree bin** | a bucket of `HashMap` (JDK 8) stored as a balanced tree instead of a list |

## 17. The lecture on one page

- **The problem.** A dictionary needs no order, so we can beat O(log n). **Hashing** maps keys to m slots with h(k) = k mod m (or any function); by pigeonhole some keys must collide.
- **Chaining** keeps a list per slot. A lookup costs 1 plus the nodes examined. With n keys in m slots (load factor α = n/m), under simple uniform hashing an absent key costs α comparisons and a stored key 1 + α/2 − α/(2n). Counted tables of 8 slots and 100,000 keys agree; but the longest chain is much longer than the average (8 at α = 1, n = 100,000).
- **A fixed function has a bad key set**, and an adversary finds it cheaply: multiples of m for x mod m, equal low bits for a mask, a search of about m·n values for a scrambled function.
- **Universal hashing** draws h at random from a family with Pr[h(x) = h(y)] ≤ 1/m. Then the expected chain length is at most n/m for every key set. The family ((a·x + b) mod p) mod m is universal (proved with p = 7 and in general, checked exhaustively for p = 101). The guarantee is **in expectation** and depends on a secret draw: some draws are bad.
- **Resizing** must rehash every key with the new m. Doubling moves fewer than 2n entries in total; growing by a constant is quadratic.
- Java's `HashMap` (JDK 8) uses chaining, a spread step, doubling and tree bins (when a bin is long and the table has at least 64 buckets). A tree bin orders its keys by hash code first; only keys with *equal* hash codes need `Comparable` to be found in logarithmic time. It does not randomise.

## Self-test

Close the lecture. Do each task on paper or explain it aloud, then open the answers. If one goes wrong, go back to the section in brackets.

1. A table has 8 slots and h(k) = k mod 8. Insert 12, 5, 20 and 13 with chaining. Which slots hold keys, and how long is each list? (2, 3)
2. A table with chaining holds 3,000 keys in 1,000 slots, and the keys are spread evenly. About how many comparisons does a lookup of an absent key cost, and of a stored key? (5, 6)
3. In 1 + α/2, what does the 1 count, and what does the α/2 count? (6)
4. Give three keys that all land in slot 7 for h(k) = k mod 1,000. Give three keys that collide in a table of 1,024 slots that uses h(k) = k & 1023. (7)
5. Why does a prime table size not protect a table against someone who knows the function? (8)
6. For p = 7 and m = 3 the family has 42 functions h(x) = ((a·x + b) mod 7) mod 3, with a from 1 to 6 and b from 0 to 6. How many of them may make x = 1 and y = 2 collide at most, if the family is universal? (11)
7. A table grows from 8 to 16 slots. Key 12 was in slot 4, key 20 too. Where are they after the rehash, and what does a copy of the array get wrong? (13)
8. Why do n inserts into a table that doubles move fewer than 2n entries in total? (14)
9. A `HashMap` holds 1,024 keys that all have the same `hashCode`, in a table of 2,048 buckets. What does a `get` cost if the keys are `Comparable`, and what if not? (15)

<details><summary>Answers with reasons</summary>

1. 12 mod 8 = 4, 5 mod 8 = 5, 20 mod 8 = 4, 13 mod 8 = 5. Slots 4 and 5 hold two keys each; the other six slots are empty.
2. α = 3,000 / 1,000 = 3. An absent key is compared with its whole list: about 3 comparisons. A stored key costs about 1 + 3/2 = 2.5.
3. The 1 is the comparison with the key itself. The α/2 counts the keys in front of it in its list: on average half of the other keys of that list.
4. 7, 1,007 and 2,007 (all leave remainder 7). For the mask, any keys with the same lowest ten bits: 5, 1,029 and 2,053 (5 + 1,024 and 5 + 2,048).
5. The attacker uses keys that differ by a multiple of the prime: k, k + p, k + 2p, … all have the same remainder. Any fixed function has such a key set, and whoever knows the function can find it.
6. At most 42/3 = 14. (Counting all 42 by program gives 10, which is below the bound, as it must be.)
7. 12 mod 16 = 12 and 20 mod 16 = 4: the two keys of old slot 4 split into slots 4 and 12. A copy of the array would leave 12 in slot 4, and a lookup of 12 would search slot 12 and miss it.
8. Each doubling moves every key that is in the table at that moment, and the table sizes double: the moves are at most n + n/2 + n/4 + … < 2n.
9. All 1,024 keys share one bin, which becomes a tree. With `Comparable` keys a `get` makes a logarithmic number of calls: 18 `equals` and `compareTo` calls together, measured in the table of section 15. Without them the tree cannot order keys with equal hash codes, and a `get` makes n/2 = 512 `equals` calls, as many as a list.

</details>

If all nine are right, do [Lab 2](../labs/LAB2_Hash_Tables.md).

**Next:** [L05](L05_Open_Addressing_Probing_And_Deletion.md) removes the linked lists: open addressing stores the entries in the array itself, which changes the cost formulas, makes deletion subtle, and opens up cuckoo hashing, a scheme with worst-case constant lookups.

## Reading

- algs4 §3.4 *Hash Tables* (read before Lab 2).
- ODS Ch 5 *Hash Tables* (read before Sheet 2).

Section numbers and titles were taken from each book's table of contents (see the [syllabus](../README.md)); the explanations in this lecture are this course's own, not the books'.

Existing repository material, checked against the measurements above: [The big picture: how HashMap works in Java](../../../../02_Data_Structures/01e_HashTable/01_complete_understanding_the_why_before_the.md#the-big-picture-how-hashmap-works-in-java), [Why O(1) is true, and the honest conditions](../../../../02_Data_Structures/01e_HashTable/01_complete_understanding_the_why_before_the.md#why-o1-is-true--and-the-honest-conditions-under-which-its-a-lie), [Why a fixed hash function is vulnerable](../../../../02_Data_Structures/01e_HashTable/01_complete_understanding_the_why_before_the.md#why-a-fixed-hash-function-is-vulnerable), and a complete [chaining implementation in Java](../../../../02_Data_Structures/01e_HashTable/02_implementation_without_collections.md#-implementation-without-collections) to compare with your own.
