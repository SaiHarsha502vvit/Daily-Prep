import { foldLeft, mapWithFold } from "./candidate";

function check(actual: unknown, expected: unknown): void {
    if (JSON.stringify(actual) !== JSON.stringify(expected)) {
        throw new Error("Unexpected result: " + JSON.stringify(actual));
    }
}

function checkTypeConstraints(): void {
    // @ts-expect-error The step must return the same accumulator type.
    foldLeft([1, 2], 0, (accumulator, item) => String(accumulator + item));

    const result = mapWithFold([1, 2], item => String(item));
    // @ts-expect-error The preserved output type here is string.
    const numberResult: readonly number[] = result;
}

check(foldLeft(Object.freeze([3, 1, 2]), 10, (state, item) => state - item), 4);
check(foldLeft([], { value: 12 }, () => { throw new Error("Empty fold called step"); }), { value: 12 });
const order: number[] = [];
const list = Object.freeze([2, 5, 7]);
const mapped: readonly string[] = mapWithFold(list, item => {
    order.push(item);
    return "item-" + item;
});
check(mapped, ["item-2", "item-5", "item-7"]);
check(order, list);
check(mapWithFold(["10", "10", "10"], parseInt), [10, 10, 10]);
check(mapWithFold([], () => { throw new Error("Empty map called convert"); }), []);

const initial = { names: [] as string[], count: 0 };
check(foldLeft(["Anna", "Lee"], initial, (state, item) => ({
    names: [...state.names, item],
    count: state.count + 1,
})), { names: ["Anna", "Lee"], count: 2 });

const format = (item: number) => "id-" + item;
const join = (state: string, item: string) => state + "[" + item + "]";
const left = foldLeft(mapWithFold(list, format), "", join);
const right = foldLeft(list, "", (state, item) => join(state, format(item)));
check(left, "[id-2][id-5][id-7]");
check(right, left);
console.log("PASS: fold order, polymorphic state, map law and compiler constraints");
