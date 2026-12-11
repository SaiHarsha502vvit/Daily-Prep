import type { State } from "./booking";
import type { DecodeError } from "./commands";

export type Receipt =
    | { kind: "applied"; available: number }
    | { kind: "invalid"; reason: DecodeError }
    | { kind: "refused"; reason: "invalid-quantity" | "insufficient" | "beyond-capacity" };

export function applyBatch(initial: State, raw: readonly unknown[]): {
    state: State;
    receipts: readonly Receipt[];
} {
    throw new Error("Implement applyBatch");
}
