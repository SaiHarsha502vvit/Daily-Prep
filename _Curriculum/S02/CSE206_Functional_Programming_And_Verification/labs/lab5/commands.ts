import type { Command } from "./booking";

export type Result<T, E> =
    | Readonly<{ kind: "ok"; value: T }>
    | Readonly<{ kind: "error"; error: E }>;

export type DecodeError = "invalid-command" | "invalid-quantity";

export function decodeCommand(input: unknown): Result<Command, DecodeError> {
    throw new Error("Implement decodeCommand");
}
