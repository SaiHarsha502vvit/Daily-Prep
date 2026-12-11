# Chapter 09 — Pigeonhole Principle

> [< Previous: 08 Counting & Combinatorics](08_Counting_Combinatorics.md) | [Course Index](README.md) | [Next → 10 Recurrence Relations](10_Recurrence_Relations.md)

---

| | |
| --- | --- |
| **Why this matters** | It tells you when a collision is certain, whatever anybody does. No hash function, no scheduler and no compression program can get around it. |
| **What you can do afterwards** | (1) state and prove the basic and the generalized principle; (2) name the objects and the boxes in a problem; (3) turn "how many must collide?" into a precise question, and answer it with a bound and a construction; (4) prove that no compression shortens every file and that sorting needs log₂(n!) comparisons; (5) keep "certain" and "likely" apart |
| **You need** | [Chapter 03](03_Proof_Techniques.md): contradiction. [Chapter 07](07_Functions_Properties.md): injective. [Chapter 08](08_Counting_Combinatorics.md): counting. |
| **Time and route** | About 4 hours reading, 4 hours practice. Core: the two principles, the section with 300 devices, applications 1 to 4. Deep dives: monotone subsequences, the sorting bound. |
| **Verified on** | Bounds checked against all distributions for small numbers, and the constructions for 300 and 256, with Python 3.13 ([`check_claims.py`](labs/audit/check_claims.py)). Graded practice: [Lab 4](labs/LAB4_Counting_Pigeonhole_Recurrences.md). |

## Before you start

- **⌈x⌉** is the smallest integer that is at least x: ⌈2.1⌉ = 3, ⌈2⌉ = 2. So ⌈x⌉ < x + 1.
- **Injective** means: no two inputs share an output ([Chapter 07](07_Functions_Properties.md)). The principle says when this is impossible.

## The big picture

Put more objects than boxes into the boxes, and some box gets two. That is the whole principle. The work is elsewhere: finding out what the objects and the boxes are, and saying exactly what you count.

```mermaid
flowchart LR
    Q["Question in English"] -->|"what is placed?"| O["m objects"]
    Q -->|"where does it go?"| B["k boxes"]
    O --> C["Compare m and k"]
    B --> C
    C -->|"m larger than k"| G["Bound: some box has at least m/k, rounded up"]
    G -->|"give an example that reaches it"| T["The bound is best possible"]
```

**How to read this diagram.** The last arrow is the one people forget. A bound without an example may be too weak. An example without a bound shows nothing about other distributions.

---

## The Most Surprising Elementary Theorem

In a group of 367 people, two people MUST share the same birthday.

No information about who those two people are. No probability — it's a certainty. 367 people, 366 possible birthdays (including Feb 29). No choice.

This is the **Pigeonhole Principle**: simple enough to state in one line, powerful enough to prove things that feel impossible without it.

---

## The Principle: Formal Statement

**Basic Pigeonhole Principle:**  
If n+1 objects are placed into n boxes, at least one box contains at least 2 objects.

**Proof by contradiction:**  
Assume no box contains 2 or more objects — each box has at most 1 object. Then the total number of objects is at most n × 1 = n. But we have n+1 objects. Contradiction. ∎

That's it. The proof is one line. The power comes from applying it cleverly.

**Analogy:** Pigeons returning to a dovecote. If 13 pigeons fly into 12 holes, at least one hole has at least 2 pigeons.

**What the principle does not say:** *which* hole is shared, *how many* holes are shared, or that the pigeons spread out evenly. All 13 may sit in one hole.

---

## The Generalized Principle

**Generalized Pigeonhole Principle:**  
If n objects are placed into k boxes, at least one box contains at least ⌈n/k⌉ objects.

**Proof by contradiction:**  
Assume every box has at most ⌈n/k⌉ − 1 objects. Then total objects ≤ k × (⌈n/k⌉ − 1) < k × (n/k) = n. But we have n objects. Contradiction. ∎

```
27 students into 4 study groups:
  At least one group has ≥ ⌈27/4⌉ = ⌈6.75⌉ = 7 students.

1000 addresses assigned to 256 possible subnets:
  At least one subnet has ≥ ⌈1000/256⌉ = ⌈3.9⌉ = 4 addresses.
```

---

## One English Question, Three Mathematical Questions

> 300 devices get an address out of 256 (10.0.0.0 to 10.0.0.255). "How many must collide?"

Before you calculate, ask: how many *what*? English lets you be vague, and mathematics does not. Write c(b) for the number of devices on address b. Then Σ c(b) = 300, and there are at least three sensible meanings:

| meaning in words | as a formula | guaranteed minimum |
|---|---|---|
| A. How full is the fullest address? | max c(b) | **2** |
| B. How many devices come to an address that already has one? | 300 − (number of used addresses) | **44** |
| C. How many devices share their address with somebody? | sum of all c(b) with c(b) ≥ 2 | **45** |

"2" is a correct answer to question A. It is a wrong answer to B and C. Here are all three, for m devices and k addresses with m > k.

**A. The fullest address holds at least ⌈m/k⌉.** This is the generalized principle above: ⌈300/256⌉ = 2. *It cannot be improved:* put 2 devices on 44 addresses and 1 device on the other 212. Check: 2 · 44 + 212 = 300 devices, 44 + 212 = 256 addresses, and nobody has 3.

**B. At least m − k devices arrive at a used address.** Let u be the number of used addresses. On each used address one device was the first, so exactly m − u devices were not the first. Since u ≤ k, we get m − u ≥ m − k = 44. *It cannot be improved:* the same distribution uses all 256 addresses, so 300 − 256 = 44.

**C. At least m − k + 1 devices share.** Let s be the number of addresses with exactly one device. The devices that do not share are exactly these s devices, so m − s devices share. Can s be k? Then every address has exactly one device and m = k, but m > k. So s ≤ k − 1, and m − s ≥ m − k + 1 = 45. *It cannot be improved:* put 45 devices on one address and 1 on each of the other 255. Check: 45 + 255 = 300.

**Look at the two constructions side by side:**

| distribution | fullest | arrive at a used address | share |
|---|---|---|---|
| 44 addresses with 2, 212 with 1 | **2** | **44** | 88 |
| 1 address with 45, 255 with 1 | 45 | **44** | **45** |
| all 300 on one address | 300 | 299 | 300 |

No distribution has the minimum in all three columns at the same time (for these numbers). "The minimum number of collisions" does not exist until you say what you count.

**A proof has two halves here.** *At least* needs an argument about every distribution. *Cannot be improved* needs one example. If you only do the first half, your bound may be true and weak ("at least 1 device shares" is also true).

**Two remarks.** In a real /24 network the first and the last of the 256 addresses are normally reserved, which leaves k = 254: the answers become 2, 46 and 47. And the minimum number of colliding *pairs* is m − k too: an address with c ≥ 1 devices has c(c − 1)/2 pairs, which is at least c − 1; now sum over the used addresses and use B.

---

## The Core Insight: When to Apply It

Pigeonhole applies whenever you can frame a problem as:

1. **Objects:** the n+1 things being placed.
2. **Boxes:** the n categories they go into.
3. **Conclusion:** something about the box with multiple objects.

The art is identifying WHAT the objects and boxes are. They are rarely literal pigeons.

---

## Classic Applications

### Application 1: Birthday Collisions

**Claim:** In a group of 23 people, there's a >50% probability two share a birthday. In a group of 367 people, it's 100% certain.

**For 100% certainty:** 367 people (objects), 366 possible birthdays (boxes, with Feb 29). If nobody was born on Feb 29, 366 people are enough.

**For 50% probability (the "Birthday Paradox"):** This is a statement about probability and needs an assumption: all birthdays equally likely and independent. Pigeonhole needs no assumption. The calculation is the worked example in [Chapter 08](08_Counting_Combinatorics.md#worked-example-a-shared-birthday-among-23-people).

**Hashing connection:** A hash function maps arbitrary keys into n buckets. If you insert n+1 different keys, at least two must land in the same bucket (collision). This is NOT a failure of the hash function — it's mathematically guaranteed by Pigeonhole.

```
Hash table with 1000 buckets.
Insert 1001 keys.
GUARANTEED: ≥ 1 bucket has ≥ 2 keys (collision). ∎

No hash function can avoid this once there are more keys than buckets.
```

---

### Application 2: Shared Property in Subsets

**Claim:** From any set of n+1 distinct integers chosen from {1, 2, ..., 2n}, at least two must sum to 2n+1.

**Setup:** Partition {1, ..., 2n} into n pairs that sum to 2n+1:
```
{1, 2n}, {2, 2n-1}, {3, 2n-2}, ..., {n, n+1}
```

Each of the n pairs is a "box." You're choosing n+1 integers from 2n total, so your n+1 integers must occupy these n boxes (Pigeonhole: some box contains 2 of your integers). The two integers in that pair sum to 2n+1. ∎

**Example (n=5):** Choose any 6 integers from {1, 2, 3, 4, 5, 6, 7, 8, 9, 10}. Pairs: {1,10}, {2,9}, {3,8}, {4,7}, {5,6}. With 6 choices and 5 boxes, two chosen integers share a pair and sum to 11.

---

### Application 3: Five Cards, Shared Suit

**Claim:** Draw any 5 cards from a standard 52-card deck. At least two cards share a suit.

**Objects:** 5 cards.  
**Boxes:** 4 suits (♠ ♥ ♦ ♣).  
**Conclusion:** ⌈5/4⌉ = 2 cards in some suit. ∎

**Turning it around:** how many cards guarantee 3 of one suit? With 8 cards it can fail: 2 of each suit. With 9 cards it cannot: ⌈9/4⌉ = 3. So the answer is 9. In general, k boxes need k · (r − 1) + 1 objects to force r in one box: one more than the largest number that can be spread without reaching r.

---

### Application 4: Two People with the Same Number of Handshakes

**Claim:** At any party of n ≥ 2 people, at least two people have shaken the same number of hands.

**Setup:** Each person can shake 0 to n-1 hands. That's n possible handshake counts (objects: n people, boxes: n counts). Why doesn't Pigeonhole apply directly? Because 0 and n-1 can't BOTH appear: if someone shook 0 hands, no one has n-1 (that person would have shaken everyone's hand including the 0-shaker's). So at any one party, at most n-1 different values occur.

**Corrected setup:** n people (objects) into at most n-1 boxes (either 0 is used and n-1 is excluded, or n-1 is used and 0 is excluded). Pigeonhole: some box has ≥ 2. Two people share a handshake count. ∎

**This is the key skill:** Pigeonhole works by FINDING the right set of boxes and showing the count of available boxes is smaller than the count of objects.

---

### Application 5: Long Monotone Subsequence (Erdős–Szekeres)

**Claim:** Any sequence of n²+1 distinct integers contains either an increasing subsequence of length n+1 OR a decreasing subsequence of length n+1.

**Watch it for n = 2, so 5 numbers: 3, 5, 1, 4, 2.** Give each number a label: the length of the longest increasing subsequence that *starts* there.

| position | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| number | 3 | 5 | 1 | 4 | 2 |
| a longest increasing run from here | 3, 5 | 5 | 1, 4 | 4 | 2 |
| label | 2 | 1 | 2 | 1 | 1 |

Five numbers, only the labels 1 and 2. So some label occurs at least ⌈5/2⌉ = 3 times: label 1 sits on 5, 4, 2. And these are decreasing. That is no accident:

**Proof for every n ≥ 1.**

1. Let label(i) be the length of a longest increasing subsequence that starts at position i.
2. If some label is at least n + 1, we have the increasing subsequence and are done.
3. Otherwise all labels are in {1, …, n}. These are the boxes. The n² + 1 positions are the objects. Some label L occurs at least ⌈(n² + 1)/n⌉ = n + 1 times.
4. Take two positions i < j with the same label L. Suppose aᵢ < aⱼ. Then we could put aᵢ in front of a longest increasing subsequence that starts at j, and get an increasing subsequence of length L + 1 that starts at i. But label(i) = L. Contradiction.
5. The numbers are distinct, so aᵢ > aⱼ. This holds for any two of the n + 1 positions with label L. Read from left to right, they are a decreasing subsequence of length n + 1. ∎

**Is n² + 1 needed?** Yes. With n² numbers it can fail: for n = 2 take 2, 1, 4, 3. The longest increasing and the longest decreasing subsequence both have length 2.

---

## Pigeonhole in System Design

**Problem:** You have a URL shortener. Short codes are 7 characters from {a-z, A-Z, 0-9} = 62 characters. After how many URLs are you guaranteed a collision?

62⁷ = 3,521,614,606,208 ≈ 3.5 trillion unique codes.

If you insert 3.5 trillion + 1 URLs, a collision is guaranteed. If the codes are chosen *at random*, a collision is likely much earlier. With m equally likely codes, the probability passes 50% at about 1.18 · √m draws. Here √m is about 1.88 million (probability about 39%), and 50% is reached at about 2.21 million URLs. A shortener that hands out codes one after another (a counter) has no collision at all before the codes run out.

Pigeonhole says when a collision is certain, whatever the method. Probability says when it is likely, for one particular method.

**Running out of ids:** A signed 32-bit integer column has the positive values 1 to 2³¹ − 1 = 2,147,483,647. A table whose ids must be different, positive and of this type holds at most that many rows over its whole life, if deleted ids are not used again. One more row would need an id that is taken. The principle says *that* it must fail. How it fails (a duplicate key error, an out-of-range error) depends on the database.

---

## The Inverse: Pigeonhole for Lower Bounds

Pigeonhole proves existence of a collision. Equivalently: if no collision is allowed (all boxes must be distinct), then the number of objects is BOUNDED by the number of boxes.

**For injections (Chapter 07):** An injection f : A → B requires |A| ≤ |B|. Proof: if |A| > |B|, Pigeonhole gives two elements of A mapping to the same box in B — violating injectivity.

This makes Pigeonhole the tool for **impossibility proofs**.

**Claim: no lossless compression makes every file shorter.** Lossless means that we can get every file back, so the function from files to compressed files must be injective.

1. Look at the files that are exactly n bits long. There are 2ⁿ of them.
2. How many files are shorter? 1 of length 0, 2 of length 1, 4 of length 2, …, 2ⁿ⁻¹ of length n − 1. Together 2⁰ + 2¹ + … + 2ⁿ⁻¹ = 2ⁿ − 1 (Chapter 04, practice problem 3).
3. If every file of length n got shorter, 2ⁿ files would go into 2ⁿ − 1 results. Two files would have the same result, and we could not get both back. ∎

For n = 2 you can see it: the four files 00, 01, 10, 11 and only three shorter ones: the empty file, 0 and 1. Real compressors work because the files we use are few among all possible ones. Some other files get longer.

**Claim: sorting by comparisons needs at least log₂(n!) comparisons in the worst case.**

1. The algorithm may only ask "is x < y?". Each question has 2 possible answers, so after h questions there are at most 2ʰ different answer sequences.
2. n different numbers can arrive in n! orders, and each order needs its own rearrangement.
3. If 2ʰ < n!, two different input orders get the same answers to all questions. The algorithm cannot tell them apart, so it does the same rearrangement for both, and at least one result is wrong.
4. So 2ʰ ≥ n!, that is h ≥ log₂(n!). ∎

How large is log₂(n!)? Keep only the larger half of the factors: n! ≥ (n/2)^(n/2), so log₂(n!) ≥ (n/2) · log₂(n/2). And n! ≤ nⁿ gives log₂(n!) ≤ n · log₂ n. Together: Θ(n log n). For n = 3: 3! = 6 orders, 2 questions give only 4 answer sequences, so 3 comparisons are needed.

---

## Section Challenge

> ### Hash Table Collision Guarantees
>
> You're designing a hash table with the following properties:
> - 1,000 buckets (indexed 0 to 999)
> - Hash function h : String → {0, 1, ..., 999}
> - Load factor α = number_of_keys / number_of_buckets
>
> **Question 1:** What is the minimum number of distinct keys that GUARANTEES at least one collision, regardless of the hash function?
>
> **Question 2:** At load factor α = 2.5 (2,500 keys), what is the minimum number of keys that MUST be in the most-loaded bucket?
>
> **Question 3:** A junior engineer says "if we use a really good hash function (uniform distribution), we can avoid collisions for up to 2,000 keys in 1,000 buckets." Is this correct? What does Pigeonhole say vs what probability says?
>
> **Question 4 (Design):** For 10,000 keys, nobody should ever find more than 5 keys in a bucket. (a) Which numbers of buckets make this impossible? (b) Which number of buckets guarantees it, whatever the hash function does?

<details>
<summary>Full derivation + answers</summary>

```
QUESTION 1: Minimum keys to guarantee a collision

Objects: keys (n+1 of them)
Boxes: 1,000 buckets

By basic Pigeonhole: n+1 > n → collision guaranteed when keys > buckets.
Minimum for guaranteed collision: 1,001 keys.

With 1,000 keys a collision can be avoided: one key per bucket. With 1,001 it
cannot, whatever the hash function does. (The shared bucket may appear long
before the 1,001st key. The principle says "by then at the latest".)

──────────────────────────────────────────────────────────

QUESTION 2: Most-loaded bucket at α = 2.5 (2,500 keys, 1,000 buckets)

By generalized Pigeonhole: at least one bucket contains ≥ ⌈2,500/1,000⌉ = ⌈2.5⌉ = 3 keys.

The most-loaded bucket has AT LEAST 3 keys.

This is a lower bound, and it can be reached: 3 keys in 500 buckets and 2 in the
other 500 makes 1,500 + 1,000 = 2,500. The fullest bucket may be much larger:
if the hash function is bad, it holds all 2,500 keys.

──────────────────────────────────────────────────────────

QUESTION 3: "Good hash function avoids collisions for 2,000 keys in 1,000 buckets"

INCORRECT. Pigeonhole says: 2,000 objects, 1,000 boxes → at least one box has ≥ 2 keys.
This is a MATHEMATICAL CERTAINTY, independent of the hash function's quality.

"Quality" of a hash function determines:
  - How EVENLY the collisions are distributed (uniform → fewer hot spots)
  - How PREDICTABLE the collisions are (cryptographic → attacker can't force collisions)

But "quality" CANNOT eliminate collisions when keys > buckets. That's not possible.

What probability says (Birthday Paradox):
  Model: every key lands in each of the 1,000 buckets with equal probability.
  Then 38 keys are enough for a collision with more than 50% probability
  (√1000 is about 32; there the probability is only about 39%).
  At 2,000 keys no probability is needed: the collision is certain.

What this means practically:
  Every hash table implementation must handle collisions (chaining or open addressing).
  No hash function — no matter how good — can guarantee collision-free operation
  once you insert more keys than you have buckets.

──────────────────────────────────────────────────────────

QUESTION 4: At most 5 keys per bucket, 10,000 keys

(a) With k buckets the fullest one holds at least ⌈10,000/k⌉ keys.
    This is at most 5 only if k ≥ 2,000.
    So every k ≤ 1,999 makes the goal impossible: ⌈10,000/1,999⌉ = 6.
    At least 2,000 buckets are NECESSARY.

(b) No number of buckets guarantees it.
    Let the hash function be h(x) = 0 for every x. Then all 10,000 keys are in
    bucket 0, with 2,000 buckets and with 2 billion.
    2,000 buckets are necessary and NOT SUFFICIENT.

WHAT PEOPLE MIX UP:
  The pigeonhole principle gives "the fullest bucket has AT LEAST ...".
  It never gives "AT MOST ...". To get "at most" you need to know something
  about the hash function:
    - "the keys are spread as evenly as possible" → then 2,000 buckets do it;
    - "every key picks a bucket at random" → then "more than 5" is possible with
      every number of buckets, and only becomes less likely.

LOAD FACTOR:
  α = keys/buckets is the AVERAGE number of keys per bucket. An average below 1
  does not mean that no bucket has 2 keys. Java's HashMap doubles its table when
  α passes 0.75, which keeps the average small. Its fullest bucket still depends
  on the hash codes.
```

</details>

---

## Common mistakes and misconceptions

**Mistake 1: Thinking "good design" avoids Pigeonhole constraints**
- If |objects| > |boxes|, a collision IS guaranteed, full stop. Quality of the hash/design only controls which collisions happen, not whether they happen.

**Mistake 2: Confusing Pigeonhole (worst case) with Birthday Paradox (expected case)**
- Pigeonhole says: after n+1 insertions into n buckets, at least 1 collision exists FOR CERTAIN.
- Birthday Paradox says: if every bucket is equally likely, a collision has probability 50% at about 1.18 · √n insertions.
- The first holds for every hash function. The second needs the assumption "equally likely".

**Mistake 3: Forgetting to identify what the "boxes" are**
- Pigeonhole requires a clear mapping: objects → boxes. Write down both, and their numbers, before you use it. In the handshake example the whole proof is in choosing boxes that cannot all be used.

**Mistake 4: Using ⌊n/k⌋ instead of ⌈n/k⌉**
- The generalized principle guarantees AT LEAST ⌈n/k⌉ (ceiling). Using floor underestimates the guarantee.
- 27 items in 4 boxes: at least ⌈6.75⌉ = 7 in some box, not ⌊6.75⌋ = 6.

**Mistake 5: Reading "at least" as "at most"**
- The principle bounds the fullest box from below. It never says that a box is not too full (Section Challenge, question 4).

---

## Practice problems

Try each one before you open the answer. Each answer names the step that earns the credit.

**Problem 9.1** **Predict first:** how many integers must you pick to be sure that two of them have a *difference* divisible by 7? **Then replace "difference" by "sum".**

<details>
<summary>Worked answer</summary>

*Difference:* 8. The boxes are the 7 remainders; two numbers with the same remainder have a difference divisible by 7. With 7 numbers (0 to 6) it fails. *Sum:* no number is enough. Take 1, 8, 15, 22, …: all have remainder 1, and any two have a sum with remainder 2. *Credit:* seeing that "same box" no longer gives the wanted property.

</details>

**Problem 9.2** 12 devices get addresses from a pool of 5. Give the three minima (fullest address, arrivals at a used address, devices that share) and a construction for each.

<details>
<summary>Worked answer</summary>

Fullest: ⌈12/5⌉ = **3**, reached by 3, 3, 2, 2, 2. Arrivals at a used address: 12 − 5 = **7**, the same distribution. Sharing: 12 − 5 + 1 = **8**, reached by 8, 1, 1, 1, 1. *Credit:* the bound and the construction, for each of the three.

</details>

**Problem 9.3** Prove: among any n + 1 different numbers from {1, …, 2n}, two are neighbours (k and k + 1). **Then take only n numbers.**

<details>
<summary>Worked answer</summary>

Boxes: {1, 2}, {3, 4}, …, {2n−1, 2n}. These are n boxes, and n + 1 numbers: two are in the same box, so they are neighbours. ∎ With n numbers it can fail: all odd numbers. *Credit:* boxes whose two members have the wanted property.

</details>

**Problem 9.4** Three servers may take at most 40 requests each. (a) 121 requests arrive. (b) 120 requests arrive. What can you say?

<details>
<summary>Worked answer</summary>

(a) Some server gets at least ⌈121/3⌉ = 41 requests. The limit is broken, whatever the load balancer does. (b) It is *possible* to keep the limit, with exactly 40 each. It is not guaranteed: one server may get all 120. *Credit:* not reading (b) as a guarantee.

</details>

---

## More common misconceptions

| Tempting idea | What is true |
| --- | --- |
| The principle says how full a box can get at most. | It only gives a lower bound for the fullest box. |
| 300 devices on 256 addresses: "2 collide". | 2 on one address, 44 arrivals at a used address, 45 devices that share. Three questions, three answers. |
| A good hash function avoids collisions up to a certain load. | With more keys than buckets it cannot. With fewer keys nothing is guaranteed in either direction. |
| A collision is likely only near m keys. | With random buckets 50% is reached at about 1.18·√m. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Pigeonhole principle** | n + 1 objects in n boxes: some box has at least 2 |
| **Generalized principle** | m objects in k boxes: some box has at least ⌈m/k⌉ |
| **Lower bound** | a value that cannot be undercut; needs an argument for every case |
| **Construction** | an example that reaches the bound and shows that it is best possible |
| **Decision tree** | all possible courses of an algorithm that only asks yes/no questions |
| **Birthday bound** | about 1.18·√m random draws give a repetition with 50% |

## Self-test

Answer first, then open the answers.

1. How many people guarantee that two have the same birth month?
2. How many guarantee that five have the same birth month?
3. 10 devices, 8 addresses. Give all three minima.
4. 100 keys, 1,000 buckets. What does the principle guarantee about collisions?
5. Among any 5 points in a square with side 2, two are at distance at most √2. What are the boxes?
6. A program claims to shorten every file by at least one bit and to restore it. Why is this impossible?

<details>
<summary>Answers with reasons</summary>

1. 13: twelve boxes plus one.
2. 12 · 4 + 1 = 49. With 48, four in each month is possible.
3. Fullest: ⌈10/8⌉ = 2. Arrivals at a used address: 10 − 8 = 2. Devices that share: 10 − 8 + 1 = 3 (three on one address, one on each of the other 7).
4. Nothing. All could be different, all could be in one bucket.
5. The four small squares with side 1. Two points in the same one are at most one diagonal, √2, apart.
6. It would map 2ⁿ files of length n injectively into 2ⁿ − 1 shorter ones.

</details>

**The chapter on one page.**

- Write: objects, boxes, the rule that puts each object into one box.
- Say what you count.
- Bound for every distribution, then an example that reaches it.
- Certain (pigeonhole) is not likely (probability).

---

## Connections

- **Chapter 07 — Functions:** Pigeonhole is the injection impossibility theorem: no injection f : A → B exists when |A| > |B|. Every use of the basic principle says: this function cannot be injective.
- **Chapter 08 — Counting:** Counting gives you |objects| and |boxes|. Pigeonhole uses that count to guarantee a collision.
- **Chapter 10 — Recurrences:** The labels in the Erdős–Szekeres proof follow a recurrence: label(i) is 1 plus the largest label(j) with j > i and aⱼ > aᵢ (or 1 if there is none). Computing them from right to left is dynamic programming.
- `02_Data_Structures/` — With more keys than buckets, collisions are unavoidable, so every general hash table needs a plan for them. Chaining, open addressing, and Robin Hood hashing are all collision *handling* strategies — not collision *avoidance* strategies.
- `03_Algorithms/A3_Lower_Bounds_And_NP.md` — The decision tree for sorting drawn out, and further lower bounds.

**Next:** [Chapter 10 Recurrence Relations](10_Recurrence_Relations.md)

---

> [< Previous: 08 Counting & Combinatorics](08_Counting_Combinatorics.md) | [Course Index](README.md) | [Next → 10 Recurrence Relations](10_Recurrence_Relations.md)
