import { transition, type State } from "./booking";
import { decodeCommand, type DecodeError } from "./commands";

export type Receipt =
    | { kind: "applied"; available: number }
    | { kind: "invalid"; reason: DecodeError }
    | { kind: "refused"; reason: "invalid-quantity" | "insufficient" | "beyond-capacity" };

export function applyBatch(initial: State, raw: readonly unknown[]): {
    state: State;
    receipts: readonly Receipt[];
} {
    let state = initial;
    const receipts: Receipt[] = [];
    for (const input of raw) {
        const decoded = decodeCommand(input);
        if (decoded.kind === "error") {
            receipts.push({ kind: "invalid", reason: decoded.error });
            continue;
        }
        const outcome = transition(state, decoded.value);
        if (outcome.kind === "applied") {
            state = outcome.state;
            receipts.push({ kind: "applied", available: state.available });
        } else {
            receipts.push({ kind: "refused", reason: outcome.reason });
        }
    }
    return { state, receipts };
}
