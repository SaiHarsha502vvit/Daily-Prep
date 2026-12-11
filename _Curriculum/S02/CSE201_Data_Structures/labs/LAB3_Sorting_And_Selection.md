> **Navigation**: [← B2-ADS syllabus](../README.md) · Weeks 6–7 · Lectures: [L06](../lectures/L06_Sorting_I_Merge_Sort_And_The_Lower_Bound.md), [L07](../lectures/L07_Sorting_II_Quicksort_Heapsort_Selection_Radix.md) · Exercises: [Sheet 3](../exercises/SHEET3_Sorting.md)

# Lab 3 — Sorting and Selection

| | |
| --- | --- |
| **Goal** | Count comparisons instead of timing code: watch simple sorts, merge sort and quicksort behave on sorted, reversed and duplicate-heavy inputs, then implement a stable merge sort, a randomised three-way quicksort and quickselect so that a grader accepts their correctness *and* their comparison counts. |
| **Outcomes tested** | B2-ADS outcomes 4 (implement and analyse merge sort and quicksort, select the k-th smallest in expected linear time) and 10 (compare implementations by measured operation counts) |
| **Time** | about 4 hours |
| **Environment** | Any OS with a **JDK 8 or newer** (`javac` and `java` on the path) and **Python 3.10 or newer**. The Java code uses Java 8 syntax only. Nothing to install or download beyond the JDK and Python. **No timing thresholds anywhere**: every check is a count, so results do not depend on your machine, its cores or JVM warm-up (the two-core `taskset` rule of the course guide therefore does not apply). |
| **Files** | Everything is in [`lab3/`](lab3/): the provided classes `Item.java`, `CountingComparator.java` and `Lab3Harness.java`; the demos `DemoL06.java` and `DemoL07.java`; `SortTrace.java`, which prints the step-by-step tables of both lectures, and `check_lectures.py`, which compares the lectures with these programs; your starter `Lab3Student.java`; the grader `check_lab3.py`; and `sheet3_check.py` (reproduces the numbers of Sheet 3). |
| **Graded by** | `python check_lab3.py Lab3Student.java` must print `RESULT: ALL PASS` as its last line (exit code 0). On Linux, macOS and WSL type `python3` instead of `python`. |
| **Verified on** | Windows 11, JDK 1.8.0_211 (`javac`/`java` from Git Bash), Python 3.13. Not verified here: Linux, macOS, WSL, any JDK newer than 8, Python 3.10 to 3.12 (the grader uses only the standard library). |

## Setup

Copy the lab folder to a scratch directory so you can edit freely (from this course's `labs/` folder):

```bash
cp -r lab3 ~/ads-lab3 && cd ~/ads-lab3        # on Windows: copy the folder anywhere and open a terminal in it
java -version && javac -version               # expected: 1.8 or newer
python --version                              # expected: Python 3.10 or newer (python3 on Linux)
```

## Step 1 — Predict, then run: the simple sorts

Compile and run the first demo:

```bash
javac DemoL06.java && java DemoL06
```

**Predict before you run** (write the numbers down): for n = 1,000, how many comparisons will selection sort make on sorted, reversed and random input? Insertion sort on sorted input? Insertion sort on reversed input? (Use n(n−1)/2 and n−1.) **Expected output of the first section:**

```text
== 1. simple sorts, n = 1000: comparisons counted ==
                 sorted      reverse       random
selection       499,500      499,500      499,500
insertion           999      499,500      246,650
bubble              999      499,500      499,175
n(n-1)/2 = 499,500   n-1 = 999   n^2/4 = 250,000
```

**Check:** your predictions for selection sort (three equal columns) and for insertion sort on sorted and reversed input must match exactly. The demo is deterministic (fixed seeds), so the random column must match too.

## Step 2 — Merge sort against its bound, and the floor

The same run prints sections 2 to 5. Find these lines in your output:

```text
  1,000        4,932      8,707      8,977      8,977       10,000
...
 5      120              7                  7              8
```

**Do:** (a) The "worst" column equals the "formula" column in every row, and both stay below the last column, n⌈lg n⌉. Explain in one sentence why the grader in Step 8 can use n⌈lg n⌉ as its limit. (b) In the table of section 5, find the row for n = 5: the best possible number of comparisons is 7 but merge sort's worst case is 8. **Check:** your sentence for (a) must say that n⌈lg n⌉ is an upper bound that every correct merge sort meets (L06 section 7).

## Step 3 — Predict, then run: quicksort's worst case

```bash
javac DemoL07.java && java DemoL07
```

**Predict before you run:** quicksort that always takes the last element as pivot sorts an array of n = 2,000 sorted elements. How many comparisons will it make? (n(n−1)/2.) How many on 2,000 equal elements? **Expected output of the first section:**

```text
== 1. quicksort with the last element as pivot ==
      n   random input         sorted        reverse      all equal
    500          4,891        124,750        124,750        124,750   n(n-1)/2 = 124,750
  1,000          9,778        499,500        499,500        499,500   n(n-1)/2 = 499,500
  2,000         24,946      1,999,000      1,999,000      1,999,000   n(n-1)/2 = 1,999,000
```

**Check:** doubling n multiplied the sorted-input cost by four, and the all-equal column is as bad as the sorted one. Then read sections 2 and 3 of the output (random pivots, three partition schemes) and note that the all-equal count of the three-way scheme is exactly n = 10,000.

## Step 4 — The provided classes

Open `Item.java` and `CountingComparator.java`. An `Item` has a `key` and an `id` (its input position). `CountingComparator.compare(a, b)` compares keys and **adds 1 to a counter**; if the counter passes a limit set by the grader it throws, so a quadratic algorithm is stopped early instead of running for minutes. The grader reads the counter after each run. Two consequences you must respect: **every comparison must go through `c.compare`** (never compare `.key` fields yourself), and you should call `c.compare` **once per pair** and keep the result (`int r = c.compare(x, p)`), because a second call for the same pair doubles your count.

Try the harness by hand on the starter (it fails, as it should):

```bash
javac Item.java CountingComparator.java Lab3Harness.java Lab3Student.java
java Lab3Harness merge dups 1000 3 1000000
```

**Expected:** `FAIL mergeSort not implemented`. After you implement merge sort the same command prints `OK` followed by the average and the maximum number of comparisons over 3 trials.

## Step 5 — Graded task A: stable merge sort

In `Lab3Student.java` implement `mergeSort(Item[] a, CountingComparator c)`: sort in place, ascending by key, **stable**, at most n⌈lg n⌉ comparisons. Allocate one auxiliary array, not one per call. Check:

```bash
python check_lab3.py Lab3Student.java
```

The lines starting `A` must now pass. **Hint:** on a tie take the element from the *left* run; the grader carries each item's input position and checks that positions increase within equal keys.

## Step 6 — Graded task B: randomised quicksort with three-way partitioning

Implement `quickSort(Item[] a, CountingComparator c, Random rnd)`: choose the pivot with `rnd`, partition into *less than*, *equal to* and *greater than* the pivot (L07 section 6), and recurse on the first and last parts only. The grader requires at most 2.5·n·lg n comparisons per run on sorted, reversed and random input (n = 10,000), at most 3n on all-equal input, and at most 8n with ten distinct keys. **Predict first:** how many comparisons will your quicksort make on 10,000 equal keys if each element is compared with the pivot once? (Answer: exactly n.) Then run the grader and read the `B` lines.

## Step 7 — Graded task C: quickselect

Implement `quickSelect(Item[] a, int k, CountingComparator c, Random rnd)`: return an item whose key is the k-th smallest key (k = 0 is the minimum). You may reorder `a`. Partition with the same three-way scheme and **continue in one side only**. The grader runs 40 trials per input with different ranks (the median, the minimum, the maximum and a random rank) and requires an average of at most 6n comparisons on random, sorted, reversed and duplicate-heavy inputs (n = 10,000) and at most 3n on all-equal input. **Predict first:** the expected cost for the median is about 3.4n (L07 section 10); a quickselect that recurses into both sides is quicksort, about 16n at this size, and will fail.

## Step 8 — Run the grader

```bash
python check_lab3.py Lab3Student.java ; echo "exit=$?"
```

**What it checks.** It compiles your file together with the provided classes in a temporary folder, runs the harness for each check in a separate JVM under a 30-second timeout (a hang counts as a failure and the remaining checks of that algorithm are skipped, so the grader always ends), and prints one line per check: that no library sort is called; mergeSort correct *and stable* on empty, one-element, all-equal, sorted, reversed, many-duplicate and random input, within n⌈lg n⌉ comparisons, and at least 8,500 comparisons on 1,000 distinct keys in random order (fewer than one random order in 500 million can be sorted with so few, L06 section 11, so a lower count means you bypassed the counter); quickSort correct on the same seven kinds of input, with the comparison limits of Step 6; quickSelect correct for many ranks, with the limits of Step 7.

**Expected when done** (the numbers after the last colon of some lines depend on your pivot choices and will differ; the `[PASS]` lines and the last line must not):

```text
[PASS] compiles: javac accepted Lab3Student.java
[PASS] no library sort used
[PASS] A mergeSort correct and stable, empty (n=0)
[PASS] A mergeSort correct and stable, one (n=1)
[PASS] A mergeSort correct and stable, equal (n=1000)
[PASS] A mergeSort correct and stable, sorted (n=1000)
[PASS] A mergeSort correct and stable, reverse (n=1000)
[PASS] A mergeSort correct and stable, dups (n=1000)
[PASS] A mergeSort correct and stable, random (n=1000)
[PASS] A mergeSort uses at most n*ceil(log2 n) comparisons (bound 10000 for n=1000): largest count seen 8755
[PASS] A mergeSort count on random input is at least 8500 (you must count through c.compare; log2 1000! = 8529.4): average 8715
[PASS] B quickSort correct, empty (n=0)
[PASS] B quickSort correct, one (n=1)
[PASS] B quickSort correct, equal (n=1000)
[PASS] B quickSort correct, sorted (n=1000)
[PASS] B quickSort correct, reverse (n=1000)
[PASS] B quickSort correct, dups (n=1000)
[PASS] B quickSort correct, random (n=1000)
[PASS] B quickSort sorted, n=10000: at most 2.5*n*log2 n = 332192 comparisons per run: max 169299
[PASS] B quickSort reverse, n=10000: at most 2.5*n*log2 n = 332192 comparisons per run: max 175428
[PASS] B quickSort random, n=10000: at most 2.5*n*log2 n = 332192 comparisons per run: max 175520
[PASS] B quickSort all equal, n=10000: at most 3n = 30000 comparisons (3-way partition): max 10000
[PASS] B quickSort 10 distinct keys, n=10000: at most 8n = 80000 comparisons: max 43218
[PASS] C quickSelect correct, one (n=1, 40 trials)
[PASS] C quickSelect correct, equal (n=1000, 40 trials)
[PASS] C quickSelect correct, sorted (n=1000, 40 trials)
[PASS] C quickSelect correct, reverse (n=1000, 40 trials)
[PASS] C quickSelect correct, dups (n=1000, 40 trials)
[PASS] C quickSelect correct, random (n=1000, 40 trials)
[PASS] C quickSelect random, n=10000: average over 40 trials at most 6n = 60000: average 26891, max 56044
[PASS] C quickSelect sorted, n=10000: average over 40 trials at most 6n = 60000: average 25144, max 49927
[PASS] C quickSelect reverse, n=10000: average over 40 trials at most 6n = 60000: average 26836, max 50810
[PASS] C quickSelect dups, n=10000: average over 40 trials at most 6n = 60000: average 18918, max 33869
[PASS] C quickSelect all equal, n=10000: at most 3n = 30000 comparisons: max 10000
RESULT: ALL PASS
```

The grader takes about 5 seconds.

## How the grader was tested

The course guide requires three tests before a lab counts. All were run on Windows 11, JDK 1.8.0_211, Python 3.13.

**1. The empty starter fails.** `python check_lab3.py Lab3Student.java` on the starter you are given: 34 checks, **32 `[FAIL]`** (each with `UnsupportedOperationException: ... not implemented`), 2 `[PASS]` (it compiles; it uses no library sort), `RESULT: SOME FAILED`, exit code 1.

**2. Plausible wrong implementations fail.** The failing ones are kept in [`lab3/mutants/`](lab3/mutants/), so you can run the grader on them yourself: `python check_lab3.py mutants/w1_first_pivot.java`. Each variant below was derived from the reference solution by one change and run through the grader:

| Variant (one mistake) | Result | Checks that caught it |
| --- | --- | --- |
| First-element pivot, no randomisation (three-way partition kept) | FAIL, 4 checks | quickSort on sorted and reversed input (more than 332,192 comparisons: the limit stops the quadratic run early); quickSelect on sorted and reversed input (more than 150,000 in one trial) |
| Two-way (Lomuto) partition with a random pivot | FAIL, 4 checks | quickSort on all-equal input (more than 30,000) and on ten distinct keys (more than 80,000); quickSelect on duplicates and on all-equal input |
| Unstable merge (`<` instead of `<=`: the left element is taken only if strictly smaller) | FAIL, 3 checks | mergeSort stability on all-equal and many-duplicate input, and the bound check, which also verifies the result |
| Quickselect that recurses into both sides (it is quicksort) | FAIL, 3 checks | quickSelect average above 6n on random, sorted and reversed input (about 16n) |
| Merge sort that compares `.key` directly, bypassing the counter | FAIL, 1 check | the count on random input is 0, below 8,500 |
| Merge that drops the tail of the right run | FAIL, 6 checks | `NullPointerException` in the correctness and bound checks |
| Quickselect that never returns (`while (true) {}` when n is above 5,000) | FAIL, 5 checks; the grader finished in 34 s | the first select check timed out after 30 s and the other four were skipped; no `java` process left over from the grader |
| Quickselect that calls `compare` twice per element (correct, but counts double) | **ALL PASS** | accepted on purpose: its average is about 3.9n, below the 6n limit; the rule in Step 4 exists to leave you margin |

The unstable-merge variant fails with exactly these lines:

```text
[FAIL] A mergeSort correct and stable, equal (n=1000): not stable: equal keys 5#999 and 5#998 changed order
[FAIL] A mergeSort correct and stable, dups (n=1000): not stable: equal keys 0#994 and 0#989 changed order
[FAIL] A mergeSort uses at most n*ceil(log2 n) comparisons (bound 10000 for n=1000): equal n=1000: not stable: equal keys 5#999 and 5#998 changed order
```

**3. The reference solution passes** (its output is in Step 8; the solution is at the end of this page).

## Step 9 — Break it on purpose

When your grader run passes, change the tie rule in the merge (take the left element only if it is strictly smaller), re-run, and confirm that the stability lines go red while the sort stays *correctly sorted*. Then undo the change. This is the bug of L06 section 8, found by a test that carries identities.

<details><summary>Reference solution (open only after your grader passes or after a real attempt)</summary>

```java
import java.util.Random;

public class Lab3Student {

    // ---------- merge sort (stable) ----------
    public static void mergeSort(Item[] a, CountingComparator c) {
        if (a.length < 2) return;
        Item[] aux = new Item[a.length];
        sort(a, aux, 0, a.length, c);
    }

    // sorts a[lo..hi)
    private static void sort(Item[] a, Item[] aux, int lo, int hi, CountingComparator c) {
        if (hi - lo < 2) return;
        int mid = (lo + hi) >>> 1;
        sort(a, aux, lo, mid, c);
        sort(a, aux, mid, hi, c);
        int i = lo, j = mid, k = lo;
        while (i < mid && j < hi) {
            // take from the right run only if it is STRICTLY smaller: equal keys stay in input order
            if (c.compare(a[j], a[i]) < 0) aux[k++] = a[j++];
            else aux[k++] = a[i++];
        }
        while (i < mid) aux[k++] = a[i++];
        while (j < hi) aux[k++] = a[j++];
        System.arraycopy(aux, lo, a, lo, hi - lo);
    }

    // ---------- 3-way partition around a random pivot ----------
    // returns {lt, gt}: a[lo..lt-1] < pivot, a[lt..gt] == pivot, a[gt+1..hi] > pivot
    private static int[] partition3(Item[] a, int lo, int hi, CountingComparator c, Random rnd) {
        Item p = a[lo + rnd.nextInt(hi - lo + 1)];
        int lt = lo, i = lo, gt = hi;
        while (i <= gt) {
            int r = c.compare(a[i], p);
            if (r < 0) swap(a, lt++, i++);
            else if (r > 0) swap(a, i, gt--);
            else i++;
        }
        return new int[] {lt, gt};
    }

    private static void swap(Item[] a, int i, int j) {
        Item t = a[i];
        a[i] = a[j];
        a[j] = t;
    }

    // ---------- randomised quicksort ----------
    public static void quickSort(Item[] a, CountingComparator c, Random rnd) {
        qs(a, 0, a.length - 1, c, rnd);
    }

    private static void qs(Item[] a, int lo, int hi, CountingComparator c, Random rnd) {
        if (lo >= hi) return;
        int[] m = partition3(a, lo, hi, c, rnd);
        qs(a, lo, m[0] - 1, c, rnd);
        qs(a, m[1] + 1, hi, c, rnd);
    }

    // ---------- quickselect ----------
    public static Item quickSelect(Item[] a, int k, CountingComparator c, Random rnd) {
        int lo = 0, hi = a.length - 1;
        while (lo < hi) {
            int[] m = partition3(a, lo, hi, c, rnd);
            if (k < m[0]) hi = m[0] - 1;          // the answer is among the smaller keys
            else if (k > m[1]) lo = m[1] + 1;     // the answer is among the larger keys
            else return a[k];                     // k lies in the block equal to the pivot
        }
        return a[k];
    }
}
```

Why it is correct. **Merge sort:** `sort(a, aux, lo, hi)` sorts the half-open range `[lo, hi)` by recursion, then merges the two sorted runs into `aux` and copies back. The right element is taken only if it is *strictly smaller* (`compare(a[j], a[i]) < 0`), so on a tie the left element, which came first in the input, goes first: the sort is stable. Each merge of m elements makes at most m − 1 comparisons, and the recursion has ⌈lg n⌉ levels, which gives the bound n⌈lg n⌉ (L06 section 7). **Quicksort:** `partition3` picks a random pivot *value* and runs Dijkstra's three-way partition, comparing each element in the range with the pivot exactly once (the invariant is in L07 section 6); it returns the boundaries `lt` and `gt` of the block equal to the pivot, so equal keys are never touched again. Random pivots make the expected cost 2n ln n on any input, and the equal block makes all-equal input cost one partition. **Quickselect:** the same partition, then `k` is compared with the block: below it, continue in the left part; above it, in the right part; inside it, `a[k]` already holds a key equal to the pivot, which is the answer. Only one side is followed, so the expected cost is linear (L07 section 10).

</details>

## Questions to answer in your lab notes

1. In Step 3, the all-equal column was as bad as the sorted column for quicksort with the last element as pivot. Why? What does the three-way partition do differently on all-equal input?
2. The grader demands at least 8,500 comparisons from merge sort on 1,000 distinct keys in *random* order. A correct insertion sort makes only 999 on *sorted* keys. Why is the demand fair for random keys, why would it be wrong for sorted ones, and what would a count of 0 tell you?
3. The reference quickselect averaged about 2.7n comparisons on random input, while the bound proved in L07 is 8n. Where does the proof lose that factor?
4. Why does the stability check need the `id` field, and why would a test on plain `int` arrays never catch the `<` against `<=` bug?

## Notes on the repository sections used

The lectures link sections of `03_Algorithms/02a_Sorting_Fundamentals`, `03_Algorithms/02b_Sorting_Advanced` and `02_Data_Structures/A3_DS_Lower_Bounds`. These files had never been verified, so before linking, every complete Java class in the linked sections (bubble, selection, insertion, merge, quick, heap, counting and radix sort, and the inversion counter) was compiled with JDK 1.8.0_211 and checked against `Arrays.sort` or a brute-force count on random arrays with duplicates and sizes 0 to 39 (counting and radix sort also with negatives). The results and the in-place fixes:

- **Radix sort** (`02b/03_non_comparison_sorting_algorithms.md`) throws `ArrayIndexOutOfBoundsException` on negative numbers; a note "non-negative ints only" was added to its concept block.
- **Quickselect** (`02b/04_sorting_algorithm_variations.md`) is correct, but its `<=` partition is quadratic on all-equal input (its "O(n) average" holds for distinct keys) and its `SPACE: O(1)` is wrong for a recursive method; the comment now says so. The section is not linked from the lectures, which teach their own three-way version.
- **Randomised quicksort proof** (`02b/01_university_proof_corner.md`) used array positions `A[i]`, `A[j]` where the probability argument is about *ranks*, and wrote the expectation as "= 2nH(n)"; it now uses the i-th and j-th smallest elements and "≤ 2nH(n)", with the exact value 2(n+1)H(n) − 4n.
- **Decision-tree summary** (`02a/01_jit_connection_when_you_need_this.md`) called counting, radix and bucket sort "sub-linear", said no new algorithm can beat Θ(n log n) (without "comparison"), and said a non-transitive comparator "throws"; corrected to "linear-time", "comparison sort" and "may throw".
- **Quicksort pitfalls** (`02a/04_quick_sort.md`) stated the legacy-merge-sort system property backwards, cited an unverifiable "real incident" (denial of service through a JVM string sort) and a "median-of-nine" detail for `DualPivotQuicksort`; the incident was replaced by the derivation of n(n−1)/2, the Lomuto all-equal case was added, and the stability bullet was corrected.
- **Heap sort** (`02b/02_the_idea.md`) gives `SPACE: O(1)` for a recursive `heapify`; the comment now mentions the O(log n) stack.
- **Lower-bounds chapter** (`02_Data_Structures/A3_DS_Lower_Bounds/01_why_ds_lower_bounds_are_harder.md`) said heaps and BSTs "cannot beat O(log n)" for their operations, which is false for find-min and for amortised insertion in some heaps; replaced by the correct statements (BST search is Ω(log n); a priority queue cannot have both insert and delete-min in o(log n)). The same chapter gives the number of outcomes of a search in a sorted array as n + 1 in one place and 2n + 1 in another; this was **not** fixed, and the lectures do not use it.

## Clean-up

```bash
cd ~ && rm -rf ~/ads-lab3
```
