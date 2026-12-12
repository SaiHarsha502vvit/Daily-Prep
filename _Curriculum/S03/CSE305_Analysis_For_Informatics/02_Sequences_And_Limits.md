> **Navigation**: [Course map](README.md) | Previous: [lecture 1, real numbers and completeness](01_Real_Numbers_And_Completeness.md) | Next: lecture 3, series (not written yet) | Demos: [labs/lecture_demos](labs/lecture_demos/)

# Lecture 2: Sequences and limits

| | |
| --- | --- |
| **Why this matters** | An iterative method (Heron, Newton, gradient descent) produces a sequence of numbers, and "it converges" is a claim about all the infinitely many terms at once. This lecture makes that claim precise, proves it for real iterations, and measures how fast they get there. |
| **What you can do afterwards** | (1) Prove a limit from the ε-N definition with an explicit N, and prove divergence. (2) Use the limit laws, squeeze and monotone convergence, and prove the last from completeness. (3) Show that Heron's iteration converges to √2 and that (1 + 1/n)^n converges. (4) Explain Bolzano-Weierstrass and Cauchy sequences, and why a Cauchy sequence of rationals can lack a limit in ℚ. (5) Tell a constant digit rate from a doubling one. |
| **You need** | [Lecture 1](01_Real_Numbers_And_Completeness.md): supremum, completeness, Archimedean property, nested intervals. |
| **Time and route** | Core path: sections 1 to 5, about 140 minutes. Deep dive: sections 6 to 8 (Bolzano-Weierstrass, Cauchy, rates), about 80 minutes. Practice (two challenges and the self-test): 40 minutes. |
| **Verified on** | `python --version` gives Python 3.13.14 on Windows; standard library only, `PYTHONDONTWRITEBYTECODE=1`, nothing installed or downloaded. Four scripts, [`05`](labs/lecture_demos/05_iteration_and_limits.py) to [`08`](labs/lecture_demos/08_rate_of_convergence.py), were run and every computed number in the text comes from their output. The proofs were checked by hand; the scripts test finitely many cases and prove nothing. |

## Before you start

- **From lecture 1.** [Completeness](01_Real_Numbers_And_Completeness.md#31-the-axiom-and-what-it-demands): every nonempty set bounded above has a supremum. [Supremum, characterization (ii)](01_Real_Numbers_And_Completeness.md#2-bounds-supremum-and-infimum): s = sup A when s is an upper bound and for every ε > 0 some a in A has a > s - ε. [Archimedean property](01_Real_Numbers_And_Completeness.md#41-the-archimedean-property): for every ε > 0 some N in ℕ has N > 1/ε. [Nested intervals](01_Real_Numbers_And_Completeness.md#51-nested-intervals): closed intervals I₁ ⊇ I₂ ⊇ ... have a common point in ℝ.
- **Triangle inequality.** |x + y| ≤ |x| + |y|, so |x - z| ≤ |x - y| + |y - z|.
- **Notation.** A **sequence** is a list a₁, a₂, a₃, ... written (a_n); a sequence may also start at n = 0. ℕ = {1, 2, 3, ...}.

## The big picture

Run an iteration and you get a sequence x₀, x₁, x₂, ... and the question "does it settle?" is about all the terms at once. The ε-N definition makes it precise. With it we prove small limits, then build tools: limit laws, squeezing, and the monotone convergence theorem, which uses completeness to show that a limit exists without knowing its value. A bounded sequence always has a convergent subsequence, and a sequence converges in ℝ exactly when its terms bunch up (Cauchy). The last section measures how many digits two iterations gain per step.

```mermaid
flowchart LR
    I["Iteration x_(n+1) = g(x_n)"] -->|"needs a precise 'settles'"| D["Definition: eps-N"]
    D -->|"at most one limit, always bounded"| B["Basic facts"]
    B -->|"sum, product, squeeze"| T["Tools"]
    C["Completeness (lecture 1)"] -->|"sup of the terms"| M["Monotone convergence"]
    M -->|"decreasing, bounded below"| H["Heron converges to sqrt 2"]
    C -->|"nested intervals"| W["Bolzano-Weierstrass"]
    W -->|"subsequence plus Cauchy"| K["Cauchy iff convergent in R"]
    H -->|"error squares each step"| R["Rate of convergence"]
```

**How to read this diagram.** Start at the top left; each arrow names what links two boxes, and the last arrow leads to section 8.

---

## 1. An iteration is a sequence

You want √2 and you have only +, × and ÷ on fractions. Heron's idea: if x is too big, then 2/x is too small, so average them. Start at x₀ = 2 and repeat x_{n+1} = (x_n + 2/x_n)/2. Lecture 1 used another map, f(y) = (2y + 2)/(y + 2), started at y₀ = 1. Run both with exact fractions.

```text
$ cd _Curriculum/S03/CSE305_Analysis_For_Informatics
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/05_iteration_and_limits.py
A. Two iterations, exact Fractions (error measure: x^2 - 2)
  n | Heron x_n (from 2)       | x_n^2 - 2 | map f y_n (from 1) | y_n^2 - 2
  0 |                         2 |  2.00e+00 |                  1 |  -1.00e+00
  1 |                       3/2 |  2.50e-01 |                4/3 |  -2.22e-01
  2 |                     17/12 |  6.94e-03 |                7/5 |  -4.00e-02
  3 |                   577/408 |  6.01e-06 |              24/17 |  -6.92e-03
  4 |             665857/470832 |  4.51e-12 |              41/29 |  -1.19e-03
  5 | 886731088897/627013566048 |  2.54e-24 |             140/99 |  -2.04e-04
```

Both columns head toward 2, Heron much faster (section 8). "Heads toward" is a picture, so we need a definition. Note that no x_n has x_n² = 2 (lecture 1, Fact 1): the target is not one of the terms.

---

## 2. The definition of a limit

### 2.1 The ε-N game

Someone gives you a tolerance, say 0.001. You must name a step after which every term is within 0.001 of the target. If you can do this for every tolerance, the target is the limit.

**Definition.** The sequence (a_n) **converges** to the real number L, written a_n → L or lim a_n = L, if

> for every ε > 0 there is N in ℕ such that for all n ≥ N: |a_n - L| < ε.

The order of the quantifiers matters. N is chosen after ε and may depend on it (smaller ε usually needs larger N). The reversed order, "there is N such that for every ε", would force a_n = L from some N on. A sequence that does not converge to any real number **diverges**.

### 2.2 Proof that 1/n → 0

**Proof 1.** Let ε > 0.

1. By the Archimedean property ([lecture 1, section 4.1](01_Real_Numbers_And_Completeness.md#41-the-archimedean-property)) there is N in ℕ with N > 1/ε.
2. Let n ≥ N. Then 1/n ≤ 1/N, and N > 1/ε gives 1/N < ε.
3. So |1/n - 0| = 1/n < ε for all n ≥ N. ∎

The terms never equal 0, and that is allowed: the definition asks for closeness, not arrival. The script tries N = floor(1/ε) + 1, the least natural number above 1/ε, on n = N to N + 2999 (a sample; Proof 1 covers all n ≥ N).

```text
B. 1/n -> 0 with N(eps) = floor(1/eps) + 1
  eps =      1/10  N =       11  |1/n - 0| < eps for n = N..N+2999: True
  eps =    1/1000  N =     1001  |1/n - 0| < eps for n = N..N+2999: True
  eps = 1/1000000  N =  1000001  |1/n - 0| < eps for n = N..N+2999: True
```

### 2.3 Proof that (n + 1)/(2n + 3) → 1/2

Work backwards from what you want, then write the proof forwards. The distance is

|(n+1)/(2n+3) - 1/2| = |2(n+1) - (2n+3)| / (2(2n+3)) = 1/(4n + 6).

We want 1/(4n + 6) < ε. That holds when 4n + 6 > 1/ε, and it is enough that 4n > 1/ε, that is n > 1/(4ε).

**Proof 2.** Let ε > 0.

1. Choose N in ℕ with N > 1/(4ε) (Archimedean property).
2. Let n ≥ N. Then 4n + 6 > 4n ≥ 4N > 1/ε.
3. So |(n+1)/(2n+3) - 1/2| = 1/(4n+6) < ε. ∎

**Predict, then run.** For ε = 1/1000 the recipe N = floor(1/(4ε)) + 1 gives N = 251. Is that the smallest step that works? Guess, then run.

```text
C. (n+1)/(2n+3) -> 1/2 with N(eps) = floor(1/(4 eps)) + 1
  eps       | N formula | least N (search) | n = N..N+2999 all within eps
       1/10 |         3 |                2 | True
      1/100 |        26 |               24 | True
     1/1000 |       251 |              249 | True
  1/1000000 |    250001 |           249999 | True
```

The least N is 249, not 251. The proof claims one N that works, not the best: step 2 threw away the 6 in 4n + 6. The search takes the first n within ε, which is the least N because 1/(4n+6) decreases as n grows. The formula is sufficient, not exact.

**In short:** to prove a limit, solve |a_n - L| < ε for n, throw away what you do not need, and name an N from the result.

### 2.4 Proof that (-1)^n diverges

The terms alternate between -1 and 1. No single L can be close to both.

**Proof 3.** Let L be any real number and ε = 1. We show that no N works.

1. By the triangle inequality, 2 = |1 - (-1)| ≤ |1 - L| + |L - (-1)|. So at least one of |1 - L| and |-1 - L| is at least 1. Call the corresponding value s, so s is 1 or -1 and |s - L| ≥ 1.
2. The value s occurs as a term for arbitrarily large n (every second term).
3. So for every N there is n ≥ N with |a_n - L| ≥ 1 = ε. The condition fails for ε = 1, whatever N is, so a_n does not converge to L.
4. L was arbitrary, so (a_n) converges to no real number. ∎

🔬 **Section Challenge: limit from the definition**

**Challenge 1 (Prove):** Show that if a_n → L, then |a_n| → |L|. Hint: compare ||a_n| - |L|| with |a_n - L|.

<details><summary>Answer</summary>

By the triangle inequality, |a_n| ≤ |a_n - L| + |L|, so |a_n| - |L| ≤ |a_n - L|. Swapping the roles, |L| - |a_n| ≤ |a_n - L|. Together ||a_n| - |L|| ≤ |a_n - L|. Given ε > 0, take N from the definition of a_n → L; for n ≥ N, ||a_n| - |L|| ≤ |a_n - L| < ε. ∎

</details>

---

## 3. Two basic facts: one limit, and bounded

You compute a limit with a script and get a number. Could another number be a limit of the same sequence? And does a convergent sequence stay in a finite range? Both answers are yes.

**Theorem (uniqueness).** A sequence has at most one limit.

**Proof 4.** Suppose a_n → L and a_n → M with L ≠ M.

1. Put ε = |L - M|/2 > 0.
2. There are N₁ and N₂ with |a_n - L| < ε for n ≥ N₁ and |a_n - M| < ε for n ≥ N₂.
3. For n ≥ max(N₁, N₂), the triangle inequality gives |L - M| ≤ |L - a_n| + |a_n - M| < 2ε = |L - M|.
4. That says |L - M| < |L - M|, which is impossible. So L = M. ∎

A sequence is **bounded** if some K has |a_n| ≤ K for all n. This means bounded above and below, as in lecture 1.

**Theorem.** A convergent sequence is bounded.

**Proof 5.** Let a_n → L.

1. Take ε = 1 and the matching N: for n ≥ N, |a_n - L| < 1, so |a_n| ≤ |a_n - L| + |L| < |L| + 1.
2. Only the terms a₁, ..., a_{N-1} are left, and there are finitely many.
3. Let K = max(|a₁|, ..., |a_{N-1}|, |L| + 1). Then |a_n| ≤ K for all n. ∎

The converse is false: (-1)^n is bounded by 1 and diverges (Proof 3). Bounded is necessary for convergence and not sufficient. Section 6 shows what boundedness does give.

Two small facts come with the definition and are used below.

- **Tails.** If a_n → L, then a_{n+1} → L. The same N works, because n + 1 ≥ N whenever n ≥ N.
- **Limits keep non-strict inequalities.** If a_n ≥ c for all n and a_n → L, then L ≥ c. (Suppose L < c. With ε = c - L > 0 and its N, a_N < L + ε = c, contradicting a_N ≥ c.) Strict inequalities do not survive: 1/n > 0 for all n, but the limit is 0.

---

## 4. Limit laws and the squeeze theorem

Is lim (a_n + b_n) the sum of the limits? Is lim (a_n · b_n) the product? The laws below hold for a_n → a and b_n → b.

| Law | Statement | What it needs |
| --- | --- | --- |
| Sum | a_n + b_n → a + b | both limits exist (Proof 6) |
| Constant multiple | c · a_n → c · a | c a fixed real |
| Product | a_n · b_n → a · b | both limits exist (Proof 7) |

The constant multiple is the product law with a constant sequence. The quotient law (needs b ≠ 0) is not used in this lecture; it follows from the product law and 1/b_n → 1/b, where |1/b_n - 1/b| < 2|b_n - b|/b² once |b_n| > |b|/2.

**Proof 6 (sum law).** Let ε > 0. Take N₁, N₂ with |a_n - a| < ε/2 for n ≥ N₁ and |b_n - b| < ε/2 for n ≥ N₂. For n ≥ max(N₁, N₂), |(a_n + b_n) - (a + b)| ≤ |a_n - a| + |b_n - b| < ε. ∎

**Proof 7 (product law).** Let a_n → a and b_n → b. We want |a_n b_n - ab| small.

1. Write a_n b_n - ab = a_n (b_n - b) + b (a_n - a). Check by expanding: a_n b_n - a_n b + b a_n - ba = a_n b_n - ab. So |a_n b_n - ab| ≤ |a_n| |b_n - b| + |b| |a_n - a|.
2. A convergent sequence is bounded (Proof 5): |a_n| ≤ K for all n, for some K > 0. Put C = K + |b| > 0.
3. Let ε > 0. By the definitions there are N₁, N₂ with |b_n - b| < ε/(2C) for n ≥ N₁ and |a_n - a| < ε/(2C) for n ≥ N₂.
4. For n ≥ max(N₁, N₂): |a_n b_n - ab| < K · ε/(2C) + |b| · ε/(2C) = (K + |b|) ε/(2C) = ε/2 < ε. ∎

Step 2 is needed because a_n multiplies something small, and without a bound on a_n the product could still be large.

**Theorem (squeeze).** If a_n ≤ c_n ≤ b_n for all n, and a_n → L and b_n → L, then c_n → L.

**Proof 8.** Let ε > 0. Take N₁, N₂ with |a_n - L| < ε for n ≥ N₁ and |b_n - L| < ε for n ≥ N₂. For n ≥ max(N₁, N₂), L - ε < a_n ≤ c_n ≤ b_n < L + ε, so |c_n - L| < ε. ∎

Example: -1/n ≤ (-1)^n/n ≤ 1/n for all n, and both outer sequences tend to 0 (Proof 1 and the constant multiple law). So (-1)^n/n → 0, although (-1)^n alone diverges.

---

## 5. Monotone sequences: limits that exist without being computed

Every proof so far needed the limit L in advance. For Heron's iteration you want a reason to believe a limit exists: the terms only go down, and they cannot go below a floor.

A sequence is **increasing** if a_n ≤ a_{n+1} for all n and **decreasing** if a_n ≥ a_{n+1} for all n; **monotone** means one of the two.

**Theorem (monotone convergence).** An increasing sequence that is bounded above converges, and its limit is sup {a_n}. A decreasing sequence that is bounded below converges, and its limit is inf {a_n}.

**Proof 9.** Let (a_n) be increasing and bounded above.

1. The set {a_n : n in ℕ} is nonempty and bounded above, so s = sup {a_n} exists by completeness ([lecture 1, section 3.1](01_Real_Numbers_And_Completeness.md#31-the-axiom-and-what-it-demands)).
2. Let ε > 0. By the characterization of the supremum ([lecture 1, section 2](01_Real_Numbers_And_Completeness.md#2-bounds-supremum-and-infimum), (ii)) there is N with a_N > s - ε.
3. For n ≥ N: a_n ≥ a_N > s - ε because the sequence is increasing, and a_n ≤ s because s is an upper bound.
4. So s - ε < a_n ≤ s, hence |a_n - s| < ε for all n ≥ N. So a_n → s.
5. For a decreasing sequence bounded below, apply this to (-a_n), which is increasing and bounded above, and use inf A = -sup(-A). The negation carries limits (the constant multiple law with c = -1). ∎

In ℚ the statement is false: the Heron sequence below is decreasing and bounded below in ℚ and has no limit in ℚ.

### 5.1 Heron's sequence converges to √2

Let x₀ = 2 and x_{n+1} = (x_n + 2/x_n)/2. Every x_n is a positive rational (induction: a positive rational plus a positive rational is positive).

**Step 1: an exact identity.** For x > 0,

((x + 2/x)/2)² - 2 = (x² + 4 + 4/x²)/4 - 2 = (x² - 4 + 4/x²)/4 = (x - 2/x)²/4 = (x² - 2)² / (4x²).

So x_{n+1}² - 2 = (x_n² - 2)² / (4x_n²) ≥ 0. Together with x₀² = 4 ≥ 2, this gives **x_n² ≥ 2 for all n**, hence x_n > 1.

**Step 2: decreasing.** x_{n+1} - x_n = (2/x_n - x_n)/2 = (2 - x_n²)/(2x_n) ≤ 0 by Step 1.

**Step 3: convergence.** The sequence is decreasing and bounded below by 1, so by Proof 9 it converges to some L, and L ≥ 1 by "limits keep non-strict inequalities".

**Step 4: the limit.** Multiply x_{n+1} = (x_n + 2/x_n)/2 by 2x_n: 2 x_n x_{n+1} = x_n² + 2. Now x_n → L and x_{n+1} → L (tails), so by the product and constant multiple laws the left side tends to 2L², and by the product and sum laws the right side tends to L² + 2. By uniqueness 2L² = L² + 2, so L² = 2. With L ≥ 1 > 0, L = √2.

The script checks the identity and the monotonicity on the first terms; they are not part of the proof:

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/06_monotone_sequences.py
A. Heron from x_0 = 2: x_n^2 - 2 >= 0 and x_{n+1} <= x_n, exactly
  all x_n^2 - 2 >= 0 for n = 0..12: True
  all x_(n+1) <= x_n for n = 0..11: True
  identity x_(n+1)^2 - 2 = (x_n^2 - 2)^2 / (4 x_n^2) holds for n = 0..12: True
  smallest term x_12 > 1: True ; digits of numerator of x_12: 1568
```

**In short:** decreasing and bounded below is a certificate that a real limit exists; the limit is then found from the recursion.

### 5.2 The sequence (1 + 1/n)^n converges

Let e_n = (1 + 1/n)^n. For a few n the script shows the terms rising; the last two lines test only n up to 300, and the proof covers all n.

```text
B. e_n = (1 + 1/n)^n, exact Fractions
  n =    1: e_n = 2.0000000000
  n =    2: e_n = 2.2500000000
  n =    5: e_n = 2.4883200000
  n =   10: e_n = 2.5937424601
  n =  100: e_n = 2.7048138294
  n = 1000: e_n = 2.7169239322
  e_n < e_(n+1) for n = 1..299: True
  all e_n < 3 for n = 1..300: True
```

**Proof 10.** By the binomial theorem, and because C(n,k) = n(n-1)...(n-k+1)/k!,

e_n = Σ_{k=0}^{n} C(n,k)/n^k = Σ_{k=0}^{n} (1/k!) · (1 - 0/n)(1 - 1/n) ... (1 - (k-1)/n).

1. *Increasing.* For fixed k ≤ n, each factor (1 - j/n) with 0 ≤ j ≤ k - 1 is at most (1 - j/(n+1)), and all factors are positive. So the k-th term of e_n is at most the k-th term of e_{n+1}. Also e_{n+1} has one more term (k = n + 1), which is positive. So e_n < e_{n+1}.
2. *Bounded above.* Each product of factors is at most 1, so e_n ≤ Σ_{k=0}^{n} 1/k!. By induction k! ≥ 2^{k-1} for k ≥ 1 (1! = 1 = 2⁰, and (k+1)! = (k+1) k! ≥ 2 · 2^{k-1} = 2^k). So e_n ≤ 1 + Σ_{k=1}^{n} 2^{-(k-1)} = 1 + (2 - 2^{-(n-1)}) < 3.
3. Increasing and bounded above by 3, so e_n converges (Proof 9), to a limit that is at most 3 and at least e₁ = 2. ∎

The limit is called e. This lecture proves only that it exists and lies in [2, 3]; that it equals the sum of 1/k! (2.71828...) is for a later lecture.

🔬 **Section Challenge: a limit found by monotonicity**

**Challenge 2 (Prove):** Let a₁ = 1 and a_{n+1} = √(2 + a_n). Show that (a_n) converges and find its limit.

<details><summary>Answer</summary>

*Bounded:* a₁ = 1 < 2, and if a_n < 2 then a_{n+1}² = 2 + a_n < 4, so a_{n+1} < 2. By induction a_n < 2 for all n. *Increasing:* a_{n+1}² - a_n² = 2 + a_n - a_n² = (2 - a_n)(1 + a_n) > 0, and both terms are positive, so a_{n+1} > a_n. By Proof 9 the sequence converges to some L with 1 ≤ L ≤ 2 (limits keep non-strict inequalities). Taking limits in a_{n+1}² = 2 + a_n gives L² = 2 + L, so (L - 2)(L + 1) = 0, and L > 0 gives L = 2. ∎

</details>

---

## 6. Deep dive: subsequences and Bolzano-Weierstrass

The sequence (-1)^n does not converge, yet it contains two that do: the terms at even n (all 1) and at odd n (all -1). Can you always find a convergent piece inside a bounded sequence? Yes.

A **subsequence** of (a_n) is a sequence a_{n₁}, a_{n₂}, a_{n₃}, ... with n₁ < n₂ < n₃ < .... Since the indices are strictly increasing whole numbers, n_k ≥ k for all k (induction: n₁ ≥ 1, and n_{k+1} > n_k ≥ k gives n_{k+1} ≥ k + 1).

**Fact.** If a_n → L, every subsequence also tends to L. (Given ε, take N from the definition. For k ≥ N, n_k ≥ k ≥ N, so |a_{n_k} - L| < ε.)

**Theorem (Bolzano-Weierstrass).** Every bounded sequence of real numbers has a convergent subsequence.

The idea: a bounded sequence lives in a closed interval. Cut it in half. One half must still hold infinitely many terms. Cut that half, and so on. The nested intervals close in on a point, and we pick one term from each.

**Proof 11.** Let |a_n| ≤ M for all n, with M > 0.

1. Let I₁ = [-M, M]. It contains a_n for infinitely many n (in fact all n).
2. Given I_k = [l, r] containing a_n for infinitely many n, split it into [l, m] and [m, r] with m = (l + r)/2. If each half contained a_n for only finitely many n, the union I_k would too. So at least one half contains a_n for infinitely many n; call it I_{k+1}. Its length is half the length of I_k.
3. The intervals I₁ ⊇ I₂ ⊇ ... are nested and closed, so by the nested interval theorem ([lecture 1, section 5.1](01_Real_Numbers_And_Completeness.md#51-nested-intervals)) some x lies in all of them. The length of I_k is 2M/2^{k-1}.
4. Choose n₁ with a_{n₁} in I₁. Having chosen n_k, the interval I_{k+1} holds infinitely many terms, so choose n_{k+1} > n_k with a_{n_{k+1}} in I_{k+1}.
5. Both a_{n_k} and x lie in the closed interval I_k, so they differ by at most its length: |a_{n_k} - x| ≤ 2M/2^{k-1}.
6. Let ε > 0. Choose N > 2M/ε. Since 2^{k-1} ≥ k (induction), for k ≥ N we get 2^{k-1} ≥ N > 2M/ε, so 2M/2^{k-1} < ε. Then |a_{n_k} - x| < ε. So a_{n_k} → x. ∎

Run the halving on a_n = (-1)^n + 1/n in your head: the even terms (1 + 1/n) sit in [0, 2], the odd terms (-1 + 1/n) in [-2, 0], and either half can be kept at step 1. If you keep the left one, the intervals close in on -1 and the chosen terms are the odd ones.

🔬 **Section Challenge: using the theorem**

**Challenge 3 (Prove):** Let (a_n) be bounded, and suppose every convergent subsequence of (a_n) has the limit L. Show that a_n → L.

<details><summary>Answer</summary>

Suppose not. Then there is ε > 0 such that |a_n - L| ≥ ε for infinitely many n (otherwise some N would work). Those infinitely many terms form a bounded subsequence. By Bolzano-Weierstrass it has a convergent subsequence, with limit M. All its terms satisfy |a_n - L| ≥ ε, so by "limits keep non-strict inequalities" (applied to |a_n - L|, Challenge 1) |M - L| ≥ ε, so M ≠ L. But it is also a convergent subsequence of (a_n), whose limit must be L. Contradiction. ∎

</details>

---

## 7. Deep dive: Cauchy sequences

Your loop does not know the limit; it sees only the distances between terms. Is "the terms get close to each other" enough for a limit to exist?

**Definition.** (a_n) is a **Cauchy sequence** if for every ε > 0 there is N such that for all m, n ≥ N: |a_m - a_n| < ε.

Compare with convergence: the target L is gone, and only the terms appear. Three facts, all by the triangle inequality or the tools above.

**Proof 12 (convergent implies Cauchy).** Let a_n → L and ε > 0. Take N with |a_n - L| < ε/2 for n ≥ N. For m, n ≥ N, |a_m - a_n| ≤ |a_m - L| + |L - a_n| < ε. ∎

**Proof 13 (Cauchy implies bounded).** Take ε = 1 and its N. For n ≥ N, |a_n| ≤ |a_N| + |a_n - a_N| < |a_N| + 1. With the finitely many terms before N, the sequence is bounded as in Proof 5. ∎

**Proof 14 (Cauchy implies convergent in ℝ).** Let (a_n) be Cauchy.

1. It is bounded (Proof 13), so Bolzano-Weierstrass gives a subsequence a_{n_k} → x.
2. Let ε > 0. Take N so that |a_m - a_n| < ε/2 for m, n ≥ N. Since a_{n_k} → x there is K₀ with |a_{n_k} - x| < ε/2 for k ≥ K₀. Take k ≥ max(N, K₀); then n_k ≥ k ≥ N too.
3. For n ≥ N: |a_n - x| ≤ |a_n - a_{n_k}| + |a_{n_k} - x| < ε/2 + ε/2 = ε. So a_n → x. ∎

```mermaid
flowchart TD
    M["Monotone and bounded"] -->|"Proof 9: sup of the terms"| V["Convergent in R"]
    V -->|"Proof 5"| B["Bounded"]
    V -->|"Proof 12"| K["Cauchy"]
    K -->|"Proof 13"| B
    B -->|"Bolzano-Weierstrass: a convergent subsequence"| S["Subsequence converges"]
    K -->|"Proof 14: subsequence plus Cauchy"| V
```

**How to read this diagram.** An arrow means "implies", with the proof that gives it. Start at "Convergent in R": it implies bounded and Cauchy, and the arrows lead back from Cauchy to convergent. Notice that no arrow leads from "Bounded" to "Convergent".

In ℝ, "Cauchy" and "convergent" are the same. In ℚ they are not, because Proof 14 used Bolzano-Weierstrass and that used nested intervals, which fail in ℚ ([lecture 1, section 5.1](01_Real_Numbers_And_Completeness.md#51-nested-intervals)). Heron's sequence is the example. It converges in ℝ (section 5.1), so it is Cauchy by Proof 12. The Cauchy condition mentions only distances between terms, so it means the same in ℚ. Every term is rational. A limit in ℚ would also be a real limit, so by uniqueness it would be √2, which is not rational. So **Heron's sequence is a Cauchy sequence in ℚ with no limit in ℚ.** The script shows the tail spread, max - min over the terms from N on:

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/07_cauchy_and_subsequences.py
A. Heron in Q: the tail spread max |x_m - x_n| over m, n >= N (terms x_0..x_8, exact)
  N = 0: spread = 5.858e-01
  N = 1: spread = 8.579e-02
  N = 2: spread = 2.453e-03
  N = 3: spread = 2.124e-06
  N = 4: spread = 1.595e-12
  N = 5: spread = 8.993e-25
  every x_n is a rational, and x_n^2 - 2 > 0 for all of them: True
```

A finite window is evidence, not a certificate; for Heron, self-test question 3 turns a consecutive difference into an error bound.


---

## 8. The computer link: how fast does it converge?

Both Heron and bisection reach √2. Which needs fewer steps? Define the measurement first.

**What is measured.** R is √2 truncated to 3000 decimal places by integer square root, computed exactly, so |R - √2| ≤ 10^-3000. For an exact rational t, the **correct digits** of t are the largest k with |t - R| < 10^-k. This is a measurement against R, valid while the error is far above 10^-3000, which holds in every row. Heron's x_n starts at x₀ = 2. For bisection on [1, 2] with the invariant lo² < 2 < hi², the table uses the left end lo_n after n steps. The script counts steps, not seconds.

**Predict, then run.** After 10 steps, about how many correct digits does each method have? Guess both before you read on.

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/08_rate_of_convergence.py
A. Correct decimal digits of x_n (Heron) and of lo_n (bisection), n steps
  n | Heron digits | bisection digits
   0 |            0 |                0
   1 |            1 |                0
   2 |            2 |                0
   3 |            5 |                1
   4 |           11 |                1
   5 |           24 |                2
   6 |           48 |                2
   7 |           97 |                3
   8 |          195 |                3
   9 |          391 |                3
  10 |          783 |                3

B. Heron: digits(x_(n+1)) / digits(x_n) for n = 4..9
  2.18, 2.00, 2.02, 2.01, 2.01, 2.00

C. Exact identity behind it: x_(n+1)^2 - 2 = (x_n^2 - 2)^2 / (4 x_n^2), n = 0..7
  holds for all 8 steps: True

D. First step n at which the measured error is below 10^-16 (16 correct digits)
  Heron x_n: n = 5
  bisection lo_n: n = 53
```

**What happened.** After 10 steps Heron has 783 correct digits and bisection has 3. Bisection's width is exactly 2^-n: one bit, about 0.301 digits, per step. Heron's digits roughly double per step, and the ratios in block B approach 2.

**Why it doubles (proof).** Put ε_n = x_n - √2. Step 1 of section 5.1 gave x_n² ≥ 2, so ε_n ≥ 0, and ε_n > 0 because x_n is rational and √2 is not (lecture 1, Fact 1).

x_{n+1} - √2 = (x_n + 2/x_n - 2√2)/2 = (x_n² + 2 - 2√2 x_n)/(2x_n) = (x_n - √2)²/(2x_n),

so ε_{n+1} = ε_n² / (2x_n) < ε_n²/2, because x_n > 1. If ε_n < 10^-d (d correct digits), then ε_{n+1} < 10^-2d / 2 < 10^-2d: **at least 2d correct digits**. Every row of block A satisfies this (for example 24 digits give at least 48 and the table shows 48; 195 gives at least 390 and the table shows 391). When the error is squared at each step, the iteration has **quadratic convergence**; bisection, whose error bound halves at each step, has **linear convergence**.

| Method | Error after n steps | Digits per step | Steps guaranteed for error < 10^-16 | Steps measured (block D) |
| --- | --- | --- | --- | --- |
| Bisection | at most 2^-n | about 0.3, fixed | 54 (2^53 < 10^16 < 2^54, by hand) | 53 |
| Heron | ε_{n+1} < ε_n²/2 | at least doubles | 5 (11 digits at n = 4 give at least 22 at n = 5) | 5 |

Quadratic convergence is the reason Newton's method, of which Heron's iteration is the case for x² - 2, is the standard tool for roots (the derivative of lecture 5 gives the general rule). The price is hidden in the step count: a Heron step needs a division, and with exact fractions the numbers double in length. Here you only count digits; comparing growth rates by limits of ratios is lecture 6.

---

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "The distance to L shrinks at every step, so a_n → L." | The sequence 1/n gets closer to -1 at every step (distance 1 + 1/n decreases) and converges to 0. The definition needs distances that go below every ε. |
| "Consecutive terms get closer, so the sequence converges." | a_n = √n has a_{n+1} - a_n = 1/(√(n+1) + √n) → 0 and is unbounded, so it diverges. |
| "a_n ≤ c_n ≤ b_n, so c_n converges."  | Only when both outer sequences have the same limit: a_n = -1 and b_n = 1 allow c_n = (-1)^n. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Linear convergence** | the error bound shrinks by a fixed factor per step, as in bisection (section 8) |
| **Quadratic convergence** | the new error is at most a constant times the square of the old one (section 8) |

## Self-test

Answer first, then open the answers.

1. Swap the quantifiers: "there is N such that for every ε > 0 and every n ≥ N, |a_n - L| < ε". Which sequences satisfy it?
2. Let a_n → 0 and let (b_n) be bounded but not known to converge. Show that a_n b_n → 0. Why does the product law not apply?
3. Heron's loop stops when |x_n - x_{n+1}| < 10^-6. Using x_n - x_{n+1} = ε_n (x_n + √2)/(2x_n), bound the error ε_{n+1} of the value you return.

<details><summary>Answers with reasons</summary>

1. For n ≥ N the condition gives |a_n - L| < ε for every ε > 0, so |a_n - L| = 0. The sequences that satisfy it are those with a_n = L from some N on. The correct order lets N grow as ε shrinks.
2. Take K > 0 with |b_n| ≤ K for all n. Given ε > 0, take N with |a_n| < ε/K for n ≥ N. Then |a_n b_n| ≤ |a_n| K < ε. The product law needs both limits to exist, and b_n need not converge, for example b_n = (-1)^n.
3. (x_n + √2)/(2x_n) = 1/2 + √2/(2x_n) ≥ 1/2, so x_n - x_{n+1} ≥ ε_n/2, that is ε_n ≤ 2(x_n - x_{n+1}) < 2 · 10^-6. By the identity of section 8, ε_{n+1} < ε_n²/2 < 2 · 10^-12. The returned value has about twice as many correct digits as the test tolerance.

</details>

**The lecture on one page.**

- Completeness enters through the supremum (monotone convergence), nested intervals (Bolzano-Weierstrass) and the Archimedean property (every ε-N choice of N); everything else is the triangle inequality and algebra.
- Without a known limit, certify existence with monotone-and-bounded or with Cauchy. Both fail to give a limit in ℚ (Heron).
- Measure convergence by digits per step: bisection gains a constant number, Heron's error is squared (ε_{n+1} < ε_n²/2).

**Next:** lecture 3, series (not written yet).
