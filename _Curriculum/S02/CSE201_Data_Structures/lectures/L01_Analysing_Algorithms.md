> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 1 · Exercises: [Sheet 1](../exercises/SHEET1_Analysis_And_Sequences.md) · Scripts: [`../labs/lab1/`](../labs/lab1/) · Next: [L02](L02_Dynamic_Arrays_And_Amortised_Analysis.md)

# L01 — Analysing Algorithms: the RAM Model, Landau Notation, Recurrences

| | |
| --- | --- |
| **Why this matters** | You have two programs for the same job and must choose one for a million records. A stopwatch on ten records cannot tell you. Counting steps can, before you write the second program. |
| **What you can do afterwards** | (1) count the steps of a loop by writing down the value of every variable after each line, and state the count as a function of the input size n; (2) say what best, worst and average case mean, and compute all three for linear search and insertion sort; (3) read the definitions of O, Ω, Θ, o and ω aloud in plain words, and prove simple claims directly from them; (4) write the recurrence of a divide-and-conquer algorithm, unroll it with real numbers, draw its recursion tree and derive the master theorem from the tree; (5) solve a recurrence by unrolling or by substitution and check the answer by induction |
| **You need** | B1-PROG (you can write and run a loop and a recursive function); B1-DISC (sums, logarithms, proof by induction) |
| **Reading** | algs4 §1.4 *Analysis of Algorithms*; Erickson Ch 1 *Recursion* |
| **Time and route** | About 4.5 hours in three sittings of 90 minutes: Part 1 is sections 1–8 (counting), Part 2 is sections 9–16 (growth and notation), Part 3 is sections 17–24 (recurrences and summary). Core path: sections 1 to 7, 9 to 12, 16 to 19 and 21. Deep dives: sections 8, 13 to 15, 20 and 22. Practice: eight challenges, the self-test, then [Sheet 1](../exercises/SHEET1_Analysis_And_Sequences.md), exercises 1 to 3. |
| **Verified on** | Windows 11, JDK 1.8.0_211, Python 3.13.14. Every table and number below is printed by [`l01_count_ops.py`](../labs/lab1/l01_count_ops.py) or [`l01_recurrences.py`](../labs/lab1/l01_recurrences.py) in [`../labs/lab1/`](../labs/lab1/); the command to repeat it is named in each section. Run the commands from inside that folder. `python check_tables.py L01` in [`../labs/`](../labs/) compares the tables on this page with a fresh run. Nothing checks the proofs but a reader. |

## Before you start

Four things from earlier courses are used all the time. Check that you can do the small example in each line.

- **`range(a, b)` in Python** gives a, a + 1, …, b − 1. So `range(1, 4)` gives 1, 2, 3 and `range(4, 4)` gives nothing.
- **Sums.** 1 + 2 + … + n = n(n + 1)/2. For n = 4: 1 + 2 + 3 + 4 = 10 = 4 · 5/2. Section 4 derives it again.
- **Logarithms.** log₂ 8 = 3, because 2³ = 8. ⌈x⌉ rounds up and ⌊x⌋ rounds down: log₂ 10 is about 3.32, so ⌈log₂ 10⌉ = 4 and ⌊log₂ 10⌋ = 3.
- **Proof by induction.** Show the claim for the smallest n. Then assume it for a smaller value and derive it for n.

## The big picture

```mermaid
flowchart LR
    P["An algorithm"] --> C["Count its steps for inputs of size n"]
    C --> K["Which input? best, worst or average case"]
    K --> F["A function of n, for example n(n−1)/2"]
    F --> L["Keep only the growth: O, Ω, Θ"]
    P --> R["It calls itself?"]
    R --> Q["Write a recurrence, add up its levels"]
    Q --> F
```

**How to read this diagram.** Follow the upper row from left to right: that is the method of Part 1 and Part 2. The lower path is the detour of Part 3. A recursive algorithm gives an equation first, and solving the equation brings you back to a function of n.

**Three questions lead through the lecture.** How many steps does this take (Part 1)? What happens when the input gets ten times larger (Part 2)? What if the algorithm calls itself (Part 3)?

**The whole lecture in a few sentences.** You cannot compare two programs by timing them, because the time depends on the machine. So you count steps instead: a count belongs to the algorithm and not to the laptop. The count depends on the input, which gives three questions (best, worst, average). To talk about how a count grows without drowning in details, you use O, Ω and Θ, which are three ways of saying "at most", "at least" and "about the same as". For recursive algorithms the count is a recurrence, and the recursion tree turns every recurrence into a sum you can read off, level by level.

---

# Part 1 — Counting steps

## 1. Two stopwatches

**The situation.** Two people each write a program that finds a value in a list. One runs hers on a laptop and gets 3 milliseconds. The other runs his on a server and gets 1 millisecond. (These two numbers are made up; they stand for any two timings.) Which program is better?

**Before.** You have two numbers and you want an answer. The numbers cannot give it, and here is why. Each time depends on:

| What the time depends on | Why it spoils the comparison |
| --- | --- |
| the machine | a server and a laptop run at different speeds |
| what else was running | another program may have used the processor |
| warm-up (in Java) | the first run is slower than later runs |
| the particular list | one list may have the value at the front, another at the back |
| the length of the list | nobody measured what happens with ten times as many values |

**What to do instead.** Do not measure time. Count a quantity that the *algorithm* decides, namely how many basic steps it performs. A count has three properties a stopwatch lacks:

1. It does not change when you change the laptop.
2. You can work it out on paper before the program exists.
3. You can check it by running the program with a counter in it.

**The name.** What you get is the **cost** of an algorithm as a function of the **input size n**.

**What people mix up.** A count does not say how many seconds the program takes. It says *how the work grows* when n grows. To get seconds you still measure once on your machine; that gives the size of one step, and the count says how many steps there will be. The rest of the course follows this rule: in every lab the grader counts copies, comparisons, probes or rotations and never reads a clock.

To make counting exact we need an agreed meaning of "one step" (section 2), practice in counting (sections 3 to 8), a way to talk about growth (sections 9 to 16) and a way to count recursive algorithms (sections 17 to 22).

## 2. The RAM model: what counts as one step

**The situation.** Look at one line of a program: `total = total + a[i]`. How many steps is that: one? Three (read `total`, read `a[i]`, write `total`)? It depends on whom you ask, and that is the problem.

**The agreement.** Computer scientists use an imaginary machine, the **RAM** (random-access machine), with simple rules:

- Memory is a long row of cells. **Reading or writing one cell takes one step**, wherever the cell is.
- Each cell holds one **word** (think of 64 bits). One arithmetic operation, one comparison, one assignment and one jump each take one step.
- A word is big enough to hold the input size n and an index into the input. Therefore `a[i]` is one step. (Numbers that do not fit in a word, such as an integer with 10,000 digits, are not covered by this rule.)
- Instructions run one after another. Nothing runs in parallel.

**Counting a representative operation.** Counting every instruction is tedious, and two compilers give two different instruction counts for the same program. So we count **one kind of operation that the algorithm cannot do without**: usually comparisons of elements, or reads and writes of array cells, or copies of elements. This is fair whenever the total number of steps is at most a fixed multiple of the count of that operation. That holds for every algorithm in this lecture.

**Where the model is wrong.** The RAM is a simplification, and you should know in which three ways:

| What the RAM says | What a real machine does | When it matters |
| --- | --- | --- |
| every memory access costs one step | a value that is already in the processor's cache is much faster to read than one in main memory | scanning an array is faster than following pointers through a linked list, although both take the same number of steps (L03 returns to this) |
| arithmetic on words costs one step | true for 64-bit values, false for very large numbers | cryptography, anything with huge integers |
| one processor | many cores | parallel algorithms are outside this course |

The size of the cache effect depends on the machine and is **not measured here**.

**In short:** the RAM gives every basic operation the price 1; the count tells you how the cost grows, and a measurement on your machine tells you the size of one step.

## 3. Counting a loop: write down every variable

**The situation.** You have a loop and you want to know how many times its body runs. The safe way is to do what the computer does: go line by line and write down the value of every variable after each line. We take the smallest loop first and n = 4.

```python
count = 0
for i in range(n):
    count += 1        # this stands for work()
```

**Do it.** `python l01_count_ops.py loop1` prints what the computer does:

| after line | i | count |
| --- | --- | --- |
| count = 0 | - | 0 |
| for i in range(4): work()  (round 1) | 0 | 1 |
| for i in range(4): work()  (round 2) | 1 | 2 |
| for i in range(4): work()  (round 3) | 2 | 3 |
| for i in range(4): work()  (round 4) | 3 | 4 |

**What happened?** The body ran once for each value of `i`, which are 0, 1, 2, 3. That is four rounds, and so the count is exactly n. If n were 8 the count would be 8; the count is a function of n, and here the function is `f(n) = n`.

**Why it matters.** This tiny table is the method for everything that follows. Whenever a loop confuses you, make a table with one row per round and one column per variable, for a small n such as 4. A pattern appears in the table before you need any formula.

## 4. Counting two nested loops: the pairs

**The situation.** Now a loop inside a loop, where the inner loop starts after the outer index:

```python
for i in range(n):
    for j in range(i + 1, n):
        work()
```

For each `i` the inner loop looks at the partners `j` that come after it. We trace n = 4. `python l01_count_ops.py pairs`:

| i | j | count after work() |
| --- | --- | --- |
| 0 | 1 | 1 |
| 0 | 2 | 2 |
| 0 | 3 | 3 |
| 1 | 2 | 4 |
| 1 | 3 | 5 |
| 2 | 3 | 6 |
| 3 | (none: range(4, 4) is empty) | 6 |

**What happened?** For `i = 0` there are three partners, for `i = 1` two, for `i = 2` one, for `i = 3` none. The count is 3 + 2 + 1 + 0 = 6.

**Why there is a formula.** The same sum for any n is (n − 1) + (n − 2) + … + 1 + 0. Write it twice, once forwards and once backwards, and add the columns:

| | first | second | … | last |
| --- | --- | --- | --- | --- |
| forwards | n − 1 | n − 2 | … | 0 |
| backwards | 0 | 1 | … | n − 1 |
| sum of the column | n − 1 | n − 1 | … | n − 1 |

There are n columns, each with the sum n − 1, so twice the count is n(n − 1), and the count is **n(n − 1)/2**. For n = 4 that is 4 · 3/2 = 6, as the table says.

**What people mix up.** The count is not "about n" and not "n²". It is n(n − 1)/2, which is half of n² minus half of n. When n doubles, the count roughly quadruples (section 9 shows this in numbers).

**Two more loops that look alike.** If the inner loop starts at `i` instead of `i + 1`, the pair (i, i) is also counted, which adds n. `python l01_count_ops.py nested` prints `36` for n = 8, against `28` for the pairs loop; the formula is n(n + 1)/2 = 36.

## 5. Counting a loop that doubles

**The situation.** An inner loop where the index doubles every round:

```python
for i in range(n):
    j = 1
    while j < n:
        work()
        j = j * 2
```

We trace n = 8. For the first two values of `i` and the last one, `python l01_count_ops.py doubling` writes down `j` before every test:

| i | j before the test j < 8 | j < 8 ? | count after work() | j after j = j * 2 |
| --- | --- | --- | --- | --- |
| 0 | 1 | yes | 1 | 2 |
| 0 | 2 | yes | 2 | 4 |
| 0 | 4 | yes | 3 | 8 |
| 0 | 8 | no: leave the loop | 3 | - |
| 1 | 1 | yes | 4 | 2 |
| 1 | 2 | yes | 5 | 4 |
| 1 | 4 | yes | 6 | 8 |
| 1 | 8 | no: leave the loop | 6 | - |
| ... |  |  | (rounds 2 to 6 behave the same) |  |
| 7 | 1 | yes | 22 | 2 |
| 7 | 2 | yes | 23 | 4 |
| 7 | 4 | yes | 24 | 8 |
| 7 | 8 | no: leave the loop | 24 | - |

**What happened?** For each `i` the inner loop sees `j` = 1, 2, 4 and stops at 8. That is 3 rounds, and 3 is the number of times you can double 1 before reaching 8, which is log₂ 8. The outer loop runs 8 times, so the total is 8 · 3 = 24. For an n that is not a power of 2 the inner loop runs ⌈log₂ n⌉ times (the logarithm rounded up), so the count is n⌈log₂ n⌉.

**The name.** log₂ n is the number of times you must double 1 to reach n, or equivalently the number of times you can halve n before you are down to 1. Logarithms appear whenever something doubles or halves.

**All three loops side by side** (this is the output of `python l01_count_ops.py` without argument, first block; each row multiplies n by 8):

| n | one loop | pairs i < j | n loops × doubling |
| --- | --- | --- | --- |
| 8 | 8 | 28 | 24 |
| 64 | 64 | 2016 | 384 |
| 512 | 512 | 130816 | 4608 |

Check one number: for n = 64 the pairs loop gives 64 · 63/2 = 2016. When n is multiplied by 8, the first count is multiplied by 8, the second by about 64 (28 → 2016 is 72 times, 2016 → 130816 is 65 times; the factor tends to 64) and the third by 16 and then by 12 (24 → 384 → 4608).

**The general method** is in the chapter [14_Mental_Models/09 — "How many times does each line run?"](../../../../14_Mental_Models/09_Complexity_Intuition.md#the-how-many-times-does-each-line-run-method): label each line with the number of times it runs, multiply the counts of nested loops, add the counts of loops one after the other, and be careful when an inner range depends on the outer variable (as in the pairs loop, where a product turns into a sum). Read that section after this lecture.

**In short:** for each loop, make a table of its variables for a small n; the number of rows is the count; then find the formula that gives that number for every n.

## 6. The same algorithm on different inputs: linear search

**The situation.** The count of a loop above depended only on n. Many algorithms do not work like that. Take **linear search**: look at the list from the left until you find the key. Here the list is `[7, 3, 9, 5, 1]`, and we count comparisons "is this element equal to the key?". `python l01_count_ops.py linear`:

| key | comparisons a[i] == key | where it stops |
| --- | --- | --- |
| 7 | 1 | index 0 |
| 3 | 2 | index 1 |
| 9 | 3 | index 2 |
| 5 | 4 | index 3 |
| 1 | 5 | index 4 |
| 4 (absent) | 5 | end of list |

**What happened?** The same list, the same n = 5, but the count is anything from 1 to 5, depending on the key. So "the cost of linear search for n = 5" is not one number. We need to say which input we mean. Three answers are standard.

| Name | Definition | Here |
| --- | --- | --- |
| **best case** | the smallest count over all inputs of size n | 1 (the key is first) |
| **worst case** | the largest count over all inputs of size n | 5 (the key is last, or absent) |
| **average case** | the expected count when the input is drawn from a stated probability distribution | 3.0, **if** the key is present and each of the five positions is equally likely |

The program prints "average over the five present keys: 3.0". The general formula is (1 + 2 + … + n)/n = (n + 1)/2, which for n = 5 is 3. The second block of `python l01_count_ops.py` (no argument) checks it on larger lists: the average over all positions is 5.5, 50.5 and 500.5 for n = 10, 100 and 1000, equal to (n + 1)/2 each time, and a missing key always costs n comparisons (10, 100, 1000).

**Why the last sentence of the table matters.** The average has no meaning without the distribution. If the key is usually absent, the average is close to n instead. "The average is small because the key is usually near the front" is a claim about a *workload*, not about linear search.

**What people mix up.** Best, worst and average are three different functions of n. Only the **worst case is a guarantee about every input**: no input of size n is slower. The best case shows what the algorithm can do; the average case predicts, but only for the distribution you wrote next to it. In this course, **unless a case is named, a bound is a worst-case bound.**

```mermaid
flowchart TD
    Alg["Algorithm A, input size n"]
    Alg --> Inputs["All inputs of size n"]
    Inputs --> Cost["Cost of A on each input (a count)"]
    Cost --> Best["Best case: the smallest count"]
    Cost --> Worst["Worst case: the largest count"]
    Cost --> Avg["Average case: expected count under a stated distribution"]
    Worst --> Bound["Guarantee: no input of size n is slower"]
    Avg --> Needs["Only meaningful together with the distribution"]
```

**How to read this diagram.** Start at the top: for one input size there are many inputs, and A has a cost on each. The three boxes in the middle are three ways to turn that set of costs into one number. The thing to notice is the last two boxes: only the worst case is a guarantee, and the average case always travels with its distribution.

## 7. Insertion sort, step by step: best and worst case

**The situation.** **Insertion sort** keeps the left part of the list sorted. For each next element (the *key*) it compares the key with the elements on its left, one by one, moves every larger element one place to the right, and puts the key into the gap. We count comparisons between two elements.

**Before.** The list `[4, 3, 1, 2]`. `python l01_count_ops.py insertion` prints every comparison. A line that says "move it right" shows the list while the larger element has been copied one step to the right and the key is still held in a variable, so one value appears twice for a moment:

| round | key | comparison | list after | comparisons so far |
| --- | --- | --- | --- | --- |
| 1 | 3 | 4 > 3: yes, move it right | [4, 4, 1, 2] | 1 |
| 1 | 3 | put the key into slot 0 | [3, 4, 1, 2] | 1 |
| 2 | 1 | 4 > 1: yes, move it right | [3, 4, 4, 2] | 2 |
| 2 | 1 | 3 > 1: yes, move it right | [3, 3, 4, 2] | 3 |
| 2 | 1 | put the key into slot 0 | [1, 3, 4, 2] | 3 |
| 3 | 2 | 4 > 2: yes, move it right | [1, 3, 4, 4] | 4 |
| 3 | 2 | 3 > 2: yes, move it right | [1, 3, 3, 4] | 5 |
| 3 | 2 | 1 > 2: no, stop | [1, 3, 3, 4] | 6 |
| 3 | 2 | put the key into slot 1 | [1, 2, 3, 4] | 6 |

**What happened?** Round 1 inserted 3 (one comparison), round 2 inserted 1 (two comparisons, it went all the way to the front, so it stopped because there was no element left to compare), round 3 inserted 2 (three comparisons: the last one, 1 > 2, said "no"). The total is 6 comparisons and 5 moves.

**Now two extreme inputs of the same size.** The program also prints:

| input | comparisons | moves |
| --- | --- | --- |
| sorted `[1, 2, 3, 4]` | 3 | 0 |
| reversed `[4, 3, 2, 1]` | 6 | 6 |
| the example `[4, 3, 1, 2]` | 6 | 5 |

**Why.** On a sorted list each key is compared once with its left neighbour, the answer is "no", and it stays: n − 1 comparisons. On a reversed list each key is compared with every element on its left, and moves past all of them: 1 + 2 + … + (n − 1) = n(n − 1)/2 comparisons, which for n = 4 is 6.

**Larger n** (the first table of the output of `python l01_count_ops.py` without argument, third block):

| n | sorted | reversed | random, average of 20 | n(n − 1)/2 | n²/4 |
| --- | --- | --- | --- | --- | --- |
| 100 | 99 | 4950 | 2569 | 4950 | 2500 |
| 400 | 399 | 79800 | 40404 | 79800 | 40000 |
| 1600 | 1599 | 1279200 | 638769 | 1279200 | 640000 |

For n = 100 the same algorithm needs 99 steps on one input and 4,950 on another. That is the difference between a linear and a quadratic algorithm, on inputs of the same size. The random column stays close to n²/4; the next section explains why.

## 8. The average case of insertion sort: counting inversions

**The situation.** What does a "typical" list cost? Say that every order of the values is equally likely. For n = 3 there are only six orders, so we can look at all of them. An **inversion** is a pair of positions where the larger value stands first. `python l01_count_ops.py perms`:

| order of 1,2,3 | inversions | insertion-sort comparisons | moves |
| --- | --- | --- | --- |
| [1, 2, 3] | 0 | 2 | 0 |
| [1, 3, 2] | 1 | 3 | 1 |
| [2, 1, 3] | 1 | 2 | 1 |
| [2, 3, 1] | 2 | 3 | 2 |
| [3, 1, 2] | 2 | 3 | 2 |
| [3, 2, 1] | 3 | 3 | 3 |

**What do you see?** Look at the columns "inversions" and "moves": they are equal in every row. Every move of insertion sort carries a larger element past a smaller one, so it removes exactly one inversion. The comparisons are the moves plus at most one extra comparison per round (the one that says "no"); for n = 3 that means at most 2 extra, and the table agrees.

**The average.** The program prints: average inversions 1.5 (formula n(n − 1)/4 = 1.5) and average comparisons 2.67 (the column sums to 16 over 6 orders). It also prints the n = 4 case: all 24 orders, average inversions 3.0 (formula 3.0), average comparisons 4.917.

**Why n(n − 1)/4 in general.** Take any two positions i < j. Of two values, one is larger. In half of all orders the larger stands first (an inversion), in the other half the smaller does. To see that the halves are equal, swap the two values in any list: this turns a list in which the pair is an inversion into an equally likely list in which it is not, and the other way round. So each of the n(n − 1)/2 pairs is an inversion with probability ½, and the expected number of inversions is n(n − 1)/2 · ½ = n(n − 1)/4. The expected comparisons are that plus at most n − 1, so for large n about n²/4. The measured column of the last table (2,569 for n = 100, 638,769 for n = 1,600) is close to n²/4, as predicted. The exact expected value is n(n − 1)/4 + (n − 1) − (Hₙ − 1), with Hₙ = 1 + 1/2 + … + 1/n: for n = 100 that is 2,569.8, and for n = 1,600 it is 641,192, a little above n²/4 = 640,000. An average of only 20 random runs varies by a few thousand at n = 1,600, so a single measurement can land on either side; this one landed below.

**What this says about "the complexity of insertion sort".** It is linear on sorted input, and quadratic on average and in the worst case. "Insertion sort is O(n)" and "insertion sort is O(n²)" are both incomplete (O is defined in section 11; read it here as "grows at most like"). A complete statement names the case.

**In short:** the count depends on the input; the worst case is a guarantee, the best case a capability, and the average case a prediction that needs its distribution.

---

🔬 **Section Challenge — Counting and cases**

**Challenge 1 (Calculation):** Count how many times `work()` runs in `for i in range(n): for j in range(i, n): work()`, and compare it with the pairs loop of section 4.

<details><summary>Answer</summary>

For `i = 0` the inner loop runs n times, for `i = 1` it runs n − 1 times, and so on down to 1 time for `i = n − 1`. The total is n + (n − 1) + … + 1 = **n(n + 1)/2**. The pairs loop starts the inner loop at `i + 1`, so it counts n(n − 1)/2; this one includes the pair (i, i), which adds n more. For n = 8 the two counts are 36 and 28, which is what `python l01_count_ops.py nested` printed. Both are quadratic with leading coefficient ½.

</details>

**Challenge 2 (Reasoning):** An algorithm P needs 5n comparisons and an algorithm Q needs n²/10 comparisons on every input. Is P faster than Q? For which n?

<details><summary>Answer</summary>

`python l01_count_ops.py crossover` prints the table:

| n | P: 5n | Q: n²/10 | faster |
| --- | --- | --- | --- |
| 10 | 50 | 10 | Q |
| 40 | 200 | 160 | Q |
| 50 | 250 | 250 | tie |
| 60 | 300 | 360 | P |
| 100 | 500 | 1000 | P |

P is faster exactly when 5n < n²/10, that is when n > 50. For n < 50, Q is faster; at n = 50 they tie at 250. The growth (linear against quadratic) decides who wins for large n, and the constants (5 against 1/10) decide where the crossover is. A statement such as "P is faster" without a range of n is incomplete.

</details>

**Challenge 3 (Reasoning):** A colleague says "linear search is O(1) on average, because on average the key is near the front". What is wrong with the statement, and what is the correct average for a key that is present and uniformly placed?

<details><summary>Answer</summary>

"Near the front" is not a distribution: an average has to be taken over a stated probability distribution of inputs. If the position of the key is uniform, the expected number of comparisons is (n + 1)/2, which grows linearly with n (section 6: 3.0 for n = 5). A key that is *usually* in the first few positions makes the average small for that workload, but then the claim belongs to the workload, not to linear search.

</details>

---

# Part 2 — Growth and Landau notation

## 9. How does the count change when n doubles?

**The situation.** You have counted three loops and one formula for each. Which of them is "bad"? You answer that by looking at what happens to the count when the input grows. We use n = 10, 20 and 40, each double the one before, and we also include a fourth count, 2ⁿ, which you will meet in recursion. `python l01_count_ops.py growth` computes each count and checks the first three against the loops themselves:

| n | one loop: n | ratio | pairs: n(n−1)/2 | ratio | doubling: n⌈log₂ n⌉ | ratio | 2 to the n | ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | 10 | - | 45 | - | 40 | - | 1024 | - |
| 20 | 20 | 2.00 | 190 | 4.22 | 100 | 2.50 | 1048576 | 1024 |
| 40 | 40 | 2.00 | 780 | 4.11 | 240 | 2.40 | 1099511627776 | 1048576 |

(A "ratio" is this row's count divided by the count one row above.)

**What do you see?**

- The first count doubles when n doubles: ratio 2.
- The second count roughly quadruples: 4.22, then 4.11, getting closer to 4.
- The third count grows a little more than double: 2.50, then 2.40, getting closer to 2.
- The fourth count is multiplied by 1,024, then by 1,048,576. It is not even the same kind of growth: doubling n *squares* the count.

**The names.** These four behaviours have names, and now you can see where each name comes from:

| Behaviour | Name | The ratio when n doubles |
| --- | --- | --- |
| count ≈ n | **linear** | 2 |
| count ≈ n² | **quadratic** | 4 |
| count ≈ n log n | **"n log n"** | slightly more than 2 |
| count ≈ 2ⁿ | **exponential** | the count is squared |

**Why this is the right question.** The quadratic count is 190/20 = 9.5 times the linear count at n = 20, and 780/40 = 19.5 times at n = 40: the gap widens by about a factor of 2 each time n doubles, and it never stops widening. The *ratio when n doubles* does not depend on constants: multiply a count by 7 and the ratio is still 4.

## 10. Dropping what does not matter

**The situation.** In section 4 the pairs loop counted n(n − 1)/2. A loop that starts the inner index at `i` counts n(n + 1)/2. Insertion sort on average counts about n²/4 plus lower terms. Three different formulas. For the question "how does the cost grow?" are they different?

**Before.** `python l01_count_ops.py ratio` divides each count by n²:

| n | n(n−1)/2 | n(n+1)/2 | n²/2 − 3n | (n(n−1)/2) / n² | (n(n+1)/2) / n² | (n²/2 − 3n) / n² |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | 45 | 55 | 20 | 0.4500 | 0.5500 | 0.2000 |
| 100 | 4950 | 5050 | 4700 | 0.4950 | 0.5050 | 0.4700 |
| 1000 | 499500 | 500500 | 497000 | 0.4995 | 0.5005 | 0.4970 |
| 1000000 | 499999500000 | 500000500000 | 4.99997e+11 | 0.5000 | 0.5000 | 0.5000 |

**What happened?** All three right-hand columns settle on ½. The part "−n", "+n" or "−3n" is a smaller and smaller share of the whole as n grows. So for large n each of the three counts is "about n²/2", and the part that decides the growth is the **leading term**.

**The idea in everyday words.** If you are asked how much a house costs, "a few hundred thousand" is the useful answer, and the 37 euros for the doorbell does not matter.

**The name.** **Landau notation** (also *asymptotic notation*) states exactly this: it compares the growth of functions of n that are not negative from some n on, and it ignores constant factors and lower-order terms. It comes in five flavours, one per relation between two functions. The next sections build them one at a time, always in the same order: first the idea, then the definition read aloud in words, then a worked proof.

## 11. O: "grows at most as fast as"

**The situation.** You have a count f(n) = n²/2 − 3n and you want to say "it is not worse than quadratic". How can that be made precise, so that it is a claim that can be wrong?

**The definition.** f = O(g) means:

> There is a constant c > 0 and a threshold n₀ such that f(n) ≤ c · g(n) for every n ≥ n₀.

**Read aloud, word by word.**

| Written | In words |
| --- | --- |
| there is a constant c > 0 | you may choose one fixed positive number, as large as you like, in advance |
| a threshold n₀ | and a starting point, as late as you like |
| f(n) ≤ c · g(n) | such that from the starting point on, f is below c copies of g |
| for every n ≥ n₀ | **every** n from there on, not just most of them |

The important words are "there is": **to prove f = O(g) you produce c and n₀ and check the inequality; to disprove it you show that no c and n₀ work.**

**Worked example.** Claim: n²/2 − 3n = O(n²). Choose c = ½ and n₀ = 0. For n ≥ 0 the term 3n is not negative, so n²/2 − 3n ≤ n²/2 = ½ · n². Done: the inequality holds for every n ≥ 0.

A second example, with different constants. Claim: 3n² + 5n + 2 = O(n²). Take c = 10 and n₀ = 1. `python l01_count_ops.py poly` checks some values:

| n | 3n² + 5n + 2 | 10 n² | 3n² + 5n + 2 ≤ 10 n² ? |
| --- | --- | --- | --- |
| 0 | 2 | 0 | no |
| 1 | 10 | 10 | yes |
| 2 | 24 | 40 | yes |
| 5 | 102 | 250 | yes |
| 10 | 352 | 1000 | yes |
| 100 | 30502 | 100000 | yes |

The row n = 0 says "no", and this is exactly why n₀ exists: the claim is only about n ≥ n₀ = 1. Why does it hold for every n ≥ 1, not only for the six rows? Because for n ≥ 1 we have 5n ≤ 5n² and 2 ≤ 2n², so 3n² + 5n + 2 ≤ 3n² + 5n² + 2n² = 10n². The chapter [03_Algorithms/A2 — Proving Big-O From the Definition](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#proving-big-o-from-the-definition) works the same example in another style; read it now.

**What people mix up.** "f = O(g)" is not a statement about a particular n. It says nothing about f(10). The constant c may be 1,000, and n₀ may be a million: the claim is still true. That is why O alone never tells you which of two algorithms to run on your data.

## 12. Ω and Θ: "at least" and "the same growth as"

**The situation.** O only gives a ceiling. "n²/2 − 3n = O(n³)" is also true, and tells you nothing. You need the floor as well.

**Definitions.**

- f = Ω(g) ("at least as fast as"): there are c > 0 and n₀ such that f(n) ≥ c · g(n) for every n ≥ n₀. It is O with the inequality turned round.
- f = Θ(g) ("the same growth"): f = O(g) **and** f = Ω(g). Equivalently, there are c₁, c₂ > 0 and n₀ with c₁ · g(n) ≤ f(n) ≤ c₂ · g(n) for every n ≥ n₀. In words: from n₀ on, f is squeezed between two copies of g.

**Worked example: n²/2 − 3n = Θ(n²).** The upper bound is section 11. For the lower bound we need a c with n²/2 − 3n ≥ c · n² from some point on. Try c = ¼. Then the claim n²/2 − 3n ≥ n²/4 is the same as n²/4 ≥ 3n, which is the same as n ≥ 12 (divide by n > 0 and multiply by 4). So **c = ¼ and n₀ = 12** work.

Check it with numbers (`python l01_count_ops.py claim1`):

| n | n²/2 − 3n | n²/4 | n²/2 − 3n ≥ n²/4 ? |
| --- | --- | --- | --- |
| 0 | 0 | 0 | yes |
| 1 | -2.5 | 0.25 | no |
| 2 | -4 | 1 | no |
| 3 | -4.5 | 2.25 | no |
| 4 | -4 | 4 | no |
| 5 | -2.5 | 6.25 | no |
| 6 | 0 | 9 | no |
| 7 | 3.5 | 12.25 | no |
| 8 | 8 | 16 | no |
| 9 | 13.5 | 20.25 | no |
| 10 | 20 | 25 | no |
| 11 | 27.5 | 30.25 | no |
| 12 | 36 | 36 | yes |
| 13 | 45.5 | 42.25 | yes |
| 14 | 56 | 49 | yes |
| 15 | 67.5 | 56.25 | yes |
| 16 | 80 | 64 | yes |

**What happened?** The last "no" is at n = 11 and the first "yes" of the unbroken run is at n = 12, where the two sides are equal (36 = 36). So the threshold n₀ = 12 is real: for n = 1 to 11 the inequality fails, and the expression is even negative for n = 1 to 5 (at n = 5: 12.5 − 15 = −2.5). The notation says nothing about small n, which is why the definitions only speak about n ≥ n₀. Both bounds hold, hence n²/2 − 3n = Θ(n²).

**In short:** O is a ceiling, Ω is a floor, Θ is both at once; each is proved by naming constants and a threshold.

## 13. "Not O": proving that no constants exist, and o and ω

**The situation.** How do you show that n² is **not** O(n)? You cannot try all constants. You do what a lawyer does: assume the opposite and let the other side choose c and n₀, then pick an n that defeats them.

**Do it.** Suppose n² ≤ c · n for every n ≥ n₀. The opponent picks c. `python l01_count_ops.py noto` shows what happens for three choices:

| c | n² ≤ c·n holds up to n = | first n where it fails | check |
| --- | --- | --- | --- |
| 10 | 10 | 11 | 11² = 121 > 10 × 11 = 110 |
| 100 | 100 | 101 | 101² = 10201 > 100 × 101 = 10100 |
| 1000 | 1000 | 1001 | 1001² = 1002001 > 1000 × 1001 = 1001000 |

**What happened?** For each c the inequality dies at n = c + 1. Dividing n² ≤ c · n by n > 0 gives n ≤ c, which is false as soon as n > c. So whichever c the opponent chooses, the integer n = max(n₀, ⌈c⌉ + 1) is at least n₀ and larger than c. That is a contradiction, and so **n² is not O(n)**. This is the template for every "is not O" proof.

**The strict versions.**

- f = o(g) ("grows strictly slower"): for **every** c > 0 there is an n₀ with f(n) ≤ c · g(n) for all n ≥ n₀. Where O says "some c", o says "every c, however small".
- f = ω(g) ("grows strictly faster"): g = o(f).

**A practical test.** If the ratio f(n)/g(n) has a limit when n grows, the limit settles the question:

| The limit of f(n)/g(n) | What it means |
| --- | --- |
| 0 | f = o(g): f is O(g) but not Ω(g) |
| a finite number greater than 0 | f = Θ(g) |
| infinity | f = ω(g) |

The table of section 10 is this test applied by hand: the ratio to n² tends to ½, so all three counts are Θ(n²). A ratio table is evidence; the proofs above give certainty.

## 14. Logarithms and exponents: what can be dropped

**The situation.** You have seen log₂ n in the doubling loop. A friend uses log₁₀ n. Are these different growth classes?

**Do it.** `python l01_count_ops.py bases`:

| n | log₂ n | log₁₀ n | log₂ n / log₁₀ n |
| --- | --- | --- | --- |
| 10 | 3.322 | 1.000 | 3.322 |
| 1000 | 9.966 | 3.000 | 3.322 |
| 1000000 | 19.932 | 6.000 | 3.322 |

**What happened?** The ratio is the same constant, 3.322, for every n. That is the rule log₂ n = log₂(10) · log₁₀ n. So log₂ n = Θ(log₁₀ n) with c₁ = c₂ = log₂ 10 ≈ 3.32, and we write O(log n) **without a base**.

**The exponent is different.** Look at the second table of the same command:

| n | 2^(n+1) / 2^n | 4^n / 2^n |
| --- | --- | --- |
| 5 | 2 | 32 |
| 10 | 2 | 1024 |
| 20 | 2 | 1048576 |
| 30 | 2 | 1073741824 |

The left column is constant: 2^(n+1) = 2 · 2ⁿ, so 2^(n+1) = Θ(2ⁿ). The right column explodes: 4ⁿ/2ⁿ = 2ⁿ, which is not bounded by any constant. So 4ⁿ is **not** O(2ⁿ): if 4ⁿ ≤ c · 2ⁿ then 2ⁿ ≤ c for all large n, which is false.

**In short:** a constant factor in front can be dropped, and the base of a logarithm is such a factor. A constant *factor* in the exponent (2²ⁿ = 4ⁿ) or a different *base of a power* changes the growth class. A constant *added* to the exponent does not: 2ⁿ⁺¹ = 2 · 2ⁿ = Θ(2ⁿ), as the table above shows.

## 15. Sums, products and polynomials

**The situation.** Your algorithm does an O(n) part and then an O(n²) part. Another does an O(log n) body inside a loop of n rounds. You want the total without re-deriving constants each time.

**Sum rule.** If f₁ = O(g₁) and f₂ = O(g₂), then f₁ + f₂ = O(max(g₁, g₂)). *Proof, one step per line.*

1. From the first hypothesis take c₁ and n₁, from the second c₂ and n₂.
2. For n ≥ max(n₁, n₂) both inequalities hold at once: f₁(n) ≤ c₁ g₁(n) and f₂(n) ≤ c₂ g₂(n).
3. Each of g₁(n) and g₂(n) is at most max(g₁(n), g₂(n)).
4. So f₁(n) + f₂(n) ≤ (c₁ + c₂) · max(g₁(n), g₂(n)).
5. That is the definition with c = c₁ + c₂ and n₀ = max(n₁, n₂). ∎

This is why "do the O(n) part, then the O(n²) part" costs O(n²).

**Product rule.** In the same way f₁ · f₂ = O(g₁ · g₂), with constant c₁ · c₂. This is why a loop of n rounds around a body of O(log n) is O(n log n).

**Polynomials.** A polynomial p(n) = a_k nᵏ + … + a₀ with a_k > 0 is Θ(nᵏ). The upper bound: for n ≥ 1, p(n) ≤ (|a_k| + … + |a₀|) · nᵏ, because every nʲ with j ≤ k is at most nᵏ (the same trick as in the example 3n² + 5n + 2 ≤ 10n²). The lower bound: the terms of lower degree are o(nᵏ), so from some point on their sum is at most (a_k/2) · nᵏ, and p(n) ≥ (a_k/2) · nᵏ. How late "some point" is depends on the coefficients; section 12 found it by hand for one case (n₀ = 12).

**What people mix up.** The sum rule is for a *fixed number* of parts. "n parts of size O(n) each" is not O(n); it is a product, O(n²).

## 16. The ladder of growth classes, and what O does not say

**The situation.** A million sorted numbers, and you look for one. How many of them do you have to look at? The best-known O(log n) algorithm is **binary search**: look at the middle element and throw away the half in which the key cannot be.

**Do it.** **Predict:** 15 sorted numbers, and the key is the last one. How many elements do you have to look at?

The sorted list is 0, 1, …, 14 (n = 15), the key is 14. `python l01_count_ops.py binary`:

| round | lo | hi | mid | a[mid] | decision for key 14 (in the list) |
| --- | --- | --- | --- | --- | --- |
| 1 | 0 | 14 | 7 | 7 | 7 < 14: look right, lo = 8 |
| 2 | 8 | 14 | 11 | 11 | 11 < 14: look right, lo = 12 |
| 3 | 12 | 14 | 13 | 13 | 13 < 14: look right, lo = 14 |
| 4 | 14 | 14 | 14 | 14 | found |

**What happened?** Before round 1, 15 positions could hold the key. Each round looks at the middle position and keeps one half: 7 positions after round 1, 3 after round 2, 1 after round 3, and round 4 checks the last one. In general after r rounds at most n/2ʳ positions remain, and the search stops when none remain, after at most ⌊log₂ n⌋ + 1 rounds. The program checks this for the worst keys at four sizes:

| n | worst number of rounds | ⌊log₂ n⌋ + 1 |
| --- | --- | --- |
| 15 | 4 | 4 |
| 1023 | 10 | 10 |
| 65535 | 16 | 16 |
| 1048575 | 20 | 20 |

In a million sorted elements you look at 20 of them at most.

**The ladder.** The common growth classes, from slow to fast, are 1, log n, √n, n, n log n, n², n³, 2ⁿ, n!. Each is strictly inside the next, in the sense of o.

```mermaid
flowchart LR
    C["1"] --> L["log n"] --> S["sqrt n"] --> N["n"] --> NL["n log n"] --> Q["n squared"] --> Cu["n cubed"] --> E["2 to the n"] --> F["n factorial"]
```

**How to read this diagram.** Read left to right: each box grows strictly slower than the box on its right (the ratio of left to right tends to 0). The thing to notice is how fast the boxes further right escape. At n = 10⁶ an n² algorithm needs 10¹² steps, about 17 minutes at 10⁹ steps per second; n³ already needs 10¹⁸ steps, about 32 years; and 2ⁿ is out of reach long before, at n = 60. At 10⁹ steps per second, 2⁶⁰ steps take about 36.5 years, and a machine that is 1,000 times faster only gets you 10 further, to n = 70. The chapter's [hierarchy section](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#the-hierarchy-you-must-know) proves log n = o(√n) with L'Hôpital's rule.

**O and "worst case" are two different ideas.** "Worst case" chooses *which function* you analyse (the maximum over inputs). O is a *bound on a function*. So you may say all of: insertion sort's worst-case time is Θ(n²); its best-case time is Θ(n); its time is Ω(n) in every case. All true, all different. "At least O(n²)" is meaningless, because O is an upper bound; use Ω for a lower bound. Write "T(n) = O(n²)" only as shorthand for "T(n) is in the set of functions that are O(n²)": the equals sign is not symmetric.

**Where constants still matter.** An algorithm with 1000n operations beats one with n²/1000 only beyond n = 10⁶ ([the chapter's constant-factor example](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#why-the-constant-factor-matters-and-when-it-doesnt) works this out). Challenge 2 was the same effect with smaller numbers. Landau notation answers "how does it scale?", never "which is faster for my n?".

---

🔬 **Section Challenge — Landau notation**

**Challenge 4 (Proof):** Prove or disprove: (a) n log₂ n = O(n²); (b) n² = O(n log₂ n).

<details><summary>Answer</summary>

(a) **True.** For n ≥ 1, log₂ n ≤ n (induction: 0 ≤ 1 at n = 1, and from n to n + 1 the left side grows by log₂(1 + 1/n) ≤ 1, the right side by exactly 1), so n log₂ n ≤ n · n = n², and c = 1, n₀ = 1 work. (b) **False.** Suppose n² ≤ c · n log₂ n for all n ≥ n₀. Dividing by n gives n ≤ c · log₂ n. Since log₂ n ≤ √n for all n ≥ 16 (at n = 16: 4 ≤ 4, and from there on √n has the larger derivative, 1/(2√n) against 1/(n ln 2)), we get n ≤ c√n, that is √n ≤ c, for every n ≥ max(16, n₀). But this fails as soon as n > c². So n log n = o(n²): they are different classes.

</details>

**Challenge 5 (Debug):** A student writes: "My algorithm takes O(n²) time in the worst case, so for n = 10 it takes about 100 steps." List two things wrong with this sentence.

<details><summary>Answer</summary>

First, O is only an **upper bound** with unspecified constants, so it predicts nothing about a particular n: the algorithm may take 3 steps or 3,000 for n = 10 and still be O(n²) (section 11: "not a statement about a particular n"). Second, the sentence uses O where it needs Θ: an algorithm that takes n steps is also O(n²), so the statement does not even say the algorithm is quadratic. To claim "about n² steps" you need a Θ bound with the constants named (for example "between n²/4 and n² steps"), and to predict a particular n you count, as in sections 3 to 5.

</details>

---

# Part 3 — Recursion and recurrences

## 17. A recursive algorithm gives an equation

**The situation.** **Merge sort** sorts a list by splitting it in two halves, sorting each half by calling itself, and then **merging** the two sorted halves: walk along both, always taking the smaller front element. We want the cost T(n) for a list of n elements. A loop gave us a sum. What does a recursive call give us?

**Before.** Let us write down what happens for n = 8:

| Step | Who does it | Work, counted as steps |
| --- | --- | --- |
| 1 | sort the left half (4 elements) | T(4) |
| 2 | sort the right half (4 elements) | T(4) |
| 3 | merge the two halves into one list of 8 | one pass over 8 elements, which we count as 8 (it needs at most 7 comparisons; we round up so that the numbers are simple) |

So T(8) = 2 · T(4) + 8. The same sentence for any n is

```text
T(n) = 2 T(n/2) + n        for n > 1      (two half-size problems + one pass to merge)
T(1) = 1                                  (one element: nothing to do but look at it)
```

**The name.** An equation in which the unknown function T appears on both sides is a **recurrence**. Many divide-and-conquer algorithms, merge sort among them, have the shape **a** subproblems of size **n/b** each, plus **f(n)** work to split and to combine. Here a = 2, b = 2, f(n) = n.

**What people mix up.** The recurrence is only as correct as your accounting. It must include *all* the work, including work that is easy to forget: copying into a temporary array, building the sublists.

**Why we want a closed form.** "T(n) = 2T(n/2) + n" does not tell you whether the algorithm is usable for n = 10⁶. We want a formula in n alone. There are three standard ways to get it, and we use all three because each catches what the others miss: unrolling (section 18), the recursion tree (section 19) and substitution (section 20).

## 18. Method 1, unrolling: compute the first values, then see the pattern

**The situation.** Two simpler recurrences, where the problem shrinks by *one* instead of by half.

- T(n) = T(n − 1) + n, with T(0) = 0. (Insertion sort's worst case has almost this shape: sort the first n − 1 elements, then insert the last one with up to n − 1 comparisons. That gives T(n) = T(n − 1) + (n − 1) = n(n − 1)/2; the version with + n gives n(n + 1)/2, the same order.)
- T(n) = 2T(n − 1) + 1, with T(0) = 0. (The Tower of Hanoi: move n − 1 discs away, move the big one, move n − 1 discs back on it.)

**Do it.** Start at T(0) and compute upward. `python l01_recurrences.py unroll`:

| n | T(n) = T(n−1) + n | how it was computed | T(n) = 2T(n−1) + 1 | how it was computed | 2ⁿ − 1 |
| --- | --- | --- | --- | --- | --- |
| 0 | 0 | given | 0 | given | 0 |
| 1 | 1 | 0 + 1 | 1 | 2 × 0 + 1 | 1 |
| 2 | 3 | 1 + 2 | 3 | 2 × 1 + 1 | 3 |
| 3 | 6 | 3 + 3 | 7 | 2 × 3 + 1 | 7 |
| 4 | 10 | 6 + 4 | 15 | 2 × 7 + 1 | 15 |
| 5 | 15 | 10 + 5 | 31 | 2 × 15 + 1 | 31 |
| 6 | 21 | 15 + 6 | 63 | 2 × 31 + 1 | 63 |
| 7 | 28 | 21 + 7 | 127 | 2 × 63 + 1 | 127 |

**What do you see?** In the right-hand half, T(n) equals 2ⁿ − 1 in every row. In the left-hand half, T(1) = 1, T(2) = 1 + 2, T(3) = 1 + 2 + 3: each value is the sum of the numbers 1 to n.

**The same thing with letters.** Substitute the recurrence into itself:

T(n) = n + T(n − 1) = n + (n − 1) + T(n − 2) = … = n + (n − 1) + … + 1 = n(n + 1)/2 = Θ(n²).

The program prints n(n + 1)/2 for n = 0 to 7 as a second table: 0, 1, 3, 6, 10, 15, 21, 28, the same numbers as the first column. For the Hanoi recurrence: 1 + 2 + 4 + … + 2ⁿ⁻¹ = 2ⁿ − 1, and that is the right column.

**Why one is quadratic and the other exponential.** In both the problem shrinks by one. But in the first there is *one* subproblem, so you add up n numbers. In the second there are *two*, so the work doubles at every step. Shrinking by a **factor** (halving) is what makes divide and conquer fast, as the next method shows.

## 19. Method 2, the recursion tree: draw the calls and add up each level

**The situation.** For T(n) = 2T(n/2) + n there is no "minus one" to unroll. Instead we draw one box per recursive call and write in it the work that call does *itself*, not counting its own calls.

**Before.** n = 8. The top call has size 8 and does the merge of 8. It makes two calls of size 4, each does a merge of 4. Each of those makes two calls of size 2, and so on, down to calls of size 1.

```mermaid
flowchart TD
    R["size 8, work 8"]
    R --> A["size 4, work 4"]
    R --> B["size 4, work 4"]
    A --> A1["size 2, work 2"]
    A --> A2["size 2, work 2"]
    B --> B1["size 2, work 2"]
    B --> B2["size 2, work 2"]
    A1 --> L1["size 1, work 1"]
    A1 --> L2["size 1, work 1"]
    A2 --> L3["size 1, work 1"]
    A2 --> L4["size 1, work 1"]
    B1 --> L5["size 1, work 1"]
    B1 --> L6["size 1, work 1"]
    B2 --> L7["size 1, work 1"]
    B2 --> L8["size 1, work 1"]
```

**How to read this diagram.** Each box is one recursive call, labelled with the size of its subproblem and the work it does itself. Read one level at a time: the top box has work 8; the two boxes below have 4 each, together 8; the four boxes below have 2 each, together 8; the eight leaves have 1 each, together 8. The thing to notice is that every level adds up to the same number, n = 8.

**Add the levels.** `python l01_recurrences.py tree8` prints the table, first for n = 8 and then for n = 16:

n = 8:

| level | subproblems | size of each | work of each | work of the level | level / previous level |
| --- | --- | --- | --- | --- | --- |
| 0 | 1 | 8 | 8 | 8 | - |
| 1 | 2 | 4 | 4 | 8 | 1.000 |
| 2 | 4 | 2 | 2 | 8 | 1.000 |
| 3 | 8 | 1 | 1 | 8 | 1.000 |

total = 32

n = 16:

| level | subproblems | size of each | work of each | work of the level | level / previous level |
| --- | --- | --- | --- | --- | --- |
| 0 | 1 | 16 | 16 | 16 | - |
| 1 | 2 | 8 | 8 | 16 | 1.000 |
| 2 | 4 | 4 | 4 | 16 | 1.000 |
| 3 | 8 | 2 | 2 | 16 | 1.000 |
| 4 | 16 | 1 | 1 | 16 | 1.000 |

total = 80

**What happened?** Halving the size doubles the number of calls, so the work per level stays n. There are log₂ n + 1 levels (4 for n = 8, 5 for n = 16), so the total is n(log₂ n + 1) = n log₂ n + n. Check: 16 · 4 + 16 = 80 and 8 · 3 + 8 = 32, as in the tables. The answer is read off the picture before any algebra, and that is the strength of this method.

## 20. Method 3, substitution: prove the guess by induction

**The situation.** The tree gave us a guess: T(n) = n log₂ n + n for n a power of 2. A guess based on a picture is not a proof. Induction turns it into one.

**Evidence first.** `python l01_recurrences.py induct` computes T(n) from the recurrence and compares it with the guess:

| n | T(n) computed from the recurrence | n log₂ n + n | equal? |
| --- | --- | --- | --- |
| 1 | 1 | 1 | yes |
| 2 | 4 | 4 | yes |
| 4 | 12 | 12 | yes |
| 8 | 32 | 32 | yes |
| 16 | 80 | 80 | yes |
| 32 | 192 | 192 | yes |
| 64 | 448 | 448 | yes |
| 128 | 1024 | 1024 | yes |
| 256 | 2304 | 2304 | yes |

**The proof, line by line.** Claim: for n a power of 2, T(n) = n log₂ n + n.

1. *Base case n = 1.* T(1) = 1, and 1 · log₂ 1 + 1 = 1 · 0 + 1 = 1. ✓
2. *Induction hypothesis.* Assume the claim for n/2: T(n/2) = (n/2) log₂(n/2) + n/2.
3. Use the recurrence: T(n) = 2T(n/2) + n.
4. Insert the hypothesis: T(n) = 2 · [(n/2) log₂(n/2) + n/2] + n.
5. Multiply out the 2: T(n) = n log₂(n/2) + n + n.
6. Use log₂(n/2) = log₂ n − 1: T(n) = n(log₂ n − 1) + n + n = n log₂ n − n + 2n = n log₂ n + n. ✓ ∎

The hypothesis was used in exactly one place (line 4), and the guess was exact, so the induction closes without any slack.

**A warning for inequality guesses.** If you guess T(n) ≤ c · n log₂ n, the base case n = 1 gives c · 1 · 0 = 0, which is less than T(1) = 1, so the induction must start at n₀ = 2 with a constant large enough for the base cases. The chapter [A2 — Method 1: the substitution method](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#method-1-the-substitution-method-guess-and-verify) works this guess as an inequality with c = 2 and n₀ = 2.

**In short:** unrolling finds a pattern, the tree shows where the work is, induction proves the answer.

## 21. The master theorem, derived from the tree

**The situation.** You solved three recurrences one by one. Most divide-and-conquer recurrences have the form **T(n) = a · T(n/b) + c · nᵈ** with constants a ≥ 1, b > 1, d ≥ 0. One computation solves them all, and it is the recursion tree with letters in it. First we draw three trees with real numbers and see what they have in common.

**Three trees for n = 16.** `python l01_recurrences.py levels`:

T(n) = 2T(n/2) + n  (a = 2, bᵈ = 2):

| level | subproblems | size of each | work of each | work of the level | level / previous level |
| --- | --- | --- | --- | --- | --- |
| 0 | 1 | 16 | 16 | 16 | - |
| 1 | 2 | 8 | 8 | 16 | 1.000 |
| 2 | 4 | 4 | 4 | 16 | 1.000 |
| 3 | 8 | 2 | 2 | 16 | 1.000 |
| 4 | 16 | 1 | 1 | 16 | 1.000 |

total = 80

T(n) = 3T(n/2) + n  (a = 3, bᵈ = 2):

| level | subproblems | size of each | work of each | work of the level | level / previous level |
| --- | --- | --- | --- | --- | --- |
| 0 | 1 | 16 | 16 | 16 | - |
| 1 | 3 | 8 | 8 | 24 | 1.500 |
| 2 | 9 | 4 | 4 | 36 | 1.500 |
| 3 | 27 | 2 | 2 | 54 | 1.500 |
| 4 | 81 | 1 | 1 | 81 | 1.500 |

total = 211

T(n) = 2T(n/2) + n²  (a = 2, bᵈ = 4):

| level | subproblems | size of each | work of each | work of the level | level / previous level |
| --- | --- | --- | --- | --- | --- |
| 0 | 1 | 16 | 256 | 256 | - |
| 1 | 2 | 8 | 64 | 128 | 0.500 |
| 2 | 4 | 4 | 16 | 64 | 0.500 |
| 3 | 8 | 2 | 4 | 32 | 0.500 |
| 4 | 16 | 1 | 1 | 16 | 0.500 |

total = 496

**What do you see?** In every tree the work per level is multiplied by the same number from one level to the next: 1 in the first, 1.5 in the second, 0.5 in the third. A sequence where each term is the previous one times a fixed number r is a **geometric sequence**, and r is here the ratio a / bᵈ: 2/2, 3/2 and 2/4.

**Where the ratio comes from.** On level i there are aⁱ calls, each of size n/bⁱ, each doing c · (n/bⁱ)ᵈ work. The level's total is aⁱ · c · nᵈ / bᵈⁱ = c · nᵈ · (a/bᵈ)ⁱ. So with **r = a / bᵈ** the level totals are c·nᵈ, c·nᵈ·r, c·nᵈ·r², …. The tree has k = log_b n levels above the leaves, and the **leaves** are aᵏ = a^(log_b n) = **n^(log_b a)** calls with constant work each. (Check with the second tree: 3⁴ = 81 leaves, and 16^(log₂ 3) = 3⁴ = 81.)

The total is therefore

```text
T(n) = c·nᵈ · (1 + r + r² + ... + r^(k-1))  +  Θ(n^(log_b a))
```

**Three cases**, because the sum behaves differently depending on r:

| r = a/bᵈ | The level totals… | The sum 1 + r + … + r^(k−1) is | T(n) | Who dominates | Seen above |
| --- | --- | --- | --- | --- | --- |
| r < 1 (a < bᵈ) | shrink geometrically | at most 1/(1 − r), a constant | **Θ(nᵈ)** | the root | third tree: top level 256 of total 496 |
| r = 1 (a = bᵈ) | are all equal | exactly k = log_b n | **Θ(nᵈ log n)** | every level equally | first tree: five levels of 16 |
| r > 1 (a > bᵈ) | grow geometrically | (rᵏ − 1)/(r − 1) = Θ(rᵏ) | **Θ(n^(log_b a))** | the leaves | second tree: last level 81 of total 211 |

**One more line for the last row.** For r > 1: c·nᵈ · rᵏ = c·nᵈ · aᵏ / b^(dk) = c·nᵈ · aᵏ / nᵈ = c · aᵏ = c · n^(log_b a), using bᵏ = n, so b^(dk) = nᵈ. The upper levels and the leaves are then of the same order. In the first row the leaves cost n^(log_b a), which is o(nᵈ) because a < bᵈ means log_b a < d, so the leaves do not change the answer.

**The name.** This is the **master theorem** for f(n) = c · nᵈ: **compare a with bᵈ**. It is proved here for n a power of b; the same results hold for other n when the subproblem sizes are ⌊n/b⌋ and ⌈n/b⌉. The general statement with any f(n) (three cases and a regularity condition) is in the chapter [A2 — The Master Theorem: complete with all cases](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#3-the-master-theorem--complete-with-all-cases), which also lists where the theorem does *not* apply. The chapter on divide and conquer has a short [recursion-tree derivation of the merge sort case](../../../../03_Algorithms/02c_Divide_And_Conquer.md#complexity-from-first-principles-recursion-tree-for-tn--2tn2--n) as a second view.

**Check the theorem against exact values.** `python l01_recurrences.py` (no argument) evaluates each recurrence exactly with T(1) = 1 and prints T(n)/g(n), where g is the Θ the theorem predicts. A ratio that settles on a constant is evidence for Θ(g):

| recurrence | master theorem says | n = 2⁴ | n = 2⁸ | n = 2¹² | n = 2¹⁶ |
| --- | --- | --- | --- | --- | --- |
| T(n) = 2T(n/2) + n | all levels equal: n log n | 1.250 | 1.125 | 1.083 | 1.062 |
| T(n) = 2T(n/2) + 1 | leaves dominate: n | 1.938 | 1.996 | 2.000 | 2.000 |
| T(n) = 4T(n/2) + n | leaves dominate: n² | 1.938 | 1.996 | 2.000 | 2.000 |
| T(n) = 3T(n/2) + n | leaves dominate: n^1.585 | 2.605 | 2.922 | 2.985 | 2.997 |
| T(n) = 2T(n/2) + n² | root dominates: n² | 1.938 | 1.996 | 2.000 | 2.000 |
| T(n) = T(n/2) + 1 | all levels equal: log n | 1.250 | 1.125 | 1.083 | 1.062 |

**Work three rows with the case table.**

- T(n) = 4T(n/2) + n: a = 4 and bᵈ = 2¹ = 2, so r = 2 > 1 and the leaves dominate: Θ(n^(log₂ 4)) = Θ(n²). The ratio 2.000 agrees.
- T(n) = 3T(n/2) + n: r = 3/2 > 1, the leaves dominate, and the exponent is log₂ 3 ≈ 1.585.
- T(n) = 2T(n/2) + n²: a = 2 < bᵈ = 4, so r = ½ < 1 and the root dominates: Θ(n²).

**What people mix up.** The rows T(n) = 4T(n/2) + n and T(n) = 2T(n/2) + n² give the same ratio 2.000 for different reasons: the first from many cheap leaves, the second from one expensive root (compare the third tree above with the second). So identify the case before quoting the result. Merge sort's ratio to n log₂ n is 1.06 at 65,536 and still falling, because the exact value is n log₂ n + n and the extra n becomes negligible.

## 22. Saving one call, and the recurrences the theorem does not cover

**Saving one recursive call.** Suppose a multiplication-like algorithm splits a problem into 4 half-size problems and combines in linear time: T(n) = 4T(n/2) + n = Θ(n²). If an algebraic trick reduces the 4 calls to 3 (this is what Karatsuba's integer multiplication does) the recurrence becomes T(n) = 3T(n/2) + n = Θ(n^1.585). `python l01_recurrences.py saving`:

| n | T4(n) = 4T(n/2) + n | T3(n) = 3T(n/2) + n | T4 / T3 |
| --- | --- | --- | --- |
| 16 | 496 | 211 | 2.4 |
| 256 | 130816 | 19171 | 6.8 |
| 4096 | 33550336 | 1586131 | 21.2 |
| 65536 | 8589869056 | 129009091 | 66.6 |

Removing one of four subproblems makes the algorithm 67 times cheaper at n = 65,536, and the gap keeps growing, because it is a difference in the **exponent**. This is why a and b, the number of calls and the shrink factor, are the quantities to improve first.

**Subtractive recurrences.** The master theorem needs the subproblems to be a constant *fraction* of n. T(n) = T(n − 1) + n and T(n) = 2T(n − 1) + 1 (section 18) must be unrolled.

**A combine cost that is not a power of n.** Take T(n) = 2T(n/2) + n log₂ n. Draw the tree for n = 16: level i has 2ⁱ calls of size n/2ⁱ, each doing (n/2ⁱ) · log₂(n/2ⁱ) work. `python l01_recurrences.py nlogn`:

| level | nodes | size | work of the level |
| --- | --- | --- | --- |
| 0 | 1 | 16 | 64 |
| 1 | 2 | 8 | 48 |
| 2 | 4 | 4 | 32 |
| 3 | 8 | 2 | 16 |
| 4 | 16 | 1 | 16 |

total = 176 and T(16) = 176. In general the level totals are n·k, n·(k − 1), …, n·1 for k = log₂ n, so the sum is n · (k + (k − 1) + … + 1) ≈ n k²/2, which is **Θ(n log² n)**. (The bottom row is 16, not 0, because a leaf costs 1 and not log₂ 1 = 0.) The script confirms the constant: T(n)/(n log₂² n) is 0.688, 0.578, 0.549, 0.535, 0.527 for n = 2⁴, 2⁸, 2¹², 2¹⁶, 2²⁰, settling near ½ (it is the block before the last one in the output of `python l01_recurrences.py`).

```mermaid
flowchart TD
    Start["Recurrence T(n) = a T(n/b) + f(n)"]
    Start --> Q1{"Is the size reduced by a constant factor b > 1?"}
    Q1 -->|"no, by a constant amount"| Unroll["Unroll: T(n-1) + n gives n squared; 2T(n-1) + 1 gives 2 to the n"]
    Q1 -->|"yes"| Q2{"Is f(n) = c n to the d?"}
    Q2 -->|"no"| Tree["Draw the tree, sum the level totals"]
    Q2 -->|"yes"| Cmp["Compare a with b to the d"]
    Cmp -->|"a less than b^d"| Root["Theta of n to the d (root dominates)"]
    Cmp -->|"a equals b^d"| Equal["Theta of n to the d times log n (all levels equal)"]
    Cmp -->|"a greater than b^d"| Leaves["Theta of n to the log base b of a (leaves dominate)"]
```

**How to read this diagram.** Start at the top with the recurrence and follow the questions. The first question separates divide and conquer (shrink by a factor) from subtractive recurrences, which must be unrolled. The second checks that the combine cost is a power of n; if not, draw the recursion tree and add up its levels. The last question is the master theorem itself. The thing to notice is that the master theorem is only a shortcut for adding up the levels of a tree, not a different idea.

---

🔬 **Section Challenge — Recurrences**

**Challenge 6 (Calculation):** Solve T(n) = 7T(n/2) + n² with the master theorem, and compare the result with 4T(n/2) + n² at n = 1,024.

<details><summary>Answer</summary>

For 7T(n/2) + n²: a = 7, b = 2, d = 2, so bᵈ = 4 and a = 7 > 4: the leaves dominate and **T(n) = Θ(n^(log₂ 7)) = Θ(n^2.807)**. (This is the recurrence of Strassen's matrix multiplication, where seven half-size products replace the obvious eight.) For 4T(n/2) + n²: a = 4 = bᵈ, so every level does equal work and T(n) = Θ(n² log n). `python l01_recurrences.py compare7` evaluates both exactly with T(1) = 1:

| n | T7 = 7T(n/2) + n² | T4 = 4T(n/2) + n² | T7 / T4 |
| --- | --- | --- | --- |
| 16 | 5261 | 1280 | 4.1 |
| 256 | 13363821 | 589824 | 22.7 |
| 1024 | 657710813 | 11534336 | 57.0 |

Seven calls are better only if they replace *eight* (Strassen's situation, Θ(n³) down to Θ(n^2.807)); next to a four-call recurrence with the same combine cost they are worse. Compare recurrences for the same problem, never across problems.

</details>

**Challenge 7 (Reasoning):** The recurrence T(n) = 2T(n/2) + n/log₂ n falls into a gap of the master theorem for f(n) = Θ(nᵈ). How would you still get its order of growth?

<details><summary>Answer</summary>

Draw the tree. Level i has 2ⁱ calls of size n/2ⁱ, so the level's work is 2ⁱ · (n/2ⁱ)/log₂(n/2ⁱ) = n/(k − i), where k = log₂ n. Summing over i = 0 … k − 1 gives n · (1/k + 1/(k − 1) + … + 1/1) = n · H_k, the harmonic number H_k ≈ ln k. So T(n) = Θ(n log log n). (The chapter [A2 — when the master theorem does not apply](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#when-the-master-theorem-does-not-apply) quotes the same result.) The recursion tree is the general tool; the master theorem is its special case in which the level sums are geometric. Check with T(1) = 1: the recurrence gives T(n) = n · (H_k + 1) exactly, for example T(16)/16 = 3.083 and H₄ + 1 = 3.083.

</details>

**Challenge 8 (Design):** You can solve a problem of size n in Θ(n²) by brute force, or divide it into 3 subproblems of size n/2 and combine in Θ(n). Decide whether the divide-and-conquer version is better, and say what would change your mind.

<details><summary>Answer</summary>

T(n) = 3T(n/2) + n has a = 3, bᵈ = 2, so it is Θ(n^1.585), asymptotically better than n². At n = 2¹⁶ the table of section 22 shows how much: 3T(n/2) + n costs 129,009,091 steps against 8,589,869,056 for the 4-call version, whose growth equals brute force's. What would change the decision: (1) the constants (a combine step of 50n instead of n moves the crossover to larger n; compute T for your n rather than trusting the exponent), (2) the recursion overhead (function calls, extra memory), and (3) a cutoff: practical implementations switch to the simple method below some size, as hybrid sorts do. The theory says which wins as n grows; the counts say where.

</details>

---

## 23. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| "My O(n log n) code is slower than the O(n²) code on my test" | The test is small, or the constants differ | Count operations for the real n; compare the formulas, not the labels (Challenge 2) | Choose by the count at the n you will see; keep the simple algorithm for small n |
| A bound is quoted without a case | Best, worst and average are mixed up | Ask "worst case over what, average over which distribution?" | Name the case: Θ(n) best, Θ(n²) worst and average for insertion sort |
| Claiming Θ where only O is proved | An upper bound was shown, the lower bound was not | Check that both inequalities have constants | Prove Ω as well, or write O |
| Dropping a term that is not lower-order | A product was treated as a sum (an inner loop that scales with n) | Make the table of variables for n = 4 (sections 3 to 5) | Multiply nested counts, add sequential counts |
| A recurrence solved with the wrong case | a was compared with b instead of bᵈ; or the combine cost was forgotten | Evaluate the recurrence for n = 2⁴ … 2¹⁶ and look at T(n)/g(n) | Draw the tree for one small n and add the levels |
| A solution "proved" by induction has the wrong constant in the base case | The hypothesis was not checked at the smallest n | Test the claim at n₀ and at n₀ + 1 | Start the induction at a larger n₀, or enlarge the constant |
| Exponential time from a recurrence that looks harmless | The problem shrinks by one, not by a factor | The recurrence has T(n−1) or T(n−2) | Look for overlapping subproblems or a way to halve the size (Week 13 returns to this) |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "O means worst case." | They are two different choices. "Worst case" picks the function, O bounds it. The best case of insertion sort is O(n) as well. |
| "This algorithm is O(n²), so it is slow." | O is only a ceiling. A linear algorithm is O(n²) too. Say Θ if you mean "grows like". |
| "O(n) beats O(n²), so I take the first one." | For large n. With 5n against n²/10, the quadratic one needs fewer steps up to n = 49 (challenge 2). |
| "The average case is the middle between best and worst." | It is an expected value and depends on the distribution of the inputs. Insertion sort needs about n²/4 on random input; its best case is n − 1. |
| "Two nested loops are always n²." | The inner loop of section 5 doubles its index: n⌈log₂ n⌉. Count the rounds. |
| "log₂ and log₁₀ are different growth classes." | They differ by the constant factor 3.32. But 2ⁿ and 4ⁿ are different classes. |
| "In the master theorem I compare a with b." | Compare a with bᵈ. The work outside the calls decides too. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Input size n** | the number that the cost is a function of, for example the number of elements |
| **RAM model** | an imaginary machine on which every basic operation costs one step |
| **Worst, best, average case** | the largest, the smallest, and the expected cost over the inputs of size n |
| **Inversion** | a pair of positions where the larger value stands first |
| **f = O(g)** | from some n on, f is at most a constant times g |
| **f = Ω(g), f = Θ(g)** | at least a constant times g; between two constant multiples of g |
| **f = o(g)** | f/g goes to 0: f grows strictly slower |
| **Recurrence** | an equation that gives T(n) with the help of T at smaller sizes |
| **Recursion tree** | one box per call with the work of this call; add the boxes level by level |
| **Master theorem** | the solution of T(n) = aT(n/b) + c·nᵈ by comparing a with bᵈ |

## 24. The lecture on one page

- **Counting.** Compare algorithms by counting steps in the RAM model, never by timing. To count a loop, write the variables for n = 4 after each line, then find the formula. Single loop: n. Pairs: n(n − 1)/2. Doubling inner loop: n⌈log₂ n⌉.
- **Cases.** The count depends on the input. Worst case: a guarantee. Best case: a capability. Average case: only with its distribution. Insertion sort: n − 1 comparisons best, n(n − 1)/2 worst, about n²/4 on average (the expected number of inversions is n(n − 1)/4).
- **Growth.** Look at the ratio when n doubles. O is a ceiling, Ω a floor, Θ both; to prove one, name c and n₀; to refute one, show that every c fails. Drop constant factors and the base of a logarithm, never a constant factor inside an exponent (2²ⁿ = 4ⁿ is not Θ(2ⁿ)).
- **Recurrences.** Unroll with real numbers, draw the tree and add each level, prove by induction. The master theorem is the tree's geometric sum: compare a with bᵈ, and the root, all levels or the leaves dominate.
- **Constants** decide where two bounds cross; use counts for your actual n.

## Self-test

Close the lecture. Do each task on paper or explain it aloud, then open the answers. If one goes wrong, go back to the section in parentheses.

1. Why can a stopwatch not tell you which of two algorithms is better? (1)
2. Trace the pairs loop for n = 5. How often does `work()` run, and what does the formula say? (4)
3. Insertion sort runs on `3 1 2`. How many inversions does the list have, how many moves and how many comparisons are made? (7, 8)
4. Say the definition of f = O(g) in words. Then prove 4n + 7 = O(n) with constants. (11)
5. Show that n³ is not O(n²). (13)
6. Draw the recursion tree of T(n) = 2T(n/2) + n, T(1) = 1, for n = 4 and add up the levels. (19)
7. Solve T(n) = 3T(n/2) + n and T(n) = 3T(n/2) + n². Which part of the tree decides in each? (21)

<details><summary>Answers with reasons</summary>

1. The time also depends on the machine, on other programs, on warm-up, on the particular input, and it was measured for one size only. A count of steps depends on the algorithm and the input.
2. i = 0 has 4 partners, then 3, 2, 1 and 0: together 10. The formula gives 5 · 4/2 = 10.
3. Two inversions: (3, 1) and (3, 2). So two moves. Comparisons: round 1 asks 3 > 1 (yes) and reaches the front; round 2 asks 3 > 2 (yes) and 1 > 2 (no). Together 3.
4. "There are a constant c > 0 and a starting point n₀, such that f(n) is at most c · g(n) for every n from n₀ on." For n ≥ 1 we have 7 ≤ 7n, so 4n + 7 ≤ 11n. Take c = 11 and n₀ = 1. Other choices are right too, for example c = 5 and n₀ = 7.
5. Suppose n³ ≤ c · n² for every n ≥ n₀. Divide by n²: n ≤ c for every n ≥ n₀. But n = max(n₀, ⌈c⌉ + 1) is larger than c. Contradiction.
6. Level 0: one call with work 4. Level 1: two calls with work 2. Level 2: four calls with work 1. Each level adds up to 4, and there are three levels: 12 = 4 · log₂ 4 + 4.
7. First: a = 3 and bᵈ = 2, so the levels grow and the leaves decide: Θ(n^(log₂ 3)) = Θ(n^1.585). Second: a = 3 and bᵈ = 4, so the levels shrink and the root decides: Θ(n²).

</details>

If all seven are right, do [Sheet 1](../exercises/SHEET1_Analysis_And_Sequences.md), exercises 1 to 3.

**Next:** [L02](L02_Dynamic_Arrays_And_Amortised_Analysis.md) applies this machinery to the first data structure with a non-obvious cost, the dynamic array, whose single operations are sometimes linear but whose sequences are not. You will need the idea of a sum of costs over a *sequence* instead of the cost of one call.

## Reading

- algs4 §1.4 *Analysis of Algorithms* (read before Sheet 1, Exercises 1 to 3).
- Erickson Ch 1 *Recursion* (read before Exercise 3 of Sheet 1).

Section numbers and titles were checked against each book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the books'.
