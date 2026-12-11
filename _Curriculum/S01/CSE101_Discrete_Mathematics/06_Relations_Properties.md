# Chapter 06 — Relations & Properties

> [< Previous: 05 Sets & Operations](05_Sets_Operations.md) | [Course Index](README.md) | [Next → 07 Functions & Properties](07_Functions_Properties.md)

---

| | |
| --- | --- |
| **Why this matters** | Java asks you to write `equals` and `compareTo`, and asks in its documentation for symmetry and transitivity. If you break them, a set loses elements, depending on the order of insertion, and no error appears. |
| **What you can do afterwards** | (1) test a relation for reflexivity, symmetry, antisymmetry and transitivity, and give a counterexample for each failure; (2) prove that equivalence classes partition a set; (3) tell partial order, total order and total preorder apart; (4) check a comparator against its contract; (5) compute a transitive closure by hand |
| **You need** | [Chapter 02](02_Predicate_Logic_Quantifiers.md): ∀ with implications. [Chapter 05](05_Sets_Operations.md): A × B and subsets. |
| **Time and route** | About 4 hours reading, 4 hours practice. Core: the four properties, equivalence relations, orders. The code section is for everybody who writes `equals`. |
| **Verified on** | Properties recomputed with Python 3.13; [`NearIntDemo.java`](labs/lab3/NearIntDemo.java) run with Java 1.8. Graded practice: [Lab 3](labs/LAB3_Relations_And_Functions.md). |

## Before you start

- **Pairs.** A × B is the set of all pairs ([Chapter 05](05_Sets_Operations.md)). A relation is a subset of it: the pairs for which the sentence is true.
- **True without cases.** An implication whose "if" never happens is true ([Chapter 01](01_Propositional_Logic.md)). So the empty relation is symmetric and transitive.

## The big picture

"Has the same age as", "is at most", "depends on": sentences with two slots. Collect the pairs for which the sentence is true, and you have a relation. Three properties together make it an equivalence (it sorts things into groups), three others make it an order (it lines things up).

```mermaid
flowchart TD
    R["Relation on a set"] -->|"reflexive and transitive"| P["Preorder"]
    P -->|"also symmetric"| E["Equivalence: groups"]
    P -->|"also antisymmetric"| O["Partial order"]
    P -->|"all pairs comparable"| T["Total preorder: can be sorted, ties allowed"]
    O -->|"all pairs comparable"| L["Total order: one line, no ties"]
```

**How to read this diagram.** Each arrow adds one property. The name **preorder** means only: reflexive and transitive. Sorting needs the box "total preorder". A TreeSet that should keep all your objects needs the box "total order", because it treats a tie as "the same".

---

## The Problem Relations Solve

You know from Chapter 05 that a Cartesian product A × B gives you all possible ordered pairs. But in practice, **most pairs don't have a meaningful connection**.

Consider employees and projects. A × B would give you every (employee, project) combination — hundreds of pairings. The *actual* assignments are a small subset: only the pairs where the employee IS on that project.

A **relation** is that subset. It says: among all possible connections, these specific ones exist.

This isn't abstract. You use relations constantly:
- "User X follows user Y" — a relation on users
- "Table A references table B" — a foreign key relation on tables
- "File A imports file B" — a dependency relation on files
- "n ≤ m" — a relation on integers
- "String s₁ comes before s₂ alphabetically" — a relation on strings

Every database foreign key, every graph edge, every ordering you've ever used is a mathematical relation.

---

## Definition: Binary Relation

A **binary relation R on set A** is a subset of A × A.

We write **a R b** (or (a, b) ∈ R) to say "a is related to b."

```
A = {Alice, Bob, Carol, Dave}

"is manager of" relation:
R = { (Alice, Bob), (Alice, Carol), (Bob, Dave) }

Alice R Bob  ✓ (Alice manages Bob)
Bob R Alice  ✗ (Bob does not manage Alice)
```

A relation is a **set of ordered pairs**. No functions, no algorithms — just a collection of "a relates to b" facts.

### Directed Graph View

Every relation corresponds to a directed graph: elements are vertices, pairs are directed edges.

```
Alice ──→ Bob
  │         │
  └──→ Carol  └──→ Dave
```

Properties of the relation become visible graph properties. This duality is why graph algorithms and relation theory end up in the same textbook.

---

## The Four Key Properties

Each property is a constraint on which pairs the relation contains. Properties can combine — a relation can have multiple properties at once.

---

### Property 1: Reflexive — "Every element relates to itself"

**Formal:** R is reflexive if ∀a ∈ A. a R a

The relation must contain all "self-pairs": (a, a) for every element a.

**Analogy:** Every file has *itself* as a dependency-or-equal relationship. Every integer is ≤ itself. Every person knows themselves.

**Directed graph signature:** Every vertex has a **self-loop**.

```
REFLEXIVE examples on {1, 2, 3}:
  ≤ relation:  {(1,1), (1,2), (1,3), (2,2), (2,3), (3,3)} — has (1,1),(2,2),(3,3) ✓
  = relation:  {(1,1), (2,2), (3,3)} — has all self-pairs ✓

NOT REFLEXIVE:
  < relation:  {(1,2), (1,3), (2,3)} — missing (1,1),(2,2),(3,3) ✗
  "is parent of": a person is not their own parent ✗
```

**Irreflexive:** R is irreflexive if ∀a ∈ A. (a, a) ∉ R — NO self-pairs. (`<` is irreflexive.)

---

### Property 2: Symmetric — "If a relates to b, then b relates to a"

**Formal:** R is symmetric if ∀a,b ∈ A. a R b → b R a

**Analogy:** Friendship. If Alice is friends with Bob, Bob is friends with Alice. Every edge is bidirectional.

**Directed graph signature:** Whenever there's an edge a → b, there's also b → a. Equivalently, every directed edge can be replaced by an undirected edge.

```
SYMMETRIC:
  "is a sibling of": Alice sibling Bob → Bob sibling Alice ✓
  "is the same age as": reflexive too, actually an equivalence relation ✓

NOT SYMMETRIC:
  "is manager of": Alice manages Bob ≠ Bob manages Alice ✗
  ≤ on integers: 1 ≤ 2 but 2 ≰ 1 ✗
```

---

### Property 3: Antisymmetric — "If a relates to b AND b relates to a, they must be equal"

**Formal:** R is antisymmetric if ∀a,b ∈ A. (a R b ∧ b R a) → a = b

**Common misread:** Antisymmetric does NOT mean "a R b implies b does NOT R a." It just says: if BOTH directions hold, the two elements must be identical. You can have (a, b) and (b, a) only when a = b.

**Analogy:** "Stands at the same place as, or before" in a queue where nobody shares a place. If Ana stands at or before Ben, and Ben at or before Ana, they stand at the same place, so they are the same person. The everyday "is at least as tall as" is *not* antisymmetric: two different people can have the same height.

**Directed graph signature:** No 2-cycles between distinct vertices. Self-loops are allowed.

```
ANTISYMMETRIC:
  ≤ on integers: if a ≤ b AND b ≤ a, then a = b ✓ (classic antisymmetry)
  "is ancestor of": A ancestor B and B ancestor A ⟹ A = B (a person is their own ancestor by convention) ✓
  "is a subset of" (⊆): A ⊆ B and B ⊆ A implies A = B ✓

NOT ANTISYMMETRIC:
  "is a sibling of": Alice sibling Bob AND Bob sibling Alice, but Alice ≠ Bob ✗
```

**Symmetric vs Antisymmetric:** A relation can be BOTH (if the only related pairs are self-pairs, i.e., a R b implies a = b). It can also be neither: on {1, 2, 3} take {(1, 2), (2, 1), (1, 3)}. It is not symmetric, because (1, 3) is there and (3, 1) is not. It is not antisymmetric, because (1, 2) and (2, 1) are both there and 1 ≠ 2. ("Is a colleague of" is no example: it is symmetric.)

---

### Property 4: Transitive — "If a relates to b and b relates to c, then a relates to c"

**Formal:** R is transitive if ∀a,b,c ∈ A. (a R b ∧ b R c) → a R c

**Analogy:** "Can reach" in a network. If router A can reach router B, and B can reach router C, then A can reach router C. Connectivity is transitive.

**Directed graph signature:** Whenever there's a path of length 2 (a → b → c), there's a direct edge (a → c). A transitive relation contains ALL shortcut edges.

```
TRANSITIVE:
  ≤ on integers: 1 ≤ 2 and 2 ≤ 3, so 1 ≤ 3 ✓
  "is ancestor of": A ancestor B and B ancestor C implies A ancestor C ✓
  "is a subset of": A ⊆ B and B ⊆ C implies A ⊆ C ✓

NOT TRANSITIVE:
  "is a direct parent of": A parent B and B parent C, but A is not the direct parent of C ✗
  "is friends with" on social networks: Alice-Bob and Bob-Carol does NOT imply Alice-Carol ✗
```

**Transitive closure:** Given any relation R, its transitive closure R⁺ is the smallest transitive relation that contains R. In graph words: (a, c) ∈ R⁺ if and only if there is a path from a to c with **at least one** edge. For "is the parent commit of", R⁺ is "is a proper ancestor of".

Build it by hand for R = {(1,2), (2,3), (3,4)}:

| round | pairs added because a → b → c | closure so far |
|---|---|---|
| start | | (1,2), (2,3), (3,4) |
| 1 | (1,3) from 1→2→3, (2,4) from 2→3→4 | 5 pairs |
| 2 | (1,4) from 1→3→4 | 6 pairs |
| 3 | none, so we are finished | R⁺ has 6 pairs |

**What people mix up:** one round is not enough. The new pairs can create further shortcuts, so you repeat until a round adds nothing.

---

## Combining Properties: The Big Three Structures

Properties rarely stand alone. Their combinations create the structures you'll use everywhere.

---

### Equivalence Relation = Reflexive + Symmetric + Transitive

**Intuition:** An equivalence relation divides the set into "same bucket" groups. All elements in a bucket are interchangeable with respect to the property.

**Classic examples:**
- "Has the same birthday as" on people (same month/day)
- "Has the same remainder when divided by 7" on integers (modular arithmetic)
- "Is the same type as" in a type system
- a correctly written `equals()` in Java (on objects that are not null)

```
"Same graduating year" on students:
  - Reflexive: a student graduated in the same year as themselves ✓
  - Symmetric: if A and B graduated same year, so did B and A ✓
  - Transitive: if A and B same year, and B and C same year, then A and C same year ✓

This divides students into graduating-year classes: {2022 class}, {2023 class}, ...
```

#### Equivalence Classes

An equivalence relation R on A partitions A into **equivalence classes** — groups where every pair of elements is related.

The equivalence class of element a: **[a] = { x ∈ A | x R a }**

**Key theorem:** Equivalence classes are either identical or completely disjoint. They partition A perfectly — every element is in exactly one class.

**Proof.** *Idea in words:* if two classes have one member in common, that member works as a bridge, and everybody on one side can walk over to the other.

1. *Every element is in some class:* a R a by reflexivity, so a ∈ [a].
2. *Two classes that share an element are equal.* Suppose z ∈ [a] and z ∈ [b]. So z R a and z R b.
3. By symmetry a R z. With z R b and transitivity: a R b. This is the bridge.
4. Now let x ∈ [a], so x R a. With a R b and transitivity: x R b, so x ∈ [b]. Hence [a] ⊆ [b].
5. Swap the roles of a and b (the situation is symmetric): [b] ⊆ [a]. So [a] = [b].
6. By step 1 every element is in at least one class, by steps 2 to 5 in at most one. ∎

Each of the three properties was used: reflexivity in step 1, symmetry in step 3, transitivity in steps 3 and 4. Drop one, and the theorem fails. "Differs by at most 1" on {1, 2, 3} is reflexive and symmetric, but not transitive. The "class" of 1 would be {1, 2}, the one of 2 would be {1, 2, 3}: they overlap and are not equal.

```
A = {0, 1, 2, 3, 4, 5, 6}
R = "same remainder mod 3"

[0] = {0, 3, 6}   (remainder 0)
[1] = {1, 4}      (remainder 1)
[2] = {2, 5}      (remainder 2)

These three classes cover all of A and share no elements. ✓
```

**Quotient set A/R:** The set of all equivalence classes. Here: A/R = { {0,3,6}, {1,4}, {2,5} } — three "buckets."

---

#### Why Java's equals() Contract Is an Equivalence Relation

Java's Object.equals() contract requires:
1. **Reflexive:** `x.equals(x)` is true.
2. **Symmetric:** `x.equals(y)` implies `y.equals(x)`.
3. **Transitive:** if `x.equals(y)` and `y.equals(z)`, then `x.equals(z)`.

These are *exactly* the three equivalence relation axioms. (The contract also asks for two practical things: the answer does not change while the objects do not change, and `x.equals(null)` is false. And `hashCode()` must agree: equal objects need equal hash codes.)

**What goes wrong if you violate them?** Suppose somebody wants "close enough" to count as equal:

```java
// BROKEN equals() — not transitive
final class NearInt {
    final int v;
    NearInt(int v) { this.v = v; }
    @Override public boolean equals(Object o) {
        return o instanceof NearInt && Math.abs(this.v - ((NearInt) o).v) <= 1;
    }
    @Override public int hashCode() { return 0; }   // 1~2, 2~3, 3~4, ...: every hash would have to be the same
}
```

1 equals 2 and 2 equals 3, but 1 does not equal 3. A `HashSet` stores a new element only if it equals none of those already there. So watch what happens when the same three numbers arrive in two different orders:

| inserted in the order 1, 2, 3 | set afterwards | inserted in the order 2, 1, 3 | set afterwards |
|---|---|---|---|
| add 1 | {1} | add 2 | {2} |
| add 2: equals 1, rejected | {1} | add 1: equals 2, rejected | {2} |
| add 3: not equal to 1, added | {1, 3} | add 3: equals 2, rejected | {2} |

The same three elements give a set of size 2 or of size 1, depending on the order. No error, no warning. The question "how many different elements are there?" has no answer, because there are no equivalence classes to count: the classes of the key theorem exist only if the relation is transitive. (`labs/lab3/NearIntDemo.java` prints both sizes.)

A second, different mistake is a `hashCode()` that does not fit `equals()`: then two equal objects can land in different buckets, and `contains` can say "no" although an equal element is stored. That bug can happen with a perfectly good equivalence relation.

The fix is always: make equals() define a proper equivalence relation.

---

### Partial Order = Reflexive + Antisymmetric + Transitive

A **partial order** is a way of ranking elements where:
- Every element is ≥ itself (reflexive).
- No two distinct elements are both ≥ each other (antisymmetric).
- Rankings chain (transitive).

"Partial" because not all pairs need to be comparable. Some elements may be **incomparable** — neither a ≤ b nor b ≤ a.

**Classic examples:**
- ≤ on numbers (total order — all pairs comparable)
- ⊆ on sets (partial order — {1} and {2} are incomparable subsets of {1,2})
- "File A is file B, or must be compiled before it" in a build system without circular dependencies
- "a divides b" on the positive integers: 2 and 3 are incomparable

```
Build dependency order on {A, B, C, D}:
  A must compile before B  → A ≤ B
  A must compile before C  → A ≤ C
  B must compile before D  → B ≤ D

Derived by transitivity: A ≤ D (A before B before D)
Are B and C comparable? No — neither depends on the other. INCOMPARABLE.
```

A **total order** is a partial order where every pair IS comparable.

If you drop antisymmetry but keep reflexive, transitive and "every pair is comparable", you get a **total preorder**: ties between different elements are allowed. Sorting people by age is the everyday case. Sorting algorithms work with total preorders; a *stable* sort keeps tied elements in their old order.

**Hasse diagram:** The standard drawing of a partial order — draw elements as nodes, edges go upward for direct ordering relationships, omit transitive shortcuts (they're implied by path).

---

## Quick Reference: Spotting Properties

| Property | Key test | Quick example |
|----------|----------|---------------|
| Reflexive | Matrix diagonal is all 1s | ≤ on ℤ |
| Irreflexive | Matrix diagonal is all 0s | < on ℤ |
| Symmetric | Matrix = its own transpose | "is a sibling of" |
| Antisymmetric | No off-diagonal pair (a,b) AND (b,a) | ≤ on ℤ |
| Transitive | For every path a→b→c, edge a→c exists | "is ancestor of" |

---

## Relations in Code — Concrete Mappings

**`Comparable<T>` (Java) — every pair must be comparable**
```java
// Ties are allowed for sorting, but a TreeSet treats a tie (0) as "the same element".
class Employee implements Comparable<Employee> {
    int salary; long id;
    @Override
    public int compareTo(Employee other) {
        int bySalary = Integer.compare(this.salary, other.salary);   // not this.salary - other.salary: that can overflow
        return bySalary != 0 ? bySalary : Long.compare(this.id, other.id);   // the tie-break keeps two people apart
    }
}
```

**TypeScript: checking for equivalence relation properties**
```typescript
// Type-level: a relation on T is a function (a: T, b: T) => boolean
type Relation<T> = (a: T, b: T) => boolean;

function isReflexive<T>(r: Relation<T>, elements: T[]): boolean {
    return elements.every(a => r(a, a));
}

function isSymmetric<T>(r: Relation<T>, elements: T[]): boolean {
    return elements.every(a => elements.every(b => !r(a, b) || r(b, a)));   // all pairs, none left out
}

// Usage:
const sameLength: Relation<string> = (a, b) => a.length === b.length;
// Reflexive: "abc".length === "abc".length ✓
// Symmetric: if |a|=|b| then |b|=|a| ✓
// Transitive: if |a|=|b|=|c|, then |a|=|c| ✓
// → sameLength is an equivalence relation ✓
```

**Database: foreign key as a relation**
```sql
-- order_items RELATES to orders (many order_items to one order)
-- This is a function-like relation (many-to-one)
ALTER TABLE order_items
    ADD CONSTRAINT fk_order
    FOREIGN KEY (order_id) REFERENCES orders(id);

-- The FK constraint enforces: an order_id that is not NULL must be the id of an existing order.
-- If order_id is also NOT NULL, "item -> its order" is a function (Chapter 07); without it, a partial function.
```

---

## Section Challenge

> ### Is This a Valid Comparator?
>
> A junior engineer writes this `Comparator` for sorting `Task` objects:
>
> ```java
> Comparator<Task> byPriority = (t1, t2) -> {
>     if (t1.priority == Priority.HIGH && t2.priority != Priority.HIGH) return -1;
>     if (t1.priority == Priority.MEDIUM && t2.priority == Priority.LOW) return -1;
>     return 0;
> };
> ```
>
> `Priority` has three values: `HIGH`, `MEDIUM`, `LOW`.
>
> **Question 1:** List all pairs where `byPriority.compare(a, b) < 0` (a comes before b).
>
> **Question 2:** Check if this comparator defines a valid partial order: is it reflexive, antisymmetric, and transitive?
>
> **Question 3:** A `TreeSet<Task>` uses this comparator. What goes wrong, and why?
>
> **Question 4:** Fix the comparator so it defines a total order consistent with HIGH > MEDIUM > LOW.

<details>
<summary>Full derivation + answers</summary>

```
QUESTION 1: Pairs where compare(a,b) < 0 (a before b):

Case 1: t1=HIGH, t2=MEDIUM → -1 (HIGH < MEDIUM in sort = HIGH first) ✓
Case 2: t1=HIGH, t2=LOW    → -1 ✓
Case 3: t1=MEDIUM, t2=LOW  → -1 ✓
All other cases: 0

──────────────────────────────────────────────────────────

QUESTION 2: Does it define an order?

Read "a comes before b or they are tied" as the relation a ≤ b, defined by
compare(a, b) ≤ 0. The comparator only ever returns -1 or 0. So compare(a, b) ≤ 0
is true for ALL pairs:

  REFLEXIVE: yes, compare(a, a) = 0.
  TRANSITIVE: yes: every pair is related, so (a, c) is never missing.
  ANTISYMMETRIC: no. compare(HIGH, MEDIUM) = -1 and compare(MEDIUM, HIGH) = 0,
    so HIGH ≤ MEDIUM and MEDIUM ≤ HIGH, but HIGH ≠ MEDIUM.

A relation in which everything is related to everything orders nothing.

Java's contract for comparators names the broken promise directly:
  sign(compare(a, b)) must be the opposite of sign(compare(b, a)).
  Here: compare(HIGH, MEDIUM) = -1, so compare(MEDIUM, HIGH) must be positive.
  It is 0. The comparator says "HIGH is before MEDIUM" if you ask one way,
  and "they are tied" if you ask the other way.

──────────────────────────────────────────────────────────

QUESTION 3: What goes wrong in TreeSet?

TreeSet calls compare(new element, element in the tree) and treats the answer 0
as "the same element, do not store it again".

  order of insertion      calls                       tree afterwards
  HIGH, then MEDIUM       compare(MEDIUM, HIGH) = 0    {HIGH}          MEDIUM is lost
  MEDIUM, then HIGH       compare(HIGH, MEDIUM) = -1   {HIGH, MEDIUM}  both are there

The result depends on the order of insertion, and nothing reports an error.
A sort may give a wrong order, or stop with the exception "Comparison method
violates its general contract!" (it does not have to notice).

──────────────────────────────────────────────────────────

QUESTION 4: Fixed comparator

The fix: map priorities to integers and use subtraction (or Integer.compare).

Option 1 — integer mapping:
  int rank(Priority p) {
      return switch (p) {
          case HIGH   -> 2;
          case MEDIUM -> 1;
          case LOW    -> 0;
      };
  }
  
  Comparator<Task> byPriority = (t1, t2) ->
      Integer.compare(rank(t2.priority), rank(t1.priority));
      // arguments swapped: the HIGHER rank comes first

  Check:
  - compare(HIGH, HIGH)   = Integer.compare(2, 2) = 0 ✓
  - compare(HIGH, MEDIUM) = Integer.compare(1, 2) < 0: HIGH comes first ✓
  - compare(MEDIUM, HIGH) = Integer.compare(2, 1) > 0: the opposite sign ✓
  - Transitive: it compares integers, and ≤ on integers is transitive ✓

  On the three PRIORITIES this is a total order. On TASKS it is only a total
  preorder: two different HIGH tasks compare as 0. For sorting that is fine.
  For a TreeSet<Task> it is still a bug: the second HIGH task would be dropped.

  Add a tie-break on something that is different for different tasks:

  Comparator<Task> forTreeSet = byPriority.thenComparingLong(t -> t.id);

──────────────────────────────────────────────────────────

THE GENERAL LESSON:

  A comparator must satisfy, for all a, b, c:
    - Opposite signs: sign(compare(a, b)) = -sign(compare(b, a))
    - Transitive: compare(a, b) > 0 and compare(b, c) > 0 gives compare(a, c) > 0
    - Ties behave alike: if compare(a, b) = 0, then a and b compare in the same
      way with every c
  That makes it a total preorder, and sorting works.

  For TreeSet and TreeMap one more thing matters: compare(a, b) = 0 exactly
  when a.equals(b) ("consistent with equals"). Otherwise elements disappear.
```

</details>

---

## Common mistakes and misconceptions

**Mistake 1: Confusing antisymmetric with asymmetric**
- **Antisymmetric:** (a R b ∧ b R a) → a = b. Self-pairs (a R a) are allowed.
- **Asymmetric:** a R b → NOT (b R a). Self-pairs are FORBIDDEN. (Asymmetric implies irreflexive.)
- `≤` is antisymmetric but NOT asymmetric (1 ≤ 1 is valid). `<` is asymmetric.

**Mistake 2: Thinking "symmetric" and "antisymmetric" are opposites**
- A relation on a single element `{(a,a)}` is BOTH symmetric AND antisymmetric.
- A relation with (a,b) and (b,a) for a ≠ b is symmetric but NOT antisymmetric.
- A relation with only (a,b) and not (b,a) for a ≠ b is antisymmetric but NOT symmetric.
- A relation with (a,b), (b,a), and (a,c) for distinct a,b,c is NEITHER.

**Mistake 3: Forgetting to check ALL pairs for transitivity**
- Transitivity requires checking EVERY possible triple (a, b, c). Missing one triple means the property fails.
- For small relations on {1,2,3}: there are 3³ = 27 triples to check (a triple whose first two pairs are not both in the relation cannot break the rule, but you still have to consider it).

**Mistake 4: Assuming "partial" order means "incomplete" or "broken"**
- "Partial" means some pairs may be incomparable — it's not a defect. Dependency graphs, feature hierarchies, and subset ordering are all partial orders.

---

## Practice problems

Try each one before you open the answer. Each answer names the step that earns the credit.

**Problem 6.1** On the integers let a ~ b mean "a − b is even". Prove that ~ is an equivalence relation and name its classes. **Then change "even" to "odd"** and test the three properties again.

<details>
<summary>Worked answer</summary>

*Reflexive:* a − a = 0 is even. *Symmetric:* b − a = −(a − b). *Transitive:* a − c = (a − b) + (b − c), a sum of two even numbers. Classes: the even numbers and the odd numbers. *With "odd":* symmetric yes. Reflexive no, 0 is not odd. Transitive no: 3 − 2 and 2 − 1 are odd, 3 − 1 = 2 is not. *Credit:* the trick a − c = (a − b) + (b − c).

</details>

**Problem 6.2** **Predict first:** how many equivalence relations are there on {1, 2, 3}?

<details>
<summary>Worked answer</summary>

As many as there are ways to cut the set into groups (the key theorem works in both directions): {1,2,3}; {1,2},{3}; {1,3},{2}; {2,3},{1}; {1},{2},{3}. **5.** There are 2⁹ = 512 relations altogether. *Credit:* counting partitions and not relations.

</details>

**Problem 6.3** "a divides b" is a partial order on the positive integers. Prove it. **Then allow all integers.** Which property fails?

<details>
<summary>Worked answer</summary>

*Reflexive:* a = 1 · a. *Transitive:* b = ka and c = lb give c = (lk)a. *Antisymmetric:* b = ka and a = lb give a = lka, so lk = 1 (a ≠ 0). For positive integers k = l = 1 and a = b. ∎ *All integers:* 2 divides −2 and −2 divides 2, but 2 ≠ −2. Antisymmetry fails, because lk = 1 also has the solution l = k = −1. *Credit:* the place where "positive" is used.

</details>

**Problem 6.4** A developer sorts version numbers as strings. Is that a total order? Is it the right one?

<details>
<summary>Worked answer</summary>

It is a total order: strings are compared character by character, and two different strings never tie. It is still the wrong one: "1.10" comes before "1.9", because '1' < '9'. Split at the dots and compare the numbers. *Credit:* separating "satisfies the contract" from "means what we want".

</details>

---

## More common misconceptions

| Tempting idea | What is true |
| --- | --- |
| Antisymmetric means not symmetric. | Equality is both. The relation {(1,2), (2,1), (1,3)} is neither. |
| Symmetric and transitive together give reflexive. | Only for elements that are related to something. The empty relation on {1} is symmetric and transitive, not reflexive. |
| A comparator that returns 0 for different objects is wrong. | It is fine for sorting. It is a problem in a TreeSet or TreeMap. |
| `a.salary - b.salary` is a safe comparator. | The difference can overflow and change its sign. Use `Integer.compare`. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Relation on A** | a subset of A × A |
| **Equivalence relation** | reflexive, symmetric, transitive |
| **Equivalence class [a]** | all x with x R a |
| **Partition** | non-empty, disjoint parts that cover the set |
| **Partial order** | reflexive, antisymmetric, transitive |
| **Transitive closure R⁺** | all pairs connected by a path with at least one edge |

## Self-test

Answer first, then open the answers.

1. Is "shares at least one hobby with" transitive?
2. Which classes has "same remainder when divided by 3" on {1, …, 7}?
3. Is ⊆ on the subsets of {1, 2} a total order?
4. R = {(1,2), (2,3), (3,1)}. Which pairs has R⁺?
5. compare(a, b) returns -1 for every pair. Which promise is broken?
6. Two objects are equal by `equals`, but have different hash codes. What can happen?

<details>
<summary>Answers with reasons</summary>

1. No. Ana: chess; Ben: chess, golf; Cem: golf. Ana–Ben and Ben–Cem, not Ana–Cem.
2. {3, 6}, {1, 4, 7}, {2, 5}. Together they are the whole set, and no number is in two.
3. No: {1} and {2} are incomparable. It is a partial order.
4. All 9. From each number you can reach every number, including itself (after three steps).
5. The opposite signs: compare(b, a) should be +1.
6. `contains` may look in the wrong bucket and say "not there". That breaks the second contract, not transitivity.

</details>

**The chapter on one page.**

- Property with ∀: a proof for arbitrary elements, or one counterexample.
- Equivalence = groups. Order = line.
- Classes are equal or disjoint because a common member is a bridge.
- Comparator: opposite signs, transitive, ties consistent.

---

## Connections

- **Chapter 05 — Sets:** A relation R on A is a subset of A × A. Union, intersection and difference of relations are the set operations on these subsets. Composition is a new operation: (a, c) is in it if some b has a R b and b S c.
- **Chapter 07 — Functions:** A function f : A → B is a special relation — a subset of A × B where every element of A appears as a left-element exactly once.
- **Chapter 11 — Graph Theory:** Every binary relation corresponds to a directed graph. Reflexive = self-loops on all vertices. Symmetric = every edge is bidirectional. Transitive = the graph equals its own transitive closure. Graph algorithms compute properties of relations.
- `08_SQL/10_Normalization.md` — Normalization theory is built on functional dependencies, which are a specific type of relation between attribute sets.
- `02_Data_Structures/` — BSTs impose a total order on keys (antisymmetric + transitive + total). Heaps impose a partial order. Understanding these as relations clarifies why BST correctness proofs look like order proofs.
- `06_OOP_Design/` — "Is a subtype of" is reflexive and transitive. With Java's classes it is also antisymmetric, so it is a partial order. In a structural type system such as TypeScript two differently named types can be subtypes of each other, so there it is only a preorder. Substitutability (the Liskov Substitution Principle) is a promise about *behaviour* on top of that relation.

**Next:** [Chapter 07 Functions & Properties](07_Functions_Properties.md)

---

> [< Previous: 05 Sets & Operations](05_Sets_Operations.md) | [Course Index](README.md) | [Next → 07 Functions & Properties](07_Functions_Properties.md)
