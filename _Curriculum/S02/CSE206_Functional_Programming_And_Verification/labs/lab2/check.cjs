const assert = require("node:assert/strict");
const { evaluate, scaleLiterals } = require("./candidate.js");

const literal = value => Object.freeze({ kind: "literal", value });
const negate = operand => Object.freeze({ kind: "negate", operand });
const add = (left, right) => Object.freeze({ kind: "add", left, right });

const expression = add(literal(3n), negate(add(literal(2n), literal(5n))));
assert.equal(evaluate(expression), -4n);
assert.deepEqual(scaleLiterals(expression, -2n),
    add(literal(-6n), negate(add(literal(-4n), literal(-10n)))));
assert.equal(evaluate(add(literal(9007199254740993n), literal(1n))), 9007199254740994n);

const leaves = [-3n, -1n, 0n, 2n].map(literal);
const cases = [...leaves, ...leaves.map(negate),
    ...leaves.flatMap(left => leaves.map(right => add(left, right)))];
const nested = cases.flatMap(left => cases.map(right => negate(add(left, right))));
const checkScaled = (before, after, factor) => {
    assert.equal(after.kind, before.kind);
    if (before.kind === "literal") {
        assert.equal(after.value, factor * before.value);
    } else if (before.kind === "negate") {
        checkScaled(before.operand, after.operand, factor);
    } else {
        checkScaled(before.left, after.left, factor);
        checkScaled(before.right, after.right, factor);
    }
};
assert.deepEqual(scaleLiterals(literal(9007199254740993n), 3n), literal(27021597764222979n));
for (const expr of [...cases, ...nested]) {
    for (const factor of [-3n, 0n, 1n, 2n]) {
        const scaled = scaleLiterals(expr, factor);
        assert.equal(evaluate(scaled), factor * evaluate(expr));
        checkScaled(expr, scaled, factor);
    }
}
console.log("PASS: exact evaluation and 2,400 structural cases");
