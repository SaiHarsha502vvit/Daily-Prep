> [Syllabus](../README.md)

# B2-FPV written examination

Allow 120 minutes. Six tasks worth 20 points each. Justify both the result and the assumptions on which the result depends.

1. Define an outcome type for a bounded inventory transition. With capacity seven and availability four, predict reserve four, release two and release six for an ordered batch. Give the upper-bound proof for successful release.
2. Evaluate `-(2 + 8) + 3`. Prove the scaling law for the addition constructor, stating both induction hypotheses. Explain why adding a new multiplication constructor changes the proof.
3. Trace a left fold with callback `(a,x) => a*10+x` on `[3,1,4]` from zero. Give a generic type signature with separate item and state parameters. State premises for fold-map fusion and give an example where logs differ.
4. Derive the lower-bound result for key six in `[1,3,6,6,8,11,14]`. Use $mid=low+\lfloor(high-low)/2\rfloor$ while $low<high$. Give initiation, both preservation cases, exit, and termination for the half-open invariant.
5. Design a decoder for a finite positive safe integer quantity and a valid kind. Explain why validating shape alone is insufficient and give data that distinguish coercion from validation. Explain how an invalid input differs from a refusal in a booking batch.
6. Suppose a programmer proposes running each half of the batch from the original state and concatenating the receipts. Give the smallest counterexample you can, and prove the corrected sequential composition rule.

<details><summary>Model answers and marking</summary>

1. Applied carries a valid new state. Refused carries a reason (5). Reserve four applies and leaves 0 available, release two applies and leaves 2 available, and release six is refused and leaves 2 available (7). Valid release uses $q\le c-a$, so $a+q\le c$. Positivity and the old lower bound imply $a+q\ge0$ (8).
2. The inner sum is ten, then −10 + 3 gives −7 (4). If $E(S_k(u))=kE(u)$ and $E(S_k(v))=kE(v)$, the transformed addition evaluates to $kE(u)+kE(v)=k(E(u)+E(v))$ (11). Multiplying the transformed children contributes two factors of $k$, so a new rule or restriction is needed (5).
3. States are 0, 3, 31 and 314 (6). A suitable signature is `foldLeft<I,S>(items: readonly I[], initial:S, step:(state:S,item:I)=>S):S` (6). For finite sequences and total pure callbacks the composed result agrees. Logging in map and step gives map-map-step-step in a two-item two-pass run, versus map-step-map-step in the fused run (8).
4. Intervals are `[0,7), [0,3), [2,3), [2,2)`. The result is two (5). Initially certified regions are empty. When the midpoint is small, sortedness certifies everything through it. Otherwise sortedness certifies everything from it onward. At exit the regions meet (10). The midpoint rule gives $low\le mid<high$ on every iteration. On `high = mid` the upper bound strictly decreases, and on `low = mid + 1` the lower bound strictly increases. The width stays nonnegative in both cases (5).
5. Check for a non-null record and recognized kind, then require a numeric positive safe integer. Return an explicit error for each failure (8). A numeric field alone admits `1.5`, `-3`, `NaN`, and `2 ** 60`, all outside the quantity contract. Coercion would turn the string `"2"` into a valid number, whereas the decoder rejects the string (5). Invalid means integrity of input assumptions was not established. Refusal means a valid request fails the current domain rule. Both retain state (7).
6. From availability one, put reserve one in each half. Independent runs both succeed but the sequence refuses the second (8). For lists `xs` and `ys`, running `xs ++ ys` from `s` executes `xs` from `s` and then `ys` from the resulting state. The result contains the second run's final state and both lists of receipts concatenated in order. After the prefix, the two executions have the same state. Induct on suffix length. With an empty suffix, neither execution changes state or appends receipts. Equal states and the same next input yield the same receipt and next state by deterministic decoding and transition. Concatenate in order (12).

</details>
