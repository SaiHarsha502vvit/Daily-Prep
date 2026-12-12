> **Navigation**: [Course map](README.md) | Previous: [lecture 3, series](03_Series.md) | Next: lecture 5, the derivative (not written yet) | Demos: [labs/lecture_demos](labs/lecture_demos/)

# Lecture 4: Continuity and the intermediate value theorem

| | |
| --- | --- |
| **Why this matters** | A root finder hands you a bracket [a, b] with f(a) < 0 < f(b) and promises a root inside. The promise is a theorem with two hypotheses, and each fails for a function you can write down. This lecture proves it, bounds the error of bisection, and shows what continuity on a closed interval adds. |
| **What you can do afterwards** | (1) Prove continuity or discontinuity at a point. (2) Prove the intermediate value theorem and say which step uses completeness and which continuity. (3) Use it for odd-degree polynomials and n-th roots. (4) Prove the bisection error bound and say what it does not tell you. (5) Prove the extreme value theorem and Heine-Cantor, and size a lookup grid from a Lipschitz constant. |
| **Time and route** | Core path: sections 1 to 7, about 150 minutes. Deep dive: sections 8 to 10, about 90 minutes. Practice (two challenges and the self-test): 40 minutes. |
| **Verified on** | `python --version` gives Python 3.13.14 on Windows; standard library only, `PYTHONDONTWRITEBYTECODE=1`, nothing installed or downloaded. Six scripts, [`14`](labs/lecture_demos/14_no_root_without_continuity_or_completeness.py) to [`19`](labs/lecture_demos/19_uniform_continuity_and_grids.py), were run; every number printed in a code block comes from their output and is *exact* (`Fraction` arithmetic, shown rounded) unless the text marks it *measured* (an error at test points or against a reference root) or *guaranteed* (it follows from a proof); hand-computed values are marked *by hand*. The proofs were checked by hand; the scripts test finitely many cases and prove nothing. |

## Before you start

You need [lecture 1](01_Real_Numbers_And_Completeness.md) and [lecture 2](02_Sequences_And_Limits.md).

- **Lecture 1.** [Fact 1](01_Real_Numbers_And_Completeness.md#1-the-rationals-have-holes): no rational q has q² = 2. [Density of ℚ](01_Real_Numbers_And_Completeness.md#42-density-of-ℚ-in-ℝ). [Nested intervals](01_Real_Numbers_And_Completeness.md#51-nested-intervals): closed intervals I₁ ⊇ I₂ ⊇ ... share a point.
- **Lecture 2.** The [sum and product laws](02_Sequences_And_Limits.md#4-limit-laws-and-the-squeeze-theorem); [limits keep non-strict inequalities](02_Sequences_And_Limits.md#3-two-basic-facts-one-limit-and-bounded); convergent sequences are bounded; [Bolzano-Weierstrass](02_Sequences_And_Limits.md#6-deep-dive-subsequences-and-bolzano-weierstrass); |a_n| → |L| when a_n → L (Challenge 1).
- **Notation.** f: D → ℝ is a function on a set D, usually an interval. A sequence is *in D* if all its terms are.

## The big picture

A bracket with f(a) < 0 < f(b) looks like proof of a root, but it needs a graph with no jump (continuity) and a line with no hole (completeness). Section 1 breaks each in turn, sections 2 to 5 make continuity precise, section 6 proves the intermediate value theorem and section 7 its error bound. Sections 8 to 10 ask what continuity on a closed interval gives besides a root.

```mermaid
flowchart LR
    B["Bracket f(a) < 0 < f(b)"] -->|"needs"| C["Continuity"]
    B -->|"needs"| K["Completeness"]
    C -->|"eps-delta equals"| S["Sequential criterion"]
    S -->|"bisection"| I["Intermediate value theorem"]
    K -->|"nested intervals"| I
    I -->|"stop at step n"| E["Error bound"]
    S -->|"Bolzano-Weierstrass"| X["Extreme values"]
    X -->|"same argument"| U["Uniform continuity"]
    U -->|"one delta"| G["Grid size"]
```

**How to read this diagram.** Start at the bracket: its two needs are the boxes it points to. Sections 2 to 5 follow continuity, 6 and 7 the theorem and its error, 8 to 10 the bottom row.

---

## 1. When a bracket has no root

Bisection halves [a, b] and keeps the half where f changes sign. Must the brackets close in on a zero? Try the step function s(x) = -1 for x < 1/2 and s(x) = 1 for x ≥ 1/2 on [0, 1]; and g(x) = x² - 2 on [1, 2] with only rational numbers allowed. Both runs are exact.

```text
$ cd _Curriculum/S03/CSE305_Analysis_For_Informatics
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/14_no_root_without_continuity_or_completeness.py
A. step(x) = -1 for x < 1/2, +1 for x >= 1/2, on [0, 1]
  n | width     | step(lo) | step(hi) | lo
   0 | 1.000e+00 |       -1 |        1 | 0.000000000000
   5 | 3.125e-02 |       -1 |        1 | 0.468750000000
  60 | 8.674e-19 |       -1 |        1 | 0.500000000000
  a midpoint value was 0 in 60 steps: False

B. g(x) = x^2 - 2 on [1, 2], rational endpoints, exact
  n | width     | g(lo)      | g(hi)     | denominator of lo
   0 | 1.000e+00 | -1.000e+00 | 2.000e+00 | 1
   5 | 3.125e-02 | -2.246e-02 | 6.641e-02 | 32
  40 | 9.095e-13 | -1.897e-12 | 6.754e-13 | 1099511627776
  a midpoint value was 0 in 40 steps: False
  g(lo) < 0 < g(hi) at all 41 brackets: True
```

In A, s takes only -1 and 1, so it has no zero although s(0) < 0 < s(1); the brackets close in on the jump at 1/2. In B a zero would be a rational x with x² = 2 (Fact 1 forbids it); the brackets close in on the hole of lecture 1.

So the theorem needs no jump (continuity, sections 2 to 5) and no hole (completeness); section 6 proves that the two suffice. This lecture is exact arithmetic. The finite-precision loop (float stopping rules, midpoint overflow, sign products that underflow) is [CSE304 lab 1](../CSE304_Numerical_Methods/labs/LAB1_Bracket_A_Root.md).

---

## 2. Limits of functions and continuity

The tolerance game of lecture 2 returns, with x in the role of n.

**Definition (limit).** Let f: D → ℝ, with points x ≠ a of D arbitrarily close to a (true when D is an interval containing a). Then lim_{x→a} f(x) = L means: for every ε > 0 there is δ > 0 such that for all x in D with 0 < |x - a| < δ, |f(x) - L| < ε.

**Definition (continuity).** f is **continuous at a** (a in D) if for every ε > 0 there is δ > 0 such that for all x in D with |x - a| < δ, |f(x) - f(a)| < ε.

The point x = a costs nothing, since |f(a) - f(a)| = 0. So when points of D accumulate at a, continuity at a says lim_{x→a} f(x) = f(a). The quantifier order matters: δ is chosen after ε and after a, so it may depend on both; x comes last. f is **continuous on D** if it is continuous at every point of D.

**Theorem (sequential criterion).** f is continuous at a if and only if f(x_n) → f(a) for every sequence (x_n) in D with x_n → a. The same holds for lim_{x→a} f(x) = L with sequences x_n ≠ a.

**Proof 1.** (⇒) Let x_n → a and ε > 0.

1. Take δ from the definition of continuity.
2. Since x_n → a, there is N with |x_n - a| < δ for all n ≥ N.
3. For n ≥ N the choice of δ gives |f(x_n) - f(a)| < ε. So f(x_n) → f(a).

(⇐) Contrapositive: if f is not continuous at a, some sequence x_n → a has f(x_n) not tending to f(a).

1. Not continuous means: there is ε > 0 such that for every δ > 0 some x in D has |x - a| < δ and |f(x) - f(a)| ≥ ε. Fix this ε.
2. For each n ∈ ℕ take δ = 1/n and choose x_n in D with |x_n - a| < 1/n and |f(x_n) - f(a)| ≥ ε. (One choice per n: this is why the reverse direction needs the list 1, 1/2, 1/3, ....)
3. x_n → a: given η > 0 take N > 1/η (Archimedean); for n ≥ N, |x_n - a| < 1/n ≤ 1/N < η.
4. Every |f(x_n) - f(a)| is at least ε, so f(x_n) does not tend to f(a). ∎

For limits, write 0 < |x - a| in the definition and x_n ≠ a in the sequences, and f(a) becomes L; step 2 then also gives 0 < |x_n - a|. Nothing else changes.

To prove f discontinuous at a, exhibit **one** sequence; to prove continuity, give a δ or check every sequence.

---

## 3. Two ε-δ proofs: δ depends on the point

For f(x) = x², |x² - a²| = |x - a||x + a|. We control the first factor; the second we bound: if |x - a| < 1, then |x + a| ≤ |x - a| + 2|a| < 1 + 2|a|.

**Proof 2 (x² is continuous on ℝ).** Let a ∈ ℝ, ε > 0, δ = min(1, ε/(1 + 2|a|)), and |x - a| < δ.

1. |x - a| < 1, so |x + a| < 1 + 2|a|.
2. |x² - a²| = |x - a||x + a| ≤ |x - a|(1 + 2|a|) < ε, because |x - a| < ε/(1 + 2|a|). ∎

For 1/x the denominator must stay away from 0: if |x - a| < |a|/2, then |x| ≥ |a| - |x - a| > |a|/2.

**Proof 3 (1/x is continuous at every a ≠ 0).** Let a ≠ 0, ε > 0, δ = min(|a|/2, εa²/2), and x ≠ 0 with |x - a| < δ.

1. |x| > |a|/2, so 1/(|x||a|) < 2/a².
2. |1/x - 1/a| = |x - a|/(|x||a|) ≤ |x - a| · 2/a² < δ · 2/a² ≤ ε. ∎

**Predict, then run.** For ε = 1/100, how much smaller is the δ of Proof 2 at a = 1000 than at a = 1? Guess, then run (79 exact test points x with |x - a| < δ per row).

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/15_epsilon_delta_for_x2_and_1_over_x.py
A. f(x) = x^2, eps = 1/100, delta = min(1, eps/(2|a|+1))
  a      | delta            | largest |x^2 - a^2| on 79 test points | below eps
       1 |            1/300 | 6.510562e-03                      | True
    1000 |         1/200100 | 9.745127e-03                      | True

B. f(x) = 1/x, eps = 1/100, delta = min(a/2, eps a^2/2)
  a        | delta                | largest |1/x - 1/a| on 79 test points | below eps
         1 |                1/200 | 4.898882e-03                       | True
    1/1000 |          1/200000000 | 4.875024e-03                       | True
```

The recipe's δ is 1/300 at a = 1 and 1/200100 at a = 1000 (exact), a ratio of 2001/3 = 667 (by hand). The worst value at a = 1000 is 9.7e-3 (measured), close to ε = 1e-2, so the recipe is not wasteful there. For 1/x, δ shrinks like a² as a → 0. Could another recipe use one δ for all a? Section 9 answers.

---

## 4. Building continuous functions

The criterion turns the limit laws of lecture 2 into closure rules.

**Theorem.** Let f, g: D → ℝ be continuous at a ∈ D.

1. f + g and f · g are continuous at a.
2. If f(D) ⊆ E and h: E → ℝ is continuous at f(a), then h ∘ f is continuous at a.
3. If g(a) ≠ 0, then f/g (defined where g ≠ 0) is continuous at a.

**Proof 4.** Let x_n → a in D.

1. By Proof 1, f(x_n) → f(a) and g(x_n) → g(a). The sum and product laws (lecture 2, Proofs 6 and 7) give (f + g)(x_n) → (f + g)(a) and (f · g)(x_n) → (f · g)(a). Proof 1 (⇐) finishes.
2. f(x_n) → f(a), and (f(x_n)) is a sequence in E, so h(f(x_n)) → h(f(a)). Proof 1 (⇐) finishes.
3. Let D' = {x in D : g(x) ≠ 0}, which contains a. The restriction of g to D' is continuous at a (a sequence in D' is a sequence in D). The function r(y) = 1/y is continuous at every y ≠ 0 (Proof 3), so by part 2 1/g = r ∘ g on D' is continuous at a, and f/g = f · (1/g), so part 1 applies. ∎

A constant is continuous (any δ) and so is f(x) = x (δ = ε). By part 1 and induction on the degree, **every polynomial is continuous on ℝ**; by part 3, **every p/q is continuous where q ≠ 0**. The proofs work on D = ℚ too, so x² - 2 of section 1 is continuous on ℚ.

---

## 5. How continuity fails

Each failure below is one sequence.

| Type | Example, at a | Sequence | What is true |
| --- | --- | --- | --- |
| Jump | s of section 1, a = 1/2 | x_n = 1/2 - 1/(2n): s(x_n) = -1, s(1/2) = 1 | left of 1/2 the values are -1, right of it 1; no value at 1/2 fits both |
| Removable | r(0) = 1, r(x) = 0 for x ≠ 0, a = 0 | x_n = 1/n: r(x_n) = 0, r(0) = 1 | values at x ≠ 0 tend to 0; redefining r(0) = 0 repairs it |
| Everywhere | D(x) = 1 for rational x, 0 otherwise | Proof 5 | continuity fails at every point |

**Proof 5 (D is discontinuous at every real a).**

1. Let a be rational and x_n = a + √2/n. Then x_n → a, and x_n is irrational: if a + √2/n were a rational ρ, then √2 = n(ρ - a) would be rational with square 2, against Fact 1. So D(x_n) = 0 and D(a) = 1.
2. Let a be irrational. By density of ℚ choose rational q_n with a < q_n < a + 1/n. Then q_n → a and D(q_n) = 1, D(a) = 0.
3. In both cases the criterion fails at a. ∎

Now multiply by x: h(x) = x · D(x) equals x at rational x and 0 at irrational x. Along the rational path a + 1/n and the irrational path a + √2/n of Proof 5, at a = 1:

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/16_indicator_of_the_rationals.py
Around a = 1: D(a) = 1, h(a) = 1
  n | rational path a + 1/n | D | h        | irrational path a + sqrt2/n | D | h
    10 |                 11/10 | 1 | 1.100000 |              1 + 1/10*sqrt2 | 0 | 0.000000
  1000 |             1001/1000 | 1 | 1.001000 |            1 + 1/1000*sqrt2 | 0 | 0.000000
```

(The numbers p + q√2 are exact pairs; for q ≠ 0 they are irrational by step 1.) The rational path gives h → 1 = h(1), the irrational path gives h = 0, so h is not continuous at 1.

🔬 **Section Challenge: continuity**

**Challenge 1 (Prove):** Let f be continuous at a with f(a) > 0. Show that some δ > 0 gives f(x) > f(a)/2 for all x in D with |x - a| < δ.

<details><summary>Answer</summary>

Take ε = f(a)/2 > 0 and its δ. For |x - a| < δ, |f(x) - f(a)| < f(a)/2, so f(x) > f(a) - f(a)/2 = f(a)/2. ∎

</details>

**Challenge 2 (Prove):** With D as in Proof 5, let h(x) = x · D(x). Show that h is continuous at 0 and at no other point.

<details><summary>Answer</summary>

At 0: |h(x)| ≤ |x|, since D(x) is 0 or 1. Given ε > 0 take δ = ε: for |x| < δ, |h(x) - h(0)| = |h(x)| ≤ |x| < ε. At rational a ≠ 0: x_n = a + √2/n has h(x_n) = 0, but h(a) = a ≠ 0. At irrational a: h(a) = 0, and the rationals q_n of Proof 5 have h(q_n) = q_n → a ≠ 0; if h(q_n) → 0, uniqueness of limits would give a = 0. In both cases the criterion fails. ∎

</details>

---

## 6. The intermediate value theorem

Let the bisection loop run forever and ask what the brackets converge to.

**Theorem (intermediate value theorem, IVT).** Let f be continuous on [a, b] with f(a) ≤ 0 ≤ f(b) or f(a) ≥ 0 ≥ f(b). Then f(c) = 0 for some c in [a, b]. If y lies between f(a) and f(b), then f(c) = y for some c in [a, b] (apply the theorem to f - y).

**Proof 6.** If f(a) = 0 or f(b) = 0, take c = a or b. Otherwise f(a) < 0 < f(b), or f(a) > 0 > f(b); in the second case replace f by -f (continuous, Proof 4). So let f(a) < 0 < f(b). Put [a₀, b₀] = [a, b]. Given I_n = [a_n, b_n] with f(a_n) < 0 < f(b_n), let m = (a_n + b_n)/2. If f(m) = 0, take c = m and stop. If f(m) < 0 let I_{n+1} = [m, b_n]; if f(m) > 0 let I_{n+1} = [a_n, m]. If the loop never stops:

1. The intervals are nested, f(a_n) < 0 < f(b_n) for all n, and b_n - a_n = (b - a)/2^n.
2. By nested intervals (lecture 1), some c lies in every I_n.
3. From a_n ≤ c ≤ b_n, 0 ≤ c - a_n ≤ (b - a)/2^n ≤ (b - a)/n, using 2^n ≥ n (induction: 2^(n+1) ≥ 2n ≥ n + 1). So a_n → c, and likewise b_n → c.
4. All a_n, b_n and c lie in [a, b], where f is continuous. By Proof 1, f(a_n) → f(c) and f(b_n) → f(c).
5. f(a_n) < 0 for all n, and limits keep non-strict inequalities, so f(c) ≤ 0. Likewise f(b_n) > 0 gives f(c) ≥ 0. So f(c) = 0. ∎

Completeness produces the point c at step 2 (and, through the Archimedean property, step 3); continuity carries the signs to c at step 4. Section 1's functions fail at these steps:

| Step | Needs | Where it fails |
| --- | --- | --- |
| 2: a point in every I_n | completeness | x² - 2 on ℚ: the intervals close in on a hole |
| 4: f(a_n) → f(c) | continuity at c | step function: c = 1/2, s(a_n) = -1, s(c) = 1 |

### 6.1 Three consequences

**Odd-degree polynomials have a real root.** Let p(x) = xⁿ + a_{n-1}x^(n-1) + ... + a₀ with n odd (divide by the leading coefficient; the roots stay). Put S = |a_{n-1}| + ... + |a₀| and M = 1 + S. Since M ≥ 1, M^k ≤ M^(n-1) for k ≤ n - 1, so the lower terms at x = ±M have absolute value at most S M^(n-1).

**Proof 7.** (1) p(M) ≥ M^n - S M^(n-1) = M^(n-1)(M - S) = M^(n-1) > 0. (2) n is odd, so (-M)^n = -M^n and p(-M) ≤ -M^n + S M^(n-1) = -M^(n-1) < 0. (3) p is continuous (section 4); IVT on [-M, M] gives a root. ∎ For even degree the guarantee fails: x² + 1 has no real root.

**Roots of positive numbers.** [Lecture 3](03_Series.md) uses n-th roots in the root test and defers their existence to this lecture.

**Proof 8.** Let c > 0, n ∈ ℕ, and g(x) = xⁿ - c, continuous by section 4.

1. g(0) = -c < 0 and g(1 + c) = (1 + c)ⁿ - c ≥ (1 + c) - c = 1 > 0, since 1 + c ≥ 1. IVT gives x₀ in [0, 1 + c] with x₀ⁿ = c, and x₀ > 0 because 0ⁿ = 0 ≠ c.
2. *Unique:* if 0 ≤ x < y then xⁿ < yⁿ (induction: x · xⁿ ≤ x · yⁿ < y · yⁿ, using x ≥ 0 and yⁿ > 0). So two different positive numbers have different n-th powers. ∎

The positive solution is the n-th root of c, written ⁿ√c; for n = 2 it is the √c of lecture 1.

**Fixed points.** A continuous f: [0, 1] → [0, 1] has a point with f(x) = x; Challenge 3 proves it, and part C of the script finds one.

The script bisects one example of each and certifies the final brackets by exact sign tests.

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/18_ivt_consequences.py
A. p(x) = x^5 - 100 x^4 + 3x - 7
  M = 1 + |-100| + |3| + |-7| = 111: p(M) = 1669877777, p(-M) = -32031285991
  a guess M = 50 instead: p(50) = -312499857, p(-50) = -937500157 (both negative: [-50, 50] is not a bracket)
  60 steps on [-111, 111]: p(lo) < 0 < p(hi): True, width 1.926e-16, lo = 99.9999970700

B. n-th root of c by bisection on [1, c] (c > 1), 50 steps; certificate lo^n < c < hi^n
  c  | n | lo                 | hi                 | lo^n < c < hi^n
   2 | 3 | 1.259921049894873 | 1.259921049894873 | True
  10 | 5 | 1.584893192461110 | 1.584893192461118 | True
   7 | 2 | 2.645751311064590 | 2.645751311064595 | True

C. f(x) = 1 - x^3 maps [0,1] into [0,1]; root of g(x) = f(x) - x on [0,1]
  g(0) = 1, g(1) = -1
  50 steps: g(lo) > 0 > g(hi): True, lo = 0.682327803828019, f(lo) - lo = 3.922e-16
```

In A the bound M = 111 gives the sign change. The guess 50 does not: p(50) and p(-50) are both negative, so [-50, 50] is not a bracket (a root may still lie inside, but none lies below 0, since for x < 0 every term of p is negative). In C the exact final bracket puts the fixed point of 1 - x³ at 0.6823278 to seven places.

🔬 **Section Challenge: fixed points**

**Challenge 3 (Prove):** Let f: [0, 1] → [0, 1] be continuous. Show that f(x) = x for some x, and that the map equal to 1 on [0, 1/2) and 0 on [1/2, 1] has no fixed point.

<details><summary>Answer</summary>

g(x) = f(x) - x is continuous (Proof 4), g(0) = f(0) ≥ 0 and g(1) = f(1) - 1 ≤ 0, so IVT gives c with g(c) = 0, that is f(c) = c. For the step map, a fixed point x < 1/2 would need x = 1 and one with x ≥ 1/2 would need x = 0; neither exists. ∎

</details>

---

## 7. The error bound of bisection

After n steps of the loop in Proof 6, how close is the midpoint m_n of I_n = [a_n, b_n] to the root c that the loop finds?

**Theorem (bisection error bound).** Let f be continuous on [a, b] with f(a) and f(b) of opposite signs, and let c be the root produced by Proof 6. For every n for which I_n is defined, c lies in I_n and

> |m_n - c| ≤ (b - a)/2^(n+1).

**Proof 9.**

1. By Proof 6, c is a root and lies in every I_n (if the loop stopped at an exact zero m_k, then c = m_k lies in I_k and in every earlier I_n). Also b_n - a_n = (b - a)/2^n.
2. The midpoint of an interval of length ℓ is within ℓ/2 of every point of it, in particular of c. So |m_n - c| ≤ (b - a)/2^(n+1). ∎

This bound is **guaranteed**, and it needs nothing about f beyond continuity and the two signs. By hand: width 1 and error at most 10^-6 needs 2^(n+1) ≥ 10^6; 2^20 = 1048576 ≥ 10^6 > 2^19 = 524288 (by hand), so n = 19 steps suffice.

The root c is decided by the signs at the ends and at the midpoints, and the theorem says nothing about |f(m_n)|. Test both on p(x) = x³ - 6x² + 8x - 1. By hand p(0) = -1, p(1) = 2, p(2) = -1, p(4) = -1, p(5) = 14, so there is a root in each of (0, 1), (1, 2), (4, 5), and a cubic has at most three: call them r₁, r₂, r₃. A rational root in lowest terms u/v forces v | u³, so v = 1 and the root divides -1; p(1) = 2 and p(-1) = -16 rule that out, so no rational midpoint is an exact zero.

**Predict, then run.** From [0, 5] the first midpoint is 2.5 and p(2.5) = -2.875 (by hand). Which root will bisection find? Guess, then run. The reference roots behind the error column come from 400 more exact steps, so they are exact to within 2^-400.

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/17_bisection_error_bound_three_roots.py
A. Which root? 20 steps from different brackets with p(a), p(b) of opposite sign
  bracket   | p(a)  | p(b)  | root found    | final bracket width | midpoint | bound (b-a)/2^21 | measured error
  [ 0,   1] |    -1 |     2 | r1 in (0,1) | 9.537e-07           | 0.1391940 | 4.768e-07        | 1.352e-07
  [ 0,   5] |    -1 |    14 | r3 in (4,5) | 4.768e-06           | 4.1149068 | 2.384e-06        | 7.536e-07
  [-1,   5] |   -16 |    14 | r3 in (4,5) | 5.722e-06           | 4.1149054 | 2.861e-06        | 2.184e-06
  [ 1,   4] |     2 |    -1 | r2 in (1,2) | 2.861e-06           | 1.7458987 | 1.431e-06        | 4.120e-07

B. Bound versus measured error on [0, 1] (root r1), n = 0..60
  |midpoint - r1| <= 1/2^(n+1) for every n = 0..60: True
  n =  5: bound 1.562e-02, measured error 1.431e-03
  n = 40: bound 4.547e-13, measured error 4.160e-13

C. A small |f(midpoint)| says little about the error, and a large one says little too (n = 20, root 1/3, bracket [0,1])
  midpoint after 20 steps: 0.333333492, error 1.589e-07, bound 4.768e-07
  f(x) = 10^6 (x - 1/3)   : |f(midpoint)| = 1.589e-01
  f(x) = (x - 1/3)^3      : |f(midpoint)| = 4.016e-21
```

Since p(2.5) < 0 < p(5), the loop keeps [2.5, 5], and only r₃ lies there; [0, 5] and [-1, 5] both end at r₃ = 4.1149 to four places (exact brackets). Bracket [1, 4] holds only r₂ and [0, 1] only r₁. In A every measured error is below the guaranteed bound; in B it comes close (4.160e-13 against 4.547e-13 at n = 40). In C both functions share the midpoint and the error 1.589e-07 (measured), yet |f(m)| = 1.589e-01 and |g(m)| = 4.016e-21 (exact) are nearly 20 orders of magnitude apart: |f(m)| depends on how steeply f changes near the root.

---

## 8. Deep dive: extreme values

You have a continuous f on [a, b]. Does it have a largest value?

**Theorem (extreme value theorem).** If f is continuous on [a, b], then f is bounded and there are x_min, x_max in [a, b] with f(x_min) ≤ f(x) ≤ f(x_max) for all x in [a, b].

**Proof 10.** *Bounded above.* Suppose not: for each n ∈ ℕ some x_n in [a, b] has f(x_n) > n.

1. Bolzano-Weierstrass gives x_(n_k) → c, and c is in [a, b] because limits keep non-strict inequalities.
2. f is continuous at c, so f(x_(n_k)) → f(c) (Proof 1), and a convergent sequence is bounded.
3. But f(x_(n_k)) > n_k ≥ k. Contradiction.

*Attained.* The set of values is nonempty and bounded above, so s, its supremum, exists.

4. For each n, s - 1/n is not an upper bound, so some y_n in [a, b] has s - 1/n < f(y_n) ≤ s. By squeeze f(y_n) → s.
5. Bolzano-Weierstrass gives y_(n_k) → d in [a, b]. By Proof 1, f(y_(n_k)) → f(d), and it also tends to s as a subsequence. By uniqueness f(d) = s: x_max = d.

*Below.* Apply this to -f. ∎

| Function | Domain | What fails | Step that breaks |
| --- | --- | --- | --- |
| 1/x | (0, 1] | unbounded above (f(1/n) = n) | 1: the limit 0 is not in the domain |
| x | (0, 1) | sup 1 and inf 0 never attained | 5: d = 1 or 0 is not in the domain |
| t(x) = x for x < 1, t(1) = 0 (discontinuous at 1) | [0, 1] | sup 1 not attained | 5: d = 1 but t(1) = 0 ≠ 1 |

🔬 **Section Challenge: the image of an interval**

**Challenge 4 (Prove):** Let f be continuous on [a, b], with m = f(x_min) and M = f(x_max). Show that the set of values f(x), x in [a, b], is exactly [m, M] (if x_min = x_max, f is constant).

<details><summary>Answer</summary>

Every value lies in [m, M] by the choice of x_min and x_max. Conversely let y be in [m, M]. f is continuous on the closed interval between x_min and x_max, which lies in [a, b], and y lies between f(x_min) = m and f(x_max) = M. By IVT (either order of the endpoints) some c has f(c) = y. ∎

</details>

---

## 9. Deep dive: uniform continuity

Is there one δ that serves every point?

**Definition.** f: D → ℝ is **uniformly continuous** on D if for every ε > 0 there is δ > 0 such that for all x, y in D with |x - y| < δ, |f(x) - f(y)| < ε.

Continuity on D puts "for all a in D" **before** "there is δ"; here δ is chosen first and depends on ε alone. Uniform continuity implies continuity (take y = a). f is **Lipschitz** with constant L > 0 on D if |f(x) - f(y)| ≤ L|x - y| for all x, y in D.

**Proof 11 (Lipschitz implies uniformly continuous).** Given ε, put δ = ε/L. If |x - y| < δ then |f(x) - f(y)| ≤ L|x - y| < ε. ∎ On [0, 1], |x² - y²| = |x + y||x - y| ≤ 2|x - y|, so x² has L = 2 and δ = ε/2 serves every point.

Negating the definition: f is **not** uniformly continuous if there is ε > 0 such that for every δ > 0 some x, y have |x - y| < δ and |f(x) - f(y)| ≥ ε.

**Proof 12 (x² on ℝ).** Take ε = 1. Given δ > 0 choose k ∈ ℕ with k > 1/δ, and x = k, y = k + 1/(2k). Then |x - y| = 1/(2k) < δ and |y² - x²| = (1/(2k))(2k + 1/(2k)) = 1 + 1/(4k²) ≥ 1. ∎

**Proof 13 (1/x on (0, 1]).** Take ε = 1. Given δ > 0 choose k ∈ ℕ with k > 1/δ, and x = 1/k, y = 1/(2k). Then |x - y| = 1/(2k) < δ and |1/x - 1/y| = |k - 2k| = k ≥ 1. ∎

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/19_uniform_continuity_and_grids.py
A. x^2 on R is not uniformly continuous. eps = 1; for delta = 1/k take x = k, y = k + 1/(2k)
  k    | delta = 1/k | |x - y|   | |x^2 - y^2|
    10 | 0.1000      | 0.050000 | 1.00250000
  1000 | 0.0010      | 0.000500 | 1.00000025

B. 1/x on (0, 1] is not uniformly continuous. eps = 1; for delta = 1/k take x = 1/k, y = 1/(2k)
  k    | delta = 1/k | |x - y|   | |1/x - 1/y|
    10 | 0.1000      | 0.050000 | 10.0
  1000 | 0.0010      | 0.000500 | 1000.0
```

Both functions are continuous at every point (Proofs 2 and 3), yet closer and closer pairs keep their values at least 1 apart. On a closed bounded interval this cannot happen.

**Theorem (Heine-Cantor).** If f is continuous on [a, b], then f is uniformly continuous on [a, b].

**Proof 14.** Suppose not: for some ε > 0, every δ > 0 allows x, y in [a, b] with |x - y| < δ and |f(x) - f(y)| ≥ ε. Take δ = 1/n to get x_n, y_n.

1. Bolzano-Weierstrass gives x_(n_k) → c, and c is in [a, b].
2. |y_(n_k) - c| ≤ |y_(n_k) - x_(n_k)| + |x_(n_k) - c| < 1/n_k + |x_(n_k) - c| ≤ 1/k + |x_(n_k) - c| → 0, so y_(n_k) → c.
3. f is continuous at c, so f(x_(n_k)) → f(c) and f(y_(n_k)) → f(c), and the difference tends to 0. Hence |f(x_(n_k)) - f(y_(n_k))| → 0 (lecture 2, Challenge 1).
4. All these terms are ≥ ε, and limits keep non-strict inequalities, so 0 ≥ ε. Contradiction. ∎

Step 1 needs a bounded domain (for Bolzano-Weierstrass) and a closed one (so that c is in it). The counterexamples break these: x = k runs to infinity for x² on ℝ, and 0 is not in (0, 1].

---

## 10. The computer link: one δ is one grid

You store f at equally spaced points and answer a query x with the value at the nearest stored point g, so |x - g| ≤ h/2. If f is Lipschitz with constant L, the error is at most L · h/2, so **h = 2ε/L guarantees an error at most ε**, with about (b - a)/h points. A table with equal spacing needs a δ that does not depend on x. (Lecture 6, the mean value theorem, will give L from the derivative.)

By algebra, x² has L = 2 on [0, 1], and on [a, 1] with a > 0, |1/x - 1/y| = |x - y|/(xy) ≤ |x - y|/a², so L = 1/a². For ε = 1/1000 the script computes the grid size and measures the worst error on the test points j/20011 that lie in [a, 1] (20012 for x², then 10006, 18010 and 19811 for a = 1/2, 1/10, 1/100), plus min(2000, cells) points next to a, where 1/x is steepest:

```text
C. Grid for table lookup: nearest grid point, spacing h; error <= L*h/2 if |f(x) - f(y)| <= L|x - y|
  function on interval   | Lipschitz | guaranteed (eps = 1/1000) | measured on the test points
  x^2 on [0, 1]          | L =      2 | grid points      1001 | measured max error 9.992e-04
  1/x on [1/2, 1]        | L =      4 | grid points      1001 | measured max error 8.992e-04
  1/x on [1/10, 1]       | L =    100 | grid points     45001 | measured max error 8.402e-04
  1/x on [1/100, 1]      | L =  10000 | grid points   4950001 | measured max error 8.352e-04
```

The grid sizes are **guaranteed**: for a = 1/10, L = 100, h = 2/(1000 · 100) = 1/50000, and (9/10) · 50000 = 45000 cells give 45001 points (by hand). The errors are **measured**, so they show only that nothing exceeded ε at those points. The guaranteed size grows like 1/a², and by Proof 13 no single δ exists on (0, 1] to stop that growth.

---

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "1/x jumps at 0, so it is not continuous." | Continuity is asked only at points of the domain, and 0 is not one. 1/x is continuous on {x ≠ 0} (Proof 3). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Bracket** | an interval [a, b] with f(a) and f(b) of opposite signs (section 1) |

## Self-test

Answer first, then open the answers.

1. A continuous function on ℝ never takes the value 0, and its value at 0 is 1. Show that all its values are positive.
2. Section 7 bounds the midpoint m_n by (b - a)/2^(n+1). What bound does the proof give for the endpoint a_n, and can it be nearly reached?
3. Is 1/x uniformly continuous on [1, ∞)?

<details><summary>Answers with reasons</summary>

1. If f(x₀) ≤ 0 for some x₀, then 0 lies between f(x₀) and f(0) = 1, and IVT on the interval between x₀ and 0 gives a zero. That contradicts the hypothesis, so f(x) > 0 for all x.
2. The root c lies in I_n, of length ℓ = (b - a)/2^n. The midpoint is within ℓ/2 of every point of I_n, but an endpoint is only within ℓ. It can come close: f(x) = x - 1 + 2^-k on [0, 1] has c = 1 - 2^-k, and for n < k the bracket is [1 - 2^-n, 1], so |a_n - c| = 2^-n - 2^-k, close to ℓ = 2^-n when k is large.
3. Yes. For x, y ≥ 1, |1/x - 1/y| = |x - y|/(xy) ≤ |x - y|, so L = 1 and δ = ε. Unlike Proof 13, xy stays at least 1.

</details>

**The lecture on one page.** Continuity is "sequences go to sequences"; completeness produces the point c, continuity makes it a root; on [a, b] one δ serves all points, and a Lipschitz constant L turns it into the grid spacing 2ε/L.

**Next:** lecture 5, the derivative (not written yet).
