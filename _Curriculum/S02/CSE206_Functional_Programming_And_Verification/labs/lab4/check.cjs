const assert = require("node:assert/strict");
const { lowerBound } = require("./candidate.js");

assert.equal(lowerBound(Object.freeze([1, 4, 4, 4, 9]), 4), 1);
assert.equal(lowerBound([], 5), 0);
assert.equal(lowerBound([4], 4), 0);
assert.equal(lowerBound([4], 5), 1);
assert.equal(lowerBound([-5, 0, 4, 9], 3), 2);

function sortedLists(remaining, min) {
    if (remaining === 0) return [[]];
    const result = [];
    for (let next = min; next <= 2; next += 1) {
        for (const tail of sortedLists(remaining - 1, next)) {
            result.push([next, ...tail]);
        }
    }
    return result;
}

let total = 0;
for (let size = 0; size <= 6; size += 1) {
    for (const values of sortedLists(size, -2)) {
        Object.freeze(values);
        for (let key = -3; key <= 3; key += 1) {
            const index = values.findIndex(item => item >= key);
            const expected = index === -1 ? values.length : index;
            assert.equal(lowerBound(values, key), expected);
            total += 1;
        }
    }
}

let reads = 0;
const counted = list => new Proxy(list, {
    get(target, property, receiver) {
        if (typeof property === "string" && /^(0|[1-9][0-9]*)$/.test(property) && ++reads > 24) {
            throw new Error("More than 24 indexed reads");
        }
        return Reflect.get(target, property, receiver);
    },
});
const even = counted(Array.from({ length: 2048 }, (_, index) => index * 2));
for (let key = -1; key <= 4095; key += 1) {
    reads = 0;
    assert.equal(lowerBound(even, key), Math.ceil(Math.max(key, 0) / 2));
}
reads = 0;
assert.equal(lowerBound(counted(Array(2048).fill(7)), 7), 0);
assert.equal(lowerBound([1, 2, 3], 1.5), 1);
assert.equal(lowerBound([1.2, 1.5, 1.8], 1.5), 1);
console.log("PASS: " + total + " exhaustive list/key pairs and logarithmic read budget");
