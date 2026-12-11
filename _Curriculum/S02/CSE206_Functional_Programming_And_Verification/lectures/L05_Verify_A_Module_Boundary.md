> [B2-FPV syllabus](../README.md) · [Lesson 4](L04_Prove_A_Search_Loop.md) · [Lab 5](../labs/LAB5_Check_An_Untyped_Boundary.md)

# L05. A module can establish the next module’s assumptions

| | |
| --- | --- |
| **Why this matters** | A typed booking command and an untyped JSON value can look alike. The proof of a transition relies on facts that raw values have yet to establish. |
| **Learning outcomes** | Derive a decoder's success postcondition, compose it with an invariant-preserving transition and distinguish invalid input from a refused operation. |
| **Time and route** | Boundary trace 30 minutes · Module composition 35 minutes · Lab two hours. |
| **Tested with** | TypeScript and Node.js run the decoder on invalid values, then compose successful decodes with the checked booking transition. |

## Before you start

Recall the [booking transition](L01_Pure_Transitions.md). A successful reservation or release must preserve `0 <= available <= capacity`. The transition assumes the state is valid. The decoding layer receives an `unknown` value, which it examines before constructing a command.

## The big picture

```mermaid
flowchart LR
  R["raw record"] --> D["decode by inspecting fields"]
  D -->|error| X["report invalid command"]
  D -->|ok with typed command| T["run booking transition"]
  T -->|applied| N["adopt legal new state"]
  T -->|refused| S["keep prior state"]
```

**How to read this diagram.** The arrows are obligations between modules. The decoder must establish a valid command in its success branch. The transition takes that command and a valid current state. Each outcome tells the caller what state to keep.

## Predict the two outcomes

Start from capacity three and availability two. Evaluate these requests independently from the same initial state. The decoder checks kind before quantity. A successful decode returns the recognized fields in a new record.

<details><summary>Worked trace</summary>

| Raw record | Decoder | Application |
| --- | --- | --- |
| `{kind:"reserve", quantity:"2"}` | Error, quantity is a string | The transition is skipped. |
| `{kind:"reserve", quantity:2}` | A reserve command | Applied with availability zero. |
| `{kind:"release", quantity:2}` | A release command | Refused because only one seat can be released. |
| `{kind:"cancel", quantity:2}` | Error, unrecognized command kind | The transition is skipped. |

Keep the evidence separate. A numeric value that is too large for available stock can satisfy the syntax and type contract and still fail the domain decision.

</details>

## Compose the postcondition with the precondition

For an ordinary record, the decoder can check that the kind belongs to the two allowed tags and that the quantity is a positive safe integer. Its success postcondition states both facts. The transition then checks them against the current capacity and availability. For unsuccessful decoding, the caller retains the current state. For a successful decode with a refused transition, the caller also retains the current state. An applied transition produces a new valid state by the arithmetic proof from Lesson 1. Both the decoder and the transition can report `invalid-quantity`. The batch reports it as invalid input when decoding fails. The defensive transition can report it as a refusal if called directly with a malformed quantity, a case successful decoding rules out.

| Module | Assumes | Establishes |
| --- | --- | --- |
| Decode | A value at the assessed input boundary | Either explicit evidence of invalid input or a recognized command of positive safe integer quantity. |
| Transition | A valid state and a typed command | A domain refusal or a new valid state. |
| Batch runner | Valid initial state and a finite dense command list | One receipt per item and a final valid state, if checking is performed in order. |

A generic result type can describe each decoder without tying the result mechanism to a particular command. TypeScript can guide callers through the result cases. A type assertion on a raw object would have no runtime decoding behavior. [TypeScript Handbook on narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html)

## Independent practice

Suppose a caller validates kind and uses `Number(input.quantity)` before checking that the result is a positive integer. Give an input accepted by that caller and rejected by the stated decoder. What would have to change for the revised application to use that coercion defensibly?

<details><summary>Worked answer</summary>

A string `"2"` becomes the numeric value two under that conversion. The stated API interprets string quantity as an error. To permit it, define which string grammar the boundary accepts, how normalization works and how errors are represented. Update tests to distinguish allowed decimal strings from malformed or out-of-range ones.

</details>

## Common misconceptions

A decoder's valid result does not settle a business request. It establishes the input facts needed to apply the business rule. Verify that a complete pipeline preserves those facts across every boundary where data enter or change.

## Key terms

| Term | Meaning |
| --- | --- |
| Decode | Inspect and construct a domain value from data of unknown shape. |
| Boundary | Location where input assumptions or ownership change. |
| Success postcondition | Facts that hold whenever an operation returns its successful alternative. |
| Composition | Connect one module's result to another module's accepted input. |

## Self-test

1. Which type represents the unchecked input? 2. What does the success case establish about quantity? 3. Can a valid release still be refused? 4. What state does an invalid item leave in a batch? 5. Which test proves a string quantity is rejected for the example?

<details><summary>Worked answers</summary>

1. `unknown`. 2. It is a positive safe integer number. 3. Yes when applying it would exceed capacity. 4. The previously valid state. 5. Try `{kind:"reserve", quantity:"2"}` and expect `invalid-quantity` at the decoding boundary.

</details>

## On one page

Validate before constructing a domain value. Write down the facts a successful decoder establishes. Check that those facts and the current state satisfy the transition contract. Keep error and refusal cases observable as they cross the module boundary.

**Next:** [Verify decoder composition](../labs/LAB5_Check_An_Untyped_Boundary.md).
