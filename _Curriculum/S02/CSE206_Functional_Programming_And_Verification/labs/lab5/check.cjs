const assert = require("node:assert/strict");
const { decodeCommand } = require("./candidate.js");
const { transition } = require("./booking.js");

for (const input of [null, [], 3, "reserve", {}, { kind: "cancel", quantity: 2 },
    { kind: " RESERVE", quantity: 2 }, { kind: ["reserve"], quantity: 2 }, Object.create({ kind: "reserve" })]) {
    assert.deepEqual(decodeCommand(input), { kind: "error", error: "invalid-command" });
}

const inheritedQuantity = Object.assign(Object.create({ quantity: 2 }), { kind: "reserve" });
for (const input of [
    { kind: "reserve" }, { kind: "reserve", quantity: "2" }, { kind: "reserve", quantity: 1.5 },
    { kind: "release", quantity: Infinity }, { kind: "release", quantity: 0 },
    { kind: "reserve", quantity: -2 }, { kind: "reserve", quantity: NaN },
    { kind: "release", quantity: Number.MAX_SAFE_INTEGER + 1 }, inheritedQuantity,
]) {
    assert.deepEqual(decodeCommand(input), { kind: "error", error: "invalid-quantity" });
}

const raw = Object.freeze({ kind: "reserve", quantity: 2, source: "form" });
const parsed = decodeCommand(raw);
assert.deepEqual(parsed, { kind: "ok", value: { kind: "reserve", quantity: 2 } });
assert.notEqual(parsed.value, raw);
const exact = { kind: "reserve", quantity: 2 };
assert.notEqual(decodeCommand(exact).value, exact);
const noPrototype = Object.assign(Object.create(null), exact);
assert.deepEqual(decodeCommand(noPrototype), { kind: "ok", value: exact });
assert.deepEqual(decodeCommand({ ...exact, hasOwnProperty: 1 }), { kind: "ok", value: exact });
assert.deepEqual(transition({ capacity: 3, available: 2 }, parsed.value),
    { kind: "applied", state: { capacity: 3, available: 0 } });

const validButRefused = decodeCommand({ kind: "release", quantity: 2 });
assert.equal(validButRefused.kind, "ok");
assert.deepEqual(transition({ capacity: 3, available: 2 }, validButRefused.value),
    { kind: "refused", reason: "beyond-capacity" });
console.log("PASS: command decoding, no coercion and typed boundary composition");
