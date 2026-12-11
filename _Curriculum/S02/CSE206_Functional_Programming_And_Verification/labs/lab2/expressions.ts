export type Expr =
    | Readonly<{ kind: "literal"; value: bigint }>
    | Readonly<{ kind: "negate"; operand: Expr }>
    | Readonly<{ kind: "add"; left: Expr; right: Expr }>;

export function evaluate(expr: Expr): bigint {
    throw new Error("Implement evaluate");
}

export function scaleLiterals(expr: Expr, factor: bigint): Expr {
    throw new Error("Implement scaleLiterals");
}
