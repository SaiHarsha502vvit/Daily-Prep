> **Navigation**: [Course map](README.md) | Previous: none (first lecture) | Next: [lecture 2, sequences and limits](02_Sequences_And_Limits.md) | Demos: [labs/lecture_demos](labs/lecture_demos/)

# Lecture 1: Real numbers and completeness

| | |
| --- | --- |
| **Why this matters** | Every limit in this course (sequences, derivatives, integrals) says "this process settles on a number". That only works if the number exists. The rationals do not guarantee it, and neither does a `float`. |
| **What you can do afterwards** | (1) Prove that √2 is not rational and say what "a hole in ℚ" means. (2) Find the supremum and infimum of a set, and say when there is no maximum. (3) State the completeness axiom and prove from it the Archimedean property, density of ℚ and the nested interval property. (4) Explain 0.999... = 1 as a supremum. (5) Explain why the finite doubles are rationals with gaps between them and what that does to a bisection loop. |
| **You need** | [CSE101 chapter 3](../../S01/CSE101_Discrete_Mathematics/03_Proof_Techniques.md): proof by contradiction. [CSE101 chapter 2](../../S01/CSE101_Discrete_Mathematics/02_Predicate_Logic_Quantifiers.md): quantifiers. |
| **Time and route** | Core path: all six sections, about 130 minutes. Practice (two challenges and the self-test): 40 minutes. |
| **Verified on** | Python 3.13.14 on Windows, standard library only. Four scripts in [`labs/lecture_demos/`](labs/lecture_demos/) were run, and every measured or computed output in the text is copied from them (a few numbers in the proofs, such as 10^16 or 2^64, are stated, not measured). The proofs were checked by hand; the scripts check finite cases only. |

## Before you start

- **Proof by contradiction.** Assume the claim is false, derive something impossible ([CSE101 chapter 3, section 4](../../S01/CSE101_Discrete_Mathematics/03_Proof_Techniques.md#4-proof-by-contradiction-reductio-ad-absurdum)).
- **"For every ε > 0 there is an n".** The order of the quantifiers matters, because n may depend on ε ([CSE101 chapter 2, section 4.3](../../S01/CSE101_Discrete_Mathematics/02_Predicate_Logic_Quantifiers.md#43-the-for-every-ε--0-trick-from-calculus)).
- **Number sets.** ℕ = {1, 2, 3, ...}, ℤ are the integers, ℚ the fractions p/q with q ≠ 0, ℝ the real numbers. A set A is **bounded above** if some number u satisfies a ≤ u for all a in A, **bounded below** if some number l satisfies l ≤ a for all a in A, and **bounded** if both hold.

## The big picture

You know how to compute with real numbers. This lecture asks what a real number is, and the answer is a property: there are no gaps. The rationals have gaps, and bisection on them shows it. The supremum lets us say what a gap is. One axiom, completeness, closes all gaps at once, and three facts that later lectures use silently follow from it. A computer's number type has gaps again. This is the first lecture; lecture 2 uses completeness for monotone sequences.

```mermaid
flowchart LR
    H["Holes in Q: sqrt 2"] -->|"needs a name for 'least above'"| S["Supremum and infimum"]
    S -->|"axiom: every bounded set has a sup"| C["Completeness of R"]
    C -->|"proof by contradiction"| A["Archimedean property"]
    A -->|"1/n gets small, then least integer"| D["Density of Q"]
    C -->|"sup of left endpoints"| N["Nested intervals"]
    C -->|"sup of truncations"| X["Decimals: 0.999... = 1"]
    H -.->|"same gaps, finite"| F["Doubles"]
```

**How to read this diagram.** Start at the top left: the problem. Each solid arrow is a step you prove in sections 1 to 5, and the arrow label says what makes it work. The dashed arrow to the bottom right is section 6.

---

## 1. The rationals have holes

You want the number whose square is 2, for example to compute `sqrt(2)`. The obvious method is bisection: the number lies between 1 and 2, so cut the interval in half, keep the half that still contains it, and repeat. Do it with exact fractions, so that no rounding can interfere.

The script [`01_sqrt2_has_no_rational_root.py`](labs/lecture_demos/01_sqrt2_has_no_rational_root.py) keeps an interval [lo, hi] with lo² < 2 < hi². Each step takes the midpoint, squares it exactly and compares with 2.

**Predict, then run.** After 8 steps, has a midpoint squared hit 2 exactly? Does the distance of mid² from 2 shrink at every step? Write down your guesses.

```text
$ cd _Curriculum/S03/CSE305_Analysis_For_Informatics
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/01_sqrt2_has_no_rational_root.py
step | midpoint | midpoint^2 - 2 | width of [lo, hi]
   1 |       3/2 |            1/4 | 1/2
   2 |       5/4 |          -7/16 | 1/4
   3 |      11/8 |          -7/64 | 1/8
   4 |     23/16 |         17/256 | 1/16
   5 |     45/32 |       -23/1024 | 1/32
   6 |     91/64 |        89/4096 | 1/64
   7 |   181/128 |       -7/16384 | 1/128
   8 |   363/256 |      697/65536 | 1/256

after 2000 steps: no midpoint squared was 2
width == 1/2**2000: True
digits in the denominator of lo: 602
denominators q up to 200000 with 2*q*q a perfect square: 0
```

**What happened.** No midpoint squared hit 2, and neither did any of the 2000. The width halves every step, but the error of the square does not: step 8 (697/65536) is worse than step 7 (7/16384). Most people guess that the squares creep steadily toward 2; only the width does.

Two thousand failures are evidence, and so is the last line (no q up to 200000). The proof for all rationals is Fact 1.

**Fact 1 (√2 is not rational).** No rational q has q² = 2. The parity argument is worked out in [CSE101 chapter 3, section 4](../../S01/CSE101_Discrete_Mathematics/03_Proof_Techniques.md#4-proof-by-contradiction-reductio-ad-absurdum): write q = p/r in lowest terms, then p² = 2r² forces p and r both to be even. We use it as Fact 1 below.

**The name.** A length √2 exists (the diagonal of a unit square), but it is not in ℚ. We say ℚ has a **hole** there: the intervals of the bisection get as narrow as you like, and the point they seem to close in on is missing from ℚ. Read this as motivation: ℝ is not defined yet, and sections 2 to 5 make it precise.

**In short:** nothing in ℚ squares to 2, so a process that should end at √2 has nowhere to end.

---

## 2. Bounds, supremum and infimum

Take the set A = {1 - 10^-n : n = 1, 2, 3, ...} = {0.9, 0.99, 0.999, ...}. Is there a biggest element? Whatever element you name, the next one is bigger. Yet the set stops somewhere: no element goes beyond 1. We need a word for "where it stops" that does not require the set to reach it.

Let A be a nonempty set of real numbers.

- **Upper bound.** A number u with a ≤ u for every a in A. If one exists, A is **bounded above**. Every number larger than an upper bound is also an upper bound.
- **Lower bound** and **bounded below**: the same with ≥.
- **Supremum** sup A: the least upper bound. It is an upper bound, and it is at most every other upper bound.
- **Infimum** inf A: the greatest lower bound. Also inf A = -sup(-A), where -A is the set of negatives.
- **Maximum** max A: a supremum that belongs to A. A set can have a supremum and no maximum.

The empty set has no supremum: every number is an upper bound, so there is no least one. That is why the definitions say nonempty.

| Set | sup | max | inf | min |
| --- | --- | --- | --- | --- |
| [0, 1] | 1 | 1 | 0 | 0 |
| [0, 1) | 1 | none | 0 | 0 |
| {1/n : n = 1, 2, 3, ...} | 1 | 1 | 0 (shown in section 4.1) | none |
| {1 - 10^-n : n = 1, 2, ...} | 1 (shown in section 5.2) | none | 0.9 | 0.9 |

**Useful form of "least".** A number s is sup A if and only if (i) s is an upper bound of A, and (ii) for every ε > 0 there is an a in A with a > s - ε.

Why. If (i) and (ii) hold and u < s were an upper bound, then ε = s - u > 0 and (ii) gives an a with a > u, a contradiction; so s is least. Conversely, if s is the least upper bound and ε > 0, then s - ε < s is not an upper bound, so some a in A lies above it. This is the "for every ε > 0" pattern from CSE101, with the same order of quantifiers: you pick ε first, then the element a may depend on it.

🔬 **Section Challenge: bounds**

**Challenge 1 (Prove):** Let A be nonempty and bounded above, and let s = sup A. Show that if s is not in A, then every interval (s - ε, s) with ε > 0 contains infinitely many elements of A.

<details><summary>Answer</summary>

By (ii) there is a₁ in A with a₁ > s - ε. Since a₁ ≤ s and s is not in A, a₁ < s. Now use (ii) with ε₂ = s - a₁ > 0: there is a₂ in A with a₂ > a₁, and again a₂ < s. Repeat. The elements a₁ < a₂ < a₃ < ... are all different, and all of them are at least a₁, so they lie in (s - ε, s). ∎

</details>

---

## 3. Completeness

### 3.1 The axiom and what it demands

**The completeness axiom.** Every nonempty subset of ℝ that is bounded above has a supremum in ℝ.

This is an axiom: ℝ is defined as the ordered field where it holds (a field with a total order that is compatible with + and ×; a construction shows one exists, and we skip it). By the formula inf A = -sup(-A), every nonempty set bounded below has an infimum as well.

The axiom is false in ℚ. The set S = {q in ℚ : q > 0 and q² < 2} is nonempty (1 is in it) and bounded above in ℚ (by 2: if q > 2, then q² > 4). Yet it has no least upper bound in ℚ. The tool for the proof is one map:

> f(x) = (2x + 2) / (x + 2), for x > 0.

Two identities, checked by expanding:

- f(x) - x = (2 - x²) / (x + 2), because 2x + 2 - x(x + 2) = 2 - x².
- f(x)² - 2 = 2(x² - 2) / (x + 2)², because (2x + 2)² - 2(x + 2)² = 4x² + 8x + 4 - 2x² - 8x - 8 = 2x² - 4.

So if x² < 2, then f(x) is bigger than x and f(x)² < 2 again. If x² > 2, then f(x) is smaller than x and f(x)² > 2. And f maps positive rationals to positive rationals. Watch it work in [`02_no_supremum_in_Q.py`](labs/lecture_demos/02_no_supremum_in_Q.py): s starts at 1 (in S) and u at 2 (an upper bound), and both are fed through f.

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/02_no_supremum_in_Q.py
k | s_k (in S)  | u_k (upper bound) | u_k - s_k
0 |           1 |                 2 | 1.000000
1 |         4/3 |               3/2 | 0.166667
2 |         7/5 |              10/7 | 0.028571
3 |       24/17 |             17/12 | 0.004902
4 |       41/29 |             58/41 | 0.000841
5 |      140/99 |             99/70 | 0.000144
after 46 steps the gap u - s is 5.911e-36 and every assertion held
```

The left column climbs inside S, the right column falls through upper bounds, and the gap between them shrinks. No rational stays inside every gap [s_k, u_k] (section 5.1 proves the same thing for decimal intervals).

### 3.2 Proof that S has no supremum in ℚ

**Proof 1.** Let u be a rational upper bound of S. We show u is not the least one.

1. Since 1 is in S, u ≥ 1, so u > 0 and f(u) is defined and rational.
2. By Fact 1, u² ≠ 2. So u² < 2 or u² > 2.
3. *Case u² < 2.* Then u is itself in S. By the identities f(u) > u and f(u)² < 2, so f(u) is in S and larger than u. That contradicts "u is an upper bound". This case cannot occur.
4. *Case u² > 2.* Put v = f(u). It is rational, v > 0, v² > 2, and v < u because u - v = (u² - 2)/(u + 2) > 0.
5. v is an upper bound of S. If some s in S had s > v, then s² > v² > 2 (both positive), but s² < 2. Contradiction.
6. So v is an upper bound smaller than u. Hence u is not the least upper bound.

Every rational upper bound was beaten, so S has no supremum in ℚ. ∎

**In short:** completeness would give S a least upper bound, and in ℚ none exists; the number it would have to be is √2.

🔬 **Section Challenge: a set with no infimum**

**Challenge 2 (Prove):** Let B = {q in ℚ : q > 0 and q² > 2}. Show that B has no infimum in ℚ.

<details><summary>Answer</summary>

Take a rational lower bound l of B. If l ≤ 0, then 1 is a larger lower bound: every b in B has b > 1, because 0 < b ≤ 1 would give b² ≤ 1. So assume l > 0. By Fact 1, l² ≠ 2.

- If l² > 2, then l is in B, and f(l) is in B with f(l) < l (identities, case x² > 2). That contradicts "l is a lower bound".
- If l² < 2, then v = f(l) > l and v² < 2. For b in B, b² > 2 > v², so b > v (both positive). So v is a lower bound larger than l.

Either way l is not the greatest lower bound. ∎

</details>

### 3.3 Completeness gives √2 in ℝ

Now work in ℝ with S_R = {x in ℝ : x > 0 and x² < 2}. It is nonempty (1 is in it) and bounded above (by 2), so s = sup S_R exists by the axiom, and s ≥ 1 > 0. The map f and its two identities hold for real x > 0 as well.

- If s² < 2, then f(s) > 0, f(s) > s and f(s)² < 2. So f(s) is in S_R and exceeds s, and s is not an upper bound. Contradiction.
- If s² > 2, then v = f(s) has 0 < v < s and v² > 2. Any x in S_R with x > v would give x² > v² > 2, so v is an upper bound smaller than s. Contradiction.

Hence s² = 2. We have built √2 from the axiom alone. ∎

---

## 4. Three consequences

### 4.1 The Archimedean property

You pick a tolerance ε = 10^-9 for a loop and want a step count n with 1/n < ε. Does such an n exist for every ε? It does, but that is a theorem, not an axiom.

**Theorem (Archimedean property).** ℕ is not bounded above in ℝ. Equivalently, for every real x there is a natural number n with n > x.

**Proof 2.**

1. Suppose ℕ were bounded above. It is nonempty, so by completeness s = sup ℕ exists.
2. s - 1 is less than s, so it is not an upper bound. There is an n in ℕ with n > s - 1.
3. Then n + 1 > s, and n + 1 is in ℕ. That contradicts "s is an upper bound of ℕ". ∎

Consequence: for every ε > 0 there is an n with 1/n < ε (take x = 1/ε). So inf {1/n} = 0: the number 0 is a lower bound, and no ε > 0 is one. This also fills the table's cell in section 2.

The script [`03_consequences_of_completeness.py`](labs/lecture_demos/03_consequences_of_completeness.py) picks such n for given x or ε. For a rational input, `floor` is enough to find it:

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/03_consequences_of_completeness.py
A. Archimedean: for x, n = floor(x) + 1 beats x
  x =          3.5000  n =        4  n > x: True
  x =    1000000.3333  n =  1000001  n > x: True
  eps =    1/1000  n =     1001  1/n < eps: True
  eps = 1/1000000  n =  1000001  1/n < eps: True
```

The theorem promises an n for every real x, including numbers you cannot write down.

### 4.2 Density of ℚ in ℝ

Between any two reals, however close, there is a fraction. Between 1/3 and 0.334, for example. We say ℚ is **dense** in ℝ.

**Theorem (density).** If a < b are real, there is a rational q with a < q < b.

**Proof 3.**

1. b - a > 0, so by Proof 2 there is n in ℕ with 1/n < b - a. Then na + 1 < nb.
2. Let m be the smallest integer with m > na. It exists: integers above na exist (Archimedean), and a nonempty set of integers bounded below has a least element (well-ordering).
3. m is the smallest, so m - 1 ≤ na, that is m ≤ na + 1.
4. So na < m ≤ na + 1 < nb. Divide by n > 0: a < m/n < b. ∎

The proof is a recipe, and the script runs it on a = 1/3 and b = 0.334:

```text
B. Density: a rational strictly between a and b
  a = 1/3, b = 167/500, b - a = 1/1500
  n = 1501, m = 501, q = m/n = 501/1501, a < q < b: True
```

Here n = 1501 gives 1/n < 1/1500 = b - a, and m = 501 is the first integer above 1501/3.

---

## 5. Nested intervals and decimals

### 5.1 Nested intervals

Bisection produces intervals I₁ ⊇ I₂ ⊇ I₃ ⊇ ..., each half the length of the one before. In ℝ they close in on a point. We prove it.

**Theorem (nested intervals).** Let I_n = [a_n, b_n] with a_n ≤ b_n and I_{n+1} ⊆ I_n for all n. Then some real x lies in every I_n.

**Proof 4.**

1. The nesting gives a₁ ≤ a₂ ≤ ... and b₁ ≥ b₂ ≥ ....
2. Every a_n is at most every b_m. If n ≤ m: a_n ≤ a_m ≤ b_m. If n > m: a_n ≤ b_n ≤ b_m.
3. So the set {a_n} is nonempty and bounded above by b₁ (and by every b_m). By completeness x = sup {a_n} exists.
4. x ≥ a_n for every n, since x is an upper bound.
5. x ≤ b_m for every m, because by step 2 each b_m is an upper bound of {a_n}, and x is the least one.
6. So a_n ≤ x ≤ b_n for every n, that is, x is in every I_n. ∎

In ℚ this fails. For k = 0, 1, 2, ... let d_k be the largest integer with d_k² < 2 · 10^(2k), and take I_k = [d_k/10^k, (d_k + 1)/10^k]. Three facts, each checked by hand:

1. *The squares straddle 2.* 2 · 10^(2k) is not a perfect square, since d² = 2 · 10^(2k) would make (d/10^k)² = 2, against Fact 1. So d_k² < 2 · 10^(2k) < (d_k + 1)².
2. *The intervals are nested.* (10 d_k)² = 100 d_k² < 2 · 10^(2k+2), so d_{k+1} ≥ 10 d_k. And (10 d_k + 10)² = 100 (d_k + 1)² > 2 · 10^(2k+2), so d_{k+1} < 10 d_k + 10. Dividing by 10^(k+1) gives I_{k+1} ⊆ I_k.
3. *No rational lies in all of them.* Let x be in every I_k. Then x² and 2 both lie in [d_k²/10^(2k), (d_k + 1)²/10^(2k)], whose length is (2 d_k + 1)/10^(2k). Since d_k < 1.5 · 10^k (because 1.5² > 2), that length is at most 4 · 10^-k. So |x² - 2| ≤ 4 · 10^-k for every k. If x² ≠ 2, the Archimedean property gives n with n > 4/|x² - 2|, and 10^n > n (true for n = 1, and 10^(n+1) > 10n ≥ n + 1), so 4 · 10^-n < |x² - 2|, a contradiction. So x² = 2, which Fact 1 forbids for rational x.

Run the script on these intervals:

```text
C. Nested intervals [d/10^k, (d+1)/10^k] around sqrt(2)
  k = 0: left =          1  width = 10^-0  left^2 < 2 < right^2: True
  k = 2: left =       1.41  width = 10^-2  left^2 < 2 < right^2: True
  k = 4: left =     1.4142  width = 10^-4  left^2 < 2 < right^2: True
  k = 6: left =   1.414213  width = 10^-6  left^2 < 2 < right^2: True
  k = 8: left = 1.41421356  width = 10^-8  left^2 < 2 < right^2: True
```

The endpoints are rational, so inside ℚ the nested intervals have empty intersection. In ℝ the theorem gives a common x, and the same estimate gives x² = 2: a second route to √2. This is the third face of the same hole.

### 5.2 Decimals and 0.999... = 1

What does the infinite string 0.d₁d₂d₃... mean? We cannot add infinitely many numbers. The honest definition uses what you now have: it is the supremum of the truncations t_n = 0.d₁...d_n. Those are bounded above by 1, so the supremum exists by completeness. For 0.999... the truncations are exactly the set A of section 2: 9/10, 99/100, 999/1000, ....

**Claim.** sup {1 - 10^-n : n = 1, 2, ...} = 1.

**Proof 5.**

1. Every element 1 - 10^-n is below 1, since 10^-n > 0. So 1 is an upper bound, and no element equals 1.
2. Let c < 1 be any number. We show c is not an upper bound. Put ε = 1 - c > 0.
3. By Proof 2 there is N in ℕ with N > 1/ε. Also 10^N > N, by the induction used in 5.1.
4. So 10^N > 1/ε, that is 10^-N < ε = 1 - c, so 1 - 10^-N > c.
5. The element 1 - 10^-N of A is above c. So no c < 1 is an upper bound, and the least upper bound is 1. ∎

Part D of the script shows both halves of the claim:

```text
D. 0.999...: the set {1 - 10^-n}
  n = 1: 1 - 10^-1 = 9/10
  n = 2: 1 - 10^-2 = 99/100
  n = 3: 1 - 10^-3 = 999/1000
  is any of the first 1000 elements equal to 1: False
  claimed upper bound c = 1 - 1/100: first n above it is n = 3
  claimed upper bound c = 1 - 1/1000000: first n above it is n = 7
  claimed upper bound c = 1 - 1/1000000000000: first n above it is n = 13
```

**What happened.** No element reaches 1 (the False line), and yet the supremum is 1, like [0, 1) in the table of section 2.

**In short:** a decimal expansion names a supremum, and two different strings (0.999... and 1.000...) can name the same one.

---

## 6. The computer link: doubles are finitely many rationals

A `float` in Python (and a `number` in TypeScript, the same IEEE 754 double) has 64 bits, so there are at most 2^64 doubles. [CSE304 chapter 1](../CSE304_Numerical_Methods/01_Floating_Point_Error_Analysis.md#13-machine-epsilon) covers the bit layout, machine epsilon and error analysis; here we ask only what the doubles look like as a number system. They are not an ordered field, because the exact sum or product of two doubles is usually not a double, and they are not dense: between neighbours there is nothing. The script [`04_floats_are_finite.py`](labs/lecture_demos/04_floats_are_finite.py) shows the symptoms.

**Predict, then run.** `0.1 + 0.2 == 0.3`: true or false? Which double do you expect for the sum?

```text
$ PYTHONDONTWRITEBYTECODE=1 python labs/lecture_demos/04_floats_are_finite.py
A. 0.1 + 0.2
  0.1 + 0.2 = 0.30000000000000004
  0.1 + 0.2 == 0.3: False
  0.3 = 0.3 ; next double after 0.3 = 0.30000000000000004
  0.1 + 0.2 == nextafter(0.3, 1): True
```

The sum is not 0.3 but the double right after the double 0.3. `math.nextafter(x, y)` returns the neighbour of x in the direction of y. (In TypeScript the same sum gives the same value; that was not run here.) The reason is that none of 0.1, 0.2, 0.3 is stored exactly:

```text
B. What the double 0.1 really is
  Fraction(0.1) = 3602879701896397/36028797018963968   denominator is a power of 2: True
  Fraction(0.5) = 1/2   denominator is a power of 2: True
  Fraction(0.1) + Fraction(0.2) == Fraction(0.3): False
  exact error of the stored 0.1: 1/180143985094819840
```

A finite double is a rational whose denominator is a power of 2. That is why 0.5 is exact and 0.1 is not: 1/10 has a factor 5 in its denominator, which no power of 2 supplies. The stored 0.1 is off by exactly 1/180143985094819840. Now repeat sections 1 and 3 on doubles, with the squares computed exactly (`Fraction` of a double is exact):

```text
C. The set {x double : x*x < 2}, with the square computed exactly
  largest double with x*x < 2 : 1.414213562373095
  the next double             : 1.4142135623730951
  d*d < 2 < e*e (exact): True
  math.sqrt(2) == the next double: True
  so this set HAS a largest element, and it is not sqrt(2)

D. Bisection on doubles, starting from [1, 2], stops
  steps until the midpoint equals lo or hi: 52
  final lo, hi: 1.414213562373095 1.4142135623730951   hi - lo = 2.220446049250313e-16
```

Two things differ from ℚ. The set of doubles with x² < 2 has a largest element, as every nonempty finite set does, and it is not √2: √2 sits between two neighbouring doubles, and `math.sqrt(2)` returns the upper one. And bisection started from [1, 2] stops after 52 steps, because the computed midpoint of two neighbours rounds to one of them (other starting intervals give other step counts). In ℚ the same loop ran 2000 steps and had not finished.

**In short:** ℝ has no gaps, ℚ has gaps at irrational points, and the doubles have gaps of a definite size, 2.22e-16 near 1.4 in part D. For normal doubles the gap never shrinks as the numbers grow and doubles at each power of 2; the rest of that story is in CSE304.

---

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "If a loop keeps halving an interval, it closes in on the answer." | In ℚ the interval can close in on a point that is not there (section 1). In doubles it stops at two neighbours (section 6). |
| "A set that is bounded has a maximum." | It has a supremum, in ℝ. The maximum exists only if the supremum belongs to the set ([0, 1) has none). |
| "Completeness only matters for strange numbers like √2." | It is what guarantees that limits, roots and integrals exist; section 3.3 builds √2 from it. |
| "`0.1 + 0.2 != 0.3` means Python has a bug." | The sum is the double after the double 0.3, and the double 0.1 is not 1/10 (section 6). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Supremum** | least upper bound of a nonempty set (section 2) |
| **Infimum** | greatest lower bound; inf A = -sup(-A) (section 2) |
| **Completeness axiom** | every nonempty set bounded above has a supremum in ℝ (section 3.1) |
| **Archimedean property** | ℕ is unbounded above in ℝ (section 4.1) |
| **Dense** | between any two reals lies a rational (section 4.2) |
| **ulp** | the gap from a double to the next one (section 6) |

## Self-test

Answer first, then open the answers.

1. Find sup and inf of {(-1)^n + 1/n : n = 1, 2, 3, ...}. Are they attained?
2. Let T be a nonempty set of rationals with a rational upper bound. Does T have a supremum in ℝ? Must it lie in ℚ?
3. Where does Proof 4 break for the closed intervals [n, ∞), n = 1, 2, 3, ...?
4. A bisection loop on doubles runs `while hi - lo > 0:` and sets `lo = mid` or `hi = mid`. Explain why it can run forever.

<details><summary>Answers with reasons</summary>

1. Even n give 1 + 1/n, at most 1.5, attained at n = 2. Odd n give -1 + 1/n, which is at most 0 and above -1, and below -1 + ε once n > 1/ε (Archimedean). The even terms exceed 1. So sup = 1.5 (attained) and inf = -1 (not attained).
2. Yes. T is nonempty, and a rational upper bound is also a real upper bound, so completeness gives a real supremum. It need not be rational: for T = the left endpoints d_k/10^k of section 5.1 it is √2.
3. These intervals are nested and closed, but the left endpoints 1, 2, 3, ... are not bounded above, so step 3 (the supremum of the a_n) has nothing to work with. By the Archimedean property no real number lies in all of them.
4. For neighbouring lo and hi the computed mid equals one of them. If it equals lo and the update is `lo = mid`, nothing changes and the loop repeats; the stop test needs a tolerance of at least one ulp.

</details>

**The lecture on one page.**

- ℚ has holes: no rational squares to 2 (Fact 1), and the set S closing in on the hole has no supremum in ℚ (Proof 1).
- Completeness is the one assumption. Archimedean uses that s - 1 is not an upper bound. Density adds the least integer above na (well-ordering). Nested intervals uses that the least upper bound is at most each b_m.
- To build a number with a property, define it as a supremum and rule out the cases that fail (s² < 2 and s² > 2 in 3.3; any c < 1 in 5.2).
- A loop that halves an interval stops at neighbouring doubles (section 6).

**Next:** [lecture 2, sequences and limits](02_Sequences_And_Limits.md).
