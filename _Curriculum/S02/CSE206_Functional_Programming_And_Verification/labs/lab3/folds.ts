export function foldLeft<Item, State>(
    items: readonly Item[],
    initial: State,
    step: (state: State, item: Item) => State,
): State {
    throw new Error("Implement foldLeft");
}

export function mapWithFold<Input, Output>(
    items: readonly Input[],
    convert: (item: Input) => Output,
): readonly Output[] {
    throw new Error("Implement mapWithFold");
}
