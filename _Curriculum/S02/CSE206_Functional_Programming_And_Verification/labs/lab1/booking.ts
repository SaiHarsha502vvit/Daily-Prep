export type Command =
    | { readonly kind: "reserve"; readonly quantity: number }
    | { readonly kind: "release"; readonly quantity: number };

export type State = Readonly<{ capacity: number; available: number }>;

export type Outcome =
    | { readonly kind: "applied"; readonly state: State }
    | { readonly kind: "refused"; readonly reason: "invalid-quantity" | "insufficient" | "beyond-capacity" };

export function transition(state: State, command: Command): Outcome {
    throw new Error("Implement the transition");
}
