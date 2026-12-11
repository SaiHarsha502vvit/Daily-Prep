> [B2-FPV syllabus](../README.md) · [Lesson 1](../lectures/L01_Pure_Transitions.md)

# Lab 1. Make rejection and success explicit

Allow 90 minutes. Use Node.js, TypeScript and Python as listed in the syllabus. Work from `labs/`.

1. With capacity five and two spaces available, predict the result of each of the following requests from that same initial state. Reserve two, reserve three, release three and release four.
2. Copy the [starter](lab1/booking.ts). Implement `transition` as a function from a state and typed command to an outcome. The input state has safe integer values satisfying `0 <= available <= capacity`. A positive safe integer quantity is required. Handle reserve without allowing negative stock and release without exceeding capacity. Return the matching refusal reason. On success return a new state and leave the input objects unchanged.
3. Run `python grade.py PATH_TO_YOUR_COPY lab1/check.cjs`. The [checker](lab1/check.cjs) compiles the candidate with strict TypeScript settings, then exercises the transition with frozen inputs and boundary cases.
4. Give a written argument that a successful release always leaves a valid state, for all valid safe integer inputs. Identify one failure mode the argument excludes by precondition.

**Assessment, 10 points.** Three for the trace and precise return cases, four for the passing implementation and three for the written argument.

<details><summary>Reference and check</summary>

Run `python grade.py lab1/reference/booking.ts lab1/check.cjs` to check the [reference](lab1/reference/booking.ts). Expect `PASS: booking boundaries, unchanged inputs and 900 small-state transitions`. A release can succeed only when its quantity is at most capacity minus available. Adding that quantity preserves the upper bound and increases a nonnegative value. The result is bounded by a safe integer capacity, so the sum remains exact. The caller must validate raw input before claiming it has a valid state.

</details>
