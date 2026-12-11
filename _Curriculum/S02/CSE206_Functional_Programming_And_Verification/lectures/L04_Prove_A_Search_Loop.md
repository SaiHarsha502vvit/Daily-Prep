> [B2-FPV syllabus](../README.md) · [Lesson 3](L03_Generic_Folds_And_Laws.md) · [Lab 4](../labs/LAB4_Check_A_Loop_Invariant.md)

# L04. What do we already know about the discarded positions?

| | |
| --- | --- |
| **Why this matters** | A binary search can return the right value at the wrong index when repeats are present. A shrinking interval also needs a proof of progress. |
| **Learning outcomes** | Specify a lower bound, establish a loop invariant and show that each iteration reduces a nonnegative variant. |
| **Time and route** | Boundary trace 30 minutes · Partial and total correctness 40 minutes · Lab two hours. |
| **Tested with** | The TypeScript implementation is compared to a linear specification. The checker includes duplicates, empty inputs and a read budget. |

## Before you start

Use zero-based indexing and half-open intervals. The input is a dense array of finite numbers in nondecreasing order, and its key is finite. Its length is $n$. Find the least index whose value is at least the key, or return $n$ if every value is smaller.

## The big picture

```mermaid
flowchart LR
  L["indices below low are too small"] --- U["unresolved indices in low through high exclusive"]
  U --- H["indices at or above high qualify"]
```

**How to read this diagram.** Repeat the three-region description after every lookup. The answer moves to the boundary when the unresolved interval becomes empty. The right region can be empty when high equals the array length.

## Predict the trace

Take `[1, 4, 4, 4, 9]` and key 4. Predict the return index and explain why finding an equal value in the first iteration is insufficient.

<details><summary>Worked trace</summary>

| Step | low | high | mid | Comparison | Updated interval |
| --- | ---: | ---: | ---: | --- | --- |
| 1 | 0 | 5 | 2 | $4\ge4$ | $[0,2)$ |
| 2 | 0 | 2 | 1 | $4\ge4$ | $[0,1)$ |
| 3 | 0 | 1 | 0 | $1<4$ | $[1,1)$ |

Index 2 qualifies, and an earlier index still might qualify. The second comparison finds such an earlier index. At termination index 1 is the first qualifying position.

</details>

## Prove partial correctness

A Hoare triple $\{P\}\ C\ \{Q\}$ states partial correctness. If precondition $P$ holds and command $C$ terminates, the result satisfies $Q$. Here $P$ includes the sortedness assumption. $Q$ says all positions before the return index are smaller, and every existing position at or after it qualifies.

| Obligation | Argument |
| --- | --- |
| Invariant | $0\le low\le high\le n$. All indices below low have values below the key. All indices at or above high and below $n$ have values at least the key. |
| Initiation | At $[0,n)$ both certified regions are empty, so the claims hold. |
| Preserve on a small midpoint | By sortedness every value through mid is also below the key. Assign low = mid + 1. |
| Preserve on a qualifying midpoint | By sortedness mid and every later value qualify. Assign high = mid. |
| Exit | With low = high, the two certified regions meet and specify the boundary. |

## Add termination to prove total correctness

Use $w=high-low$ as the variant. For $w>0$, choose $mid=low+\lfloor w/2\rfloor$. Since $0\le\lfloor w/2\rfloor<w$, the midpoint is an index inside the unresolved interval.

If $a[mid]<key$, update $low$ to $mid+1$. The new width is $w-\lfloor w/2\rfloor-1$, which is at most $\lfloor w/2\rfloor$. Otherwise update $high$ to $mid$. The new width is exactly $\lfloor w/2\rfloor$. Both widths are nonnegative and strictly smaller than $w$. Repeated halving gives $O(\log(n+1))$ comparisons.

## Independent practice

Replace the update for a small midpoint with low = mid. Trace `[4]` with key five and decide which proof obligations still hold.

<details><summary>Worked answer</summary>

The midpoint is zero. Assigning low = mid leaves `[0,1)` unchanged. The index bounds and existing certified regions remain valid. The variant fails to shrink, so the loop can repeat indefinitely. This explains why a preservation argument by itself does not establish that the function returns.

</details>

## Common misconceptions

Testing a loop on large inputs can reveal slow progress, but it does not establish a decreasing variant for every state. For this proof, sortedness justifies the claims about the entire discarded ranges from the one midpoint comparison.

## Key terms

| Term | Meaning |
| --- | --- |
| Precondition | Assumption needed before executing the command. |
| Postcondition | Required result when execution completes. |
| Loop invariant | Claim true before the loop and again after each iteration. |
| Variant | Measure that decreases strictly on each iteration and is bounded below. |

## Self-test

1. Is high itself part of the unresolved interval? 2. What is the answer when all values are below the key? 3. Where does sortedness enter the proof? 4. Why is returning an equal midpoint too early for lower bound? 5. Which additional obligation turns partial correctness into total correctness?

<details><summary>Worked answers</summary>

1. No. 2. The length. 3. It justifies certifying entire ranges after a midpoint comparison. 4. Another equal value can appear at an earlier index. 5. Show termination for states satisfying the precondition.

</details>

## On one page

Describe what being outside the unresolved interval means. Prove the initial interval satisfies that claim, and prove each update preserves it. Use the shrinking interval for termination and the meeting boundary for the result.

**Next:** [Check the search loop against its specification](../labs/LAB4_Check_A_Loop_Invariant.md).
