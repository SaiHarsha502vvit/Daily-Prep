export type Command =
    | { readonly kind: "reserve"; readonly quantity: number }
    | { readonly kind: "release"; readonly quantity: number };

export type State = Readonly<{ capacity: number; available: number }>;

export type Outcome =
    | { readonly kind: "applied"; readonly state: State }
    | { readonly kind: "refused"; readonly reason: "invalid-quantity" | "insufficient" | "beyond-capacity" };

export function transition(state: State, command: Command): Outcome {
    const quantity = command.quantity;
    if (!Number.isSafeInteger(quantity) || quantity <= 0) {
        return { kind: "refused", reason: "invalid-quantity" };
    }
    if (command.kind === "reserve" && quantity > state.available) {
        return { kind: "refused", reason: "insufficient" };
    }
    if (command.kind === "release" && quantity > state.capacity - state.available) {
        return { kind: "refused", reason: "beyond-capacity" };
    }
    const change = command.kind === "reserve" ? -quantity : quantity;
    return { kind: "applied", state: { ...state, available: state.available + change } };
}
