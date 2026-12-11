# Chapter 01 — Propositional Logic

> **Course:** CSE101 Discrete Mathematics · **Unit:** 1 (Logic & Proof) · **Week:** 1
> **Prerequisites:** None
> **Reading time:** ~3-4 hours · **Lab time:** ~3 hours

---

| | |
| --- | --- |
| **Why this matters** | A condition in code, a filter in a query and an access rule in a document all say something that is true or false. If you misread "if", you draw a conclusion the rule never promised. |
| **What you can do afterwards** | (1) translate English sentences into formulas and back; (2) fill in a truth table; (3) prove two formulas equivalent by a table or by laws; (4) tell converse, inverse and contrapositive apart and say which one a rule guarantees; (5) refute a claimed equivalence with one row |
| **You need** | High-school algebra. No earlier chapter. |
| **Time and route** | About 3 hours reading, 3 hours practice. Core: sections 1–4, 6 and 7. Section 5 and the long derivation in section 6 can wait for a second reading. |
| **Verified on** | Truth tables recomputed with Python 3.13 ([`check_claims.py`](labs/audit/check_claims.py)). Graded practice: [Lab 1](labs/LAB1_Truth_Tables_And_Quantifiers.md). |

## Before you start

- **True and false.** We only talk about sentences that are one or the other. "Close the door" is neither.
- **A counterexample.** One case in which a claim fails is enough to refute it.

## The big picture

A sentence becomes a formula. The formula has a truth table: its value in every possible situation. Two formulas mean the same exactly when their tables are equal. The laws of logic are shortcuts, so that you do not have to write the table each time.

```mermaid
flowchart LR
    E["English sentence"] -->|"translate"| F["Formula with P, Q, R"]
    F -->|"try every row"| T["Truth table"]
    T -->|"same column?"| Q["Equivalent or not"]
    F -->|"apply laws"| Q
```

**How to read this diagram.** Follow the upper path first: it always works and takes 2ⁿ rows for n letters. The lower path is shorter, but every step needs a law that was itself proved by a table. Both must give the same answer.

---

## Why You're Here

Every conditional in code, every database `WHERE` clause, every digital circuit, every legal contract, every security policy — these are all propositional logic at work. When you write `if (user.isAuthenticated && hasPermission)`, you're writing a propositional formula. When you debug "this condition should be true but isn't firing," you're working logic backwards. When you simplify a tangled conditional, you're applying logical equivalences.

The students who skip propositional logic don't lose the ability to write conditions — they lose the ability to **reason about** conditions. A senior engineer can look at a 20-line nested if and say "this whole thing is equivalent to a 3-line guard clause." That skill is propositional logic in action.

---

## 1. What Is a Proposition?

A **proposition** is a statement that is unambiguously TRUE or FALSE.

**Real-world analogy: a thermostat reading**

> "The kitchen temperature is above 70°F."

At any moment, this is true or false. It can't be "kind of true" or "70% true." A thermometer reads 71°F → TRUE. A thermometer reads 65°F → FALSE. No third option.

Compare to these NON-propositions:

| Statement | Why it's not a proposition |
|-----------|----------------------------|
| "What time is it?" | Questions aren't true or false. |
| "Close the door." | Commands aren't true or false. |
| "This sentence is false." | Paradox — can't assign a truth value. |
| "She is tall." | Ambiguous without context (who is "she"? What does "tall" mean?). |

Propositions are written as letters: P, Q, R, etc. Each letter stands for a specific true-or-false statement.

```
P = "It is raining"
Q = "The ground is wet"
R = "I have an umbrella"
```

At any moment in the real world, P, Q, R each have a specific truth value. Logic is the study of how to combine and reason about those values.

---

## 2. Connectives — Building Compound Propositions

A connective combines simple propositions into compound ones, just like operators combine numbers in arithmetic.

### 2.1 Negation: ¬ (NOT)

`¬P` means "P is false."

Truth table (the entire definition):

| P | ¬P |
|---|----|
| T | F  |
| F | T  |

**Real-world analogy: A light switch with one bulb.**

The switch's `is_on` state and the bulb's `is_dark` state are negations of each other.

In code: `!isAuthenticated`, `!user.hasPermission()`, `NOT EXISTS (SELECT ...)`. Pure negation.

### 2.2 Conjunction: ∧ (AND)

`P ∧ Q` is TRUE only when BOTH P and Q are true.

| P | Q | P ∧ Q |
|---|---|-------|
| T | T |   T   |
| T | F |   F   |
| F | T |   F   |
| F | F |   F   |

**Real-world analogy: A safe deposit box with two keys.**

The box opens (TRUE) only when the customer's key AND the bank's key are both used. Either alone — the box stays locked.

In code: `if (user.isAdmin && user.has2FA) { ... }`. Both conditions required.

### 2.3 Disjunction: ∨ (OR)

`P ∨ Q` is TRUE when AT LEAST ONE of P, Q is true.

| P | Q | P ∨ Q |
|---|---|-------|
| T | T |   T   |
| T | F |   T   |
| F | T |   T   |
| F | F |   F   |

**Crucial note:** This is **inclusive** OR. "Coffee or tea?" in everyday speech often means "one or the other, not both" (exclusive). In logic, OR includes both — having both coffee AND tea still satisfies "P ∨ Q."

If you mean "exactly one but not both," that's the **exclusive or** (XOR): `P ⊕ Q`. XOR is just `(P ∨ Q) ∧ ¬(P ∧ Q)`.

**Real-world analogy: An airport security line.**

"You can use the line if you have a flight today OR have an airport employee badge." Either alone gets you in. Both also gets you in (a flying employee). Only "neither" keeps you out.

### 2.4 Implication: → (IF...THEN)

`P → Q` reads "if P then Q" or "P implies Q."

This is the trickiest connective for beginners. Let's build it carefully.

**Real-world analogy: A vending machine promise.**

> "If you put in $2, the machine gives you a soda."

When is this promise BROKEN? Only one scenario: you put in $2, and you get NO soda. That's the lie.

What about: you put in $5 and get a soda? The promise wasn't violated — the machine didn't promise anything about $5 inputs.

What about: you put in nothing, and you get no soda? Of course — no promise was made about no-input cases.

What about: you put in nothing, and somehow a soda appears? Lucky, but the promise wasn't broken. The promise was only about what happens when you DO put in $2.

Truth table:

| P (paid $2) | Q (got soda) | P → Q (promise kept) |
|---|---|---|
| T | T |   T  ← paid, got soda — promise kept |
| T | F |   F  ← paid, no soda — PROMISE BROKEN |
| F | T |   T  ← didn't pay, got soda — promise wasn't tested |
| F | F |   T  ← didn't pay, no soda — promise wasn't tested |

The implication is FALSE only in row 2 — the only scenario where the promise was actively violated.

**The vacuous truth principle:**

If P is false, then `P → Q` is automatically true, no matter what Q is. This feels strange ("if pigs fly, then 2+2=5" is TRUE?). It is a choice in the definition, and the useful one: "every admin has 2FA" should not become false because there are no admins yet. When the premise does not hold, the promise was never tested, so it was not broken.

In code you meet it as an empty list:

```javascript
[].every(user => user.has2FA)   // true: no user breaks the promise
```

The result says nothing about 2FA. It says that nobody was found without it. If "there must be at least one user" matters to you, check that separately.

### 2.5 Biconditional: ↔ (IF AND ONLY IF)

`P ↔ Q` is TRUE when P and Q have the SAME truth value (both T or both F).

| P | Q | P ↔ Q |
|---|---|-------|
| T | T |   T   |
| T | F |   F   |
| F | T |   F   |
| F | F |   T   |

**Real-world analogy: the light in a fridge.**

"The light is on ↔ the door is open." If one is true, so is the other; if one is false, so is the other. A fridge whose light stays on with the door closed breaks the biconditional, although it keeps the one-way promise "door open → light on".

In code: `isAuthenticated === hasValidToken` — they must match exactly.

---

## 3. Operator Precedence and Parentheses

Mathematical operator precedence (high to low):
```
¬   (highest, applied first)
∧
∨
→
↔   (lowest)
```

So `P ∨ Q ∧ R` means `P ∨ (Q ∧ R)`, just like `1 + 2 × 3` means `1 + (2 × 3)`.

**Best practice:** Use parentheses liberally. Don't trust your reader to remember precedence. `P ∨ (Q ∧ R)` is clearer than `P ∨ Q ∧ R` even when they mean the same thing.

---

## 4. Truth Tables — The Ground Truth

A truth table enumerates EVERY possible combination of input truth values and shows the result of a formula.

For n variables, there are 2ⁿ rows.

**Example: Construct truth table for `(P → Q) ∧ (Q → P)`**

| P | Q | P → Q | Q → P | (P → Q) ∧ (Q → P) |
|---|---|-------|-------|--------------------|
| T | T |   T   |   T   |        T          |
| T | F |   F   |   T   |        F          |
| F | T |   T   |   F   |        F          |
| F | F |   T   |   T   |        T          |

Look at that final column: T, F, F, T. That's the same as `P ↔ Q`. So we've discovered an equivalence:

> `(P → Q) ∧ (Q → P) ≡ P ↔ Q`

Two formulas with the same truth table mean the same thing. They're equivalent.

---

## 5. Tautologies, Contradictions, Contingencies

A **tautology** is a formula that's TRUE in every row of its truth table. Always true regardless of input.

Example: `P ∨ ¬P` — "P or not-P."

| P | ¬P | P ∨ ¬P |
|---|----|---|
| T | F  | T |
| F | T  | T |

The famous "law of excluded middle" — every proposition is true or false; there's no middle ground.

A **contradiction** is FALSE in every row. Always false.

Example: `P ∧ ¬P` — "P and not-P." Impossible.

A **contingency** is sometimes true, sometimes false depending on inputs. Most formulas you'll see in practice are contingencies.

**Why tautologies matter:**

A tautology is true because of its form alone, whatever its letters stand for. That is why a tautology can be used as a step in any proof, on any subject.

If a formula is a contradiction, it can be used in proofs by contradiction (Chapter 03).

---

## 6. Logical Equivalences — The Algebra of Logic

Two formulas are **logically equivalent** (written `≡`) if they have identical truth tables. Equivalences are the rewriting rules of logic, like algebraic identities for numbers.

### 6.1 The core equivalences

These are worth memorizing. They're used constantly in simplification.

**Identity laws:**
```
P ∧ T ≡ P
P ∨ F ≡ P
```

**Domination laws:**
```
P ∨ T ≡ T
P ∧ F ≡ F
```

**Idempotent laws:**
```
P ∧ P ≡ P
P ∨ P ≡ P
```

**Double negation:**
```
¬(¬P) ≡ P
```

**Commutative laws:**
```
P ∧ Q ≡ Q ∧ P
P ∨ Q ≡ Q ∨ P
```

**Associative laws:**
```
(P ∧ Q) ∧ R ≡ P ∧ (Q ∧ R)
(P ∨ Q) ∨ R ≡ P ∨ (Q ∨ R)
```

**Distributive laws:**
```
P ∧ (Q ∨ R) ≡ (P ∧ Q) ∨ (P ∧ R)
P ∨ (Q ∧ R) ≡ (P ∨ Q) ∧ (P ∨ R)
```

**De Morgan's laws** (the most-used in code):
```
¬(P ∧ Q) ≡ ¬P ∨ ¬Q
¬(P ∨ Q) ≡ ¬P ∧ ¬Q
```

**Implication rewrite:**
```
P → Q ≡ ¬P ∨ Q
```

(This is a profound identity — it shows that implication is REDUCIBLE to negation and disjunction. Logic doesn't strictly need →; we use it because it's clearer.)

### 6.2 De Morgan's Laws — The Refactoring Workhorse

De Morgan's laws are the most practical equivalences for daily code.

**Statement:** "NOT (A AND B)" is the same as "NOT A OR NOT B."

**Real-world example:**

A vending machine has the rule: "Refund the customer if NOT (purchase was successful AND item was delivered)."

By De Morgan:

> "Refund the customer if (purchase was not successful) OR (item was not delivered)."

Both say the same thing. The second form is often easier to act on — each condition is a separate check.

**Code application:**

```javascript
// BEFORE (hard to read)
if (!(user.isLoggedIn() && user.hasValidSession())) {
  redirectToLogin();
}

// AFTER (De Morgan'd, easier to read)
if (!user.isLoggedIn() || !user.hasValidSession()) {
  redirectToLogin();
}
```

The conditions are now separable. A code reviewer can immediately see: "redirect if not logged in, OR if session invalid."

### 6.3 Simplification by Sequence of Equivalences

Each equivalence is a single rewrite rule. Chaining them simplifies expressions.

**Example: Simplify `(P → Q) ∧ (¬P → Q)`**

Step 1: Apply implication rewrite to both implications.
```
(P → Q) ∧ (¬P → Q)
≡ (¬P ∨ Q) ∧ (¬(¬P) ∨ Q)
```

Step 2: Apply double negation.
```
≡ (¬P ∨ Q) ∧ (P ∨ Q)
```

Step 3: Apply distributive law (reverse direction).
```
≡ Q ∨ (¬P ∧ P)
```

Step 4: `¬P ∧ P` is a contradiction (always false).
```
≡ Q ∨ F
```

Step 5: Apply identity law.
```
≡ Q
```

So `(P → Q) ∧ (¬P → Q) ≡ Q`. Check it independently with the complete truth table, because a slip in the algebra would go unnoticed:

| P | Q | P → Q | ¬P → Q | both | Q |
|---|---|---|---|---|---|
| T | T | T | T | **T** | **T** |
| T | F | F | T | **F** | **F** |
| F | T | T | T | **T** | **T** |
| F | F | T | F | **F** | **F** |

The last two columns agree in all four rows, and four rows are all there are. So here the table *is* a proof. In words: Q follows if P is true, Q follows if P is false, and P is one of the two. This is the logic behind proof by cases (Chapter 03).

**Why this matters:** In code, you might find:

```javascript
if (
  (isAdmin ? hasReadAccess : true) &&    // P → Q where P is isAdmin
  (!isAdmin ? hasReadAccess : true)      // ¬P → Q
) { showData(); }
```

The whole tangle equals `hasReadAccess`: whoever the user is, read access is what counts. (This uses that `isAdmin` gives the same value both times it is read. If reading it has a side effect, the two versions are different programs.)

---

## 7. Implication — The Special Cases

Implication is so central that its variants deserve special treatment.

For a statement `P → Q`:

| Variant | Form | Equivalent? |
|---------|------|-------------|
| Original | `P → Q` | — |
| Converse | `Q → P` | NOT equivalent |
| Inverse | `¬P → ¬Q` | NOT equivalent |
| Contrapositive | `¬Q → ¬P` | **EQUIVALENT** ✓ |

**The contrapositive is logically equivalent to the original.**

This is one of the most useful facts in mathematics. If proving `P → Q` directly is hard, prove the contrapositive `¬Q → ¬P` instead. Same statement, often easier proof.

### 7.1 Worked example

Original: "If a number is divisible by 4, it is even."

- **Converse:** "If a number is even, it's divisible by 4." FALSE (6 is even but not divisible by 4).
- **Inverse:** "If a number is NOT divisible by 4, it's NOT even." FALSE (6 is not div by 4 but is even).
- **Contrapositive:** "If a number is NOT even, it's NOT divisible by 4." TRUE — and equivalent to the original.

### 7.2 Why the contrapositive is equivalent — proved by truth table

| P | Q | P → Q | ¬Q | ¬P | ¬Q → ¬P |
|---|---|-------|----|----|---------|
| T | T |   T   | F  | F  |    T    |
| T | F |   F   | T  | F  |    F    |
| F | T |   T   | F  | T  |    T    |
| F | F |   T   | T  | T  |    T    |

The 3rd and 6th columns are identical. Same truth table = equivalent formulas.

### 7.3 Common code-debugging fallacy: affirming the consequent

```javascript
if (user.isAdmin) {
  grantAccess();
}
```

Looking at access logs and seeing `grantAccess` was called, you cannot conclude `user.isAdmin` was true. That's affirming the consequent — converse, not implication.

Maybe the original code grew:

```javascript
if (user.isAdmin || user.hasOverride) {
  grantAccess();
}
```

Now `grantAccess` is also called for people who are not admins. Let A = "the user is an admin" and G = "access was granted". Keep three statements apart:

| Statement | Form | What has to be true so that you may use it |
|---|---|---|
| the rule | A → G | every admin who asks is let in |
| its contrapositive | ¬G → ¬A | **the rule, and nothing more** (the two are equivalent) |
| its converse | G → A | there is **no other way** to get access |

Many people attach the wrong condition. "This `if` is the only path to `grantAccess`" is what you need for the *converse*. It does not give you the contrapositive. Suppose the `if` is the only path, but an admin's request is stopped earlier, for example by a rate limiter. Then access was denied and the user *is* an admin, so "denied, therefore not an admin" is false. What broke is the rule A → G itself.

So before you read a log line "access denied" as "not an admin", check that the rule really holds for this request: the code reached the `if`, it ran to the end, and nothing afterwards took the access away. If the code is `if (isAdmin || hasOverride)`, the rule is (A ∨ O) → G, and denial tells you ¬A ∧ ¬O.

---

## 8. Worked Examples — Translation

The hardest part of propositional logic is **translation**: turning English into formulas (and back).

### 8.1 English → Formula

"You can graduate only if you've passed all required courses and completed your thesis."

Define:
- G = "you graduate"
- P = "you've passed all required courses"
- T = "you've completed your thesis"

Translation: `G → (P ∧ T)`

Note: "only if" reverses the direction in English-speak. "X only if Y" means "if X then Y" (Y is a necessary condition for X). Versus "if X then Y" — same logic, different English.

### 8.2 Formula → English

`(¬R ∧ ¬D) → ¬T`

where R = "it's raining," D = "it's dark," T = "I need a flashlight"

Translation: "If it's not raining and not dark, then I don't need a flashlight."

Or equivalently (by contrapositive): "If I need a flashlight, then it's raining or dark." Same meaning.

### 8.3 Tricky English phrases

| English | Translation |
|---------|-------------|
| "P only if Q" | P → Q |
| "P if Q" | Q → P |
| "P if and only if Q" | P ↔ Q |
| "Neither P nor Q" | ¬P ∧ ¬Q |
| "Not both P and Q" | ¬(P ∧ Q) = ¬P ∨ ¬Q |
| "Unless P, Q" | ¬P → Q (or equivalently P ∨ Q) |

The "unless" trap catches students. "I'll go to the park unless it rains" means "if it doesn't rain, I'll go" — `¬R → G`.

---

## Section Challenge

> A house alarm has the rule: "The siren sounds **exactly when** the alarm is armed AND (a door is open OR a window is broken) AND it has been more than 30 seconds since the last 'disarm' code was entered."
>
> 1. Define propositions for each atomic condition and write the formula for "siren sounds."
> 2. The homeowner reports a false alarm: the siren went off but no door was open and no window was broken. What's the LOGICAL conclusion about the system's state?
> 3. Use De Morgan's laws to refactor the negation `¬(siren sounds)` into a form that explains "when the siren stays quiet."

<details>
<summary>Answer with full derivation</summary>

```
PART 1 — DEFINE AND TRANSLATE:

Define:
  A = "the alarm is armed"
  D = "a door is open"
  W = "a window is broken"
  R = "more than 30 seconds since last disarm code"
  S = "the siren sounds"

Formula:
  S ↔ A ∧ (D ∨ W) ∧ R

PART 2 — THE FALSE-ALARM DEDUCTION:

Observed:
  S = T (siren sounded)
  D = F (no door open)
  W = F (no window broken)

From the formula, since S = T:
  T = A ∧ (D ∨ W) ∧ R
  T = A ∧ (F ∨ F) ∧ R
  T = A ∧ F ∧ R
  T = F

CONTRADICTION! T = F is impossible.

WHERE THE ↔ WAS NEEDED:
  The rule says "exactly when". With only "if", the rule would be
  A ∧ (D ∨ W) ∧ R → S. Then S = T with D = W = F breaks nothing:
  the siren may have another cause. No contradiction, no conclusion.

WHAT THIS MEANS LOGICALLY:
  Our formula CANNOT explain the observed siren. The system's behavior
  doesn't match its stated rules. Possibilities:
  - The alarm sensor for door/window is BROKEN (D or W was true,
    but the sensor reported false to the alarm logic)
  - The alarm has a hidden rule we didn't model (e.g., motion sensor,
    smoke detector, manual panic button)
  - The siren circuit fired without the alarm logic asking it to
    (a hardware fault)

ENGINEER'S TAKEAWAY:
  When observed reality contradicts your model, EITHER:
  - Your model is incomplete (add the missing rule)
  - Your sensors are unreliable (add monitoring)
  - The system has a fault (debug at hardware level)
  
  Propositional logic forces you to articulate which one.

PART 3 — REFACTORING ¬(siren sounds):

  ¬S ≡ ¬(A ∧ (D ∨ W) ∧ R)

Apply De Morgan to the outer conjunction:
  ≡ ¬A ∨ ¬(D ∨ W) ∨ ¬R

Apply De Morgan to ¬(D ∨ W):
  ≡ ¬A ∨ (¬D ∧ ¬W) ∨ ¬R

REPHRASING:
  The siren stays QUIET when:
  - the alarm is NOT armed, OR
  - (no door is open AND no window is broken), OR
  - at most 30 seconds have passed since the last disarm code

PRACTICAL VALUE:
  The original positive formulation tells you when the siren SHOULD fire.
  The De Morgan'd negative form tells you what RESETS the alarm to silent.
  Both forms describe the same system; different forms help debug different
  scenarios.

  - Homeowner: "Why didn't the siren go off when the window broke?"
    Check: was the alarm armed? Was the disarm code recently entered?
    The negative form directly enumerates the silent conditions.

  - Burglar (hypothetical): "How do I keep the siren quiet?"
    The negative form gives them the menu: disarm the alarm, or break in
    without opening a door or breaking a window, or act within 30 seconds of a disarm code
    (each of the three is enough on its own, because they are joined by OR).

  Real security systems use this analysis to find ATTACK SURFACES —
  every disjunct in the silent-condition formula is a way to circumvent
  the alarm. Knowing them helps you design countermeasures (e.g., "the
  disarm-grace window is a vulnerability; shorten it").
```

</details>

---

## Practice Problems

1. Build the truth table for `(P → Q) → P`. Is it a tautology? Contradiction? Contingency?
2. Show that `P → Q ≡ ¬Q → ¬P` using a truth table.
3. The sentence "I'll buy a new phone if and only if my current one breaks or a new model is announced and my contract is up" can be read in two ways. Write both formulas, and give a situation in which they differ.
4. Simplify `(P ∧ Q) ∨ (P ∧ ¬Q)` using equivalences.
5. Use De Morgan to refactor: `¬((rainy ∨ snowy) ∧ ¬have_umbrella)`.

<details>
<summary>Worked answers</summary>

**1.** For (P, Q) = TT, TF, FT, FF the value of P → Q is T, F, T, T, so (P → Q) → P is T, T, F, F. It is a contingency. The column equals the column of P, so (P → Q) → P ≡ P.

**2.** See the table in section 7.2: both columns read T, F, T, T.

**3.** Let B = buy, K = the current phone breaks, M = a new model is announced, C = the contract is up. Reading 1: B ↔ ((K ∨ M) ∧ C). Reading 2: B ↔ (K ∨ (M ∧ C)). They differ when the phone breaks and the contract is still running (K = T, C = F): reading 1 says no new phone, reading 2 says buy one. The precedence rules of section 3 pick reading 2 for the *formula* K ∨ M ∧ C, but English has no such rule, so ask.

**4.** (P ∧ Q) ∨ (P ∧ ¬Q) ≡ P ∧ (Q ∨ ¬Q) [distributive, backwards] ≡ P ∧ T [excluded middle] ≡ P [identity].

**5.** ¬((r ∨ s) ∧ ¬u) ≡ ¬(r ∨ s) ∨ u ≡ (¬r ∧ ¬s) ∨ u: "it is dry, or I have an umbrella". As an implication: (r ∨ s) → u.

</details>

---

## Practice: change one assumption

Try each one before you open the answer. Each answer names the step that earns the credit.

**Problem 1.1** **Predict first, then change one word.** The rule is: "If the alarm is armed and a door or window is open, the siren sounds." The siren sounds. What do you know? Now the rule becomes: "The siren sounds **if and only if** the alarm is armed and a door or window is open." What do you know now?

<details>
<summary>Worked answer</summary>

*First rule:* nothing about doors, windows or the alarm. The siren may have other reasons. *Second rule:* the alarm is armed, and a door or a window is open (or both). *The step that earns the credit:* naming the direction you use. From "siren" you go against the arrow of the first rule, and only the second rule has an arrow that way.

</details>

**Problem 1.2** Show that P → (Q → R) and (P ∧ Q) → R are equivalent. **Then move the brackets:** is (P → Q) → R also equivalent to them?

<details>
<summary>Worked answer</summary>

*Equivalent:* P → (Q → R) ≡ ¬P ∨ (¬Q ∨ R) ≡ (¬P ∨ ¬Q) ∨ R ≡ ¬(P ∧ Q) ∨ R ≡ (P ∧ Q) → R. *Not equivalent:* take P, Q, R all false. P → (Q → R) is true, because P is false. (P → Q) → R is true → false, so false. *Credit:* one concrete row with both values written out.

</details>

---

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "If P then Q" also says "if Q then P". | That is the converse, a different claim. Admins have access; paid users may have it too. |
| "If P then Q" is false when P is false. | It is true. The rule promised something only for the case P. An unused promise is not broken. |
| "P or Q" means exactly one of them. | In logic ∨ allows both. "Exactly one" is XOR. |
| "Only admins get in" means "admins get in". | It means "got in ⇒ admin". An admin may still be refused. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Proposition** | a statement that is true or false |
| **Implication P → Q** | false only when P is true and Q is false |
| **Contrapositive** | ¬Q → ¬P, equivalent to P → Q |
| **Converse** | Q → P, not equivalent to P → Q |
| **Tautology** | true in every row |
| **Logical equivalence ≡** | same value in every row |

## Self-test

Answer first, then open the answers.

1. P is false and Q is false. What is P → Q?
2. Negate "the cache is warm and the query is fast" in plain words.
3. Rule: "if a build fails, a mail is sent." No mail was sent. What follows?
4. Same rule. A mail was sent. What follows?
5. How many rows does a table with 5 letters have, and why?
6. Someone says P → Q and ¬P → ¬Q are equivalent. Refute it with one row.

<details>
<summary>Answers with reasons</summary>

1. True. The only row that breaks P → Q is P true, Q false.
2. "The cache is not warm, or the query is not fast." De Morgan turns "and" into "or". Saying "neither … nor" would claim too much.
3. If the rule was followed, the build did not fail (contrapositive).
4. Nothing about the build. Mails may be sent for other reasons (that would be the converse).
5. 2⁵ = 32: two choices for each letter.
6. P false, Q true: P → Q is true, ¬P → ¬Q is true → false, so false.

</details>

**The chapter on one page.**

- To **prove** an equivalence: all rows, or a chain of laws.
- To **refute** it: one row.
- A rule P → Q gives you Q from P, and ¬P from ¬Q. Nothing else.

---

## Connections

- **Chapter 02 — Predicate Logic:** introduces ∀ (for all) and ∃ (exists), which extend propositional logic to statements about collections.
- **Chapter 03 — Proof Techniques:** uses propositional logic to formalize what makes an argument valid.
- **Chapter 04 — Induction:** builds on `P → Q` reasoning to prove infinite chains of facts.
- `06_OOP_Design/01_OOPS_Principles.md` — every `if/else` in code is propositional logic; equivalences tell you which refactorings keep the meaning.
- `08_SQL/05_Queries_SELECT_WHERE.md` — `WHERE` clauses are propositional formulas with NULL adding three-valued logic.
- `03_Algorithms/A1_Correctness_Proofs.md` — loop invariants are propositional statements about program state.

**Next:** [Chapter 02 Predicate Logic & Quantifiers](02_Predicate_Logic_Quantifiers.md)

---

> [Course Index](README.md) | [Next → 02 Predicate Logic & Quantifiers](02_Predicate_Logic_Quantifiers.md)
