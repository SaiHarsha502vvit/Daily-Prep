> [B2-FPV syllabus](../README.md) · [Lab 1](../labs/LAB1_Check_A_Pure_Transition.md)

# L01. What can a booking transition return?

| | |
| --- | --- |
| **Why this matters** | A test that catches one bad reservation does not tell you which input states the code preserves. A precise transition gives you both an implementation target and a proof obligation. |
| **Learning outcomes** | Model alternatives with a tagged union, derive transition preconditions and prove preservation of an availability invariant. |
| **Time and route** | State trace 30 minutes · Types and preservation 35 minutes · Lab 90 minutes. |
| **Tested with** | The strict TypeScript checker and Node.js lab exercise frozen inputs, numeric boundaries and an exhaustive small-state model. |

## Before you start

Use the ideas of function parameters and return values from [B1-PROG](../../../S01/CSE102_Programming_Fundamentals/README.md). Here the function accepts the entire state it needs. The contract restricts capacity and availability to safe integers with $0\le available\le capacity$. An invariant is a property we require before a valid transition and want to preserve after it.

## The big picture

```mermaid
flowchart LR
  A["well-formed state and command"] --> T["compute transition"]
  T -->|quantity fits| N["applied with a new valid state"]
  T -->|quantity rejected| F["refused with a reason"]
  N --> U["caller can adopt new state"]
  F --> V["caller keeps existing state"]
```

**How to read this diagram.** Supply the same two inputs to obtain an equivalent outcome. The function constructs an outcome. The caller chooses whether to adopt the new state, record a refusal, or move on.

## Make alternatives explicit

A reservation may succeed or fail. The successful result needs a new state. The refused result needs a reason. A discriminated union gives each alternative a shared tag `kind` and distinct payload. Within an `if (outcome.kind === "applied")` branch, the type checker can narrow to the case with a state. At an untrusted boundary, inspect and validate the actual value before treating it as a command. [TypeScript Handbook, discriminated unions](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#discriminated-unions)

From capacity five and availability two, predict four independent outcomes.

<details><summary>Worked trace</summary>

| Command | Acceptance condition | Result |
| --- | --- | --- |
| Reserve 2 | $2 \le 2$ | Applied with available 0. |
| Reserve 3 | $3 \le 2$ fails | Refused as insufficient. |
| Release 3 | $3 \le 5-2$ | Applied with available 5. |
| Release 4 | $4 \le 5-2$ fails | Refused as beyond capacity. |

Each row starts at the same state. If the caller had adopted the first row's state before the third row, release three would leave availability three instead of five.

</details>

## Prove that each allowed result preserves the range

Write $a$ for availability, $c$ for capacity and $q$ for quantity. Quantities must be positive safe integers. For a successful reserve, $q\le a$ and $q>0$. Therefore $a-q\ge 0$, and $a-q\le a\le c$. For a successful release, $q\le c-a$, which gives $a+q\le c$. Also $a+q\ge a\ge 0$. In each case the result lies between zero and a safe integer capacity, so arithmetic on these integer values remains exact.

| Outcome | State after the caller processes it | Why the invariant holds |
| --- | --- | --- |
| Reservation succeeds | $a-q$ available | At most $a$ is removed. |
| Release succeeds | $a+q$ available | At most $c-a$ is added. |
| Refused | Original state | The caller keeps the state and the transition leaves its inputs untouched. |

This proof uses the preconditions. The `number` type alone permits a fractional quantity and values such as `NaN`. A runtime check establishes the extra numeric assumptions. `readonly` blocks direct writes through a typed reference. The implementation also avoids changes to input values as a behavioral property.

## Independent practice

The reserve guard changes from rejecting $q>a$ to rejecting $q\ge a$. Does the invariant still hold? What test exposes the change?

<details><summary>Worked answer</summary>

The stricter guard still preserves the availability range for surviving requests. It violates a different part of the specification because a valid request for exactly the remaining seats should succeed. Reserve two from availability two and expect an applied outcome with zero available. Preservation and acceptance both need their own evidence.

</details>

## Common misconceptions

A set of passing tests provides evidence for its inputs. The preservation argument ranges over every input satisfying the model, based on its assumptions. A TypeScript tag creates an explicit type contract at compile time. At runtime an external value needs validation before it enters that contract.

## Key terms

| Term | Meaning |
| --- | --- |
| Pure function | A computation determined by its inputs that leaves external state unchanged. |
| Discriminated union | A type with alternatives distinguished by a shared tag. |
| Precondition | A requirement on a call or its inputs. |
| Invariant | A condition every permitted state transition preserves. |

## Self-test

1. Which case carries the new state? 2. What bounds the release quantity? 3. Which counterexample distinguishes $q>a$ from $q\ge a$? 4. Which invalid numeric value could pass a careless fractional check? 5. Why can exhaustive checking for capacity eight leave a claim about larger capacity open?

<details><summary>Worked answers</summary>

1. The applied case. 2. Capacity minus current available spaces. 3. A positive request equal to available spaces. 4. The guard `q <= 0` evaluates to `false` for `NaN`, so it would let that value through. `Number.isSafeInteger(q)` rejects `NaN`, infinities, fractions and integers outside the safe range. A separate `q > 0` check enforces positivity. 5. Those runs only enumerate the smaller input space. A proof uses the transition's general inequalities.

</details>

## On one page

State the invariant and functional preconditions. Draw one row for every outcome. Derive the arithmetic bounds and verify that the code allows each required boundary case.

**Next:** [Run the transition checks](../labs/LAB1_Check_A_Pure_Transition.md).
