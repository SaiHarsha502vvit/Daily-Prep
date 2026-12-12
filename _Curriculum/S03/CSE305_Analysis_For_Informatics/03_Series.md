> **Navigation**: [Course map](README.md) | Previous: [lecture 2, sequences and limits](02_Sequences_And_Limits.md) | Next: lecture 4, continuity (not written yet) | Demos: [labs/lecture_demos](labs/lecture_demos/)

# Lecture 3: Series

| | |
| --- | --- |
| **Why this matters** | Quicksort's average cost and the error of a numerical formula are sums with unboundedly many terms. A loop adds finitely many, so you need to know when the infinite sum exists, how far a partial sum is from it, and when a loop's answer means nothing. |
| **What you can do afterwards** | (1) Prove that a geometric series converges exactly when \|r\| < 1 and that the harmonic series diverges. (2) Pick and prove the right test. (3) Separate absolute from conditional convergence and show a rearrangement that changes a sum. (4) Compute how many terms guarantee an error below a tolerance, and spot a stopping rule that a divergent series would pass. |
| **You need** | [Lecture 2](02_Sequences_And_Limits.md): the ε-N definition; the [limit laws](02_Sequences_And_Limits.md#4-limit-laws-and-the-squeeze-theorem) (sum, constant multiple, product); [monotone convergence](02_Sequences_And_Limits.md#5-monotone-sequences-limits-that-exist-without-being-computed); a convergent sequence is bounded; [limits keep non-strict inequalities, and a_n → L gives a_{n+1} → L](02_Sequences_And_Limits.md#3-two-basic-facts-one-limit-and-bounded) (the shift fact); the [Cauchy criterion](02_Sequences_And_Limits.md#7-deep-dive-cauchy-sequences) (Proofs 12 and 14: in ℝ, convergent and Cauchy are the same). |
| **Time and route** | Core path: sections 1 to 6, about 150 minutes. Deep dive: sections 7 to 9 (absolute and conditional convergence, ratio and root, rearrangement), about 100 minutes. Section 10 and practice: 50 minutes. |
| **Verified on** | `python --version` gives Python 3.13.14 on Windows; standard library only, `PYTHONDONTWRITEBYTECODE=1`, nothing installed or downloaded. Five scripts, [`09`](labs/lecture_demos/09_harmonic_floats_and_exact.py) to [`13`](labs/lecture_demos/13_error_bounds_how_many_terms.py), were run; every number below is copied from their output and labelled **guaranteed** (proved), **exact** (`Fraction` arithmetic from a proved formula) or **measured** (floats or decimals). The proofs were checked by hand; scripts test finitely many cases and prove nothing. |

## Before you start

- **Notation.** A series is written Σ a_n. Its **partial sums** are S_n = a₁ + ... + a_n. Series that start at 0 use s_n = a₀ + ... + a_n.
- **Not available yet.** The logarithm is lecture 10 and the integral test is lecture 9. Nothing about ln is proved here; the one column that uses `math.log` is labelled measured.

## The big picture

You cannot add infinitely many numbers, so a series is defined as the limit of its partial sums. Everything below is lecture 2 applied to the sequence (S_n). The geometric series can be solved exactly. The harmonic series shows that terms tending to zero are not enough. The rest are tests, each a cheaper way to show that (S_n) is bounded or Cauchy, each with a case where it stays silent.

```mermaid
flowchart TD
    P["Partial sums S_n (a sequence)"] -->|"must have a_n to 0"| T["Term test"]
    P -->|"terms at least 0: S_n increasing"| B["Bounded S_n iff converges"]
    B -->|"compare with a known series"| C["Comparison, condensation"]
    P -->|"Cauchy criterion on blocks"| A["Absolute convergence"]
    A -->|"geometric domination"| R["Ratio and root tests"]
    P -->|"signs alternate, terms decrease"| L["Leibniz test"]
    L -->|"converges, but not absolutely"| O["Rearrangement changes the sum"]
```

**How to read this diagram.** Start at the top: everything is about partial sums. The left arrows lead to nonnegative terms, where boundedness decides; the right arrows handle signs. The last box is section 9.

---

## 1. A sum that stops growing

The harmonic number H_n = 1 + 1/2 + ... + 1/n sets the average cost of quicksort ([CSE201 lecture 7, section 4](../../S02/CSE201_Data_Structures/lectures/L07_Sorting_II_Quicksort_Heapsort_Selection_Radix.md#4-the-expected-number-of-comparisons)). Here we ask what H_n does as n grows without end. Sum 1/k in single precision (`float32`, emulated with `struct`) and next to it in 40-digit `Decimal`.

**Predict, then run.** Does the `float32` sum keep growing like the exact sum? If it stops, at about what value and at which k? (The output shows selected rows of the script.)

```text
$ cd _Curriculum/S03/CSE305_Analysis_For_Informatics
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/09_harmonic_floats_and_exact.py
A. sum of 1/k in single precision (float32, emulated) against a 40-digit Decimal sum
        k | float32 sum | Decimal sum (6 places)
     1000 |    7.485478 | 7.485471
  1000000 |   14.357358 | 14.392727
  2097152 |   15.403683 | 15.133307
  4000000 |   15.403683 | 15.779021
  first k with fl(s + 1/k) == s: 2097152, where s = 15.403683
  float32 sum at k = 4000000 equals that s: True
  bit pattern of s: 0x4176757c, last bit 0 (even)
```

The float sum froze at k = 2,097,152 = 2²¹ and never moved again, while the 40-digit Decimal sum passed it. You can do the arithmetic by hand. A `float32` has 24 significant bits, so floats in [8, 16) are multiples of 2⁻²⁰. The sum was in that range and the next term is 2⁻²¹, exactly half a step. Round-to-nearest-even sends a tie back to the old value only if the old value has an even last bit; the script reads the bits of s (0x4176757c, last bit 0, measured), so it stays. Had the bit been odd, the first stall would have come one term later. Once one addition changes nothing, later ones cannot: rounding to nearest is monotone, so for a smaller term x′ ≤ x we get s ≤ fl(s + x′) ≤ fl(s + x) = s.

So the float partial sums are bounded, and the exact ones are not (section 4). A loop that stops "when the sum stops changing" reports 15.403683 for a sum that does not exist. (Doubles stall too, near k = 2⁴⁸ by the same arithmetic and the same last-bit condition; estimated by hand, not run.)

---

## 2. A series is its partial sums

Add the terms one at a time and keep the running total: S₁, S₂, S₃, .... That sequence is the object.

**Definition.** Σ a_n **converges** to S if S_n → S in the ε-N sense of [lecture 2](02_Sequences_And_Limits.md#2-the-definition-of-a-limit). Otherwise it **diverges**. By uniqueness of limits there is at most one S.

**Tails.** Fix N. The partial sums of Σ_{n>N} a_n are S_n − S_N, which differ from S_n by the constant S_N. By the sum law, one converges exactly when the other does. So dropping or changing finitely many terms never changes whether a series converges (it does change the sum).

**Proof 1 (term test).** If Σ a_n converges, then a_n → 0.

1. Let S_n → S. By the shift fact from lecture 2 (a_n → L gives a_{n+1} → L), S_{n−1} → S as well.
2. a_n = S_n − S_{n−1} → S − S = 0 by the sum law. ∎

Read it backwards: if a_n does not tend to 0, the series diverges. The converse is false, and section 4 shows it.

**Proof 2 (Cauchy criterion for series).** Σ a_n converges if and only if for every ε > 0 there is N such that for all n > m ≥ N: |a_{m+1} + ... + a_n| < ε.

1. a_{m+1} + ... + a_n = S_n − S_m.
2. So the condition says (S_n) is Cauchy. In ℝ a sequence is Cauchy exactly when it converges (lecture 2, Proofs 12 and 14). ∎

**Proof 3 (nonnegative terms).** If a_n ≥ 0 for all n, then Σ a_n converges if and only if (S_n) is bounded above.

1. S_{n+1} = S_n + a_{n+1} ≥ S_n, so (S_n) is increasing.
2. Increasing and bounded above converges (monotone convergence, lecture 2, Proof 9).
3. Conversely a convergent sequence is bounded (lecture 2, Proof 5). ∎

---

## 3. The geometric series

You have 1 + 1/2 + 1/4 + ... in mind: a stick, half of what is left each time. Start with the finite sum, since it is exact.

**Partial sums.** For r ≠ 1 and s_n = 1 + r + ... + rⁿ:

(1 − r) s_n = (1 + r + ... + rⁿ) − (r + r² + ... + r^{n+1}) = 1 − r^{n+1},

because every middle term appears once with each sign. So s_n = (1 − r^{n+1})/(1 − r), and the exact error is r^{n+1}/(1 − r) after the limit is known.

**Proof 4 (rⁿ → 0 when |r| < 1).** If r = 0 this is trivial. Otherwise write |r| = 1/(1 + h) with h > 0.

1. *Bernoulli's inequality:* (1 + h)ⁿ ≥ 1 + nh for every h ≥ 0 and n ≥ 1. For n = 1 it is an equality, and if it holds for n then (1 + h)^{n+1} ≥ (1 + nh)(1 + h) = 1 + (n + 1)h + nh² ≥ 1 + (n + 1)h.
2. So |r|ⁿ ≤ 1/(1 + nh) < 1/(nh).
3. Let ε > 0. Choose N > 1/(hε) (Archimedean). For n ≥ N, |rⁿ − 0| < ε. ∎

**Theorem.** Σ_{k=0}^{∞} r^k converges if and only if |r| < 1, and then the sum is 1/(1 − r).

**Proof 5.** If |r| < 1: s_n = (1 − r^{n+1})/(1 − r), and r^{n+1} → 0 (Proof 4 and the shift fact), so s_n → 1/(1 − r) by the limit laws. If |r| ≥ 1: |r^k| ≥ 1 for all k, so the terms do not tend to 0 and the series diverges by Proof 1. ∎

The script checks the formula and the error exactly for r = 1/2, −1/3, 9/10 and n ≤ 200 (a finite check; Proof 5 covers every n):

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/10_geometric_and_comparison.py
A. Geometric series sum_{k=0}^{n} r^k, exact Fractions: S_n = (1 - r^(n+1))/(1 - r), error = r^(n+1)/(1 - r)
  both identities hold exactly for r = 1/2, -1/3, 9/10 and n = 0..200: True
  r     | n  | S_n (float)  | 1/(1-r)      | error r^(n+1)/(1-r)
   9/10 |  5 |  4.685590000 | 10.000000000 | 5.314e+00
   9/10 | 50 |  9.953616023 | 10.000000000 | 4.638e-02
```

With r = 9/10 the sum is 10 and 50 terms leave an error of 0.046: the closer |r| is to 1, the more terms you need.

---

## 4. The harmonic series diverges

The terms 1/k tend to 0, as the term test demands. Does the sum exist? Group the terms in blocks that double in length.

**Proof 6 (Oresme).** Let H_n = 1 + 1/2 + ... + 1/n.

1. For k ≥ 1 take the block B_k = 1/(2^{k−1} + 1) + ... + 1/2^k. It has 2^k − 2^{k−1} = 2^{k−1} terms, and each is at least 1/2^k. So B_k ≥ 2^{k−1}/2^k = 1/2.
2. H_{2^k} = 1 + B₁ + ... + B_k ≥ 1 + k/2.
3. Let M be any real number. By the Archimedean property pick k > 2M. Then H_{2^k} > 1 + M > M. So (H_n) is not bounded above.
4. The terms are nonnegative, so by Proof 3 the series diverges. ∎

So a_n → 0 is necessary and not sufficient. The proof also gives a guaranteed number: H_n ≥ m once n ≥ 2^{2m−2}. The script checks the inequalities exactly for k ≤ 14 (the proof covers all k) and measures how many terms are really needed.

```text
B. Exact Fractions: H(2^k) >= 1 + k/2, and the block sums H(2^k) - H(2^(k-1))
  both inequalities hold for k = 1..14 (exact): True; smallest block sum 0.500000

D. How many terms to reach m: guaranteed by H(2^k) >= 1 + k/2, and measured
   m | guaranteed n = 2^(2m-2) | measured least n with H(n) >= m
   2 |                       4 |          4
   6 |                    1024 |        227
  10 |                  262144 |      12367
```

Now the slowness, measured with `math.log` (the logarithm is lecture 10; nothing about it is proved here). Script block C, not reproduced, gives H(10⁶) = 14.392727 and ln 10⁶ = 13.815511, which differ by 0.577216, and H(10⁶) − H(10⁵) = 2.302581 (about 2.30 per factor of 10 in n). [CSE201 lecture 7](../../S02/CSE201_Data_Structures/lectures/L07_Sorting_II_Quicksort_Heapsort_Selection_Radix.md#4-the-expected-number-of-comparisons) states H(n) ≈ ln n + 0.5772. The 40-digit Decimal sum is only 15.133307 after 2,097,152 terms (section 1), so watching partial sums creep will not show the divergence.

---

## 5. Comparison: bound a series by one you know

You cannot sum 1/n² in closed form yet, and you do not need to: for nonnegative terms, Proof 3 asks only for a bound on the partial sums.

**Theorem (comparison).** Let 0 ≤ a_n ≤ b_n for all n ≥ N. If Σ b_n converges, so does Σ a_n. If Σ a_n diverges, so does Σ b_n.

**Proof 7.** By tails, assume N = 1. The partial sums satisfy A_n ≤ B_n. If Σ b_n converges, (B_n) is bounded above (Proof 3), so (A_n) is, and Σ a_n converges (Proof 3). The second statement is the contrapositive. ∎

**Proof 8 (Σ 1/n² converges).** For n ≥ 2, n² ≥ n(n − 1) > 0, so 1/n² ≤ 1/(n(n − 1)) = 1/(n − 1) − 1/n. Add for k = 2, ..., n: the right side telescopes (each 1/k appears once with each sign, except the ends) to 1 − 1/n. So S_n ≤ 1 + (1 − 1/n) = 2 − 1/n < 2, bounded above, and Σ 1/n² converges (Proof 3). ∎

The same step bounds the error. For N > n, S_N − S_n ≤ (1/n − 1/N) < 1/n, and limits keep ≤, so **the tail after n terms is at most 1/n** (guaranteed). The script checks the bound exactly for n ≤ 2000 and then measures it:

```text
B. sum 1/k^2: S_n <= 2 - 1/n (exact for n = 1..2000), then measured values
  S_n <= 2 - 1/n for n = 1..2000: True
  measured S_(10^6) = 1.644933067
  n      | S_n (measured) | guaranteed bound 2 - 1/n | measured S_(10^6) - S_n | guaranteed tail bound 1/n
      10 |    1.549767731 |              1.900000000 |               9.517e-02 | 1.000e-01
    1000 |    1.643934567 |              1.999000000 |               9.985e-04 | 1.000e-03
```

**Limit comparison.** What if a_n ≤ b_n fails, but a_n/b_n settles down?

**Theorem.** Let a_n, b_n > 0 and a_n/b_n → c with 0 < c < ∞. Then Σ a_n and Σ b_n both converge or both diverge.

**Proof 9.** Take ε = c/2 in the definition: for n ≥ N, c/2 < a_n/b_n < 3c/2, so (c/2) b_n < a_n < (3c/2) b_n. If Σ b_n converges, so does Σ (3c/2) b_n (constant multiple), and Σ a_n converges by comparison. If Σ b_n diverges, Σ (c/2) b_n diverges and comparison shows Σ a_n diverges. ∎

Example: a_n = (n + 1)/n³ and b_n = 1/n². Here a_n/b_n = 1 + 1/n → 1 (sum law), so Σ (n + 1)/n³ converges, because Σ 1/n² does.

---

## 6. Condensation and the p-series

Is Σ 1/(n√n) finite? Comparison with 1/n² points the wrong way (the terms are bigger) and comparison with 1/n says nothing (the terms are smaller than a divergent series). Look only at the terms at the powers of 2.

**Theorem (Cauchy condensation).** Let a₁ ≥ a₂ ≥ ... ≥ 0. Then Σ a_n converges if and only if Σ_{j≥0} 2^j a_{2^j} converges.

**Proof 10.** Let S_n = a₁ + ... + a_n and T_k = Σ_{j=0}^{k} 2^j a_{2^j}. Both are increasing.

1. *Upper bound.* Split 1, ..., 2^{k+1} − 1 into blocks j = 0, ..., k, where block j holds the 2^j indices 2^j, ..., 2^{j+1} − 1. Each term in block j is at most a_{2^j} (decreasing). So for every n < 2^{k+1}: S_n ≤ T_k.
2. *Lower bound.* S_{2^k} = a₁ + Σ_{j=1}^{k} (a_{2^{j−1}+1} + ... + a_{2^j}). The j-th bracket has 2^{j−1} terms, each at least a_{2^j}, so it is at least (1/2) 2^j a_{2^j}. Hence S_{2^k} ≥ a₁ + (1/2) Σ_{j=1}^{k} 2^j a_{2^j} ≥ (1/2) T_k.
3. If (T_k) is bounded above by B, every S_n is at most B (choose k with n < 2^{k+1}), so Σ a_n converges (Proof 3). If (S_n) is bounded above by C, then T_k ≤ 2 S_{2^k} ≤ 2C, so Σ 2^j a_{2^j} converges. ∎

**The p-series.** Take a_n = 1/n^p for a positive integer p, or p = 3/2, where n^{3/2} = n√n uses only the square root of lecture 1. Then 2^j a_{2^j} = (2^{1−p})^j, a geometric series with ratio 2^{1−p} (for p = 3/2 the ratio is 1/√2, because √(2^j) = (√2)^j: both are positive with square 2^j). By Proof 5, for these p, it converges exactly when 2^{1−p} < 1, that is p > 1. So Σ 1/n^{3/2} converges (ratio 1/√2), Σ 1/n² converges (ratio 1/2), and for p = 1 the condensed series is 1 + 1 + 1 + ..., a second proof that the harmonic series diverges. For real p, n^p needs the exponential of lecture 10; the proof is the same. The script checks Proof 10's two inequalities exactly for 1/n and 1/n² up to k = 12, and in floats for 1/(n√n) up to k = 16:

```text
D. Condensation blocks, exact. T_k = sum_{j=0}^{k} 2^j a(2^j); claims S_n <= T_k for n < 2^(k+1), S_(2^k) >= T_k/2
  a_n = 1/n   : both claims hold for k = 0..12: True
  a_n = 1/n^2 : both claims hold for k = 0..12: True
E. a_n = 1/(n*sqrt(n)) (the power 3/2): T_k = sum_{j<=k} (1/sqrt 2)^j, doubles, k = 0..16
  S_n <= T_k and S_(2^k) >= T_k/2 hold for k = 0..16 (float tolerance 1e-9): True
  guaranteed: T_k < 1/(1 - 1/sqrt 2) = 3.414214; measured S_(2^17 - 1) = 2.606851
```

---

## 7. Deep dive: absolute convergence and the alternating series

Terms with both signs can cancel.

**Definition.** Σ a_n **converges absolutely** if Σ |a_n| converges. If Σ a_n converges but Σ |a_n| diverges, it **converges conditionally**.

**Proof 11 (absolute implies convergent).** Let Σ |a_n| converge.

1. By the Cauchy criterion (Proof 2) for Σ |a_n|: for ε > 0 there is N with |a_{m+1}| + ... + |a_n| < ε for n > m ≥ N.
2. By the triangle inequality, |a_{m+1} + ... + a_n| ≤ |a_{m+1}| + ... + |a_n| < ε.
3. By Proof 2 for Σ a_n, the series converges. ∎

**Theorem (Leibniz).** Let c₁ ≥ c₂ ≥ ... ≥ 0 with c_n → 0. Then Σ (−1)^{n+1} c_n converges to some S, and S lies between S_n and S_{n+1} for every n, so **|S − S_n| ≤ c_{n+1}**.

**Proof 12.**

1. *Even sums increase:* S_{2m+2} − S_{2m} = c_{2m+1} − c_{2m+2} ≥ 0. *Odd sums decrease:* S_{2m+1} − S_{2m−1} = −c_{2m} + c_{2m+1} ≤ 0.
2. S_{2m} = S_{2m−1} − c_{2m} ≤ S_{2m−1} ≤ S₁, and S_{2m+1} = S_{2m} + c_{2m+1} ≥ S_{2m} ≥ S₂. By monotone convergence S_{2m} → E and S_{2m−1} → O.
3. S_{2m+1} − S_{2m} = c_{2m+1} → 0, so O − E = 0 by the limit laws and uniqueness. Call the common value S.
4. Given ε, the even sums beyond some N₁ and the odd sums beyond some N₂ are within ε of S; every n ≥ max(N₁, N₂) is even or odd, so S_n → S.
5. *Error.* S_{2m} increases to S, so S_{2m} ≤ S; S_{2m+1} decreases to S, so S ≤ S_{2m+1}. Hence S lies between S_n and S_{n+1} for every n, and |S − S_n| ≤ |S_{n+1} − S_n| = c_{n+1}. ∎

With c_n = 1/n, **Σ (−1)^{n+1}/n converges**, while Σ 1/n diverges: the alternating harmonic series converges conditionally. Also S ≥ S₂ = 1/2 > 0. The script checks the monotonicity and the error bound for n ≤ 2000, using `Decimal(2).ln()` only as a measuring stick for S:

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/12_alternating_and_rearrangement.py
A. Alternating harmonic series S_n = 1 - 1/2 + 1/3 - ... (exact Fractions, n up to 2000)
  even sums increase: True; odd sums decrease: True; S_(2m) < S_(2m+1): True
  |S - S_n| <= 1/(n+1) for n = 1..2000: True
  n    | S_n          | |S - S_n|    | 1/(n+1)
  1000 | 0.6926474306 | 4.997500e-04 | 9.990010e-04
```

🔬 **Section Challenge: check the hypotheses**

**Challenge 1 (Decide):** Does Σ (−1)^n n/(n + 1) converge?

<details><summary>Answer</summary>

No. Leibniz needs c_n → 0, and here c_n = n/(n + 1) = 1 − 1/(n + 1) → 1. The terms do not tend to 0, so the series diverges by Proof 1. ∎

</details>

---

## 8. Deep dive: the ratio and root tests

If consecutive terms have ratio near q < 1, the series should behave like Σ qⁿ (section 3).

**Theorem (ratio test).** Let a_n ≠ 0 for all n (from some index on is enough) and |a_{n+1}|/|a_n| → L, where L is a real number or L = +∞. If L < 1, Σ a_n converges absolutely. If L > 1, it diverges. If L = 1, the test says nothing.

**Proof 13.** *L < 1.* Put q = (1 + L)/2, so L < q < 1. With ε = q − L there is N with |a_{n+1}|/|a_n| < q for n ≥ N.

1. By induction, |a_n| ≤ |a_N| q^{n−N} for n ≥ N.
2. The partial sums of Σ_{n≥N} |a_N| q^{n−N} are at most |a_N|/(1 − q) (Proof 5), so by comparison and tails Σ |a_n| converges.
3. By Proof 11, Σ a_n converges.

*L > 1.* Choose q with 1 < q < L (q = (1 + L)/2 if L is finite, q = 2 if L = ∞). For n ≥ N the ratio exceeds q, so |a_{n+1}| > q |a_n| > |a_n|, so |a_n| ≥ |a_N| > 0. If a_n → 0, keeping ≤ would give 0 ≥ |a_N|, which is false. So a_n does not tend to 0, and Proof 1 gives divergence. ∎

**Theorem (root test).** If |a_n|^{1/n} → L, then Σ a_n converges absolutely when L < 1 and diverges when L > 1; L = 1 says nothing. (Every positive real has a unique positive n-th root; for n = 2 this is [lecture 1, section 3.3](01_Real_Numbers_And_Completeness.md#33-completeness-gives-2-in-ℝ), and for every n it is proved in [lecture 4, section 6.1](04_Continuity_And_The_IVT.md#61-three-consequences) from the intermediate value theorem. The root test is used here on that basis.)

**Proof 14.** Take q as before. *L < 1:* for n ≥ N, |a_n|^{1/n} < q, so |a_n| < qⁿ (the n-th power keeps order on positive numbers); compare with Σ qⁿ, then Proof 11. *L > 1:* for n ≥ N, |a_n| > qⁿ > 1, so a_n does not tend to 0. ∎

**Both tests are silent at L = 1.** Σ 1/n diverges and Σ 1/n² converges, and both have limit 1:

- Ratio: n/(n + 1) = 1 − 1/(n + 1) → 1, and its square → 1 (product law).
- Root: we need n^{1/n} → 1. For n ≥ 2 let c > 0 be the 2n-th root of n, so cⁿ = √n (both are positive with square n) and n^{1/n} = c² (c² is positive and (c²)ⁿ = n). Put c = 1 + h with h ≥ 0 (c < 1 would give cⁿ < 1 ≤ √n). Bernoulli gives √n = (1 + h)ⁿ ≥ 1 + nh, so h ≤ (√n − 1)/n < 1/√n. Then 1 ≤ n^{1/n} = 1 + 2h + h² ≤ 1 + 2/√n + 1/n ≤ 1 + 3/√n. Given ε > 0, take n > 9/ε²: then n^{1/n} − 1 < ε. So n^{1/n} → 1. Then (1/n)^{1/n} = 1/b with b = n^{1/n} ≥ 1, and |1/b − 1| = (b − 1)/b ≤ b − 1 → 0. The root of 1/n² is the square of that, → 1.

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/11_ratio_and_root_tests.py
A. Ratio a_(n+1)/a_n and root a_n^(1/n), measured in doubles
  1/n    (diverges)
      1000 |    0.999001 | 0.993116
  1/n^2  (converges)
      1000 |    0.998003 | 0.986279
  n/2^n  (converges)
      1000 |    0.500500 | 0.503466
B. Finite checks behind the proofs
  n^(1/n) <= 1 + 3/sqrt(n) for n = 2..20000 (float check, tolerance 1e-12): True
  a_n = 2^-n times 2 (n even) or 1 (n odd): ratios a_(n+1)/a_n for n = 1..6: 1, 0.25, 1, 0.25, 1, 0.25
  roots a_n^(1/n) for n = 10, 11, 40: 0.5359, 0.5000, 0.5087
```

The first two ratios at n = 1000 do not say which series diverges. Where L < 1 the test works: for a_n = n/2ⁿ the ratio is 1/2 + 1/(2n) → 1/2, so Σ n/2ⁿ converges absolutely.

| Test | Needs | Concludes | Silent when |
| --- | --- | --- | --- |
| Comparison | 0 ≤ a_n ≤ b_n | the smaller series converges if the bigger one does; the bigger diverges if the smaller does | the inequality points the wrong way |
| Ratio, root | a_n ≠ 0 (ratio); limit L exists, possibly ∞ | absolute convergence if L < 1, divergence if L > 1 | L = 1, or no limit |
| Leibniz | alternating, decreasing to 0 | convergence, error ≤ c_{n+1} | terms do not decrease |

The root test can decide where the ratio test cannot. Let a_n = 2⁻ⁿ (n odd) and 2 · 2⁻ⁿ (n even). The ratios alternate between 1/4 and 1, so they have no limit, but 1/2 ≤ a_n^{1/n} ≤ 2^{1/n}/2 ≤ n^{1/n}/2 → 1/2, so the root test shows convergence.

🔬 **Section Challenge: ratio test**

**Challenge 2 (Prove):** Show that Σ xⁿ/n! converges for every real x, and explain what that says about xⁿ/n! as n grows.

<details><summary>Answer</summary>

For x = 0 every term is 0. Otherwise the ratio of consecutive terms is |x|/(n + 1) → 0 < 1, so the series converges absolutely. By Proof 1 its terms tend to 0: xⁿ/n! → 0 for every x. ∎

</details>

---

## 9. Deep dive: rearranging a conditionally convergent series

Finitely many numbers add up to the same total in any order. Does an infinite sum? Reuse the terms of the alternating harmonic series (sum S > 0, section 7) in a new order: one positive term, then two negative ones.

1 − 1/2 − 1/4 + 1/3 − 1/6 − 1/8 + 1/5 − 1/10 − 1/12 + ...

Group k is 1/(2k − 1) − 1/(2(2k − 1)) − 1/(4k). Every denominator appears exactly once, so this is a **rearrangement**: odd denominators are the positive terms, and an even number 2j is 2(2k − 1) when j is odd and 4k when j is even, exactly one of the two.

**Proof 15 (the new sum is S/2).** Let T_n be the partial sums of the new series.

1. Group k equals 1/(2(2k − 1)) − 1/(4k) = (1/2)(1/(2k − 1) − 1/(2k)).
2. So T_{3m} = (1/2) Σ_{k=1}^{m} (1/(2k − 1) − 1/(2k)) = (1/2) S_{2m}, and S_{2m} → S gives T_{3m} → S/2.
3. T_{3m+1} − T_{3m} = 1/(2m + 1) and T_{3m+2} − T_{3m} = 1/(2m + 1) − 1/(2(2m + 1)) = 1/(2(2m + 1)). Both tend to 0, so T_{3m+1} and T_{3m+2} also tend to S/2, and as in step 4 of Proof 12, T_n → S/2. ∎

Since S > 0, S/2 ≠ S: the same terms, a different sum, and no logarithm was used. The script checks step 2 exactly for m ≤ 1000:

```text
B. Rearrangement: after each positive term 1/(2k-1), take -1/(2(2k-1)) and -1/(4k)
  first 9 terms: 1, -1/2, -1/4, 1/3, -1/6, -1/8, 1/5, -1/10, -1/12
  T_(3m) == S_(2m)/2 exactly, and no denominator used twice, for m = 1..1000: True
  every denominator 1..2000 appears among these 3000 terms: True
```

**Riemann's theorem.** If Σ a_n converges conditionally, then for every real c there is a bijection σ of ℕ with Σ a_{σ(n)} = c. **Proof sketch, not a full proof.** The positive terms alone sum to +∞ and the negative ones to −∞: if one part converged, so would the other (Σ a_n converges), and Σ |a_n| would converge. Build the order greedily: add unused positive terms until the total exceeds c, then unused negative terms until it is below c, and repeat. Each crossing overshoots by at most the last term used, which tends to 0 (Proof 1), and every term is used eventually. The script runs this with target 3/2 (exact arithmetic; the distances are **measured**):

```text
C. Greedy rearrangement towards the target 3/2 (exact Fractions, each term used at most once)
  steps | positives used | negatives used | partial sum  | |sum - 3/2|
     10 |              8 |              2 | 1.2718004218 | 2.282e-01
   3000 |           2502 |            498 | 1.4997681509 | 2.318e-04
```

**A different phenomenon: float order.** Exact finite sums do not depend on order. Floats do, through rounding, not through infinity:

```text
D. Float order (doubles): the same finite sum, added in different orders
  (1e16 + 1.0) + -1e16 = 0.0
  (1e16 + -1e16) + 1.0 = 1.0
  sum of 1/k, k = 1..10^6: forward 14.392726722864989, backward 14.392726722865772, math.fsum 14.392726722865724
```

Every order has the same exact value, so each difference is rounding (1e16 + 1.0 rounds back to 1e16). The rearrangement above is the opposite case: exact arithmetic, and the infinite sum itself changes.

---

## 10. The computer link: how many terms?

A loop has to stop. Two proved bounds say where: the geometric error r^{n+1}/(1 − r) (section 3) and the Leibniz bound c_{n+1} (section 7). The target is an error below 10⁻⁶. "Exact" below means the least n found with `Fraction` arithmetic from the proved error formula.

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/13_error_bounds_how_many_terms.py
A. Geometric series sum_{k>=0} r^k = 1/(1-r); S_n has the terms k = 0..n; exact error = r^(n+1)/(1-r)
  r      | least n with error < 1e-6 (exact) | error at n-1  | error at n    | first n with term r^n < 1e-6 | error there
     1/2 |                                20 | 1.907e-06 | 9.537e-07 |                           20 | 9.537e-07
    9/10 |                               152 | 1.109e-06 | 9.979e-07 |                          132 | 8.208e-06
  99/100 |                              1832 | 1.009e-06 | 9.984e-07 |                         1375 | 9.863e-05

B. Alternating harmonic series: |S - S_n| <= 1/(n+1), which is below 1e-6 once n + 1 > 10^6
  guaranteed n = 1000000; measured error at n = 1000000: 5.000e-07
  measured: first n with error < 1e-6 is 500000; last n up to 1000000 with error >= 1e-6 is 499999
```

The rule "stop at the first n whose last added term is below 10⁻⁶" stops at 132 and 1375 for r = 9/10 and 99/100, with errors 8.2e-06 and 9.9e-05: too early. The Leibniz guarantee is n = 10⁶ (since n + 1 > 10⁶); the measured need is 500000.

After n terms the geometric error is (last term) · r/(1 − r), so a tolerance on the term is a tolerance on the error only when r ≤ 1/2. The worst case applies the same rule to the harmonic series:

```text
C. A stopping rule 'stop at the first n whose last added term is below 1e-6' on the harmonic series
  the rule stops at n = 1000001; H(n) = 14.392728
  measured H(10^7) = 16.695311, which is 2.302584 larger
```

The rule stops, though the series has no sum. **A stopping rule must use a proved bound on the tail** (geometric, Leibniz, or the 1/n bound of Proof 8), not the size of the last term.

---

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "The terms are below 10⁻⁶, so the sum is settled." | The harmonic partial sum rose by 2.30 between n = 10⁶ and n = 10⁷ (section 10). |

## Key terms

Terms are defined in bold where they first appear; no term needs a separate entry.

## Self-test

Answer first, then open the answers.

1. Show that Σ (2n + 1)/(n²(n + 1)²) converges and find its exact sum. Hint: write the term as a difference.
2. Classify Σ (−1)^{n+1}/√n as absolutely convergent, conditionally convergent or divergent, and say how many terms Leibniz guarantees for an error below 10⁻³.

<details><summary>Answers with reasons</summary>

1. (2n + 1)/(n²(n + 1)²) = 1/n² − 1/(n + 1)², since (n + 1)² − n² = 2n + 1. The partial sum is 1 − 1/(n + 1)², which tends to 1 by the limit laws. The sum is exactly 1.
2. 1/√n ≥ 1/n, so the absolute series diverges by comparison with Proof 6. The terms 1/√n decrease to 0, so Leibniz gives convergence: conditional. The error is at most 1/√(n + 1) < 10⁻³ when n + 1 > 10⁶, so n = 10⁶ terms are guaranteed enough.

</details>

**The lecture on one page.**

- Decide in this order: does a_n → 0 (if not, divergence)? Are the terms nonnegative (then bounded partial sums decide, through comparison, condensation, ratio or root)? Do the signs alternate with decreasing terms (Leibniz)? Otherwise use the Cauchy criterion.
- For nonnegative terms, existence comes from bounded partial sums; with signs it needs the Cauchy criterion or a structure such as Leibniz.

**Next:** lecture 4, continuity and the intermediate value theorem (not written yet).
