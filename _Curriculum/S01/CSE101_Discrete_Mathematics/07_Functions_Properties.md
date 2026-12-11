# Chapter 07 — Functions & Properties

> [< Previous: 06 Relations & Properties](06_Relations_Properties.md) | [Course Index](README.md) | [Next → 08 Counting & Combinatorics](08_Counting_Combinatorics.md)

---

| | |
| --- | --- |
| **Why this matters** | "Can I get the input back from the output?" decides whether an encoding is lossless, whether an id identifies something, and whether two sets have the same size. |
| **What you can do afterwards** | (1) say what makes a rule a function and name its domain and codomain; (2) prove or refute injective and surjective; (3) prove the composition theorems and the theorem about inverses; (4) say what is held still when a function has several inputs, as in a cipher |
| **You need** | [Chapter 02](02_Predicate_Logic_Quantifiers.md): ∀∃ and ∃ unique. [Chapter 06](06_Relations_Properties.md): relations. |
| **Time and route** | About 3 hours reading, 3 hours practice. Core: the three properties, composition, inverses. The Section Challenge is a longer application. |
| **Verified on** | Finite claims checked for all functions between small sets with Python 3.13. Graded practice: [Lab 3](labs/LAB3_Relations_And_Functions.md). |

## Before you start

- **Relation.** A set of pairs ([Chapter 06](06_Relations_Properties.md)). A function is a relation in which every input has exactly one output.
- **Contrapositive.** "Different inputs give different outputs" is the same as "equal outputs come from equal inputs" ([Chapter 01](01_Propositional_Logic.md)). The second form is easier to calculate with.

## The big picture

A function gives every input exactly one output. Two questions describe it well. Do two inputs ever share an output? (If never: injective.) Is every possible output really reached? (If yes: surjective.) If both answers are good, the function can be run backwards.

```mermaid
flowchart LR
    F["Function f from A to B"] -->|"no output twice"| I["Injective"]
    F -->|"every output reached"| S["Surjective"]
    I -->|"and surjective"| B["Bijective"]
    S -->|"and injective"| B
    B -->|"run it backwards"| V["Inverse function exists"]
```

**How to read this diagram.** Injective and surjective are independent questions. Answer both. Only where the two arrows meet do you get an inverse on the whole of B.

---

## The Problem Functions Solve

Chapter 06 introduced relations — subsets of A × B where any element of A can relate to zero, one, or many elements of B.

Most real processes need something stronger: **given an input, there is exactly one output**. A tax bracket formula doesn't say "this income could give several tax rates — pick one." The length of a word does not change when you ask twice.

A **function** is a relation with this exactness guarantee. It is the right tool for any deterministic mapping: input → unique output.

(Look closely at what counts as the input. Hashing the same password twice with a modern password hash gives two different results. It is still a function, but of *two* inputs: the password and a random salt.)

---

## Definition: Function

A **function** f : A → B is a relation f ⊆ A × B such that:

1. **Total:** Every element a ∈ A appears in at least one pair (a, b) ∈ f.
2. **Deterministic:** Every element a ∈ A appears in at most one pair (a, b) ∈ f.

Together: every element of A appears in **exactly one** pair.

We write **f(a) = b** to mean (a, b) ∈ f.

```
A = {Alice, Bob, Carol}    (students)
B = {A, B, C, D, F}       (grades)

VALID FUNCTION (each student gets exactly one grade):
  f = {(Alice, A), (Bob, B), (Carol, A)}
  f(Alice) = A, f(Bob) = B, f(Carol) = A

INVALID (not a function — Bob gets two grades):
  {(Alice, A), (Bob, B), (Bob, C), (Carol, A)}

INVALID (not a function — Carol gets no grade):
  {(Alice, A), (Bob, B)}
```

---

## Vocabulary: Domain, Codomain, Range

```
            f
    A ─────────────────→ B
  [Domain]         [Codomain]
                      ↑
                [Range = f(A) = actual outputs used]
```

| Term | Meaning | Example above |
|------|---------|---------------|
| **Domain** | The input set A | Students |
| **Codomain** | The allowed output set B | Grades A–F |
| **Range** (or Image) | The subset of B actually produced: f(A) | {A, B}; C, D and F are not used |

**Critical distinction:** Codomain is what the function *can* produce; range is what it *does* produce.

A function that doesn't use all of B (range ⊊ codomain) is common. A function that covers all of B (range = codomain) is **surjective**.

---

## The Three Key Properties

### Injective (One-to-One): No Two Inputs Share an Output

**Formal:** f is injective if ∀a₁, a₂ ∈ A. f(a₁) = f(a₂) → a₁ = a₂

Equivalently (contrapositive): a₁ ≠ a₂ → f(a₁) ≠ f(a₂).

**Analogy:** A fingerprint database. Every person has exactly one fingerprint pattern, and no two different people share the same pattern. You can reverse-lookup: given a fingerprint, you find at most one person.

**Directed graph view:** Every B-node has **at most one** incoming arrow.

```
INJECTIVE (different inputs → different outputs):
Alice ──→ A
Bob   ──→ B     ← each grade used at most once
Carol ──→ C

NOT INJECTIVE (Alice and Carol both map to A):
Alice ──→ A ←── Carol   ← two inputs share one output
Bob   ──→ B
```

**Consequence of injectivity:**
- If both sets are finite: |Domain| ≤ |Codomain| (you can't give more items their own slot than there are slots).
- The function is reversible IF you only look at its range: given f(a), you can recover a.

---

### Surjective (Onto): Every Output Is Hit

**Formal:** f is surjective if ∀b ∈ B. ∃a ∈ A. f(a) = b

Every element of B must be the output for at least one input.

**Analogy:** Seating arrangements at a theater where EVERY seat is sold. The mapping (person → seat) is surjective — no seat is empty. (But two people might share a seat if the function isn't also injective.)

**Directed graph view:** Every B-node has **at least one** incoming arrow.

```
SURJECTIVE (every grade used at least once):
Alice ──→ A
Bob   ──→ A     ← A used twice, but that's ok — surjectivity doesn't prevent it
Carol ──→ B
Dave  ──→ C
      ──→ D     ← must be used
      ──→ F     ← must be used
(Domain must be large enough to cover all outputs)

NOT SURJECTIVE (grade F never assigned):
Alice ──→ A
Bob   ──→ B     ← F has no incoming arrow
Carol ──→ C
```

**Consequence of surjectivity:**
- If both sets are finite: |Domain| ≥ |Codomain| (you need at least as many inputs as outputs).
- Every output is achievable — the function "covers" B completely.

---

### Bijective: Both Injective AND Surjective

A function is **bijective** if it is both injective (no two inputs share an output) and surjective (every output is used).

Result: a **perfect pairing** between A and B. Every input has a unique output, and every output has a unique input.

**Analogy:** A coat-check room with exactly one coat per hanger and one hanger per coat. You give your coat (input) and get a unique ticket (output). The ticket uniquely identifies your coat — one-to-one in both directions.

**Consequence of bijectivity:**
- |A| = |B| (must have equal size for finite sets)
- The function has a well-defined **inverse** f⁻¹ : B → A

```
BIJECTIVE:
Alice ──→ A
Bob   ──→ B
Carol ──→ C

f⁻¹:
A ──→ Alice
B ──→ Bob
C ──→ Carol
```

**Where you meet a bijection: block ciphers.** A block cipher such as AES with one fixed key K turns every 128-bit block into a 128-bit block. Decryption must give back exactly one plaintext, so E_K must be injective. Because inputs and outputs are the *same finite* set, injective already makes it surjective (claim 3 below). So E_K is a bijection, a permutation of the 2¹²⁸ blocks. The fixed key matters; the Section Challenge shows what happens if you vary the key instead.

---

## Summary Table

| Property | Arrow diagram | Sizes (finite sets) | Can reverse? |
|----------|--------------|-------------|------------|
| Injective | Each B-node ≤ 1 incoming | \|A\| ≤ \|B\| | Yes (on range only) |
| Surjective | Each B-node ≥ 1 incoming | \|A\| ≥ \|B\| | Not uniquely |
| Bijective | Each B-node = 1 incoming | \|A\| = \|B\| | Yes (full inverse) |
| Neither | Some B-node 0, some B-node 2 or more | no conclusion | No |

Read the size column in one direction only: "injective ⇒ |A| ≤ |B|". A function with |A| ≤ |B| need not be injective (send everything to the same b).

---

## Composition: Building Pipelines

If f : A → B and g : B → C, the **composition** g ∘ f : A → C is defined:

**(g ∘ f)(a) = g(f(a))**

Apply f first, then g. Right-to-left reading (mathematical convention): "g after f."

```
Translation pipeline:
  f : English → German     ("hello" ↦ "hallo")
  g : German  → French     ("hallo" ↦ "allo")

  g ∘ f : English → French  ("hello" ↦ "allo")
```

**Composition preserves properties:**
- If f and g are injective, g ∘ f is injective.
- If f and g are surjective, g ∘ f is surjective.
- If f and g are bijective, g ∘ f is bijective.

**Claim 1: injective after injective is injective.** Suppose (g ∘ f)(a₁) = (g ∘ f)(a₂), that is g(f(a₁)) = g(f(a₂)). Since g is injective, f(a₁) = f(a₂). Since f is injective, a₁ = a₂. ∎

**Claim 2: surjective after surjective is surjective.** Take any c ∈ C. Since g is surjective, there is b ∈ B with g(b) = c. Since f is surjective, there is a ∈ A with f(a) = b. Then (g ∘ f)(a) = g(b) = c. ∎ (Both claims together give the bijective case.)

**Claim 3: if A and B are finite with the same size, f : A → B is injective exactly when it is surjective.** *Injective ⇒ surjective:* the |A| inputs have |A| different outputs, so the range has |A| = |B| elements and is all of B. *Surjective ⇒ injective:* if two inputs shared an output, the range would have at most |A| − 1 < |B| elements, and some b would be missed. ∎ For infinite sets this is false: n ↦ n + 1 on {0, 1, 2, …} is injective and never reaches 0.

**What the converse gives.** If g ∘ f is injective, then f is injective (if f(a₁) = f(a₂), then g(f(a₁)) = g(f(a₂)), so a₁ = a₂). But g need not be: take A = {1}, B = {1, 2}, C = {1}, f(1) = 1 and g(1) = g(2) = 1. Here g ∘ f is even bijective.

**In code:**
```typescript
// Function composition
const double = (x: number) => x * 2;
const addTen = (x: number) => x + 10;

// g ∘ f = addTen after double
const doubleThenAdd10 = (x: number) => addTen(double(x));
doubleThenAdd10(5);  // = 20

// In functional style:
const compose = <A, B, C>(g: (b: B) => C, f: (a: A) => B) => (a: A) => g(f(a));
const transform = compose(addTen, double);
transform(5);  // = 20
```

---

## Inverse Functions

If f : A → B is bijective, the **inverse function** f⁻¹ : B → A is defined:

**f⁻¹(b) = a iff f(a) = b**

**Properties:**
- f⁻¹ ∘ f = idₐ (the identity function on A): undoing f after f gets you back to start.
- f ∘ f⁻¹ = id_B (the identity function on B): undoing in the other order too.

```
f : {1,2,3} → {a,b,c}
f(1) = a, f(2) = b, f(3) = c

f⁻¹ : {a,b,c} → {1,2,3}
f⁻¹(a) = 1, f⁻¹(b) = 2, f⁻¹(c) = 3

(f⁻¹ ∘ f)(1) = f⁻¹(f(1)) = f⁻¹(a) = 1 ✓
```

**Theorem.** f : A → B has an inverse function (a function h : B → A with h(f(a)) = a for all a and f(h(b)) = b for all b) **if and only if** f is bijective.

*⇒:* Let h be an inverse. Injective: if f(a₁) = f(a₂), apply h to both sides: a₁ = a₂. Surjective: for any b, the element h(b) is mapped to b. *⇐:* Let f be bijective. For each b there is at least one a with f(a) = b (surjective) and at most one (injective). So "h(b) = that a" defines a function, and both equations hold by construction. ∎

**Critical:** Only bijections have inverses. A non-injective function cannot have an inverse (f⁻¹(b) would be ambiguous — which input do you return?). A non-surjective function cannot have an inverse defined on all of B (some b has no preimage).

---

## Important Functions You'll Use Constantly

**Identity function:** idₐ(a) = a — maps every element to itself. The neutral element for composition.

**Floor and ceiling:**
- ⌊x⌋ = greatest integer ≤ x. ⌊3.7⌋ = 3, ⌊-1.2⌋ = -2.
- ⌈x⌉ = least integer ≥ x. ⌈3.2⌉ = 4, ⌈-1.8⌉ = -1.
- Used everywhere in algorithm analysis: binary search splits at ⌊n/2⌋, merge sort at ⌈n/2⌉.

**Modulo function:** a mod m — returns the remainder of a/m in range [0, m).
- 17 mod 5 = 2. (-3) mod 5 = 2 (in mathematical convention; Java's `%` gives -3).
- This is a **many-to-one surjection**: many integers map to the same remainder.
- Equivalence relation generated by mod m: a ≡ b (mod m) iff m | (a - b). Equivalence classes are {…, −m, 0, m, 2m, …}, {…, 1−m, 1, m+1, 2m+1, …}, and so on: m classes, and the negative numbers belong to them too.

**Hash function:** maps arbitrarily large inputs to a fixed-size range [0, N).
- NOT injective (pigeonhole: if |Domain| > N, collisions are inevitable).
- Ideally approaches surjection (uses all buckets).
- Collision = two distinct inputs with the same output = injectivity failure.
- Chapter 09 (Pigeonhole) will prove why collisions in a hash table with n > |range| are not just likely but **guaranteed**.

---

## Functions in Code — The Direct Mapping

**Pure functions in functional programming** are exactly mathematical functions: same input always produces same output (deterministic), no side effects. `Array.map()` applies a function to each element — it's function application.

```typescript
// Array.map applies f to every element — it's f applied to each input
const nums = [1, 2, 3, 4];
const doubled = nums.map(x => x * 2);   // [2, 4, 6, 8]

// map is f : number[] → number[] where each element transformed by double : number → number
// It composes perfectly because map preserves the structure
```

**Java `Function<T, R>` — explicitly the mathematical concept:**
```java
import java.util.function.Function;

Function<String, Integer> length = String::length;   // f : String → Integer
Function<Integer, Boolean> isEven = n -> n % 2 == 0; // g : Integer → Boolean

// Composition: g ∘ f
Function<String, Boolean> isEvenLength = length.andThen(isEven);
// isEvenLength.apply("hello") = isEven(length("hello")) = isEven(5) = false
// isEvenLength.apply("java") = isEven(4) = true
```

**The `Optional<T>` monad** handles partial functions:
- A partial function is one NOT defined on all inputs (e.g., "divide by" is undefined at divisor = 0).
- Java's `Optional<T>` wraps the output: the function returns `Optional.empty()` when the input is out-of-domain.
- This is how you safely encode partial functions while keeping the type system honest.

---

## Functions and Counting: Connecting to Chapter 08

When A and B are finite, function properties have cardinality consequences that appear in counting proofs:

| Function type | Cardinality constraint | Use in counting |
|---------------|----------------------|-----------------|
| Injective f: A → B | \|A\| ≤ \|B\| | Pigeonhole (Chapter 09): if \|A\| > \|B\|, no injection exists |
| Surjective f: A → B | \|A\| ≥ \|B\| | Every slot is used: "each of 3 tasks gets at least one person" |
| Bijective f: A → B | \|A\| = \|B\| | Counting by bijection: pair A off with a set whose size you know |

The bijection technique is powerful: to count |A|, find a bijection between A and some set B whose size you already know. This is how many combinatorial identities are proven — not by formula, but by exhibiting a bijection.

---

## Section Challenge

> ### Two functions hidden in one cipher
>
> A block cipher takes a key and a block and returns a block: c = E(k, p). From this one machine we can make two different functions, depending on what we hold still.
>
> - **Hold the key still:** E_k : Blocks → Blocks, E_k(p) = E(k, p).
> - **Hold the plaintext still:** F_p : Keys → Blocks, F_p(k) = E(k, p).
>
> Here is a toy cipher with four blocks (0 to 3) and four keys. Each row is one key:
>
> | key | block 0 ↦ | block 1 ↦ | block 2 ↦ | block 3 ↦ |
> |---|---|---|---|---|
> | k1 | 0 | 1 | 2 | 3 |
> | k2 | 0 | 1 | 3 | 2 |
> | k3 | 1 | 0 | 2 | 3 |
> | k4 | 3 | 2 | 1 | 0 |
>
> **Question 1:** Is E_k injective for every key? Surjective? Why must a usable cipher have this?
>
> **Question 2:** Is F_0 (plaintext block 0 held still) injective? Surjective? Does that make the cipher unusable?
>
> **Question 3:** Which of the two functions does *decryption* invert?
>
> **Question 4:** Somebody sees that block 0 was encrypted to 0. Which keys are possible? What does one more pair (block 2 ↦ 3) tell them?
>
> **Bonus:** A hash function g maps bit strings of any length to 256 bits. Can g be injective? Must it be surjective?

<details>
<summary>Full derivation + answers</summary>

**Question 1.** Look along each row. Every row contains 0, 1, 2, 3, each once. So each E_k is injective and surjective. Injective is what decryption needs: if two plaintexts had the same ciphertext under the same key, the receiver could not tell which one was meant. Surjective then comes for free, because both sets are the same finite set (claim 3 of the composition section).

**Question 2.** Look down the column of block 0: 0, 0, 1, 3. The keys k1 and k2 share the output 0, so F_0 is not injective. The output 2 never appears, so F_0 is not surjective. The cipher still works: every key decrypts its own ciphertexts correctly. Nothing in the definition of a cipher says that different keys must give different ciphertexts for one particular block.

This is also what one expects of a real cipher. If each of 2¹²⁸ keys sends a fixed block to a random-looking one of 2¹²⁸ blocks, then some blocks are hit several times and some not at all. (With m balls thrown at random into m boxes, a box stays empty with probability (1 − 1/m)ᵐ, which is about 1/e ≈ 37%.) So "F_p must be a bijection, otherwise the scheme is insecure" is **false**.

**Question 3.** E_k, with the key held still: D_k(E_k(p)) = p. Decryption gives back the *plaintext*, not the key. A function that went from ciphertexts back to keys would be an attack, not a decryption.

**Question 4.** Block 0 ↦ 0 leaves k1 and k2: the set of possible keys is the *preimage* of 0 under F_0. The second pair, block 2 ↦ 3, leaves only k2. Each known pair of plaintext and ciphertext shrinks the set of possible keys. With real ciphers this set cannot be found by looking at a table, because the table would have 2¹²⁸ rows.

Does it help an attacker that k1 and k2 agree on block 0? Not by itself. They differ on block 2, so k1 is no replacement for k2.

**Bonus.** g cannot be injective: there are infinitely many bit strings and only 2²⁵⁶ outputs. More concretely, among the 2²⁵⁷ strings of length 257 two must share an output (pigeonhole, Chapter 09). So collisions exist for every such function. "Collision resistant" means that nobody knows a feasible way to *find* one, which is a statement about effort and not about existence. Whether a given hash function is surjective is a separate question that its definition does not answer; for SHA-256 it is not known. (Strictly, SHA-256 accepts only messages shorter than 2⁶⁴ bits. That is still far more than 2²⁵⁶ messages, so the argument stands.)

</details>

---

## Common mistakes and misconceptions

**Mistake 1: Confusing domain and codomain**
- f : A → B does NOT mean every element of B is used. B is what the function *can* produce (codomain). What it *does* produce is the range (image), which is a subset of B.

**Mistake 2: Drawing a conclusion from sizes in the wrong direction**
- Right: if |A| > |B| (finite), no function from A to B is injective.
- Wrong: if |A| ≤ |B|, the function is injective. The sizes only say that an injection is *possible*. Whether your f is one depends on its values.

**Mistake 3: Mixing up the inverse function and the preimage**
- An injective function that is not surjective has no inverse *on all of B*, but it has an inverse on its range.
- If the function is not injective, even the range does not help: for f(x) = x² nobody can say whether 4 came from 2 or from −2.
- A non-injective function has multiple preimages — the "inverse" is a relation (set-valued), not a function.
- This is why `sqrt(4)` returns only +2 in most languages (not ±2) — the convention picks the positive branch to make sqrt a function.

**Mistake 4: Confusing f ∘ g with g ∘ f**
- Composition is NOT commutative. (g ∘ f)(x) = g(f(x)) applies f first.
- In code: `.andThen(g)` applies g after the current function. `.compose(f)` applies f before.

---

## Practice problems

Try each one before you open the answer. Each answer names the step that earns the credit.

**Problem 7.1** Let f(n) = 2n + 1 from the integers to the integers. Injective? Surjective? **Then change only the codomain** to the odd integers.

<details>
<summary>Worked answer</summary>

*Injective:* 2a + 1 = 2b + 1 gives a = b. *Surjective:* no, 4 is not reached, because 2n + 1 = 4 has no integer solution. *Codomain "odd integers":* every odd m is 2n + 1 for some integer n, by the definition of odd. Now f is bijective with the inverse m ↦ (m − 1)/2. *Credit:* the same rule with another codomain is another function.

</details>

**Problem 7.2** **Predict first:** are there more injective functions from 3 elements to 5, or more surjective ones from 4 elements to 2? Then count. How many injective functions are there from a set with 3 elements to a set with 5? How many surjective ones from a set with 4 elements to a set with 2?

<details>
<summary>Worked answer</summary>

*Injective:* 5 · 4 · 3 = 60. *Surjective:* all 2⁴ = 16 functions minus the 2 that use only one output: 14. *Credit:* counting the functions that miss something, and not missing that there are two of them.

</details>

**Problem 7.3** Prove f⁻¹(S ∩ T) = f⁻¹(S) ∩ f⁻¹(T) for preimages. **Then take images instead:** is f(X ∩ Y) = f(X) ∩ f(Y)?

<details>
<summary>Worked answer</summary>

*Preimages:* x ∈ f⁻¹(S ∩ T) ⇔ f(x) ∈ S and f(x) ∈ T ⇔ x ∈ f⁻¹(S) and x ∈ f⁻¹(T). ∎ *Images:* ⊆ holds, equality not always. f(x) = x², X = {−1}, Y = {1}: X ∩ Y = ∅, so the left side is ∅, and the right side is {1}. If f is injective, equality holds: y = f(x₁) = f(x₂) with x₁ ∈ X, x₂ ∈ Y gives x₁ = x₂ ∈ X ∩ Y. *Credit:* where injectivity enters.

</details>

**Problem 7.4** A sender adds a parity bit to every block of 3 bits, so that the number of ones is even. See this as a function from 3-bit blocks to 4-bit blocks. Injective? Surjective? What is the use of the answer "no"?

<details>
<summary>Worked answer</summary>

Injective: the first three bits can be read off. Not surjective: only 8 of the 16 blocks are reached, those with an even number of ones. That is the point: if one bit flips on the way, the result is a block that is *not* in the range, and the receiver notices. *Credit:* linking "not surjective" to "errors can be seen".

</details>

---

## More common misconceptions

| Tempting idea | What is true |
| --- | --- |
| Injective means "every input has only one output". | That is the definition of a function. Injective: every *output* has at most one input. |
| f(x) = x² is not injective. | Not on the real numbers. On {0, 1, 2, …} it is. The domain is part of the function. |
| \|A\| ≤ \|B\| makes f injective. | It only makes an injection possible. |
| Surjective is a property of the formula. | It depends on the codomain: n ↦ 2n is surjective onto the even numbers and not onto all integers. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Domain, codomain** | the allowed inputs; the set the outputs are taken from |
| **Range** | the outputs that really occur |
| **Injective** | f(a₁) = f(a₂) ⇒ a₁ = a₂ |
| **Surjective** | for every b there is an a with f(a) = b |
| **Bijective** | both; exactly then an inverse function exists |
| **Preimage f⁻¹({b})** | the set of all inputs with output b; exists for every function |

## Self-test

Answer first, then open the answers.

1. f : {1, 2, 3} → {a, b}. Can f be injective?
2. Is n ↦ n + 1 on the integers bijective? On {0, 1, 2, …}?
3. g ∘ f is surjective. Which of f, g must be?
4. First line of a proof that f(x) = 3x − 5 is injective on the reals?
5. Users → e-mail addresses should let you find the user by address. Which property?
6. How many functions go from a set with 3 elements to one with 2?

<details>
<summary>Answers with reasons</summary>

1. No. Three inputs, two outputs: two inputs share one (Chapter 09).
2. On the integers yes (inverse n ↦ n − 1). On {0, 1, 2, …} it is injective, but 0 is not reached.
3. g: every c is g(f(a)), so it is g of something. f need not be: A = C = {1}, B = {1, 2}, g constant.
4. "Let f(a) = f(b), so 3a − 5 = 3b − 5." Add 5, divide by 3: a = b.
5. Injective. In a database: a unique constraint on the column.
6. 2³ = 8: for each input two choices.

</details>

**The chapter on one page.**

- Name domain and codomain first.
- Injective: start with f(a₁) = f(a₂). Surjective: start with an arbitrary b and find an a.
- Refute with two inputs, or with one b that is missed.
- Inverse ⇔ bijective.

---

## Connections

- **Chapter 05 — Sets:** A function f : A → B is a subset of A × B with a totality + determinism constraint.
- **Chapter 06 — Relations:** A function is a relation where each left-element appears exactly once. Understanding functions as special relations clarifies why the inverse of a non-bijection is a relation, not a function.
- **Chapter 08 — Counting:** Bijections are the counting tool: |A| = |B| iff a bijection A ↔ B exists. Surjections and injections count different combinatorial objects.
- **Chapter 09 — Pigeonhole:** If f : A → B with |A| > |B|, then f CANNOT be injective — at least two inputs share an output. This is the Pigeonhole Principle stated as a function property.
- `25_Python_ML_DL_NLP/` — A neural network is a composition of functions, layer after layer. Backpropagation applies the chain rule, the rule for the derivative of a composition.
- `07_Modern_Java/` — Java `Function<T, R>`, `Predicate<T>`, `UnaryOperator<T>` are all mathematical functions. `andThen()` is forward composition (f then g), `compose()` is backward composition (g before this).

**Next:** [Chapter 08 Counting & Combinatorics](08_Counting_Combinatorics.md)

---

> [< Previous: 06 Relations & Properties](06_Relations_Properties.md) | [Course Index](README.md) | [Next → 08 Counting & Combinatorics](08_Counting_Combinatorics.md)
