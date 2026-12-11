> [B1-ARCH syllabus](../README.md) · [Lesson 1](L01_Fixed_Width_Words.md) · [Lab 2](../labs/LAB2_Trace_A_Clocked_Counter.md)

# L02. Which values change before and after the clock edge?

| | |
| --- | --- |
| **Why this matters** | A counter has both logic to compute the next value and a register to hold its current value. Transform a verbal rule into a trace with an unambiguous observation point. |
| **Learning outcomes** | Derive a full adder, explain ripple carry and use a transition table to check hold, increment and reset. |
| **Time and route** | Gates 30 minutes · Clocked state 25 minutes · Lab 90 minutes. |
| **Tested with** | The Python lab enumerates a full adder's eight input rows and a counter's 64 possible combinations of current state, enable and reset. |

## Before you start

Use [fixed-width words](L01_Fixed_Width_Words.md) to read binary weights. A combinational block computes outputs from current inputs. A register stores a value that persists between active clock edges. In this timing model all input signals are stable when the register samples them.

## The big picture

```mermaid
flowchart LR
  Q["register output Q"] --> A["increment adder"]
  A --> M["reset and enable select next value"]
  Q --> M
  E["enable and reset"] --> M
  M -->|D sampled at active clock edge| Q
```

**How to read this diagram.** Start with the old register output Q and the current control inputs. The combinational logic settles on the value D. At the active edge Q takes that value. Treat Q after the edge as the old value for the next row of a trace.

## From a truth table to a circuit

A half adder adds two bits. Its sum is one if exactly one input is one, which XOR computes. Its carry is one if both inputs are one, which AND computes.

A full adder also reads the carry from the previous position. Let $p$ be the XOR of the two operands. The sum is $p$ XOR the incoming carry. An outgoing carry is generated if both operands are one, or propagated if exactly one operand is one and the incoming carry is one. The gate expression combines those conditions with OR.

| Operand A | Operand B | Carry in | Sum | Carry out |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 | 0 |
| 0 | 0 | 1 | 1 | 0 |
| 0 | 1 | 0 | 1 | 0 |
| 0 | 1 | 1 | 0 | 1 |
| 1 | 0 | 0 | 1 | 0 |
| 1 | 0 | 1 | 0 | 1 |
| 1 | 1 | 0 | 0 | 1 |
| 1 | 1 | 1 | 1 | 1 |

To increment `0111`, feed in a carry of one at bit zero and a second operand of all zeros. Bits zero through two each compute one plus one. Each yields zero and forwards a carry. Bit three computes zero plus one, gives one and clears the carry. The stored word is `1000`. With a simple ripple circuit a carry can travel through every bit stage. That dependency helps explain why a wider adder can take longer to settle.

## Predict the state after each edge

A synchronous reset has priority over enable. Starting from 14, predict the output after one enabled edge, followed by a hold, an enabled edge, an enabled reset edge and one more enabled edge.

<details><summary>Worked trace</summary>

| Edge | Old Q | Enable | Reset | New Q | Carry |
| --- | ---: | --- | --- | ---: | ---: |
| 1 | 14 | Yes | No | 15 | 0 |
| 2 | 15 | No | No | 15 | 0 |
| 3 | 15 | Yes | No | 0 | 1 |
| 4 | 0 | Yes | Yes | 0 | 0 |
| 5 | 0 | Yes | No | 1 | 0 |

Carry in this model is an output for the sampled transition. Only Q is carried forward as state. If the design also stored carry, it would need a separate register and reset rule.

</details>

## Common misconceptions

A synchronous reset specifies what happens at an edge. A combinational sum may change before the next edge while current Q retains its old value. In a physical design, clock period, propagation delays and setup and hold constraints determine which inputs can be captured reliably. The model tests the logical transition under stable-input assumptions.

## Key terms

| Term | Meaning |
| --- | --- |
| Combinational logic | A map from present inputs to outputs. |
| Sequential logic | Outputs and transitions depend on stored state. |
| Multiplexer | Logic that selects one input value based on a control signal. |
| Ripple carry | An adder in which each position can depend on the carry out of the previous position. |

## Independent practice

Change the design so an enabled edge at 15 holds at 15 and reports carry one. Reset still has priority. Starting from 14, predict three consecutive enabled edges and one enabled edge with reset asserted.

<details><summary>Worked answer</summary>

The transitions report `(15, 0)`, `(15, 1)`, `(15, 1)` and `(0, 0)`. The unchanged state across the second and third transitions distinguishes saturation from modular wrap. The reset case checks that the new saturation rule leaves reset priority intact.

</details>

## Self-test

1. What gates implement a half adder? 2. What sum and carry does `1 + 1 + 1` produce? 3. What value follows `1111` on an enabled edge? 4. What happens at state 6 with enable clear and reset asserted? 5. Which dependency can determine the adder's settling time?

<details><summary>Worked answers</summary>

1. XOR for sum and AND for carry. 2. Sum bit one and carry one, which encode three. 3. Zero and carry one. 4. The reset selects zero and carry zero. 5. The longest path through the chain of carry stages can determine when the complete result becomes stable.

</details>

## On one page

Derive combinational outputs for the current inputs. Use control signals to select the next value. A clock edge copies that selected value into the register. Check both the next state and any flags the model produces.

**Next:** [Build a trace in Lab 2](../labs/LAB2_Trace_A_Clocked_Counter.md).
