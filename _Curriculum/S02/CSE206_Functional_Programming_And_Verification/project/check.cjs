const assert = require("node:assert/strict");
const { applyBatch } = require("./candidate.js");
const initial = Object.freeze({ capacity: 5, available: 2 });
const inputs = Object.freeze([
    { kind: "reserve", quantity: 2 },
    { kind: "reserve", quantity: "1" },
    { kind: "reserve", quantity: 1 },
    { kind: "release", quantity: 4 },
    { kind: "release", quantity: 2 },
    { kind: "reserve", quantity: 4 },
].map(Object.freeze));
const expected = {
    state: { capacity: 5, available: 0 },
    receipts: [
        { kind: "applied", available: 0 },
        { kind: "invalid", reason: "invalid-quantity" },
        { kind: "refused", reason: "insufficient" },
        { kind: "applied", available: 4 },
        { kind: "refused", reason: "beyond-capacity" },
        { kind: "applied", available: 0 },
    ],
};
assert.deepEqual(applyBatch(initial, inputs), expected);
assert.deepEqual(applyBatch(initial, []), { state: initial, receipts: [] });
assert.deepEqual(applyBatch(initial, [null, {}, []]), {
    state: initial,
    receipts: Array.from({ length: 3 }, () => ({ kind: "invalid", reason: "invalid-command" })),
});
assert.deepEqual(applyBatch(initial, [-1, NaN, 1.5].map(quantity => ({ kind: "reserve", quantity }))), {
    state: initial,
    receipts: Array.from({ length: 3 }, () => ({ kind: "invalid", reason: "invalid-quantity" })),
});
for (let split = 0; split <= inputs.length; split += 1) {
    const first = applyBatch(initial, inputs.slice(0, split));
    const second = applyBatch(first.state, inputs.slice(split));
    assert.deepEqual([first.receipts.concat(second.receipts), second.state],
        [expected.receipts, expected.state]);
}
assert.deepEqual(initial, { capacity: 5, available: 2 });
console.log("PASS: mixed batch, empty and invalid batches, and seven split points");
