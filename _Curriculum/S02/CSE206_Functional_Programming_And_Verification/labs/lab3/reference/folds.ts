export function foldLeft<Item, State>(
    items: readonly Item[],
    initial: State,
    step: (state: State, item: Item) => State,
): State {
    let state = initial;
    for (const item of items) {
        state = step(state, item);
    }
    return state;
}

export function mapWithFold<Input, Output>(
    items: readonly Input[],
    convert: (item: Input) => Output,
): readonly Output[] {
    return foldLeft<Input, Output[]>(items, [], (result, item) => {
        result.push(convert(item));
        return result;
    });
}
