> **Navigation**: [← B2-ADS syllabus](../README.md) · Weeks 4–5 · Lectures: [L04 Hashing I](../lectures/L04_Hashing_Chaining_And_Universal_Hashing.md), [L05 Hashing II](../lectures/L05_Open_Addressing_Probing_And_Deletion.md) · Exercises: [Sheet 2](../exercises/SHEET2_Hashing.md)

# Lab 2 — Hash Tables

| | |
| --- | --- |
| **Goal** | Measure chaining and probing against their formulas, construct colliding keys, then implement an open-addressing hash map (linear probing, resizing, tombstone deletion) whose probe counts you can read off a counter. |
| **Outcomes tested** | B2-ADS outcomes 3 (why hashing gives expected constant time and what breaks it) and 10 (compare implementations by counted operations) |
| **Time** | about 5 hours |
| **Environment** | Any OS with a JDK 8 or newer (`javac` and `java` on the path) and Python 3.10 or newer. Nothing is downloaded by this lab; if you have no JDK, install one yourself first (the syllabus gives the command for WSL2). All code is Java 8 syntax. Nothing in this lab depends on speed: every threshold is a **count of probes**. |
| **Files** | Everything is in [`lab2/`](lab2/). Demos from the lectures: `ChainDemo`, `Collide`, `UniversalDemo`, `JdkCollisions`, `ResizeDemo`, `ProbeSeq`, `ProbeCurves`, `TombstoneDemo`, `CuckooTrace`, `CuckooDemo` (all `.java`). Provided classes: `Probes`, `ProbeTable`, `Lab2Hash`, `Lab2Check`. **Your file: [`OpenHashMap.java`](lab2/OpenHashMap.java).** Checker: `check_lab2.py`. Wrong implementations to try the checker on: [`mutants/`](lab2/mutants/) |
| **Graded by** | `python check_lab2.py OpenHashMap.java` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | Windows 11 Home (10.0.26200), JDK 1.8.0_211 (Git Bash), Python 3.13.14. Probe counts do not depend on the machine; they depend only on the Java code and the fixed random seeds, so your numbers must match the expected output exactly. `JdkCollisions` reports the behaviour of the JDK you run it on; its expected output below is for JDK 8. |

## Setup

Work on a copy, so that the repository stays clean (from this course's `labs/` folder):

```bash
cp -r lab2 ~/ads-lab2 && cd ~/ads-lab2
javac -version && java -version     # expected: 1.8 or newer
python --version                    # expected: 3.10 or newer (use python3 on Linux or macOS)
```

## Step 1 — Chaining: predict, then measure

[Lecture L04, Sections 5 and 6](../lectures/L04_Hashing_Chaining_And_Universal_Hashing.md) derived that a chaining table with load factor α costs α comparisons for an absent key and 1 + α/2 for a stored one.

**Predict first.** For α = 2 and α = 8 write down both numbers. Then run:

```bash
javac ChainDemo.java && java ChainDemo
```

**Expected output** (the first part; the Poisson histogram follows it):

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

**Check:** your predictions for α = 2 (2.0 and 2.0) and α = 8 (8.0 and 5.0) are within 0.02 of the measured columns. In the histogram printed below the table, the fraction of empty buckets at α = 1 must be close to e⁻¹ = 0.3679.

## Step 2 — Construct the bad input

```bash
javac Collide.java && java Collide
```

**Predict first:** how many comparisons does it take to insert 2,000 keys that all land in one bucket? (Work it out from n(n − 1)/2 before you run.)

**Expected output:**

```text
1. fixed hash h(x) = x mod m, m = 1000, n = 2000 keys
   random keys     : longest chain    7, total comparisons      2,065
   multiples of 1000: longest chain 2000, total comparisons  1,999,000  (n(n-1)/2 = 1,999,000)

2. fixed hash h(x) = x & (m-1), m = 1024 (a power-of-two table), n = 2000 keys
   random keys           : longest chain    8, total comparisons      1,949
   multiples of 1024     : longest chain 2000, total comparisons  1,999,000
   i*1024 + 37           : longest chain 2000, total comparisons  1,999,000
   even numbers 0,2,4,...: longest chain    4 (only half the buckets are ever used)

3. a scrambled function is no safer: h(x) = (x * 2654435761L mod 2^32) >>> 22  (10 bits, m = 1024)
   searching x = 0,1,2,... for keys with h(x) = 0: 2000 keys found after trying 2,047,047 values (about m * n = 2,048,000)
   random keys   : longest chain    9, total comparisons      1,944
   searched keys : longest chain 2000, total comparisons  1,999,000
   first five colliding keys: 0 610 1597 3194 4181
```

**Check:** the "multiples" rows equal your prediction exactly.

**Do:** edit `Collide.java` so that part 1 uses m = 1009 (a prime) and the keys `i * 1009`, and confirm that the cost is again 1,999,000 comparisons (lecture Challenge 4).

## Step 3 — Universal hashing

```bash
javac UniversalDemo.java && java UniversalDemo
```

Part 1 checks the universality proof of L04 exhaustively for p = 101 (it takes a couple of seconds). **Expected:** four lines ending in `OK`, every worst-pair probability below 1/m. Part 2 draws 2,000 random (a, b) against the keys that destroy `x mod m`; part 3 shows the same kind of keys against a function whose (a, b) the adversary knew.

**Check:** in part 2 the *median* cost is about the proved bound C(n, 2)/m = 1,999 (here 1,276), not 1,999,000. In part 3 the targeted function costs 1,999,000 comparisons and fresh draws about 1,966.

**Do (notes):** part 2 shows a worst draw of 399,000. Explain in two sentences why this does not contradict the theorem. (Hint: what exactly does universality bound?)

## Step 4 — What the JDK does (JDK 8)

```bash
javac JdkCollisions.java && java JdkCollisions
```

Read the five parts against [L04, Section 15](../lectures/L04_Hashing_Chaining_And_Universal_Hashing.md). **Check:** in part 3 the first `TreeNode` bin appears after the **11th** colliding key (the 9th and 10th double the table to 32 and 64 buckets), and part 4 shows 2,048 `equals` calls per `get` for 4,096 non-Comparable colliding keys. On a newer JDK the internal layout of `HashMap` may differ, and the program may then fail to find the field it reads by reflection; that is not a problem with your setup.

## Step 5 — Probes against the formulas (predict, then run)

[Lecture L05, Section 6](../lectures/L05_Open_Addressing_Probing_And_Deletion.md) gives, for an unsuccessful search at load α:

| Scheme | Expected probes |
| --- | --- |
| Double hashing (idealised uniform hashing) | 1 / (1 − α) |
| Linear probing | ½ (1 + 1 / (1 − α)²) |

**Predict first.** Fill in this table with the formulas, to two decimals, **before** you run anything:

| α | Double hashing | Linear probing |
| --- | --- | --- |
| 0.50 | | |
| 0.80 | | |
| 0.90 | | |

Then run:

```bash
javac ProbeSeq.java ProbeCurves.java && java ProbeSeq && java ProbeCurves
```

**Expected** (the unsuccessful-search table of `ProbeCurves`):

```text
 alpha |  lin meas lin theory |      quad    double      rand   1/(1-a)
  0.25 |      1.39      1.39 |      1.37      1.33      1.33      1.33
  0.50 |      2.50      2.50 |      2.16      2.00      2.00      2.00
  0.70 |      6.03      6.06 |      3.84      3.34      3.33      3.33
  0.80 |     13.00     13.00 |      5.92      5.01      4.99      5.00
  0.90 |     49.44     50.50 |     12.08     10.01     10.01     10.00
  0.95 |    190.28    200.50 |     23.95     19.98     20.01     20.00
```

**Check:** your predictions are 2.00 / 2.50, 5.00 / 13.00 and 10.00 / 50.50, and each agrees with the measured column to within 3% (linear probing at 0.90 is 49.44 against 50.50, a finite-table effect). In your notes: at which of these load factors does linear probing first need more than twice the probes of double hashing? What does `ProbeSeq` show about an even step in double hashing?

## Step 6 — Deletion: predict the table, then run

On paper, take a table of 8 slots with h(k) = k mod 8 and linear probing. Insert 3, 11, 19, 4 and **draw the 8 slots**. Remove 11 by emptying its slot, then write down what `get(19)` and `get(4)` return. Then run:

```bash
javac TombstoneDemo.java && java TombstoneDemo
```

**Check:** part 1 matches your drawing: with the naive removal both lookups fail; with a tombstone both succeed. In part 2 the policy "tombstones never cleaned" ends at 608.87 probes for an unsuccessful search at constant live load; the "rebuild" policy stays at or below 1.90; and backward-shift deletion stays at 1.51 to 1.53 with `live keys missing after all those deletions: 0 of 4915`.

## Step 7 — The graded task: `OpenHashMap`

Open `OpenHashMap.java` and implement an open-addressing map from `int` keys to `int` values.

**The rules** (they are also in the file's header):

1. Store slots in the provided `ProbeTable`. **Read a slot's state only through `table.state(i)`:** every call counts one probe, and that counter is what the checker reads. `key(i)`, `value(i)`, `fill`, `setValue`, `bury` and `clear` are not counted.
2. Start each probe sequence from `Lab2Hash.hash(key)`. It is `key * 0x9E3779B1`, so about half of the values are **negative**, and `Integer.MIN_VALUE` hashes to itself. Step by +1 and wrap around.
3. The capacity is a power of two and starts at 16.
4. `remove` leaves a **tombstone** (`table.bury(i)`). Lookups walk past tombstones and stop at an `EMPTY` slot.
5. Before adding a **new** key: if `live + dead + 1 > capacity / 2`, rebuild. The new capacity is **twice** the current one if `live + 1 > capacity / 4`, otherwise the same size (the rebuild then only clears tombstones); copy every live entry, **re-placing each with the new capacity**; tombstones are dropped.
6. `put` returns the old value (or `null`), `remove` returns the removed value (or `null`), `get` returns `null` for an absent key, and `size()` and `capacity()` report the live count and the number of slots.

**Hints.** (a) Write a private helper `find(key)` that returns the slot of a key or -1 first; `get`, `containsKey` and `remove` are then short. (b) `put` has to search **to the first empty slot** even after it has seen a tombstone: remember where the first tombstone was, but store nothing until you know the key is absent. (c) Masking with `capacity - 1` gives a non-negative index even for a negative hash. (d) For the stride keys of check 7, mix the high bits of the hash into the low bits before you mask (L05, Section 7).

**Check** (run it after each method; failing lines name what to fix):

```bash
python check_lab2.py OpenHashMap.java ; echo "exit=$?"
```

**Expected when done:**

```text
[PASS] basic: put, get, overwrite, remove, size behave as specified
[PASS] random_ops: 500000 random operations agree with java.util.HashMap, including 5 extreme keys
[PASS] cluster: deleting inside a cluster, then looking up, updating and reinserting keys behind tombstones, all correct
[PASS] negative_keys: keys with negative hash values work (3 of 7 special keys, and 5000 negative keys)
[PASS] resize: 20000 keys survive repeated growth; capacity 65536 keeps the live load at most 1/2
[PASS] probes_random: average probes: successful 1.47 (limit 3.0), unsuccessful 2.41 (limit 6.0), load 0.49
[PASS] probes_stride: average probes: successful 1.92 (limit 3.0), unsuccessful 2.56 (limit 6.0), load 0.49
[PASS] churn: 2.84 probes per operation over 600,000 operations (limit 12.0), capacity 8192 for 2000 live keys
RESULT: ALL PASS
exit=0
```

The probe averages depend on your hash mixing, so they may differ from these; they must stay below the limits. The checker takes about 2 seconds on a correct solution.

**What the eight checks do.** `basic` is a hand-written script. `random_ops` runs 500,000 random operations against `java.util.HashMap`, with key ranges small enough that most deletes hit a present key and most inserts re-insert a deleted one, and with extreme keys. `cluster` builds keys that share one probe sequence (their hashes agree in bits 0-9 and 16-25, so they collide under a mask or a modulo, with or without a high-bit fold), deletes from the middle and from the front of the cluster, and then looks up, updates and re-inserts the keys behind the tombstones. `negative_keys` uses keys whose hash is negative. `resize` inserts 20,000 distinct keys and verifies every one afterwards. The two `probes_` checks insert 32,000 keys, which leaves the reference at load 0.49, just below the next rebuild at 0.5, the worst moment for probe counts, and count probes for 32,000 successful and 32,000 unsuccessful lookups with random keys and with keys that are multiples of 1,024. `churn` removes and inserts 200,000 times at a constant 2,000 live keys, so only an implementation that cleans tombstones keeps its probe count and capacity bounded. A **probe budget** turns an endless probe loop into a failure, and a limit of 120 s per check (the environment variable `LAB2_TIMEOUT` shortens it when you test the checker itself) catches any other hang.

## How the checker was tested

The grader must fail a wrong implementation before it can be trusted. It was run on the empty starter, on eight plausible wrong implementations (in [`mutants/`](lab2/mutants/); each is the reference solution with one change, described in its first line) and on the reference solution. To repeat a row, run `python check_lab2.py mutants/<name>.java`.

| Implementation | Result | Checks that failed |
| --- | --- | --- |
| Empty starter (`OpenHashMap.java` as given) | SOME FAILED, exit 1 | all 8 (`not implemented yet`) |
| `delete_empties`: `remove` empties the slot instead of leaving a tombstone | SOME FAILED, exit 1 | `random_ops`, `cluster`, `churn` |
| `tombstone_reuse`: `put` writes into the first tombstone without searching on for the key | SOME FAILED, exit 1 | `random_ops`, `cluster` |
| `no_resize`: the table never grows | SOME FAILED, exit 1 | `random_ops`, `negative_keys`, `resize`, `probes_random`, `probes_stride`, `churn` (probe budget exceeded: the table fills and the probe loop never ends) |
| `resize_at_full`: rebuild only when the table is almost full | SOME FAILED, exit 1 | `resize` (load above 1/2), `probes_random` (456.03 unsuccessful probes at load 0.98), `probes_stride`, `churn` (167.88 probes per operation) |
| `resize_forgets_rehash`: entries copied to the same slot numbers in the larger table | SOME FAILED, exit 1 | `random_ops`, `negative_keys`, `resize`, `probes_random`, `probes_stride`, `churn` (stored keys not found) |
| `negative_index`: start slot is `hash % capacity`, negative for a negative hash | SOME FAILED, exit 1 | `basic`, `random_ops`, `negative_keys`, `resize`, `probes_random`, `probes_stride`, `churn` (`ArrayIndexOutOfBoundsException`) |
| `never_cleans_tombstones`: the rebuild test counts only live keys | SOME FAILED, exit 1 | `churn` (probe budget exceeded: no empty slot is left) |
| `weak_hash`: `hash & mask` with no high-bit fold | SOME FAILED, exit 1 | `probes_stride` (250.50 successful probes against a limit of 3.0 at load 0.49) |
| Reference solution (below) | ALL PASS, exit 0 | none |

A solution that uses `Math.abs(hash) % capacity` instead of the mask also passes: with a power-of-two capacity, `Math.abs(Integer.MIN_VALUE) % capacity` is 0, not negative, so that variant is correct (it distributes the keys differently). The limits (3.0 successful, 6.0 unsuccessful, 12.0 per operation under churn) are two to four times the reference's measurements (1.47 and 2.41 at load 0.49 for random keys, 1.92 and 2.56 for stride keys, 2.84 per operation under churn), so a correct implementation with a reasonable mixing step passes with room to spare, while every wrong implementation above fails either by a wrong answer or by a wide margin. No threshold is a time, so a slower machine or fewer cores change no result. A hang was tested too: an implementation whose `get` never returns produces `timed out after 5 s (an endless loop?)` for every check when run with `LAB2_TIMEOUT=5`.

<details><summary>Reference solution (open only after your checker passes or after a real attempt)</summary>

```java
public class OpenHashMap {
    private static final int INITIAL_CAPACITY = 16;
    private final Probes probes;
    private ProbeTable table;

    public OpenHashMap(Probes probes) {
        this.probes = probes;
        this.table = new ProbeTable(INITIAL_CAPACITY, probes);
    }

    /** Where the probe sequence of key starts. The hash may be negative; masking with capacity - 1 makes the index non-negative. */
    private static int start(int key, int capacity) {
        int h = Lab2Hash.hash(key);
        h ^= h >>> 16;                       // let the high bits influence the low bits that the mask keeps
        return h & (capacity - 1);
    }

    /** Slot holding key, or -1. Stops at the first EMPTY slot and walks over tombstones. */
    private int find(int key) {
        int mask = table.capacity() - 1;
        int i = start(key, table.capacity());
        while (true) {
            byte s = table.state(i);
            if (s == ProbeTable.EMPTY) return -1;
            if (s == ProbeTable.FULL && table.key(i) == key) return i;
            i = (i + 1) & mask;
        }
    }

    public Integer get(int key) {
        int i = find(key);
        return i < 0 ? null : table.value(i);
    }

    public Integer put(int key, int value) {
        int mask = table.capacity() - 1;
        int i = start(key, table.capacity());
        int firstTombstone = -1;
        while (true) {
            byte s = table.state(i);
            if (s == ProbeTable.EMPTY) break;                          // the key is not in the table
            if (s == ProbeTable.DELETED) {
                if (firstTombstone < 0) firstTombstone = i;            // remember it, but keep looking for the key
            } else if (table.key(i) == key) {
                Integer old = table.value(i);
                table.setValue(i, value);
                return old;
            }
            i = (i + 1) & mask;
        }
        if (table.live() + table.dead() + 1 > table.capacity() / 2) {
            rebuild();
            return put(key, value);                                    // the key is new: this call adds it
        }
        table.fill(firstTombstone >= 0 ? firstTombstone : i, key, value);
        return null;
    }

    public Integer remove(int key) {
        int i = find(key);
        if (i < 0) return null;
        Integer old = table.value(i);
        table.bury(i);
        return old;
    }

    public boolean containsKey(int key) { return find(key) >= 0; }

    public int size() { return table.live(); }

    public int capacity() { return table.capacity(); }

    /** New table (doubled when live + 1 > capacity / 4, else the same size); every live entry is re-placed with the NEW capacity; tombstones vanish. */
    private void rebuild() {
        ProbeTable old = table;
        // double when the live keys alone take more than a quarter of the table; otherwise only clear the tombstones
        int newCapacity = old.live() + 1 > old.capacity() / 4 ? 2 * old.capacity() : old.capacity();
        ProbeTable fresh = new ProbeTable(newCapacity, probes);
        int mask = newCapacity - 1;
        for (int j = 0; j < old.capacity(); j++) {
            if (old.state(j) != ProbeTable.FULL) continue;
            int i = start(old.key(j), newCapacity);
            while (fresh.state(i) != ProbeTable.EMPTY) i = (i + 1) & mask;
            fresh.fill(i, old.key(j), old.value(j));
        }
        table = fresh;
    }
}
```

Why it is correct: the invariant is that every key is reachable from its start slot without crossing an `EMPTY` slot. `find` and `put` stop only at `EMPTY` (or at the key), so tombstones never end a search. `put` remembers the first tombstone but writes there only after reaching an `EMPTY` slot, which proves the key is absent, so no key is stored twice. `remove` buries the slot instead of emptying it, so the invariant survives deletion. The rebuild test `live + dead + 1 > capacity / 2` counts tombstones as occupied, so at least half of the slots stay `EMPTY`, which bounds an unsuccessful search at about 2.5 probes on average at the fullest moment (Knuth's formula at α = 0.5) and prevents endless probing. The rebuild re-places every key with `start(key, newCapacity)`, because a key's start slot depends on the capacity, and it drops the tombstones. The mask `capacity - 1` turns a negative hash into a valid index, and `h ^= h >>> 16` lets the high bits of the hash influence the slots that the mask keeps, which is what handles the stride keys. The amortised cost of a rebuild is O(1) per operation by the geometric argument of L04.

</details>

## Questions to answer in your lab notes

1. In Step 2 you needed about m · n = 2 million candidates to find 2,000 keys that collide under the scrambled function. Estimate how many candidates an attacker needs for 100,000 colliding keys against a table of 2²⁰ buckets, and explain why a secret random choice of function (Step 3) removes the attacker's advantage even though the *family* is public.
2. In Step 5, linear probing at α = 0.5 needs 2.50 probes for a failed search and chaining needs 0.5 comparisons at the same load. Give one reason why linear probing may still be the faster table in practice, and say why this lab cannot test it.
3. In Step 6, the policy that rebuilds when `live + dead > m/2` ran 20 rebuilds in 80,000 steps although the number of live keys never changed. Why is rebuilding into a table of the *same* size correct here, and what is its amortised cost per step?
4. Suppose your `put` stores into the first tombstone it sees and stops searching. Describe the shortest sequence of operations that makes `size()` too large, and say which check of the grader finds it.
5. The `churn` check fails for `never_cleans_tombstones` with an exceeded probe budget instead of a slow answer. Explain what the implementation is doing at that moment, and why a table with no `EMPTY` slot cannot answer "absent".

## Clean-up

```bash
cd ~ && rm -rf ~/ads-lab2
```
