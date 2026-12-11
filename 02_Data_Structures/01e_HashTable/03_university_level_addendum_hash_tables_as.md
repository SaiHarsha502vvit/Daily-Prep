# 🎓 University-Level Addendum — Hash Tables as Formal Theory

> **Navigation**: [← Implementation WITHOUT Collections](02_implementation_without_collections.md) | [Chapter overview](../01e_HashTable.md)
> Page 3 of 3 in **Hash Tables**

| | |
| --- | --- |
| **Why this matters** | "A hash table is O(1)" is true only under conditions. When a service gets slow or an entry disappears, you have to know which condition was broken. |
| **What you can do afterwards** | (1) compute when the first collision comes, and say why that has nothing to do with the number 0.75; (2) say what the load factor limits and what it does not limit; (3) count what growing a table costs; (4) name the rules that a key must obey, and predict what happens when one is broken; (5) choose a map and justify the choice |
| **You need** | [Page 1](01_complete_understanding_the_why_before_the.md) (buckets, chains, `hashCode`) and [page 2](02_implementation_without_collections.md) (the code of a small table) |
| **Time and route** | About 2.5 hours. Core path: sections 1, 2, 4 and 5. Deep dives: sections 3 and 8. Practice: the predictions on the way, section 9 and the self-test. The proofs are in the course lectures [L04](../../_Curriculum/S02/CSE201_Data_Structures/lectures/L04_Hashing_Chaining_And_Universal_Hashing.md) and [L05](../../_Curriculum/S02/CSE201_Data_Structures/lectures/L05_Open_Addressing_Probing_And_Deletion.md). |
| **Verified on** | JDK 1.8.0_211, 17 and 21 on Windows 11. [`HashFacts.java`](HashFacts.java) prints the tables of sections 1, 2, 3, 5 and 8. All three JDKs print the same. In the folder of this page: `mkdir out`, then `javac -encoding UTF-8 -d out HashFacts.java`, then for example `java -cp out HashFacts first`. You can delete `out` afterwards. |

## Before you start

- **Bucket, chain, collision.** The hash function sends each key to one of m buckets. Keys in the same bucket form a chain. Two different keys in one bucket are a collision.
- **Load factor.** α = n/m, the number of keys divided by the number of buckets. 12 keys in 16 buckets give α = 0.75.
- **Probability of "and".** If the second key misses the first with chance 7/8, and the third then misses both with chance 6/8, all three are apart with chance 7/8 · 6/8.

## The big picture

People ask three different questions about collisions and often mix up the answers.

```mermaid
flowchart LR
    T["n keys in m buckets"] --> A["Will any two keys collide?"]
    T --> B["How long is a chain on average?"]
    T --> C["How long can the longest chain be?"]
    A --> A1["More likely than not from about 1.18·√m keys"]
    B --> B1["n/m, the load factor. Growing the table keeps it small"]
    C --> C1["Up to n, if the hash function is bad or an attacker knows it"]
```

**How to read this diagram.** Each row is one question with its answer. The load factor appears only in the middle row. It cannot prevent collisions (top row), and it gives no guarantee for the longest chain (bottom row).

---

## 1. When does the first collision come?

**The situation.** A table has 1,024 buckets and a good hash function: every bucket is equally likely for every key. You insert one key after another.

**Predict:** after how many keys is a collision more likely than not? After 512, when the table is half full?

**First by hand, with 8 buckets.** A new key avoids a collision if it lands in a bucket that is still free.

| key | free buckets | chance to hit a free one | chance that all keys so far are apart |
| --- | --- | --- | --- |
| 1st | 8 of 8 | 8/8 | 1 |
| 2nd | 7 of 8 | 7/8 | 0.875 |
| 3rd | 6 of 8 | 6/8 | 0.875 · 0.75 = 0.656 |
| 4th | 5 of 8 | 5/8 | 0.656 · 0.625 = 0.410 |

With four keys the chance of a collision is already 1 − 0.410 = 59%, although half of the buckets are empty.

**The rule.** For n keys in m buckets: P(no collision) = (m/m) · ((m−1)/m) · … · ((m−n+1)/m).

**Now 1,024 buckets.** `java -cp out HashFacts first`:

| keys n | load factor n/1024 | chance of at least one collision | the same, 200,000 trials | average number of colliding pairs |
| --- | --- | --- | --- | --- |
| 8 | 0.008 | 2.70% | 2.66% | 0.03 |
| 16 | 0.016 | 11.11% | 10.96% | 0.12 |
| 32 | 0.031 | 38.70% | 38.74% | 0.48 |
| 37 | 0.036 | 48.22% | 48.37% | 0.65 |
| 38 | 0.037 | 50.10% | 50.22% | 0.69 |
| 46 | 0.045 | 64.16% | 64.27% | 1.01 |
| 64 | 0.063 | 86.61% | 86.65% | 1.97 |
| 128 | 0.125 | 99.97% | 99.97% | 7.94 |

**What happened?** 38 keys are enough. At that moment the load factor is 0.037, so more than 96% of the buckets are empty. The last column explains it: 38 keys form 38 · 37/2 = 703 *pairs*, and every pair is a chance to collide. This is the **birthday paradox**: 23 people share a birthday with probability 50.7%, although there are 365 days.

**Four numbers that get mixed up** (m = 1,024):

| number of keys | what it means |
| --- | --- |
| √m = 32 | a rule of thumb for the size. The chance is only 38.7% |
| about 1.18·√m, so 38 | the chance reaches 50% |
| about √(πm/2) + 0.67, so 40.8 | the first collision comes with this key *on average* |
| about √(2m), so 45 to 46 | the average number of colliding pairs, n(n − 1)/(2m), reaches 1 |

**In short:** collisions are normal, and they start long before the table is full. A table for changing keys needs a rule for two keys that want the same bucket: a chain, or another slot.

---

## 2. What the load factor does, and what it does not do

**The situation.** If collisions start at load 0.037, why does Java wait until 0.75 before it makes the table larger?

**Because one collision is cheap.** A chain of two keys costs one more comparison. What you must prevent is *long* chains, and their average length is exactly n/m.

**Predict:** a table has load factor 0.75. How many of its buckets are empty: 25%, or more?

`java -cp out HashFacts chains` puts random strings into 1,048,576 buckets, with the bucket rule of Java's `HashMap`:

| load factor | empty buckets | length 1 | length 2 | length 3 | length 4 or more | longest chain | comparisons, stored key | comparisons, absent key |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.5 | 60.6% | 30.3% | 7.6% | 1.3% | 0.2% | 7 | 1.25 | 0.50 |
| 0.75 | 47.2% | 35.4% | 13.3% | 3.3% | 0.7% | 7 | 1.37 | 0.75 |
| 2.0 | 13.6% | 27.0% | 27.1% | 18.0% | 14.3% | 13 | 2.00 | 2.00 |
| 8.0 | 0.0% | 0.3% | 1.1% | 2.9% | 95.7% | 26 | 5.00 | 8.00 |

**What do you see?**

- At load 0.75 almost **half** of the buckets are empty, not a quarter. The keys do not spread themselves evenly; some buckets get two or three.
- Searching for an absent key costs α comparisons, because you walk one average chain. Finding a stored key costs about 1 + α/2: the key itself, plus half of the others in its chain ([L04, section 6](../../_Curriculum/S02/CSE201_Data_Structures/lectures/L04_Hashing_Chaining_And_Universal_Hashing.md#6-why-1--α2-the-expected-cost-and-a-measurement) proves both).
- At load 8 the table still works. It is slower, 5 comparisons for a stored key, and not broken.
- The cost grows with α and not with n. If the table grows with the keys, α stays below a fixed limit and the average cost stays constant. That is the whole meaning of "O(1) on average".

**What the load factor does not do.** It says nothing about the *longest* chain. Put the eight keys 0, 16, 32, …, 112 into a new `HashMap<Integer, …>`. The table has 16 buckets, so the load is only 0.5, and all eight keys are in **one** bucket, because their last four bits are equal. A small α helps only if the hash function spreads your keys.

**Why 0.75?** It is a compromise between memory and comparisons, not a border where something breaks. The comment in the source of `HashMap` calls it "a good tradeoff between time and space costs". At 0.5 you save 0.12 comparisons per stored key and need half as many buckets again; at 2.0 you save buckets and pay 0.63 comparisons more.

---

## 3. What growing costs

**The situation.** When `size` passes capacity · 0.75, `HashMap` allocates a table twice as large and moves every entry. One `put` then costs n moves. Is that still "O(1)"?

**Count it.** Start with the default 16 buckets and insert n entries. `java -cp out HashFacts grow`:

| entries | doublings | final capacity | entries moved in all doublings | moved per entry |
| --- | --- | --- | --- | --- |
| 13 | 1 | 32 | 13 | 1.00 |
| 100 | 4 | 256 | 184 | 1.84 |
| 1,000 | 7 | 2,048 | 1,531 | 1.53 |
| 1,000,000 | 17 | 2,097,152 | 1,572,869 | 1.57 |

**What happened?** The doublings move 13, 25, 49, 97, … entries. Each number is about twice the one before it, so all of them together are only about twice the last one. However large n becomes, a `put` pays for about two moves at most. This is the **amortised** cost, and it is O(1). All n inserts together cost O(n), not O(n log n). (L04 counts one move less per doubling, because its model grows *before* it stores the new entry.) [L04, section 14](../../_Curriculum/S02/CSE201_Data_Structures/lectures/L04_Hashing_Chaining_And_Universal_Hashing.md#14-doubling-or-adding-counting-the-moves) compares doubling with growing by a fixed amount, which is quadratic.

**What "amortised" does not promise.** One unlucky `put` still moves everything. In a program that must answer within a fixed time, that single slow call can matter.

**Avoid the doublings if you know n.** `new HashMap<>(n)` is often not enough. It rounds n up to a power of two, and only 75% of that may be filled: for n = 1,000,000 the table gets 1,048,576 buckets and still doubles once. Use one of these:

```java
Map<String, Integer> a = new HashMap<>((int) (n / 0.75) + 1);   // every Java version
Map<String, Integer> b = HashMap.newHashMap(n);                 // works on JDK 21; JDK 17 does not have it
```

**Memory.** An entry is an object with a header, the stored hash and three references: 32 bytes on a 64-bit JVM with the usual compressed references. The table adds 4 bytes per bucket. After a table has doubled, that gives between 37 and 43 bytes per entry, and measuring the heap gave 36 to 44. The key and value objects come on top.

---

## 4. The rules that must hold

| Rule | Who keeps it | What happens if it is broken |
| --- | --- | --- |
| **H1. The load stays bounded:** after every `put`, size ≤ capacity · 0.75 | `HashMap` | Average chains grow with n, and lookups get slower and slower |
| **H2. The hash spreads the keys:** your keys should not share buckets more often than random ones | You, with `hashCode` | Long chains at a small load factor (section 2) |
| **H3. After growing, every entry is placed again** with the new capacity | `HashMap`, or you in your own table | Entries sit in buckets where nobody looks |
| **H4. Equal keys have equal hash codes:** `a.equals(b)` implies `a.hashCode() == b.hashCode()` | You | `get` looks in another bucket and returns `null` |
| **H5. A key does not change while it is in the map** | You | The entry is still there, but no lookup finds it (section 6) |
| **H6. Every entry can be reached from its bucket** | `HashMap`, or you in your own table | Lost entries after a wrong `remove` or a wrong pointer |

H4 does not work in the other direction. Different keys may have equal hash codes: `"Aa".hashCode()` and `"BB".hashCode()` are both 2112. That is a collision and not an error.

The compiler checks none of these rules. H2, H4 and H5 are your job.

---

## 5. What Java really does

Many pages on the internet, and earlier versions of this one, describe things that Java does not do. This is what the installed JDKs show.

| Question | Answer | How it was checked |
| --- | --- | --- |
| Is `String.hashCode()` random? | **No.** It is the same in every run and every version, because its formula is part of the documentation | `java -cp out HashFacts keys` prints 2112 for `"Aa"` and for `"BB"` on JDK 8, 17 and 21 |
| Does `HashMap` mix in a secret seed? | **No.** It only computes `h ^ (h >>> 16)` | Source of JDK 8 |
| What protects it from long chains? | A bucket that would hold more than 8 entries becomes a red-black tree, if the table has at least 64 buckets. A smaller table doubles instead | [L04, section 15](../../_Curriculum/S02/CSE201_Data_Structures/lectures/L04_Hashing_Chaining_And_Universal_Hashing.md#15-case-study-javas-hashmap-on-jdk-8), insert by insert |
| Does the tree always give O(log n)? | Nearly. The tree is ordered by hash code first, so keys with *different* hash codes are found quickly. Only keys with one and the *same* hash code need a second order: they must be `Comparable`, as `String` is. If they are not, the search may have to visit the whole tree | 4,096 keys in one bucket, not `Comparable`: 1 call of `equals` per lookup with different hash codes, 2,049 with equal ones (JDK 8). See also L04, section 15 |
| How often does a tree appear by accident? | Almost never. With a good hash function, a bucket gets 9 or more keys about once in 290 million buckets at load 0.5, and about once in 9.5 million at load 0.75 | Poisson formula; the source comment of `HashMap` prints such a table for load 0.5 |
| Does `ConcurrentHashMap` use 16 lock segments? | **Not since JDK 8.** A writer locks only the first entry of the one bucket that it changes, and readers do not lock | `synchronized (f)` in the source of JDK 8, which calls the old `Segment` class unused |

**Other languages decide differently.** CPython mixes a random seed into string hashes, so `hash("Alice")` changes from run to run.

---

## 6. What breaks a hash table

**One case step by step: a key that changes.** A list is used as a key, and then the list is modified.

```java
List<Integer> key = Arrays.asList(1, 2, 3);
map.put(key, "value");      // stored with hash 30817
key.set(0, 99);             // the same list is now [99, 2, 3], hash 124995
```

**Predict:** what do `map.get(Arrays.asList(99, 2, 3))` and `map.get(Arrays.asList(1, 2, 3))` return?

<details><summary>Output of <code>java -cp out HashFacts keys</code>, with the reason</summary>

Both return `null`, and the map still has size 1.

- **[99, 2, 3]** has the hash 124995. The entry was stored under 30817, so the lookup does not find a matching hash.
- **[1, 2, 3]** has the hash 30817 and finds the right entry. But then `equals` compares it with the key in the map, which is now [99, 2, 3]. They are not equal.

The entry can be printed but not found. Only an iteration over the map reaches it.

</details>

**The common failures:**

| What you see | Cause | Rule | What to do |
| --- | --- | --- | --- |
| `get` returns `null` for a key that you can see in the printed map | The key changed after `put`, or `equals` was written without `hashCode` | H5, H4 | Use immutable keys (`String`, `Integer`, records with immutable fields). Always write both methods together |
| Slow lookups for some inputs only | Many keys in one bucket: a `hashCode` that returns a constant, or numbers that share their last bits | H2 | Use all fields of the key (`Objects.hash(...)`). Test: put many real keys into a table and count the chain lengths. With a good hash they look like the table in section 2 |
| One request keeps a server busy for a long time | An attacker sends many keys with the same hash (**hash flooding**) | H2 | Limit the number of keys per request. Trees help for `String` keys. For your own table, draw the hash function at random ([L04, sections 7 to 12](../../_Curriculum/S02/CSE201_Data_Structures/lectures/L04_Hashing_Chaining_And_Universal_Hashing.md#7-one-fixed-function-has-a-set-of-keys-that-all-collide)) |
| A pause now and then while a big map is being filled | One `put` doubles the table and moves every entry | none | Create the map with the right capacity (section 3) |
| `ConcurrentModificationException` in a loop | The loop adds or removes entries while it walks over the map. One thread is enough | none | `map.entrySet().removeIf(...)`, or the iterator's own `remove()` |
| Lost entries or strange sizes with several threads | `HashMap` is not made for writing from several threads | none | `ConcurrentHashMap`. With `Collections.synchronizedMap` you must hold the map's lock yourself while you loop over it |
| Out of memory with a load factor far below 0.75 | Many buckets for few entries | none | Keep 0.75 unless you have measured a reason |

**Hash flooding is real.** In December 2011 the advisory [oCERT-2011-003](https://ocert.org/advisories/ocert-2011-003.html) listed PHP (CVE-2011-4885), Apache Tomcat (CVE-2011-4858), Ruby (CVE-2011-4815), the V8 JavaScript engine (CVE-2011-5037) and others. Anyone can make colliding strings for Java: `"AaAa"`, `"AaBB"`, `"BBAa"` and `"BBBB"` all have the same hash code.

---

## 7. Which map for which job?

```mermaid
flowchart TD
    Q0{"Do you look up exact keys?"}
    Q1{"Do you need the keys in sorted order, or ranges?"}
    Q2{"Must even the slowest lookup be O(1)?"}
    Q3{"Do several threads write?"}
    Q4{"Are the keys primitive numbers, and memory is tight?"}
    Q0 -- NO --> A1["Sorted array or tree: search by order"]
    Q0 -- YES --> Q1
    Q1 -- YES --> A2["TreeMap: O(log n), with subMap for ranges"]
    Q1 -- NO --> Q2
    Q2 -- YES --> A3["Perfect hashing for fixed keys, or cuckoo hashing"]
    Q2 -- NO --> Q3
    Q3 -- YES --> A7["ConcurrentHashMap"]
    Q3 -- NO --> Q4
    Q4 -- YES --> A5["Open addressing without objects, for example Int2IntOpenHashMap of the library fastutil"]
    Q4 -- NO --> A6["HashMap"]
    classDef ask fill:#cfe8ff,stroke:#1565c0,color:#111
    classDef ans fill:#c8f7c5,stroke:#2e7d32,color:#111
    class Q0,Q1,Q2,Q3,Q4 ask
    class A1,A2,A3,A5,A6,A7 ans
```

**How to read this diagram.** Start at the top and answer one blue question after the other. The first green box that you reach is the choice.

| Job | Choice | Why |
| --- | --- | --- |
| Count, find duplicates, cache by key | `HashMap` | O(1) on average, and order is not needed |
| Sorted iteration, "all keys between A and B" | `TreeMap` | O(log n) per operation, O(log n + k) for a range with k results |
| Cache that forgets the oldest entry | `LinkedHashMap` in access order | A hash table plus a linked list for the order of use |
| Keys are the constants of an enum | `EnumMap` | An array indexed by the constant, no hashing |
| Several threads read and write | `ConcurrentHashMap` | One bucket is locked, not the map |
| Keys spread over several servers | Consistent hashing ([page](../A4_Randomized_Data_Structures/07_consistent_hashing_distributed_hashing_without_r.md)) | Adding a server moves few keys |

**Worked example.** You store users by signup date and ask for "everybody who signed up in the last 7 days".

- With a `HashMap` you find one exact date quickly, but for a range you must look at *all* entries.
- With a `TreeMap`, `subMap(from, to)` walks to the first date in O(log n) and then visits only the k results.
- **Choice:** `TreeMap`. Sorting the `HashMap` again for every question would cost O(n log n) each time.

---

## 8. Edge cases

`java -cp out HashFacts keys` tries a `null` key and a `null` value on five maps:

| map | null key | null value |
| --- | --- | --- |
| HashMap | accepted | accepted |
| LinkedHashMap | accepted | accepted |
| TreeMap | NullPointerException | accepted |
| Hashtable | NullPointerException | NullPointerException |
| ConcurrentHashMap | NullPointerException | NullPointerException |

(A `TreeMap` with your own comparator, for example `Comparator.nullsFirst(...)`, accepts a `null` key.)

| Case | What to know |
| --- | --- |
| `get` returns `null` | The key is absent, *or* its value is `null`. `containsKey` tells you which |
| The same key is put twice | The value is replaced, and `size` does not change |
| Capacity 1 | `new HashMap<>(1)` grows to 2, 4 and 8 while you insert, so it repairs itself |
| Capacity is always a power of two | The bucket is `hash & (capacity − 1)`, which keeps only the last bits. This is why equal last bits collide (section 2) |
| Order of iteration | Not specified. It can change when the table grows |
| More than 2³¹ − 1 entries | `size()` is an `int` and returns at most 2,147,483,647 |

---

## 9. Exam-style problems

**Problem 1 (analysis, 8 min).** A table with chaining has m buckets and n keys. Every bucket is equally likely for every key, independently. New keys are added at the end of a chain. Derive the expected number of comparisons for finding a stored key that is chosen at random.

<details><summary>Model answer</summary>

Suppose the key was inserted as number i. Before it, i − 1 keys were inserted, and each of them is in the same bucket with probability 1/m. So on average (i − 1)/m keys stand in front of it, plus one comparison for the key itself.

The chosen key is equally likely to be any of the n keys: 1 + (1/n) · Σ (i − 1)/m for i = 1, …, n. The sum 0 + 1 + … + (n − 1) is n(n − 1)/2, which gives

**1 + (n − 1)/(2m) = 1 + α/2 − α/(2n).**

For α = 0.75 and large n that is 1.375, and the table in section 2 shows 1.37. *Credit:* the sum over i. "The average chain has α keys, so it costs 1 + α" is the usual mistake: you stop when you find the key, on average after half of the others.

</details>

**Problem 2 (design, 10 min).** Design a cache for c entries with `get` and `put` in O(1) on average. When it is full, it forgets the entry that was not used for the longest time.

<details><summary>Model answer</summary>

Use a hash map from key to list node, and a doubly linked list in order of use, newest first.

- `get(k)`: find the node in the map, move it to the front, return its value.
- `put(k, v)`: if the key exists, change the value and move the node to the front. Otherwise add a node at the front and an entry in the map. If there are now more than c entries, remove the last node *and* its entry in the map.

**Invariant:** the map and the list contain the same keys, and the list is in order of use. *Credit:* the list must be doubly linked, because you have to unlink a node from the middle in O(1). In Java, `new LinkedHashMap<>(c, 0.75f, true)` with `removeEldestEntry` does the same.

</details>

**Problem 3 (proof, 6 min).** In open addressing all keys are in the array itself. Suppose every probe hits an occupied slot with probability α < 1, independently of the others. Show that finding a free slot takes 1/(1 − α) probes on average.

<details><summary>Model answer</summary>

At least k + 1 probes are needed exactly if the first k probes all hit occupied slots, which has probability αᵏ. The expected number of probes is the sum of these probabilities: 1 + α + α² + … = **1/(1 − α)**.

For α = 0.5, 0.9 and 0.99 that is 2, 10 and 100. *Credit:* say that independence is a model. Linear probing builds clusters and needs more probes ([L05, sections 5 and 6](../../_Curriculum/S02/CSE201_Data_Structures/lectures/L05_Open_Addressing_Probing_And_Deletion.md#6-how-many-probes-theory-and-measurement)). Compare this with chaining: here α close to 1 is a disaster, there it is harmless.

</details>

---

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "Above load 0.75 the table becomes O(n)." | Nothing breaks at 0.75. At load 2 a stored key costs 2 comparisons. It becomes O(n) if the table *never* grows |
| "Collisions start when the table is nearly full." | With 1,024 buckets, 38 keys are enough for an even chance |
| "The birthday paradox is the reason for the load factor." | The birthday paradox is about the *first* collision. The load factor is about the *average chain* |
| "A low load factor protects me from long chains." | Not if the keys share a bucket. Eight keys in 16 buckets can all be in one |
| "Java randomises its string hashes." | It does not. CPython does |
| "`Integer.hashCode()` spreads numbers well." | It returns the number itself, so 0, 16, 32, … all land in bucket 0 of a new table with 16 buckets |
| "Inserting n keys costs O(n log n), because there are log n doublings." | The doublings grow in size. Their sum is about 2n |

## Key terms

| Term | Meaning |
| --- | --- |
| **Load factor α** | keys divided by buckets; the average chain length |
| **Birthday paradox** | a collision is likely after about √m keys, because pairs count and not keys |
| **Amortised cost** | the total cost of many operations, divided by their number |
| **Rehashing** | placing every entry again after the table has grown |
| **Tree bin** | a bucket that Java has turned into a red-black tree |
| **Hash flooding** | an attack with many keys that share one bucket |
| **Open addressing** | all entries stand in the array; a collision continues the search at another slot |

## The page on one page

- **First collision:** P(no collision) = (m/m)((m−1)/m)…((m−n+1)/m). An even chance comes at about 1.18·√m keys.
- **Average cost:** α comparisons for an absent key, about 1 + α/2 for a stored one. Growing the table keeps α small.
- **No guarantee for the longest chain:** that depends on the hash function and on who chooses the keys.
- **Growing** by doubling costs about two moves per entry in total, but a single `put` can be slow.
- **Your duties:** equal keys need equal hash codes, the hash should spread your keys, and keys must not change.
- **Java** has no hash seed. It turns crowded buckets into trees. Many keys with the same hash code are still slow if they cannot be ordered.

## Self-test

Close the page, answer, then open the answers.

1. A table has 16 buckets. How likely is a collision among the first three keys?
2. A friend says: "My table has load factor 0.5, so no chain is longer than 1." Give a counterexample and the correct statement.
3. A `HashMap` starts with 16 buckets. Which `put` makes it grow for the first time, and which for the second time?
4. You override `equals` in a class `Point` and forget `hashCode`. What can happen with `map.put(new Point(1, 2), "A")` and `map.get(new Point(1, 2))`?
5. An attacker sends many keys with the same hash code. Why does a tree in the bucket help if the keys are `String`s, but perhaps not if they are objects of your own class?

<details><summary>Answers with reasons</summary>

1. 1 − (16/16)(15/16)(14/16) = 1 − 0.820 = 18%.
2. The keys 0, 16, …, 112 in 16 buckets: load 0.5, one chain of length 8. Correct: the *average* chain length is 0.5.
3. The 13th, because 12 = 16 · 0.75 entries are allowed. Then the table has 32 buckets and allows 24, so the 25th.
4. The two objects are equal, but they inherit different hash codes from `Object` (almost always). `get` then finds nothing and returns `null`.
5. The hash codes are equal, so they give no direction. `String` is `Comparable`: the search compares the strings and goes left or right at every node. A class without an order gives the tree nothing more to compare, and the search may have to visit every node.

</details>

## Where this connects

- [Course lecture L04](../../_Curriculum/S02/CSE201_Data_Structures/lectures/L04_Hashing_Chaining_And_Universal_Hashing.md): proofs, universal hashing, the JDK case study. [Lecture L05](../../_Curriculum/S02/CSE201_Data_Structures/lectures/L05_Open_Addressing_Probing_And_Deletion.md): open addressing and cuckoo hashing. [Lab 2](../../_Curriculum/S02/CSE201_Data_Structures/labs/LAB2_Hash_Tables.md) lets you measure chaining and build a map with open addressing.
- [Counting in B1-DISC](../../_Curriculum/S01/CSE101_Discrete_Mathematics/README.md): where the birthday formula comes from.
- [Linked lists](../01c_LinkedList.md): a chain is one. [Randomised structures](../A4_Randomized_Data_Structures.md): Bloom filters and consistent hashing. [Internals](../01g_DS_Internals.md): more of the JDK's code.

**Next:** [Trees and heaps](../01f_Trees_Heaps.md), for the questions that need order.

---

[← Implementation WITHOUT Collections](02_implementation_without_collections.md) | [Chapter overview](../01e_HashTable.md)
