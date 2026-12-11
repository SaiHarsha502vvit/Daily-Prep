> [Syllabus](../README.md) · Lessons 1–3

# Sheet 1. From examples to laws

Allow 90 minutes. Each problem is worth five points. Award three for the reasoning and two for the result.

1. Start with capacity six and availability three. Process reserve three, release four, reserve five and release one in order. Report each result and the final state.
2. A guard permits a release when quantity is at most capacity. Give a valid state and command for which it breaks the invariant. Rewrite the guard and derive the bound.
3. Evaluate the tree `-(3 + (-4)) + 7`. Scale every literal by −3, compute the result and explain where exact arithmetic matters.
4. Prove that scaling all literals preserves node count for every tree in Lesson 2. Write the rules for node count before using induction.
5. A left fold concatenates items starting with `"s"`. Trace it on `["a","b","c"]`. Choose a test that detects reversal and one that detects invoking the step on empty input.
6. Let map increment each integer by one. Let the left fold add the values to an initial sum of ten. Trace both the map-first and fused versions over `[2,5,7]` and state why their final results agree.

<details><summary>Worked solutions</summary>

1. Reserve three applies and leaves 0 available. Release four applies and leaves 4 available. Reserve five is refused with four still available. Release one applies with five available. Capacity stays six.
2. Capacity five and availability four with quantity two would produce availability six. Require quantity at most capacity minus current availability. Adding current availability to both sides gives the upper bound.
3. The tree evaluates to $-(3-4)+7=8$. Scaling gives $-(-9-(-12))-21=-24$. The law uses exact distributivity. Floating-point intermediate results can introduce independent rounding.
4. Count one at a literal, one plus the child count at a negation, and one plus both child counts at an addition. Scaling leaves each constructor in place. Apply the hypothesis to the child in the negation case and to both children for addition. Substitution into the count equations gives the same count.
5. State values are `s, sa, sab, sabc`. The reversed case would end at `scba`. An empty fold should return `s` without calling a callback that throws.
6. Map produces `[3,6,8]`. The accumulator is ten, then 13, 19 and 27 in both traversals. At each step the fused callback computes exactly the mapped integer used by the two-pass version.

</details>
