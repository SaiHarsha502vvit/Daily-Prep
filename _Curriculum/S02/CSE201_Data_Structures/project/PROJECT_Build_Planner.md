> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 14 · Builds on: [L03](../lectures/L03_Linked_Lists_Stacks_Queues_Deques.md), [L04](../lectures/L04_Hashing_Chaining_And_Universal_Hashing.md), [L05](../lectures/L05_Open_Addressing_Probing_And_Deletion.md), [L08](../lectures/L08_Priority_Queues_Binary_Heaps_And_Decrease_Key.md), [L11](../lectures/L11_Graphs_Traversal_Topological_Order_And_Components.md), [L12](../lectures/L12_Shortest_Paths_And_Minimum_Spanning_Trees.md), [L13](../lectures/L13_Greedy_Algorithms_And_Dynamic_Programming.md) · Marking: [RUBRIC.md](RUBRIC.md)

# Project — A Build Planner

| | |
| --- | --- |
| **Goal** | Write `BuildPlanner.java`, a tool that reads a list of tasks with durations and dependencies and (1) finds every dependency cycle, (2) gives a valid build order and the critical path, (3) schedules the tasks on *k* workers by list scheduling and compares the result with the two lower bounds, and (4) measures hash probes, edge reads and heap operations on generated inputs of growing size and compares them with the predicted complexities. It must handle a million tasks without recursion. |
| **Outcomes tested** | B2-ADS outcomes 1, 2, 3, 5, 7, 8, 9 and 10 (the mapping is in Section 8) |
| **Time** | about 17 hours (budget 15 to 20) |
| **Environment** | Any OS with a JDK 8 or newer (`javac`, `java` on the path) and Python 3.10 or newer. Nothing is downloaded. All code is Java 8 syntax. No check depends on speed: budgets are **counts** (probes, edge reads, heap operations); the 900-second timeout per group only stops endless loops. The full checker needs about 1.5 GB of heap for the million-task inputs. |
| **Files** | [`files/`](files/): `Planner.java` (the interface), `Schedule.java`, `OpCounter.java` (counters), `ProjectRun.java` (command-line runner), **`BuildPlanner.java` (your file, a starter that compiles and throws `UnsupportedOperationException`)**, `gen_tasks.py` (seeded generator), `check_project.py` (the checker). Wrong implementations to try the checker on: [`mutants/`](mutants/). Reference: [`reference_solution/BuildPlanner.java`](reference_solution/BuildPlanner.java) |
| **Graded by** | `python check_project.py BuildPlanner.java` must print `RESULT: ALL PASS` (exit code 0); then the report and a 15-minute review against the [rubric](RUBRIC.md) |
| **Verified on** | Windows 11 Home (10.0.26200), Oracle JDK 1.8.0_211 (Git Bash), Python 3.13, 2026-12-10. Every count in this page depends only on the Java code and the fixed seeds, so your numbers must match where the page says so. |

## 1. What you are building

A software build is a set of tasks. Each task has a name, a duration (in minutes, say) and a list of tasks that must finish before it may start. A build planner answers four questions:

1. **Is the plan consistent?** If task *a* needs *b*, *b* needs *c* and *c* needs *a*, nothing can ever start. The planner must name every such tangle.
2. **In what order can the tasks run, and how long does the whole build take with as many workers as you like?** That time is the length of the *critical path*: the longest chain of dependent tasks.
3. **How long does it take with only *k* workers?** Finding the best schedule is NP-hard (a result beyond this course), so the planner uses a greedy rule, *list scheduling*, and states how far from optimal it can be.
4. **Does the code scale as the lectures predict?** You count operations, not seconds.

### Input format

One task per line: `name duration dep1 dep2 ...`, fields separated by spaces or tabs. Names are strings without white space. Durations are positive integers. Blank lines and lines whose first character is `#` are ignored. A dependency may name a task that is defined **later** in the file. A dependency may be listed twice (harmless). A task may depend on itself (that is a cycle).

```text
# a small build
fetch 2
gen 3 fetch
compile_a 5 gen
compile_b 4 gen
compile_c 6 fetch
link 2 compile_a compile_b compile_c
test 7 link
docs 3 gen
package 1 test docs
```

An invalid file is rejected by `load` with an `IllegalArgumentException` whose message contains the offending name: a **duplicate task name**, a **dependency that names no task**, a **duration that is not a positive integer** (message contains the task's name; a line with no duration counts too).

### Output format

You do not print anything yourself. `Planner` is the interface your class implements; the provided `ProjectRun` calls it and prints the plan:

```bash
cp -r files ~/ads-project && cd ~/ads-project          # work on a copy; your file is BuildPlanner.java
javac *.java
java -Xss1m ProjectRun tasks.txt 1,2,4 --full           # worker counts 1, 2 and 4
```

For the sample above, `java -Xss1m ProjectRun sample.txt 2 --full` prints (shortened to the lines that carry the answer):

```text
TASKS 9
WORK 33
CYCLES 0
ORDER fetch gen compile_c compile_a compile_b docs link test package
CRITICAL 20
CHAIN fetch gen compile_a link test package
SCHEDULE 2 22
S fetch 0 0
S gen 0 2
S compile_c 1 2
S compile_a 0 5
S compile_b 1 8
S docs 0 10
S link 1 12
S test 0 14
S package 0 21
```

Lines `S name worker start` give, for every task, the worker (0 to *k*−1) and the start time; `SCHEDULE k makespan` gives the finish time of the last task. `STAT` lines (not shown) print your counters. With a cyclic input the same program prints (an excerpt for the file `a 1 c / b 1 a / c 1 b / s 2 s / z 3 a / ok 4`):

```text
CYCLES 2
CYCLE a b c
CYCLE s
ORDER none
CRITICAL -1
CHAIN none
SCHEDULE 2 none
```

`z` depends on the cycle but is on none, so it is not reported; `s` depends on itself, so it is a cycle of one task. Your order of components and of names inside a component is free; the checker compares sets.

## 2. The rules, exactly

The checker implements these independently. Where the page says "the smaller line number", the line number counts task lines only (comments and blank lines are skipped), from 0, in file order.

**The graph.** Task *u* is a *dependency* of *v* when *v*'s line lists *u*. The edge goes *u → v*. A **cycle component** is a strongly connected component with more than one task, or a task with an edge to itself.

**Earliest finish.** `EF(v) = dur(v) + max EF(u)` over the dependencies *u* of *v* (the maximum over an empty set is 0). The **critical path length** is `max EF(v)`. A **critical chain** lists tasks *c₁, ..., cᵣ* where each *cᵢ* is a dependency of *cᵢ₊₁* and the durations add up to the critical path length. This is the longest-path idea of [Sheet 6, Exercise 9](../exercises/SHEET6_Shortest_Paths_And_Spanning_Trees.md): relax the edges once, in topological order.

**Remaining critical-path length (the priority).** `rank(v) = dur(v) + max rank(w)` over the tasks *w* that have *v* as a dependency (0 if none). It is the length of the longest chain that *starts* at *v*.

**List scheduling on *k* workers.** Time starts at 0, all *k* workers are free, a task is *ready* when all its dependencies have finished.

1. At the current time *t*, while a worker is free and a task is ready: take the ready task with the **largest rank** (ties: the **smaller line number**) and give it the **free worker with the smallest number**. It starts at *t* and finishes at *t + dur*.
2. If no task is running, stop. Otherwise advance *t* to the earliest finish time among the running tasks, and release **every** task that finishes at that time (its worker becomes free, and a task whose last dependency just finished becomes ready). Go to step 1.

Releases at time *t* happen before any start at time *t*. The **makespan** is the largest finish time. With *k* larger than the number of tasks the extra workers are never used. The rule is deterministic, so the checker compares your start time for every task with its own. (Worker numbers are only checked for validity: in range, and no two tasks overlap on one worker.)

**Lower bounds and Graham's bound.** Any schedule needs at least `max(critical path, W / k)` time, where *W* is the total work: no schedule beats the critical path, and *k* workers cannot do *W* units of work in less than *W / k*. **Cited result, not proved here:** Graham (1966) showed that every list schedule (a schedule in which no worker idles while a task is ready) has makespan at most `W/k + (1 − 1/k) · CP`, and therefore at most `(2 − 1/k) · OPT`, because `OPT ≥ max(CP, W/k)`. The checker verifies the first inequality on every schedule it receives (`k · makespan ≤ W + (k − 1) · CP`), so a schedule that leaves a worker idle needlessly is caught; your report verifies the second experimentally. An experiment that stays under the bound is evidence for the cited theorem, not a proof of it.

**What you must count.** `OpCounter.probe()` for every hash-table slot or chain node your code inspects when it looks up or inserts a name, including the re-insertions when your table grows; `OpCounter.edge()` for every dependency edge you read; `OpCounter.heap()` for every `offer` or `poll` on a `java.util.PriorityQueue`. The checker bounds only the probes (at most 8 per name operation, where a name operation is one task name or one dependency name in the file); the other two counters feed your report.

## 3. Where each part comes from

| Part | Lecture material | What you take from it |
| --- | --- | --- |
| Growing arrays for tasks and edges | [L02](../lectures/L02_Dynamic_Arrays_And_Amortised_Analysis.md) | Doubling gives O(1) amortised appends; you need it for the task list and your hash table |
| Queues and stacks without recursion | [L03](../lectures/L03_Linked_Lists_Stacks_Queues_Deques.md) | An array as queue (Kahn) and as explicit stack (iterative depth-first search) |
| Hash table of names | [L04](../lectures/L04_Hashing_Chaining_And_Universal_Hashing.md), [L05](../lectures/L05_Open_Addressing_Probing_And_Deletion.md) | Load factor, resizing, expected probes per operation, why `String.hashCode` is not enough |
| Cycles | [L11 §4 and §6](../lectures/L11_Graphs_Traversal_Topological_Order_And_Components.md) | Depth-first search with an explicit stack, strongly connected components, the failure modes of recursion |
| Order and critical path | [L11 §5](../lectures/L11_Graphs_Traversal_Topological_Order_And_Components.md), [L12 §1](../lectures/L12_Shortest_Paths_And_Minimum_Spanning_Trees.md) | Topological order by in-degrees; relaxation in topological order, with maximum instead of minimum |
| Ready queue | [L08](../lectures/L08_Priority_Queues_Binary_Heaps_And_Decrease_Key.md) | Heap operations cost O(log n); `java.util.PriorityQueue` is allowed |
| The greedy rule | [L13 §3 and §11](../lectures/L13_Greedy_Algorithms_And_Dynamic_Programming.md) | What a greedy rule can promise (a bound) and what it cannot (optimality); the exchange argument is not available here |
| Counting instead of timing | [L01](../lectures/L01_Analysing_Algorithms.md), [Lab 7](../labs/LAB7_Shortest_Paths_And_Spanning_Trees.md) | The RAM model; the counted-operation method of the labs |

## 4. Deliverables

1. `BuildPlanner.java`: your implementation (the only file the checker reads of yours).
2. `REPORT.md`, at most about 1,500 words, from the template in Section 7, with every number produced by a command you can rerun.
3. Your answers to the reviewer questions in Section 9, ready for the 15-minute review.

You may add helper scripts for the report; they are not graded as code. Everything in `BuildPlanner.java` is yours: the hash table, the graph arrays, the algorithms. `ArrayList`, arrays, `StringTokenizer`, `Arrays` and `PriorityQueue` are allowed.

## 5. Milestones

| # | Milestone | Hours | Done when |
| --- | --- | --- | --- |
| M1 | Parse and map names to ids with your own hash table; reject invalid files | 3 | The three `M1 errors` checks and both `M1 hashing` checks pass; you can say what your load factor is at the end of the largest test and why the probe count is what it is |
| M2 | Report every cyclic component, without recursion per task | 3 | All three `M2` checks pass, including the one with a cycle through 300,000 tasks at `-Xss1m` |
| M3 | Topological order, critical path length, one critical chain | 3 | All `M3` checks pass, including a chain of 1,000,000 tasks |
| M4 | List scheduling on *k* workers with a priority queue | 4 | All four `M4` checks pass; you can compute the sample's `k = 2` schedule (makespan 22) by hand |
| M5 | Measurements, experiments and the report | 4 | Every number in `REPORT.md` is printed by a command; a classmate can follow the table without asking you |
| | **Total** | **17** | |

## 6. Acceptance criteria (checked by script)

`python check_project.py BuildPlanner.java` prints one line per check. Each line is `[PASS]` or `[FAIL]` and ends with the first problem found. The 20 lines are:

| Group | Check | What a pass means |
| --- | --- | --- |
| Rules | no `HashMap`, `HashSet`, `LinkedHash*`, `TreeMap`, `TreeSet`, `Hashtable`, `Map` or `Set` types, `Collectors`; no threads, executors, parallel streams, reflection | the source contains none of these words (comments and strings are stripped first) |
| Build | compiles with the provided classes | `javac` succeeds |
| M1 | load: forward references, CRLF line ends, tabs, comments, empty file, repeated dependencies | `taskCount` and `totalWork` are right on 11 hand-made files |
| M1 | three error checks | each invalid input raises `IllegalArgumentException` and the message contains the culprit's name |
| M1 | hashing, 300,000 random names | at most 8 probes per name operation |
| M1 | hashing, 32,768 names with the same `String.hashCode()` | at most 8 probes per name operation |
| M2 | cycles on hand-made files | the reported components are exactly the independent SCCs with a cycle |
| M2 | cycles, 150 random graphs with injected cycles | same, certified |
| M2 | cycles, a cycle through 300,000 tasks; 300,000 tasks with 20 long cycles | same, with `-Xss1m` |
| M3 | order, 150 random graphs | every task after all its dependencies; `null` for cyclic builds |
| M3 | critical path, 150 random graphs | length equals the independent longest path; the chain is a real chain of that length; `-1` and `null` for cyclic builds |
| M3 | chain of 1,000,000 tasks (components, order, critical path) | no stack overflow, certified |
| M3 | DAG of 1,000,000 tasks, depth 1000 | certified |
| M4 | the sample, `k = 1..4` | makespans 33, 22, 20, 20 |
| M4 | hand-made files, `k` from 1 to 50 | valid, equal to the stated rule, within Graham's inequality |
| M4 | 150 random graphs, 3 values of `k` each | same |
| M4 | 25 graphs with unit durations | same (equal priorities everywhere: the tie-break matters) |
| M4 | 1,000,000 tasks (`k = 8, 1000`) and a sink with 100,000 dependencies on one line | same |

**How the answers are certified.** The checker does not trust your answer; it checks a certificate computed independently. For cycles it runs its own iterative strongly-connected-components algorithm and compares the sets of components. For the order it checks that the output is a permutation in which every dependency comes first. For the critical path it computes the longest path itself, and checks that your chain is a chain (each task a dependency of the next) whose durations add up to that length. For the schedule it checks that every dependency has finished before its dependant starts, that worker numbers are in range, that no worker runs two tasks at once, that the makespan equals the latest finish, Graham's inequality, and finally that every start time equals the start time of the rule in Section 2, which it also implements independently. A schedule that is valid but follows a different priority fails the last check; that is deliberate, because the rule is part of the specification.

**Options.** `--quick` replaces the million-task inputs by 200,000 tasks (about 20 seconds instead of about 80). `--measure` prints the operation-count table of Section 7 for your code instead of checking it.

## 7. The report

At most about 1,500 words, with these sections:

1. **Design.** Your hash function and table (open addressing or chaining, growth rule, load factor), the graph representation, and how each stage avoids recursion. Say where *amortised* constant time is used (arrays that double, the table) and why a single insertion can still be expensive.
2. **Predictions.** Before you measure, write down the expected growth of each counter, with the reason: probes per name operation; edge reads of the cycle search, the order and the critical path, as multiples of *m* (the number of dependency edges); edge reads and heap operations of the schedule, as multiples of *m* and *n*. Time is not measured.
3. **Table.** Run `python check_project.py BuildPlanner.java --measure` (generated DAGs of 1,000 to 256,000 tasks, three dependencies per task at most, *k* = 4). For the reference solution it prints:

```text
n        m        names+deps  probes/op  cyc e/m   ord e/m   crit e/m  sched e/m  heap ops/n
1000     1479     2479        1.79       1.00      1.00      1.00      2.00       6.00
4000     6013     10013       1.75       1.00      1.00      1.00      2.00       6.00
16000    24410    40410       1.87       1.00      1.00      1.00      2.00       6.00
64000    96342    160342      1.75       1.00      1.00      1.00      2.00       6.00
256000   383238   639238      1.85       1.00      1.00      1.00      2.00       6.00
```

   Your table will differ in the probe column (your hash function and load factor are yours) and perhaps in the others (your passes may read edges more or fewer times). For each column, say whether it matches your prediction and explain every difference. Why does `probes/op` stay flat while *n* grows 256-fold? What would it do with a table that never grows? (Try it: the mutant [`m6_hash_never_resizes.java`](mutants/m6_hash_never_resizes.java) shows 1024 buckets.)
4. **Greedy versus the lower bounds.** On a generated input of your choice (at least 20,000 tasks) run `ProjectRun` with `k` = 1, 2, 4, 8, 16, 32, 64, 128. For each `k` report the makespan, the lower bound `max(CP, W/k)`, their ratio, and Graham's bound `W/k + (1 − 1/k) · CP`. For the reference solution on `gen_tasks.py layered --n 20000 --seed 7 --deps 3 --depth 400 --maxdur 20` (work *W* = 210,745, critical path 6,361):

   | k | makespan | lower bound max(CP, W/k) | ratio | Graham's bound W/k + (1−1/k)CP |
   | --- | --- | --- | --- | --- |
   | 1 | 210,745 | 210,745.0 | 1.000 | 210,745.0 |
   | 2 | 105,373 | 105,372.5 | 1.000 | 108,553.0 |
   | 4 | 52,687 | 52,686.2 | 1.000 | 57,457.0 |
   | 8 | 26,344 | 26,343.1 | 1.000 | 31,909.0 |
   | 16 | 13,172 | 13,171.6 | 1.000 | 19,135.0 |
   | 32 | 6,586 | 6,585.8 | 1.000 | 12,748.0 |
   | 64 | 6,361 | 6,361.0 | 1.000 | 9,554.5 |
   | 128 | 6,361 | 6,361.0 | 1.000 | 7,957.8 |

   On this input the rule is within 0.01% of the lower bound for every *k*: the input has plenty of parallelism, the bound `2 − 1/k` is a **worst-case** statement, and random inputs are far from the worst case. Two things to add in your report: (a) the *k* at which the critical path takes over from *W/k* as the bound that matters (here between 32 and 64), and what that means for buying more workers; (b) an input on which the ratio is **not** 1. The file `a 3 / b 3 / c 2 / d 2 / e 2` (five independent tasks, one per line) with `k = 2` gives makespan 7, while the optimum is 6 (a and b on one worker, c, d and e on the other): a ratio of 7/6, below the 1.5 that Graham's bound allows for `k = 2`. Check the 7 by hand with the rule of Section 2, then find an input with a larger ratio and say what the theorem allows for its `k`.

5. **Discussion.** One paragraph: when you would stop trusting the greedy rule (name one thing it does not model: communication cost between workers, tasks that need two workers, workers of different speeds), and one thing this project cannot show (wall-clock time, memory).

## 8. How the project maps to the outcomes

| Outcome | Where it is tested | Rubric row |
| --- | --- | --- |
| 1 Analyse an algorithm in the RAM model | Predictions in the report: counts as multiples of *n*, *m* | E |
| 2 Amortised cost of a dynamic array | Growth of the task arrays and the hash table; the report's design section | A, E |
| 3 Hashing: expected constant time, what breaks it | Own hash table; the probe bound on random names and on names with equal `hashCode` | A |
| 5 Binary heap and priority queues | The ready queue keyed by remaining critical-path length; heap operations counted | D |
| 7 Graph traversal: topological order, strongly connected components | Cycle report, build order, no recursion on 10⁶ tasks | B, C |
| 8 Shortest paths (the DAG case) | Critical path as relaxation in topological order with maximum instead of minimum | C |
| 9 Greedy design | List scheduling; what the greedy rule promises (Graham, cited) and what it does not | D, E |
| 10 Compare by counted operations | The measurement table and its explanation | E |

## 9. Failure modes a reviewer will probe

Each is a way for a solution to look right on small inputs and be wrong. The checker catches the ones marked **(checker)**; the reviewer asks about the others.

| Probe | What a wrong answer looks like | Where it shows |
| --- | --- | --- |
| "Run it on a chain of a million tasks." | Recursive depth-first search or recursive longest-path memoisation: `StackOverflowError` at `-Xss1m` **(checker)** | M2 and M3 large checks |
| "One cycle through 300,000 tasks." | A cycle found, but the report lists only part of it, or recursion again **(checker)** | M2 large check |
| "Two cycles share a task: how many components?" | Two reported cycles instead of one component `{p, q, r}`; or one cycle per back edge **(checker)** | M2 hand-made |
| "Tasks that depend on a cycle but are on none." | Everything Kahn's algorithm cannot output is reported as one cycle **(checker)** | M2 hand-made and random |
| "A task depends on itself." | A component of size 1 is dropped **(checker)** | M2 hand-made |
| "The same name twice; a dependency on a task that does not exist." | The second definition silently replaces the first; a missing dependency becomes id −1 and crashes later, or is ignored **(checker)** | M1 error checks |
| "A dependency names a task defined later." | One pass over the file that looks names up while reading: fails on forward references **(checker)** | M1 load |
| "Why is your hash function not `String.hashCode`?" | Cannot say; names with equal hash codes (`Aa` and `BB` collide) all land in one cluster **(checker)** | M1 hashing |
| "What happens to your probes when the table is full to 99%?" | Cannot connect load factor to expected probes from L04/L05 | Review |
| "Critical path of a build with two independent chains." | Sum of everything instead of the longest chain; shortest instead of longest path **(checker)** | M3 |
| "Is your critical chain unique?" | Claims uniqueness; ties give several chains, any one is valid | Review |
| "`k = 1` and `k` larger than the number of tasks." | Off-by-one in the worker array; idle workers counted in the makespan **(checker)** | M4 hand-made |
| "Tasks with equal priority: who goes first?" | Wrong tie-break, or an unstated one **(checker)** | M4 unit durations |
| "What if you used the shortest remaining path as priority?" | Cannot reason about what the rule is for; the largest first keeps the critical chain moving | Review |
| "Does list scheduling give the optimum?" | "Yes" (it is optimal for k = 1, and not in general: the five-task file of Section 7 gives 7 against 6), or a proof of Graham's bound that you did not do | Review, report |
| "How many heap operations does the schedule make?" | Cannot say 2 per task for the ready queue, and why the other two queues exist | Report table |

## 10. How the checker was tested

The checker was run on the starter, on the reference solution and on ten plausible mistakes kept in [`mutants/`](mutants/). Timings are from the reference machine; none of them enter any verdict.

**Starter:** the rules line and the compile line pass, the other 18 checks fail with "M1 (load) is not written yet", and the run ends with `RESULT: SOME FAILED` (exit code 1).

**Reference solution** (exit code 0):

```text
[PASS] Rules: no java.util hash map/set/tree map or Map/Set types, no threads, no reflection: ok
[PASS] Compile BuildPlanner.java with the provided classes: ok
[PASS] M1 load: forward references, CRLF, tabs, comments, empty file, repeated dependencies: 11 hand-made files parsed: counts and total work agree
[PASS] M1 errors: a duplicate task name raises IllegalArgumentException naming it: 2 invalid inputs rejected with IllegalArgumentException naming the culprit
[PASS] M1 errors: a dependency naming no task raises IllegalArgumentException naming it: 3 invalid inputs rejected with IllegalArgumentException naming the culprit
[PASS] M1 errors: a duration that is not a positive integer raises IllegalArgumentException naming the task: 5 invalid inputs rejected with IllegalArgumentException naming the culprit
[PASS] M1 hashing: 300000 tasks with random names, at most 8 probes per name operation: probes within the bound
[PASS] M1 hashing: 32,768 task names with the SAME String.hashCode, at most 8 probes per name operation: probes within the bound
[PASS] M2 cycles: self-dependency, two cycles sharing a task, separate cycles, tasks below a cycle (hand-made): components equal the independent SCCs
[PASS] M2 cycles: 150 random small graphs with injected cycles, components certified: 150 graphs: reported components = independent SCCs
[PASS] M2 cycles: one cycle through 300000 tasks, and 300000 tasks with 20 long injected cycles (-Xss1m): components certified, no stack overflow
[PASS] M3 order: valid topological order on 150 random graphs (null for the cyclic ones): every dependency comes before its dependants
[PASS] M3 critical path: length = independent longest path, chain is a real chain of that length (150 graphs): 150 random graphs certified
[PASS] M3 deep chain of 1000000 tasks: components, order and critical path without recursion (-Xss1m): no stack overflow; answers certified
[PASS] M3 large DAG of 1000000 tasks, depth 1000: order and critical path: certified
[PASS] M4 schedule: the sample build gives makespans 33, 22, 20, 20 for k = 1..4: critical path 20; makespans 33, 22, 20, 20 for k = 1, 2, 3, 4
[PASS] M4 schedule: hand-made files, k = 1 up to 50 (k larger than the width), valid, equal to the stated rule, within Graham's inequality: 11 files, every k certified
[PASS] M4 schedule: 150 random small graphs, 3 values of k each, start times equal the stated rule: 450 schedules certified
[PASS] M4 schedule: 25 graphs with unit durations (many equal priorities: the tie-break matters): 100 schedules certified
[PASS] M4 schedule: 1000000 tasks and a sink with 100,000 dependencies on one line: 1000000 tasks with k = 8, 1000 and a 100,000-dependency line with k = 7, 1000: certified
RESULT: ALL PASS
```

**Mutants** (every one ends with `RESULT: SOME FAILED`):

| Mutant | The mistake | First FAIL: check and reason |
| --- | --- | --- |
| `m1_recursive_dfs.java` | Depth-first search by recursion | M2, cycle through 300,000 tasks: case ring-300000: cycles() threw StackOverflowError |
| `m2_kahn_leftovers_as_one_cycle.java` | Reports everything Kahn's algorithm cannot output as one cycle | M2, hand-made: reported 8 task(s) as a cycle component, but they are not exactly one strongly connected component |
| `m3_first_cycle_only.java` | Stops after the first cyclic component | M2, hand-made: missed a cyclic component of 1 task(s), for example ['s'] |
| `m4_shortest_instead_of_longest.java` | Minimum instead of maximum in the critical path | M3, random graphs: case random-5: critical path length 86, expected 128 |
| `m5_ignores_priority_rule.java` | Takes ready tasks in line order and ignores the rank | M4, hand-made: case sample: k=1: the stated rule starts compile_a at 11, you start it at 5 |
| `m6_hash_never_resizes.java` | Hash table with a fixed 1,024 buckets | M1, random names: 110,537,171 probes for 751,424 name operations (147.1 per operation, limit 8) |
| `m7_string_hashcode.java` | Uses `String.hashCode()` | M1, equal hash codes: 1,250,597,568 probes for 65,409 name operations (19,119.7 per operation, limit 8) |
| `m8_duplicates_accepted.java` | A second definition of a name is accepted silently | M1, duplicate names: no exception (the input is invalid) |
| `m9_wrong_tie_break.java` | Equal ranks: larger line number first | M4, hand-made: case fan-in-k-1-and-large: k=1: the stated rule starts t0 at 0, you start it at 27 |
| `m10_self_dependency_missed.java` | Components of one task are never reported | M2, hand-made: missed a cyclic component of 1 task(s), for example ['s'] |

Two of them show why the checker tests what it does: `m5` and `m9` produce valid schedules with the same makespan as the rule on the failing case, so only the comparison of start times catches them there.

## Reference solution

[`reference_solution/BuildPlanner.java`](reference_solution/BuildPlanner.java) is a complete solution (about 330 lines): open-addressing hash table with linear probing, load factor at most 1/2, polynomial hash with multiplicative spreading; compressed adjacency arrays; Tarjan's algorithm with an explicit stack; Kahn's algorithm; one pass of relaxation in topological order; three binary heaps (ready, running, free workers). Open it only after your own planner passes or after a real attempt; comparing designs is part of the learning.
