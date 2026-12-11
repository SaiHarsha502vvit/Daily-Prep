const assert = require("node:assert/strict");
const { transition } = require("./candidate.js");

const state = Object.freeze({ capacity: 5, available: 2 });
assert.deepEqual(transition(state, { kind: "reserve", quantity: 2 }),
    { kind: "applied", state: { capacity: 5, available: 0 } });
assert.deepEqual(transition(state, { kind: "release", quantity: 3 }),
    { kind: "applied", state: { capacity: 5, available: 5 } });
assert.deepEqual(transition(state, { kind: "reserve", quantity: 3 }),
    { kind: "refused", reason: "insufficient" });
assert.deepEqual(transition(state, { kind: "release", quantity: 4 }),
    { kind: "refused", reason: "beyond-capacity" });
for (const quantity of [0, -1, 0.5, NaN, Infinity, Number.MAX_SAFE_INTEGER + 1]) {
    for (const kind of ["reserve", "release"]) {
        assert.deepEqual(transition(state, { kind, quantity }),
            { kind: "refused", reason: "invalid-quantity" });
    }
}
assert.deepEqual(state, { capacity: 5, available: 2 });

for (let capacity = 0; capacity <= 8; capacity += 1) {
    for (let available = 0; available <= capacity; available += 1) {
        for (const kind of ["reserve", "release"]) {
            for (let quantity = 1; quantity <= 10; quantity += 1) {
                const input = Object.freeze({ capacity, available });
                const command = Object.freeze({ kind, quantity });
                const result = transition(input, command);
                const next = kind === "reserve" ? available - quantity : available + quantity;
                assert.equal(result.kind, next >= 0 && next <= capacity ? "applied" : "refused");
                if (result.kind === "applied") {
                    assert.deepEqual(result.state, { capacity, available: next });
                }
                assert.deepEqual(transition(input, command), result);
            }
        }
    }
}
console.log("PASS: booking boundaries, unchanged inputs and 900 small-state transitions");
