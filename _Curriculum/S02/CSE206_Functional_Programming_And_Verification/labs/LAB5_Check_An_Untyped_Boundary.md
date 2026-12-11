> [B2-FPV syllabus](../README.md) · [Lesson 5](../lectures/L05_Verify_A_Module_Boundary.md)

# Lab 5. Show that the decoder establishes a precondition

Allow two hours. Use the course tools from `labs/`. The existing booking transition expects a typed command. The module you write turns a raw input into a command or an explicit error.

1. Starting from `{capacity: 3, available: 2}`, classify `{kind: "reserve", quantity: "2"}`, `{kind: "reserve", quantity: 2}` and `{kind: "release", quantity: 2}`. Distinguish decoding outcomes from application outcomes.
2. Copy [commands.ts](lab5/commands.ts). Implement `decodeCommand`. It accepts a non-null non-array object with own properties `kind` and `quantity`. Kind must be exactly `"reserve"` or `"release"`; otherwise return `invalid-command`. For a valid kind, return `invalid-quantity` if quantity is missing or if it is anything other than a positive safe integer number. Check kind first. Additional fields are allowed. Return a fresh command containing just the recognized fields. Inputs in the assessed domain are ordinary records with data properties, including records with no prototype. A shadowing `hasOwnProperty` field can be ignored.
3. Run `python grade.py PATH_TO_YOUR_COPY lab5/check.cjs --support lab1/reference/booking.ts`. Keep the support file named `booking.ts`. It provides the imported command type and the checked transition.
4. Explain why every `ok` result can enter the transition. Give a test that rejects a coercion of a string to a number. Then give a valid command that still fails the business rule.

**Assessment, 10 points.** Three for predicting both boundaries, four for passing checks, and three for stating the postcondition and its limits.

<details><summary>Reference and check</summary>

Run `python grade.py lab5/reference/commands.ts lab5/check.cjs --support lab1/reference/booking.ts` for the [reference](lab5/reference/commands.ts). Expect `PASS: command decoding, no coercion and typed boundary composition`. A numeric reserve for two is valid and can take availability to zero. A numeric release for two is a valid command, but the transition refuses it because only one seat can be released at this initial state.

</details>
