> **Navigation**: [← Programme](../../PROGRAMME.md) · Term B2 · Previous course pages (kept as reference): [CSE201 wrapper](reference/previous_CSE201_wrapper_2026-10.md), [CSE202 wrapper](reference/previous_CSE202_wrapper_2026-10.md)

# B2-ADS — Algorithms and Data Structures

| | |
| --- | --- |
| **Programme ID** | B2-ADS (repository folder CSE201; the former CSE202 now redirects here) |
| **Modelled on** | TUM IN0007 *Grundlagen: Algorithmen und Datenstrukturen*, 6 ECTS, 180 hours (75 contact, 105 self-study), second semester, assessed by a 90-minute written exam — as stated in TUM's module description, read 2026-11-30 |
| **Workload** | about 180 hours over 14 weeks (about 13 hours a week: 2 lecture, 2 exercise class, 4 reading, 5 lab and exercises) |
| **Prerequisites** | B1-PROG (you can write and run small Java programs), B1-DISC (proof by induction, sums, logarithms, graphs as sets). TUM lists the equivalent modules IN0001 and IN0015 as recommended. |
| **Status** | ✅ **Meets the course standard** (checked 2026-12-10): every artifact below exists and is linked from the weekly plan; every lab grader was run on its starter (fails), its plausible wrong solutions (fail) and its reference (passes); every computed answer in the sheets and the exam is reproduced by a script. |

## What this course is for

TUM's module description states three outcomes, paraphrased here from the German original: you **master** the basic algorithms and data structures covered; you can **analyse their complexity independently** and apply the analysis to related problems; and you can **use, modify and compare** the algorithms and data structures covered. This course turns those into checkable outcomes. After it you can:

1. **Analyse** an algorithm in the RAM model: count operations, state the result in Landau notation, and solve the recurrences that divide-and-conquer produces.
2. **Derive** the amortised cost of a dynamic array and use it to choose between arrays, linked lists, stacks, queues and deques.
3. **Explain** why hashing gives expected constant time, what breaks it (load, bad hash functions, adversarial keys), and how chaining, probing and universal hashing respond.
4. **Implement and analyse** merge sort, quicksort, heap sort and radix sort, prove the Ω(n log n) lower bound for comparison sorting, and select the *k*-th smallest element in expected linear time.
5. **Implement** a binary heap with decrease-key and explain when a different priority queue pays off.
6. **Maintain** balanced search trees (AVL and (a,b)-trees) under insertion and deletion, and prove their height bounds.
7. **Apply** graph traversal (BFS, DFS) to reachability, topological order, and strongly and biconnected components.
8. **Compute** shortest paths (Dijkstra, Bellman–Ford) and minimum spanning trees (Prim, Kruskal with union–find), and say when each is correct and how fast.
9. **Design** algorithms with greedy choice and dynamic programming, and prove a greedy choice correct or show why it fails.
10. **Compare** implementations by measured operation counts rather than by intuition, and justify a data-structure choice for a stated workload.

Outcome 9 goes beyond IN0007's content list (TUM teaches these design methods in later modules); it is included because the ACM/IEEE CS2023 curriculum lists greedy algorithms and dynamic programming under its *Algorithmic Foundations* knowledge area, and later courses here rely on them.

## Lab environment

- **Required:** any operating system with a **JDK 8 or newer** (`javac` and `java` on the path) and **Python 3.10 or newer** (the graders are Python scripts that compile and run your Java). All lab code uses Java 8 syntax, so it compiles on any newer JDK.
- **On WSL2/Ubuntu**, install a JDK yourself: `sudo apt install openjdk-21-jdk-headless`. On Windows or macOS, any JDK distribution works.
- **No timing thresholds.** Labs measure complexity by **counting operations** (comparisons, array accesses, probes, rotations), never by wall-clock time, so results do not depend on the machine or on JVM warm-up.

## Weekly plan

The order follows IN0007's content list. "Existing material" names the repository chapters each lecture builds on; the lecture links the exact sections it reuses and teaches the rest itself.

| Week | Lecture | Existing material it builds on | Reading (verified tables of contents) | Lab / sheet |
| --- | --- | --- | --- | --- |
| 1 | [L01 Analysing algorithms: the RAM model, Landau notation, recurrences](lectures/L01_Analysing_Algorithms.md) | `03_Algorithms/A2_Complexity_FirstPrinciples`, `02_Data_Structures/A2_DS_Complexity_FirstPrinciples`, `03_Algorithms/02c_Divide_And_Conquer`, `14_Mental_Models/09_Complexity_Intuition` | algs4 §1.4 Analysis of Algorithms; Erickson Ch 1 Recursion | [Sheet 1](exercises/SHEET1_Analysis_And_Sequences.md) |
| 2 | [L02 Sequences I: dynamic arrays and amortised analysis](lectures/L02_Dynamic_Arrays_And_Amortised_Analysis.md) | `02_Data_Structures/01b_Arrays`, `02_Data_Structures/A2_DS_Complexity_FirstPrinciples` (amortised analyses) | ODS Ch 2 Array-Based Lists | [Lab 1](labs/LAB1_Dynamic_Arrays_And_Deques.md), [Sheet 1](exercises/SHEET1_Analysis_And_Sequences.md) |
| 3 | [L03 Sequences II: linked lists, stacks, queues, deques](lectures/L03_Linked_Lists_Stacks_Queues_Deques.md) | `02_Data_Structures/01c_LinkedList`, `01d_Stack_Queue` | algs4 §1.3 Stacks and Queues; ODS Ch 3 Linked Lists | [Lab 1](labs/LAB1_Dynamic_Arrays_And_Deques.md), [Sheet 1](exercises/SHEET1_Analysis_And_Sequences.md) |
| 4 | [L04 Hashing I: chaining, load factor, universal hashing](lectures/L04_Hashing_Chaining_And_Universal_Hashing.md) | `02_Data_Structures/01e_HashTable` | algs4 §3.4 Hash Tables; ODS Ch 5 Hash Tables | [Lab 2](labs/LAB2_Hash_Tables.md), [Sheet 2](exercises/SHEET2_Hashing.md) |
| 5 | [L05 Hashing II: open addressing, probing, deletion, perfect hashing](lectures/L05_Open_Addressing_Probing_And_Deletion.md) | `02_Data_Structures/01e_HashTable`, `A4_Randomized_Data_Structures` | algs4 §3.4; ODS Ch 5 | [Lab 2](labs/LAB2_Hash_Tables.md), [Sheet 2](exercises/SHEET2_Hashing.md) |
| 6 | [L06 Sorting I: simple sorts, merge sort, the comparison lower bound](lectures/L06_Sorting_I_Merge_Sort_And_The_Lower_Bound.md) | `03_Algorithms/02a_Sorting_Fundamentals`, `02b_Sorting_Advanced`, `02_Data_Structures/A3_DS_Lower_Bounds` | algs4 §2.1 Elementary Sorts, §2.2 Mergesort; ODS Ch 11 Sorting Algorithms | [Lab 3](labs/LAB3_Sorting_And_Selection.md), [Sheet 3](exercises/SHEET3_Sorting.md) |
| 7 | [L07 Sorting II: quicksort, heap sort, selection, radix sort](lectures/L07_Sorting_II_Quicksort_Heapsort_Selection_Radix.md) | `03_Algorithms/02a_Sorting_Fundamentals` (quick sort), `02b_Sorting_Advanced` (non-comparison sorts) | algs4 §2.3 Quicksort, §2.5 Sorting Applications; ODS Ch 11 | [Lab 3](labs/LAB3_Sorting_And_Selection.md), [Sheet 3](exercises/SHEET3_Sorting.md) |
| 8 | [L08 Priority queues: binary heaps, decrease-key, binomial heaps](lectures/L08_Priority_Queues_Binary_Heaps_And_Decrease_Key.md) | `02_Data_Structures/01f_Trees_Heaps` (heaps), `02b_DS_Variants_Advanced` (heap variants) | algs4 §2.4 Priority Queues; ODS Ch 10 Heaps | [Lab 4](labs/LAB4_Priority_Queues.md), [Sheet 4](exercises/SHEET4_Priority_Queues_And_Search_Trees.md) |
| 9 | [L09 Search trees I: binary search trees and AVL trees](lectures/L09_Binary_Search_Trees_And_AVL_Trees.md) | `03_Algorithms/05_Trees`, `07c_Advanced_Trees_Deep`, `02_Data_Structures/01f_Trees_Heaps` | algs4 §3.2 Binary Search Trees; ODS Ch 6 Binary Trees | [Lab 5](labs/LAB5_Balanced_Search_Trees.md), [Sheet 4](exercises/SHEET4_Priority_Queues_And_Search_Trees.md) |
| 10 | [L10 Search trees II: (a,b)-trees, B-trees, and red–black trees as their binary form](lectures/L10_AB_Trees_B_Trees_And_Red_Black_Trees.md) | `03_Algorithms/07c_Advanced_Trees_Deep` | algs4 §3.3 Balanced Search Trees, §6.2 B-trees; ODS Ch 9 Red-Black Trees, Ch 14 External Memory Searching | [Lab 5](labs/LAB5_Balanced_Search_Trees.md), [Sheet 5](exercises/SHEET5_Balanced_Trees_And_Graph_Traversal.md) |
| 11 | [L11 Graphs I: representations, BFS, DFS, topological order, strongly and biconnected components](lectures/L11_Graphs_Traversal_Topological_Order_And_Components.md) | `03_Algorithms/05b_Graphs_Internals`, `05c_Graphs_Fundamentals`, `04_Patterns_Templates/28_Topological_Sort_Pattern` | algs4 §4.1 Undirected Graphs, §4.2 Directed Graphs; Erickson Ch 5 Basic Graph Algorithms, Ch 6 Depth-First Search | [Lab 6](labs/LAB6_Graph_Traversal.md), [Sheet 5](exercises/SHEET5_Balanced_Trees_And_Graph_Traversal.md) |
| 12 | [L12 Graphs II: shortest paths and minimum spanning trees](lectures/L12_Shortest_Paths_And_Minimum_Spanning_Trees.md) | `03_Algorithms/05d_Graphs_Advanced_Algos` (Bellman–Ford), `14_Union_Find_DSU_Complete`, `12_Greedy_Algorithms_Complete` (graph greedy) | algs4 §1.5 Case Study: Union-Find, §4.3 Minimum Spanning Trees, §4.4 Shortest Paths; Erickson Ch 7 Minimum Spanning Trees, Ch 8 Shortest Paths | [Lab 7](labs/LAB7_Shortest_Paths_And_Spanning_Trees.md), [Sheet 6](exercises/SHEET6_Shortest_Paths_And_Spanning_Trees.md) |
| 13 | [L13 Design methods: greedy and dynamic programming](lectures/L13_Greedy_Algorithms_And_Dynamic_Programming.md) | `03_Algorithms/12_Greedy_Algorithms_Complete`, `04a_DP_Internals`, `04b_DP_Fundamentals`, `14_Mental_Models/11_Greedy_vs_DP_Decision` | Erickson Ch 3 Dynamic Programming, Ch 4 Greedy Algorithms | [Sheet 7](exercises/SHEET7_Greedy_And_Dynamic_Programming.md) |
| 14 | Review, project presentation, exam | — | — | [Project](project/PROJECT_Build_Planner.md) ([rubric](project/RUBRIC.md)), [exam](exam/EXAM.md) |

**Books.** Free: *Algorithms, 4th Edition* by Sedgewick and Wayne (booksite algs4.cs.princeton.edu, Java), *Open Data Structures (in Java)* by Morin (opendatastructures.org, CC BY 2.5 Canada), *Algorithms* by Erickson (jeffe.cs.illinois.edu, 1st edition 2019, CC BY 4.0). Section and chapter numbers above were read from each book's own table of contents on 2026-11-30. TUM's main reference is Mehlhorn and Sanders, *Algorithms and Data Structures — The Basic Toolbox* (Springer, 2008); its chapter numbers were not checked, so it is cited without them.

## Practice layer

Problem sets are attached to the lecture that teaches the topic, not read as a separate path: `05_Problem_Solving`, `04_Patterns_Templates` and `20_Interview_Mastery/Problem_Sets_DSA` serve as additional exercises after the matching sheet. Graduate topics found in `03_Algorithms` (randomised algorithms, approximation and linear programming, FFT, game theory, NP-hardness in depth) belong to [M1-AALG](../../PROGRAMME.md) and are not part of this course.

## Assessment

| Part | Weight | How it is checked |
| --- | --- | --- |
| Labs 1–7 | 30% | Each lab has a grader that compiles and runs your Java; a lab counts when it prints `RESULT: ALL PASS` and you can explain the result |
| Project | 20% | Graded with the course rubric |
| Exam | 50% | 90 minutes, written, closed book, as in IN0007; questions in the style of the exercise sheets, with grading criteria |

## Course files

Lectures `lectures/L01_…`–`L13_…`; labs `labs/LAB1_…`–`LAB7_…`, each with a `labs/labN/` folder holding the Java starter, any provided classes and the Python grader `check_labN.py`; sheets `exercises/SHEET1_…`–`SHEET7_…` (Sheet 1 = L01–L03, 2 = L04–L05, 3 = L06–L07, 4 = L08–L09, 5 = L10–L11, 6 = L12, 7 = L13); `project/`; `exam/EXAM.md`. Authoring rules: [course_authoring_guide.md](../../TEMPLATES/course_authoring_guide.md).
