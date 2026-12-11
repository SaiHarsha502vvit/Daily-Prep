# Chapter 12 — Boolean Algebra & Circuits

> [< Previous: 11 Graph Theory Foundations](11_Graph_Theory_Foundations.md) | [Course Index](README.md)

---

| | |
| --- | --- |
| **Why this matters** | A processor, a permission mask and a WHERE clause all compute with 0 and 1. The same few laws simplify all three, and over finitely many bits you can check everything. |
| **What you can do afterwards** | (1) turn a truth table into a formula and a circuit, and explain why this always works; (2) simplify with laws and with a Karnaugh map, with overlapping groups; (3) prove that NAND is functionally complete and that AND with OR is not; (4) use bit masks without the "any or all" mistake; (5) say what SAT asks and what NP-complete means |
| **You need** | [Chapter 01](01_Propositional_Logic.md): the laws of logic. [Chapter 08](08_Counting_Combinatorics.md): 2ⁿ rows. |
| **Time and route** | About 4 hours reading, 4 hours practice. Core: laws, sum of products, minimization, bitwise operations. SAT is an outlook on later courses. |
| **Verified on** | All identities checked over all rows, the minimum of 4 gates by building every circuit with 3 gates, with Python 3.13 ([`check_claims.py`](labs/audit/check_claims.py)). Graded practice: [Lab 5](labs/LAB5_Graphs_And_Boolean_Functions.md). |

## Before you start

- **Truth tables and laws** from [Chapter 01](01_Propositional_Logic.md). Only the notation changes: A·B for ∧, A + B for ∨, Ā for ¬.
- **Binary numbers.** 110₂ = 4 + 2 = 6. Bit 0 is the rightmost.

## The big picture

Start from a table that says what the output should be. Every row with a 1 gives one product; the sum of these products is a correct formula. It is usually too long. Laws or a Karnaugh map make it shorter, and a second table check shows that nothing was lost.

```mermaid
flowchart LR
    T["Truth table"] -->|"one product per 1"| S["Sum of products"]
    S -->|"laws or Karnaugh map"| M["Shorter formula"]
    M -->|"one gate per operation"| C["Circuit"]
    M -->|"check every row"| T
```

**How to read this diagram.** The arrow back to the table is part of the method. With n inputs there are 2ⁿ rows, and checking all of them is a proof.

---

## Closing the Loop

You started this course with propositional logic in Chapter 01: propositions that are TRUE or FALSE, connected by ∧ (AND), ∨ (OR), ¬ (NOT), → (implies), ↔ (biconditional).

Boolean algebra is the same system — but studied from the hardware side. When an engineer designs a CPU, they're building physical mechanisms (transistors → logic gates → circuits) that implement Boolean operations. The mathematics of propositional logic IS the mathematics of digital hardware.

By the end of this chapter, you'll see:
- How De Morgan's laws turn one circuit into another.
- How a truth table becomes a circuit.
- What the SAT problem (Boolean satisfiability) asks, and why it is hard.
- How bitwise operations in your code are Boolean algebra, applied to 32 or 64 bits at once.

---

## Boolean Variables and Operations

A **Boolean variable** takes values in {0, 1} (false/true, off/on, LOW/HIGH).

The three fundamental operations:

| Operation | Symbol | Logic | Gates |
|-----------|--------|-------|-------|
| NOT | ¬A, A̅, ~A | complement | inverter |
| AND | A·B, A∧B, AB | conjunction | AND gate |
| OR | A+B, A∨B | disjunction | OR gate |

**Priority:** NOT binds tightest, then AND, then OR (just like × before + in arithmetic).

**XOR (exclusive OR):** A ⊕ B = (A ∨ B) ∧ ¬(A ∧ B) = "exactly one of A, B is true."

XOR undoes itself: (A ⊕ B) ⊕ B = A. Parity bits and the one-time pad both use this.

---

## Boolean Algebra Laws

These are the same identities from Chapter 05 (sets) and Chapter 01 (logic) — unified:

| Law | AND form | OR form |
|-----|----------|---------|
| Identity | A · 1 = A | A + 0 = A |
| Annihilation | A · 0 = 0 | A + 1 = 1 |
| Idempotence | A · A = A | A + A = A |
| Complement | A · Ā = 0 | A + Ā = 1 |
| Double negation | ¬(¬A) = A | — |
| Commutativity | A·B = B·A | A+B = B+A |
| Associativity | (A·B)·C = A·(B·C) | (A+B)+C = A+(B+C) |
| Distributivity | A·(B+C) = A·B + A·C | A+(B·C) = (A+B)·(A+C) |
| De Morgan | ¬(A·B) = Ā + B̄ | ¬(A+B) = Ā · B̄ |
| Absorption | A·(A+B) = A | A+(A·B) = A |

**The law of duality:** Any Boolean identity remains valid if you swap AND↔OR and 0↔1 throughout. This is why AND/OR laws always come in pairs. *Why it works:* negate every variable and both sides of the identity, and push the negations inwards with De Morgan. Every AND becomes an OR, every 0 a 1, and the negations at the variables cancel.

**Prove one law from others:** A + Ā·B = (A + Ā)·(A + B) [distributivity] = 1·(A + B) [complement] = A + B [identity]. We use this below.

---

## Logic Gates: Hardware Implements Algebra

A **logic gate** is a physical device (implemented with transistors) that computes a Boolean function.

```
AND gate:     A ──┐
              B ──┤>── A·B

OR gate:      A ──┐
              B ──┤≥1── A+B

NOT gate:     A ──┤o── Ā

NAND gate:    A ──┐
              B ──┤>o── ¬(A·B) = Ā+B̄   (AND then NOT)

NOR gate:     A ──┐
              B ──┤≥1o── ¬(A+B) = Ā·B̄  (OR then NOT)

XOR gate:     A ──┐
              B ──┤=1── A⊕B
```

**NAND and NOR are functionally complete:** any Boolean function can be implemented using only NAND gates (or only NOR gates). One type of building block is enough.

**Proof that NAND is functionally complete:**
```
NOT A     = NAND(A, A)
A AND B   = NAND(NAND(A,B), NAND(A,B))  = NOT(NAND(A,B))
A OR B    = NAND(NAND(A,A), NAND(B,B))  = NAND(NOT A, NOT B) = ¬(Ā·B̄) = A+B (De Morgan) ✓
```

This shows that NAND can imitate NOT, AND and OR. Why is that enough? Because the next section builds **every** truth table from NOT, AND and OR. Both parts together are the proof. (The constants come too: 1 = NAND(A, NAND(A, A)), and 0 is its negation.)

**AND and OR alone are not complete,** not even if you may also use the constants 0 and 1. Change one input from 0 to 1. The output of an AND or OR gate can then stay the same or go up, but never go down. The next gate gets inputs that stayed or went up, so the same holds for its output, and so on through the whole circuit. But NOT A goes *down*, from 1 to 0, when A goes up. So no such circuit computes NOT A. ∎

---

## From Truth Table to Circuit: Sum of Products

**Problem:** Given a truth table, build a Boolean expression (and then a circuit) that produces the correct output.

**Minterm:** A product (AND) of all variables (negated or not) that evaluates to 1 for exactly one input row.

**Sum of Products (SOP) / canonical DNF:**  
Take all rows where the output is 1. For each such row, write the minterm. OR all minterms together.

**Example: XOR from truth table**

| A | B | A⊕B | minterm |
|---|---|-----|---|
| 0 | 0 | 0   | |
| 0 | 1 | 1   | Ā·B |
| 1 | 0 | 1   | A·B̄ |
| 1 | 1 | 0   | |

**SOP form:** A⊕B = (Ā·B) + (A·B̄)

Circuit: two AND gates + one OR gate (plus NOT gates for Ā and B̄). Correct.

This procedure ALWAYS works: any truth table → SOP form → circuit.

**Why it is correct.** Each minterm is 1 in its own row and 0 in all others. So in a row where the output should be 1, its own minterm makes the OR 1. In a row where the output should be 0, no minterm in the sum belongs to this row, so all are 0 and the OR is 0. ∎ One special case: if the output is 0 in every row, there is no minterm to write. Use A·Ā.

---

## Minimization: Why Simplification Matters

The SOP form is correct but often not minimal. More gates = larger chip, higher cost, more power, more heat.

**Algebraic simplification:**

```
F(A, B, C) = A·B·C + A·B·C̄
           = A·B·(C + C̄)    [distributivity]
           = A·B·1           [complement law]
           = A·B             [identity]
```

Before: two 3-input AND gates, one OR gate and an inverter for C. After: one 2-input AND gate.

### Karnaugh Maps (K-Maps)

A **Karnaugh map** is a visual tool for simplifying Boolean expressions by grouping minterms that differ in one variable.

**2-variable K-map for F = Ā·B + A·B:**

```
       B=0    B=1
A=0 │  0   │  1  │
A=1 │  0   │  1  │

Column B=1 is all 1s → F = B (A is irrelevant)
```

**3-variable K-map:** Gray code ordering (only one bit changes between adjacent cells) allows grouping:

```
         BC=00  BC=01  BC=11  BC=10
A=0  │   0   │   1   │   1   │   0   │
A=1  │   0   │   1   │   1   │   0   │
```

The 4 middle cells (BC=01, BC=11 in both A=0 and A=1 rows) group to **C**. Read it off the labels: in BC=01 and BC=11 the value of C is 1 both times, B is once 0 and once 1, and A is once 0 and once 1. What stays the same remains; what changes drops out.

*Check with one cell:* A=0, B=0, C=1 holds a 1. The answer "C" gives 1 there. The tempting answer "B" gives 0.

**K-map grouping rules:**
- Groups must be rectangles of size 1, 2, 4, 8, ... (powers of 2).
- Groups may wrap around edges (the map is toroidal).
- Larger groups → fewer literals in the resulting term → simpler circuit.
- Cover all 1-cells with as few groups as possible, each as large as possible. **Groups may overlap:** covering a 1 twice is harmless, because X + X = X.

**K-maps are only practical up to 4-5 variables.** Beyond that, computer-aided design (CAD) tools use algorithms. Quine–McCluskey finds a minimal two-level form; for large circuits tools use heuristics.

---

## The SAT Problem: Boolean Algebra Meets Complexity

**Boolean Satisfiability (SAT):**  
Given a Boolean formula, does there exist an assignment of TRUE/FALSE to its variables that makes the formula TRUE?

**Example:**  
F = (A ∨ B) ∧ (Ā ∨ C) ∧ (B̄ ∨ C̄)

Is F satisfiable? Try A=T, B=F, C=T:
- (T ∨ F) = T ✓
- (F ∨ T) = T ✓
- (T ∨ F) = T ✓

Yes — the formula is satisfiable. ✓

**Why SAT matters:**
- SAT was the FIRST problem proven NP-complete (Cook–Levin theorem, 1971).
- NP-complete means two things. SAT is in NP: if somebody gives you an assignment, you can check it in polynomial time. And every problem in NP can be reduced to SAT in polynomial time.
- No polynomial-time algorithm for SAT is known. If you found one, you would have proved P = NP. If you proved that none exists, you would have proved P ≠ NP.

**But SAT solvers work in practice:**
- Solvers such as MiniSat and CaDiCaL handle many industrial formulas with a very large number of variables. Other formulas with only a few hundred variables defeat them. NP-complete is a statement about the worst case.
- They do not try all 2ⁿ assignments. *Unit propagation*: if a clause has one literal left, that literal must be true. *Clause learning* (CDCL): after a conflict, remember its reason as a new clause.
- Z3 is an *SMT* solver: a SAT solver combined with knowledge about numbers, arrays and so on.
- Applications: checking that two circuits compute the same function, software verification, planning, solving version constraints.

**How to ask a solver for a proof.** "Are F and G equivalent?" is the question "is F ⊕ G unsatisfiable?". If the solver finds an assignment, it is a counterexample. If there is none, F and G are equal for all inputs. Over finitely many Boolean variables a complete search *is* a proof.

---

## Bitwise Operations: Boolean Algebra in Your Code

Every programming language exposes Boolean algebra directly through bitwise operators:

| Boolean algebra | Java/TypeScript | Applies to |
|-----------------|----------------|------------|
| A AND B | `a & b` | Integers (bit by bit) |
| A OR B | `a \| b` | Integers |
| A XOR B | `a ^ b` | Integers |
| NOT A | `~a` | Integer (bitwise complement) |
| Left shift | `a << n` | Multiplies by 2ⁿ, if the result fits (otherwise the top bits are lost) |
| Right shift | `a >> n` | Divides by 2ⁿ and rounds down: `-5 >> 1` is -3, while `-5 / 2` is -2 in Java |

**Power-of-2 check using Boolean algebra:**

n is a power of 2 iff n has exactly one bit set.

```java
boolean isPowerOf2(int n) {
    return n > 0 && (n & (n - 1)) == 0;
    // n     =  0001000  (e.g., 8)
    // n-1   =  0000111
    // n&(n-1) = 0000000 = 0 → exactly one bit set ✓
    
    // n     =  0001001  (9 — not power of 2)
    // n-1   =  0001000
    // n&(n-1) = 0001000 ≠ 0 → fails ✓
}
```

**Why it works for every n > 0.** Write n in binary as (some bits) 1 0…0, where the shown 1 is the lowest 1-bit. Subtracting 1 turns this 1 into 0 and the zeros behind it into ones, and leaves the bits in front alone. So n & (n−1) is n without its lowest 1-bit. The result is 0 exactly when that was the only one. ∎ (Two examples, as in the comments, would not prove it.)

**Extracting bits (bitmask patterns):**

```java
// Set bit k: n | (1 << k)
// Clear bit k: n & ~(1 << k)
// Toggle bit k: n ^ (1 << k)
// Check if bit k is set: (n >> k) & 1
```

**Permission systems using bitmasks:**

```typescript
const READ    = 0b100;  // 4
const WRITE   = 0b010;  // 2
const EXECUTE = 0b001;  // 1

const perms = READ | WRITE;   // 0b110 = 6

function can(perms: number, needed: number): boolean {
    return (perms & needed) === needed;   // are ALL needed bits set?
}

can(perms, READ);    // true
can(perms, EXECUTE); // false
can(perms, READ | EXECUTE); // false: one of the two is missing
```

**The trap:** `(perms & needed) !== 0` asks "is *any* needed bit set?". For one bit it is the same question. For `READ | EXECUTE` it says yes although EXECUTE is missing. This is "∃ instead of ∀" from Chapter 02, written in bits.

The numbers are those of UNIX file permissions: r = 4, w = 2, x = 1, so `rwx` = 7 = 111₂ and `rw-` = 6.

---

## Connecting the Course: Everything Was About Boolean Reasoning

Looking back at CSE101:

| Chapter | Concept | Boolean connection |
|---------|---------|-------------------|
| 01 | Propositional logic | Boolean algebra IS propositional logic |
| 02 | Quantifiers | Over a finite domain ∀ is a long AND and ∃ a long OR |
| 03 | Proofs | Proof by contradiction = show ¬P → F (Boolean 0) |
| 04 | Induction | Loop invariant = a Boolean property preserved by each step |
| 05 | Sets | Set operations ARE Boolean algebra on membership predicates |
| 06 | Relations | Relation membership is a Boolean predicate on pairs |
| 07 | Functions | Injectivity/surjectivity are Boolean properties of relations |
| 08-09 | Counting | Counting subsets = enumerating Boolean vectors |
| 10 | Recurrences | The number of truth table rows: R(n) = 2·R(n−1), R(0) = 1, so 2ⁿ |
| 11 | Graphs | Connectivity = reachability, a Boolean property |
| 12 | Boolean algebra | The laws themselves |

---

## Section Challenge

> ### Circuit Design from Spec to Implementation
>
> You're designing hardware logic for a priority encoder. Three input signals (A, B, C) represent button presses. Your output has two bits (Y₁, Y₀) that encode which button was pressed with highest priority (C > B > A). If no button is pressed, output is 00.
>
> Priority table:
> | C | B | A | Y₁ | Y₀ | Meaning |
> |---|---|---|----|----|---------|
> | 0 | 0 | 0 | 0  | 0  | No press |
> | 0 | 0 | 1 | 0  | 1  | A pressed |
> | 0 | 1 | 0 | 1  | 0  | B pressed |
> | 0 | 1 | 1 | 1  | 0  | B wins (B > A) |
> | 1 | 0 | 0 | 1  | 1  | C pressed |
> | 1 | 0 | 1 | 1  | 1  | C wins |
> | 1 | 1 | 0 | 1  | 1  | C wins |
> | 1 | 1 | 1 | 1  | 1  | C wins |
>
> **Question 1:** Write the canonical SOP expression for Y₁ and Y₀ from the truth table.
>
> **Question 2:** Simplify Y₁ and Y₀ algebraically (or using K-map reasoning).
>
> **Question 3:** Verify your simplified expressions produce the correct truth table.
>
> **Question 4:** What is the minimum gate count for Y₁ and Y₀ combined?

<details>
<summary>Full derivation + answers</summary>

```
QUESTION 1: Canonical SOP from truth table

Rows where Y₁ = 1 (output bit 1 is high):
  C=0,B=1,A=0: C̄·B·Ā
  C=0,B=1,A=1: C̄·B·A
  C=1,B=0,A=0: C·B̄·Ā
  C=1,B=0,A=1: C·B̄·A
  C=1,B=1,A=0: C·B·Ā
  C=1,B=1,A=1: C·B·A

Y₁ = C̄·B·Ā + C̄·B·A + C·B̄·Ā + C·B̄·A + C·B·Ā + C·B·A

Rows where Y₀ = 1 (output bit 0 is high):
  C=0,B=0,A=1: C̄·B̄·A
  C=1,B=0,A=0: C·B̄·Ā
  C=1,B=0,A=1: C·B̄·A
  C=1,B=1,A=0: C·B·Ā
  C=1,B=1,A=1: C·B·A

Y₀ = C̄·B̄·A + C·B̄·Ā + C·B̄·A + C·B·Ā + C·B·A

──────────────────────────────────────────────────────────

QUESTION 2: Simplification

SIMPLIFY Y₁ (take the products in pairs that differ in A only):

  C̄·B·Ā + C̄·B·A = C̄·B·(Ā+A) = C̄·B
  C·B̄·Ā + C·B̄·A = C·B̄
  C·B·Ā + C·B·A  = C·B

  Y₁ = C̄·B + C·B̄ + C·B
     = C̄·B + C·(B̄+B)      [distributivity]
     = C̄·B + C             [complement, identity]
     = C + B                [C + C̄·X = C + X, proved above]

  In words: "B or C was pressed."

SIMPLIFY Y₀:

  Y₀ = C̄·B̄·A + C·B̄ + C·B     [the same pairs as before]
     = C̄·B̄·A + C
     = C + B̄·A              [C + C̄·X = C + X, with X = B̄·A]

  In words: "C was pressed, or A without B."

──────────────────────────────────────────────────────────

QUESTION 3: Verification, all 8 rows

VERIFY Y₁ = B + C:
  B=0, C=0 → 0 ✓ (rows 0, 1)
  B=1, C=0 → 1 ✓ (rows 2, 3)
  B=0, C=1 → 1 ✓ (rows 4, 5)
  B=1, C=1 → 1 ✓ (rows 6, 7)

VERIFY Y₀ = C + A·B̄:
  C=0, B=0, A=0: 0 + 0·1 = 0 ✓ (row 0: Y₀=0)
  C=0, B=0, A=1: 0 + 1·1 = 1 ✓ (row 1: Y₀=1)
  C=0, B=1, A=0: 0 + 0·0 = 0 ✓ (row 2: Y₀=0)
  C=0, B=1, A=1: 0 + 1·0 = 0 ✓ (row 3: Y₀=0)
  C=1, B=0, A=0: 1 + 0·1 = 1 ✓ (row 4: Y₀=1)
  C=1, B=0, A=1: 1 + 1·1 = 1 ✓ (row 5: Y₀=1)
  C=1, B=1, A=0: 1 + 0·0 = 1 ✓ (row 6: Y₀=1)
  C=1, B=1, A=1: 1 + 1·0 = 1 ✓ (row 7: Y₀=1) ✓

──────────────────────────────────────────────────────────

All 8 rows are all possible inputs, so this is a proof, not a sample.

──────────────────────────────────────────────────────────

QUESTION 4: Minimum gate count

Y₁ = B + C
  1 OR gate. Gate count: 1.

Y₀ = C + A·B̄
  1 NOT gate (for B̄)
  1 AND gate (for A·B̄)
  1 OR gate (for C + A·B̄)
  Gate count: 3.

TOTAL: 4 gates (2 OR, 1 NOT, 1 AND).

IS 4 THE MINIMUM? Showing a circuit with 4 gates proves "at most 4". For "at
least 4" somebody must rule out every circuit with 3 gates. With the inputs A, B, C
and gates NOT, 2-input AND, 2-input OR there are finitely many circuits with 3
gates. `labs/audit/check_claims.py` builds all of them, and none gives both
outputs. So 4 is the minimum for these gate types. With other gates the number
may change.

COMPARE WITH THE CANONICAL FORM (gates with as many inputs as needed):
  Y₁: 6 ANDs + 1 OR.  Y₀: 5 ANDs + 1 OR.  Shared inverters: 3.
  Four of the minterms appear in both outputs and can be shared:
  6 + 5 - 4 = 7 different ANDs, 2 ORs, 3 inverters: 12 gates.
```

</details>

---

## Common mistakes and misconceptions

**Mistake 1: Confusing bit operations with logical operations in code**
- `&` (bitwise AND) vs `&&` (logical AND) in Java/C++. 
- `&&` short-circuits (stops if first operand is false). `&` evaluates both and operates on all bits.
- `if (x != null && x.isEmpty())` is correct. `if (x != null & x.isEmpty())` throws a NullPointerException when x is null.

**Mistake 2: K-map grouping errors**
- Groups MUST be rectangles with sizes that are powers of 2: 1, 2, 4, 8.
- A 3-cell group is NOT valid. You must cover it with overlapping 2-cell groups.
- Groups CAN wrap: the left column and right column are "adjacent" in a toroidal K-map.

**Mistake 3: Thinking De Morgan's law reverses precedence**
- ¬(A+B) = Ā·B̄ — correct. The ¬ distributes, AND and OR SWAP.
- ¬(A+B)·C = (Ā·B̄)·C, not (Ā·B̄)·C̄ — the ¬ stands in front of (A+B) only.

**Mistake 4: Assuming SOP is always the minimum implementation**
- SOP (sum of products) gives a 2-level circuit (AND-OR) which is fast, but not always minimum.
- Product of Sums (POS = OR-AND) or NAND-NAND implementations may use fewer gates.
- Modern synthesis tools explore multiple representations.

---

## Practice problems

Try each one before you open the answer. Each answer names the step that earns the credit.

**Problem 12.1** M(A, B, C) is 1 if at least two inputs are 1. Write the sum of products, then simplify with a Karnaugh map.

<details>
<summary>Worked answer</summary>

Sum of products: Ā·B·C + A·B̄·C + A·B·C̄ + A·B·C. In the map there are three groups of two cells, and all of them use the cell A·B·C: M = A·B + A·C + B·C. *Credit:* letting the groups overlap. Without overlap you would get A·B + A·B̄·C + Ā·B·C, which is correct and longer.

</details>

**Problem 12.2** Prove the absorption law A + A·B = A from the other laws.

<details>
<summary>Worked answer</summary>

A + A·B = A·1 + A·B [identity] = A·(1 + B) [distributivity] = A·1 [annihilation] = A [identity]. ∎ *Credit:* one law per step, named.

</details>

**Problem 12.3** **Predict first:** what does `n & -n` give for n = 12? Why?

<details>
<summary>Worked answer</summary>

4. In two's complement −n = ~n + 1. 12 = 1100₂. ~12 ends in …0011, plus 1 gives …0100. The AND keeps only the bit that both have: 0100₂ = 4, the lowest 1-bit of n. *Credit:* following the carry: it runs through the trailing ones of ~n and stops at the place of the lowest 1 of n.

</details>

**Problem 12.4** Show that XOR, AND and the constant 1 together are functionally complete. **Then take the constant 1 away.**

<details>
<summary>Worked answer</summary>

NOT A = A ⊕ 1. With NOT and AND, De Morgan gives OR: A + B = ¬(Ā·B̄). And NOT, AND, OR build every table. ∎ *Without 1:* if all inputs are 0, XOR gives 0 and AND gives 0, so every circuit gives 0. NOT A must give 1 for A = 0. Impossible. ∎ *Credit:* an invariant ("all zeros in, zero out") that holds for every circuit, not only for the ones you tried.

</details>

---

## More common misconceptions

| Tempting idea | What is true |
| --- | --- |
| Karnaugh groups must not overlap. | They may. X + X = X, so covering a 1 twice does no harm. |
| The constant letter in a group is the one that changes. | The one that stays the same remains in the product. The others drop out. |
| `(p & mask) != 0` checks that all bits are set. | It checks that at least one is. For all: `(p & mask) == mask`. |
| NP-complete means unsolvable. | It means: no polynomial algorithm is known for all inputs. Many single inputs are easy. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Minterm** | a product with every variable once; 1 in exactly one row |
| **Sum of products** | OR of the minterms of all rows with output 1 |
| **Functionally complete** | every truth table can be built from these gates |
| **Karnaugh map** | a table in which neighbours differ in one variable |
| **Duality** | swap AND with OR and 0 with 1: an identity stays true |
| **SAT** | is there an assignment that makes the formula true? |

## Self-test

Answer first, then open the answers.

1. Simplify A·B + A·B̄.
2. Write the sum of products for a function that is 1 only at A=1, B=0, C=1.
3. Build NOT A with one NAND gate.
4. What is the dual of A·(A + B) = A?
5. perms = 0b101, needed = 0b110. What do the two checks say?
6. How can a SAT solver show that two circuits are equal for every input?

<details>
<summary>Answers with reasons</summary>

1. A·(B + B̄) = A·1 = A.
2. A·B̄·C: one minterm.
3. NAND(A, A) = ¬(A·A) = Ā.
4. A + A·B = A: the other absorption law.
5. perms & needed = 0b100. "!= 0" says yes, "== needed" says no. Bit 1 is missing.
6. Ask for an input with F ⊕ G = 1. If none exists, they are equal.

</details>

**The chapter on one page.**

- Table → sum of products → simplify → check all rows.
- Grouped cells: keep what is constant.
- All bits: `(p & m) == m`. Any bit: `(p & m) != 0`.
- Finite and complete = proof.

---

## Course Capstone: What You Now Can Do

After Chapter 12 you should be able to do this. If one line feels shaky, go back to that chapter before the exam:

- **Logic (Ch01-02):** translate any English claim into formal logic, evaluate its truth, negate it precisely.
- **Proofs (Ch03-04):** prove or disprove claims using direct proof, contradiction, contrapositive, induction.
- **Sets (Ch05):** model collections, operations, and power sets; apply inclusion-exclusion.
- **Relations (Ch06):** classify relations by their properties; identify equivalence relations and partial orders.
- **Functions (Ch07):** distinguish injective/surjective/bijective; compose and invert; connect them to counting.
- **Counting (Ch08-09):** count permutations and combinations; apply pigeonhole for guaranteed collisions and impossibility proofs.
- **Recurrences (Ch10):** write and solve recurrences; apply Master Theorem; connect to DP.
- **Graphs (Ch11):** model relationships as graphs; reason about connectivity, cycles, and DAG ordering.
- **Boolean Algebra (Ch12):** translate between truth tables, algebraic expressions, and circuits; simplify using laws and K-maps.

**What comes next:** the [proof portfolio](portfolio/README.md), ten proofs of your own with a rubric, and the [final exam](exam/final_exam.md). Following a proof and writing one are different skills. The portfolio trains the second.

**Next:** [the proof portfolio](portfolio/README.md) and [the final exam](exam/final_exam.md)

---

> [< Previous: 11 Graph Theory Foundations](11_Graph_Theory_Foundations.md) | [Course Index](README.md)

---

*Continue with [CSE102 Programming Fundamentals](../CSE102_Programming_Fundamentals/README.md).*
