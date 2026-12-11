import type { Command } from "./booking";

export type Result<T, E> =
    | Readonly<{ kind: "ok"; value: T }>
    | Readonly<{ kind: "error"; error: E }>;

export type DecodeError = "invalid-command" | "invalid-quantity";

export function decodeCommand(input: unknown): Result<Command, DecodeError> {
    if (
        typeof input !== "object" || input === null || Array.isArray(input) ||
        !("kind" in input) || !Object.hasOwn(input, "kind") ||
        (input.kind !== "reserve" && input.kind !== "release")
    ) {
        return { kind: "error", error: "invalid-command" };
    }
    if (
        !("quantity" in input) || !Object.hasOwn(input, "quantity") ||
        typeof input.quantity !== "number" ||
        !Number.isSafeInteger(input.quantity) || input.quantity <= 0
    ) {
        return { kind: "error", error: "invalid-quantity" };
    }
    return { kind: "ok", value: { kind: input.kind, quantity: input.quantity } };
}
