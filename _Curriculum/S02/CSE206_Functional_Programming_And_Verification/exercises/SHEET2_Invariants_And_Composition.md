> [Syllabus](../README.md) · Lessons 4–5

# Sheet 2. Verify the loop and the boundary

Allow 90 minutes. Each task is worth five points. Award two for the outcome and three for the argument.

1. Trace lower bound for key two in `[1,2,2,5,9,10]`. Include the first narrowing step that encounters equality and the final result.
2. Show why initially choosing high = length − 1 breaks the stated half-open invariant. Provide a one-element example.
3. Use $mid=low+\lfloor(high-low)/2\rfloor$ while $low<high$. Explain why assigning `low = mid` when `a[mid] < key` can preserve the invariant and still loop indefinitely. State a variant and fix the update.
4. From capacity four and availability one, classify this ordered batch: release `"1"`, release 2, reserve 4, reserve 3. Distinguish invalid input and business refusal.
5. State a postcondition for successful decode and explain which additional fact about the current application state is needed by the transition proof.
6. Prove the receipt-count invariant after processing the first $i$ items. Then explain what changes if the specified policy stops at the first invalid input instead of continuing.

<details><summary>Worked solutions</summary>

1. From `[0,6)`, mid three has value five, so high becomes three. Mid one equals two, so high becomes one. Mid zero is smaller, so low becomes one. The answer is one.
2. With list `[1]` and key two, high would be zero at entry, thereby certifying that the value at index zero is at least two. It is smaller and the correct result is one.
3. For `[1]` and key two, mid equals low equals zero. Keeping low leaves the region claims valid but the unresolved interval unchanged. With variant high minus low, setting low to mid + 1 strictly decreases the width because $low\le mid<high$.
4. The string quantity is invalid, so availability stays one. Release two applies, giving three. Reserve four is refused at three. Reserve three applies, giving zero.
5. An ok result contains a recognized command kind and a positive safe integer number. The transition also needs a valid state with safe integer capacity and availability satisfying $0\le a\le c$.
6. At the empty prefix, both counts are zero. Every processed item appends one receipt. By induction the length is $i$ after $i$ items. If the run stops after the first invalid item, the same proof applies to the prefix actually processed, including that invalid item if it receives a receipt. The contract needs to expose whether any suffix remains unprocessed.

</details>
