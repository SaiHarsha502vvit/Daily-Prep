export type Expr =
    | Readonly<{ kind: "literal"; value: bigint }>
    | Readonly<{ kind: "negate"; operand: Expr }>
    | Readonly<{ kind: "add"; left: Expr; right: Expr }>;

export function evaluate(expr: Expr): bigint {
    switch (expr.kind) {
        case "literal": return expr.value;
        case "negate": return -evaluate(expr.operand);
        case "add": return evaluate(expr.left) + evaluate(expr.right);
    }
}

export function scaleLiterals(expr: Expr, factor: bigint): Expr {
    switch (expr.kind) {
        case "literal": return { kind: "literal", value: factor * expr.value };
        case "negate": return { kind: "negate", operand: scaleLiterals(expr.operand, factor) };
        case "add":
            return {
                kind: "add",
                left: scaleLiterals(expr.left, factor),
                right: scaleLiterals(expr.right, factor),
            };
    }
}
