**TypeScript Chapter 1/3** | [Index](../00_MASTER_INDEX.md) | [Next → Advanced Types](02_TS_Advanced_Types.md)

# TypeScript Foundations — Why Types Matter

## 0. War Stories — What Happens Without TypeScript Discipline

### Story 1: The `any` migration that shipped a runtime crash to production

A React team migrated from JavaScript to TypeScript. To move fast, the lead engineer ran `allowJs: true` and added `// @ts-ignore` on every error. 6 weeks later: "migration complete, we're on TypeScript."

Six months after that, a production crash: `TypeError: Cannot read properties of undefined (reading 'price')`. The bug: a checkout component was calling `item.price.toFixed(2)`. The API had changed — `price` was sometimes null for free items. The JavaScript code would have had the same bug. But the TypeScript migration should have caught it.

Root cause: the checkout component was typed `item: any`. The `@ts-ignore` that was added during migration to silence a narrowing error had prevented TypeScript from ever checking `item.price`.

The crash cost $0 — it was a display bug. But it happened in front of investors at a product demo.

**What should have been done:**
```typescript
// Instead of: item: any (the ts-ignore escape)
interface CartItem {
  id: string;
  name: string;
  price: number | null; // null = free item
}

// TS now forces you to handle null:
const display = item.price !== null
  ? item.price.toFixed(2)
  : 'Free';
// item.price.toFixed(2) without the null check → TS error before it ships
```

**Lesson:** A TypeScript migration that replaces JS files with TS files but sprinkles `any` and `@ts-ignore` everywhere is not a migration — it's renaming files. The safety only activates when you type things properly.

### Story 2: The missing `strictNullChecks` that made the type system a lie

You want to update the email for a user ID. The example has one user, `u1`. What happens if the caller asks for `u2`?

```typescript
type User = { id: string; email: string };
const storedUser: User = { id: "u1", email: "before@example.test" };

function getUserById(id: string): User {
	return id === storedUser.id ? storedUser : null;
}

const user = getUserById("u2");
user.email = "after@example.test";
```

Save the snippet as `before.ts` in a scratch directory and run `tsc --strictNullChecks false before.ts`, then `node before.js`. The compiler accepts the declared return type. At runtime, the lookup returns `null`. Assigning `user.email` throws `TypeError: Cannot set properties of null (setting 'email')`. The stored user's email stays `before@example.test`.

Run `tsc --strict --noEmit before.ts`. The compiler now reports error `TS2322` at the return statement because the `User` return type does not allow `null`.

The lookup has two valid results. Declare `User | null`, then handle the missing user before updating the email.

```typescript
type User = { id: string; email: string };
const storedUser: User = { id: "u1", email: "before@example.test" };

function getUserById(id: string): User | null {
	return id === storedUser.id ? storedUser : null;
}

function updateEmail(id: string, email: string): boolean {
	const user = getUserById(id);
	if (user === null) return false;

	user.email = email;
	return true;
}

console.log(updateEmail("u2", "after@example.test"), storedUser.email);
console.log(updateEmail("u1", "after@example.test"), storedUser.email);
```

Save this version as `after.ts`. Run `tsc --strict after.ts`, then `node after.js`.

| ID | Lookup result | Return value | Stored email |
| --- | --- | --- | --- |
| `u2` | `null` | `false` | `before@example.test` |
| `u1` | The stored user | `true` | `after@example.test` |

After the `null` branch returns, TypeScript narrows `user` to `User`. The compiler checks the declared types. The `if` statement handles the missing user at runtime. Both examples were checked with TypeScript 5.9.3 and Node.js 22.13.0. [TypeScript `strictNullChecks` documentation](https://www.typescriptlang.org/tsconfig/strictNullChecks.html)

---

## 5W1H — Why This Chapter?

WHAT: TypeScript is JavaScript + STATIC TYPE CHECKING.
It compiles to plain JS. Every valid JS is valid TS.

WHY: JS bugs often come from type mismatches:

- Passing string where number expected
- Accessing property on undefined object
- Calling function with wrong arguments
  TS catches these at COMPILE TIME — before users see them.

WHO: Every professional JS developer. React, Angular, Vue,
Node — all major ecosystems have TS support. Most job
listings now require TypeScript.

WHEN: Immediately after learning JS fundamentals.

WHERE: Everywhere JS runs. TS compiles away — the browser/Node
never sees TypeScript, only the resulting JavaScript.

HOW: Install → write .ts files → compiler (tsc) or bundler
(Vite) transpiles to .js → runs as usual.

---

## 1. Setup & Configuration

```bash
# Install TypeScript
npm install -g typescript    # Global (for tsc command)
npm install -D typescript    # Project dependency

# Initialize tsconfig.json
npx tsc --init

# Compile
npx tsc                      # Compile all .ts files
npx tsc file.ts              # Compile single file
npx tsc --watch              # Watch mode (auto-recompile)
```

### tsconfig.json — Key Options Explained

```json
{
  "compilerOptions": {
    "target": "ES2022", // Which JS version to output
    "module": "ESNext", // Module system (ESM)
    "strict": true, // Enable ALL strict checks (ALWAYS!)
    "esModuleInterop": true, // Better import compatibility
    "skipLibCheck": true, // Skip node_modules type checking
    "forceConsistentCasingInImports": true,
    "outDir": "./dist", // Output directory
    "rootDir": "./src", // Source directory
    "declaration": true, // Generate .d.ts files
    "sourceMap": true, // Generate .map files for debugging
    "noImplicitAny": true, // Error on implicit 'any' type
    "strictNullChecks": true, // null/undefined are separate types
    "noUnusedLocals": true, // Error on unused variables
    "noUnusedParameters": true, // Error on unused function params
    "resolveJsonModule": true, // Allow importing .json files
    "jsx": "react-jsx" // For React projects
  },
  "include": ["src/**/*"],
  "exclude": ["node_modules", "dist"]
}
```

> **`strict: true` is non-negotiable — what it turns on and why each
> matters:**
>
> `strict: true` is a single switch that enables seven flags. Together
> they change what the type checker *rejects*, not what it emits.
> The compiled JS is identical either way; the difference is which
> bugs the compiler refuses to let ship.
>
> | Flag                             | What the checker starts rejecting                                                      |
> |----------------------------------|----------------------------------------------------------------------------------------|
> | `noImplicitAny`                  | Any parameter or variable whose type the checker couldn't infer — forces you to name it. |
> | `strictNullChecks`               | `null` and `undefined` assigned to non-nullable types — the biggest safety win.       |
> | `strictFunctionTypes`            | Callbacks passed where the parameter types don't match contravariantly.                |
> | `strictBindCallApply`            | `f.call`/`.apply`/`.bind` with mismatched argument types (previously typed as `any`).  |
> | `strictPropertyInitialization`   | Class fields declared but never assigned in a constructor.                             |
> | `noImplicitThis`                 | `this` used inside a function whose call-site can't fix the receiver.                  |
> | `alwaysStrict`                   | Parses every file in strict mode and emits `"use strict"` at runtime.                  |
>
> **The failure mode without strict.** The checker still *runs*, but
> most unsafe patterns silently degrade to `any` — you get the
> appearance of type safety with none of the guarantees. That's how a
> team ends up with green CI, no compile errors, and a production
> `Cannot read properties of undefined` at the demo. Turn strict on
> from day one; retrofit is painful.

---

## 2. Basic Types

```typescript
// PRIMITIVES:
let name: string = "Harsha";
let age: number = 24; // All numbers (int, float, NaN, Infinity)
let isActive: boolean = true;
let nothing: null = null;
let notDefined: undefined = undefined;
let id: symbol = Symbol("id");
let big: bigint = 100n;

// ARRAYS:
let numbers: number[] = [1, 2, 3];
let names: Array<string> = ["A", "B"]; // Generic syntax (same thing)
let mixed: (string | number)[] = [1, "hello", 2];

// TUPLE (fixed-length array with specific types per position):
let pair: [string, number] = ["Harsha", 24];
let rgb: [number, number, number] = [255, 128, 0];
// pair[0] is string, pair[1] is number — TS knows!

// ENUM:
enum Direction {
  Up = "UP",
  Down = "DOWN",
  Left = "LEFT",
  Right = "RIGHT",
}
let dir: Direction = Direction.Up;

// const enum (inlined at compile time — more efficient):
const enum HttpStatus {
  OK = 200,
  NotFound = 404,
  ServerError = 500,
}
// REASONING: const enum replaces the reference with the literal value.
// HttpStatus.OK compiles to just 200 (no runtime object).

// ANY — escape hatch (AVOID unless migrating from JS):
let anything: any = "hello";
anything = 42;
anything.foo.bar(); // No error! TS doesn't check `any` at all.

// UNKNOWN — safe alternative to any:
let value: unknown = "hello";
// value.toUpperCase(); // ❌ Error! Must narrow first.
if (typeof value === "string") {
  value.toUpperCase(); // ✅ Now TS knows it's string.
}

// VOID — function returns nothing:
function logMessage(msg: string): void {
  console.log(msg);
}

// NEVER — function never returns (throws or infinite loop):
function throwError(msg: string): never {
  throw new Error(msg);
}
function infiniteLoop(): never {
  while (true) {}
}
```

> **Why "top" and "bottom" are the right words here, not just labels.**
> TypeScript's type checker is fundamentally an **assignability**
> checker — every rule reduces to "can a value of type A go where a
> type B is expected?" `unknown` sits at the top because EVERY other
> type is assignable **to** it (any string, number, or object can be
> stored in an `unknown` variable — that's what makes it a safe
> catch-all), but `unknown` is assignable to almost nothing else
> without narrowing first. `never` sits at the bottom for the exact
> opposite reason: nothing is assignable **to** it (there is no value
> that could ever legally be a `never`), which is precisely why
> reaching a `never`-typed variable in a switch's `default` branch
> proves every real case was already handled — if any case had been
> missed, the leftover type there wouldn't be empty.

```mermaid
graph TD
    unknown["unknown — TOP type<br/>(everything is assignable TO it)"]
    unknown --> string
    unknown --> number
    unknown --> boolean
    unknown --> object["object"]
    object --> Array
    object --> Function
    object --> Literal["{...}"]
    unknown --> null
    unknown --> undefined
    unknown --> void
    unknown -.->|"opts OUT of checking<br/>entirely, not a normal subtype"| any["any — SPECIAL"]
    string --> never["never — BOTTOM type<br/>(nothing is assignable TO it)"]
    number --> never
    boolean --> never
```

**How to read this diagram.** The tree shows TypeScript's assignability hierarchy: `unknown` at the top fans out to `string`, `number`, `boolean`, `object` (which splits into `Array`, `Function` and object literals), `null`, `undefined` and `void`, and the primitives then converge on `never` at the bottom. Read an arrow `A --> B` as "a `B` can be stored in an `A`"; the thing to notice is that `any` hangs off `unknown` by a dotted line because it opts out of checking instead of being a normal subtype.

`any` is drawn with a dashed line on purpose — it isn't really part of the hierarchy at all; assigning to or from `any` skips the assignability check completely, which is exactly why it's dangerous (Section 2's `anything.foo.bar()` compiles with zero complaint) and why `unknown` — a real, checked member of the hierarchy — is the safe substitute.

---

🔬 **Section Challenge — 2. Basic Types**

**Challenge 1 (Reasoning):** You receive API data typed as `any`. A colleague says "it works fine." Why is this dangerous, and what's the safe alternative?

<details><summary>Answer</summary>

`any` silently disables ALL type checking. `data.nonExistent.deep.property` compiles fine but crashes at runtime. The safe alternative is `unknown`: it accepts any value but FORCES you to narrow before use (`if (typeof data === 'string')`, or a custom type guard). `any` is "I don't care about safety." `unknown` is "I don't know yet, but I'll check before I use it."

</details>

## 3. Interfaces & Type Aliases

```typescript
// INTERFACE — Describes object shape:
interface User {
  id: number;
  name: string;
  email: string;
  age?: number; // Optional (number | undefined)
  readonly createdAt: Date; // Cannot be reassigned
}

const user: User = {
  id: 1,
  name: "Harsha",
  email: "h@test.com",
  createdAt: new Date(),
};
// user.createdAt = new Date(); // ❌ Error — readonly!

// TYPE ALIAS — Can describe ANY type (not just objects):
type ID = string | number;
type Callback = (data: string) => void;
type Pair<T> = [T, T];
type Status = "active" | "inactive" | "pending"; // Union literal

const userId: ID = "abc123";
const status: Status = "active";
// const bad: Status = "deleted"; // ❌ Error!

// EXTENDING:
interface Animal {
  name: string;
  sound(): string;
}

interface Dog extends Animal {
  breed: string;
  fetch(): void;
}

// Type intersection (equivalent):
type Cat = Animal & {
  indoor: boolean;
  purr(): void;
};

// See the interface-vs-type table below.
```

**`interface` vs `type` — what each can express and why to pick which:**

| Capability                          | `interface`                          | `type`                                 |
|-------------------------------------|--------------------------------------|----------------------------------------|
| Describe an object shape            | Yes                                  | Yes                                    |
| Extend an existing shape            | `extends`                            | `&` (intersection)                     |
| Declaration merging across files    | **Yes** — same name auto-merges     | No — duplicate identifier             |
| Alias a primitive (`type Id = string`) | No                                | Yes                                    |
| Union of types (`A \| B`)           | No                                   | Yes                                    |
| Tuple / fixed-length array types    | No                                   | Yes                                    |
| Mapped types (`{ [K in keyof T]: ... }`) | No                              | Yes                                    |

**Rule of thumb.** Reach for `interface` when a type describes an
object or class shape you might extend later — especially public API
types that library consumers may want to augment (declaration
merging is what lets them). Reach for `type` for anything the
`interface` grammar can't express: unions, primitives, tuples, and
mapped/conditional types. Being consistent inside a codebase
matters more than being clever.

### Declaration Merging (Interface Superpower)

```typescript
// Interfaces with the same name MERGE automatically:
interface Window {
  myCustomProp: string;
}
// Now window.myCustomProp is typed!

// This is how TS extends built-in types:
interface Array<T> {
  customMethod(): T[];
}
// Now all arrays have customMethod in the type system.

// REASONING: Declaration merging is how third-party libraries
// extend global types. TypeScript uses it extensively internally.
// Types CANNOT merge — that's a key difference.
```

> **Why `interface` can merge and `type` structurally cannot — this
> is a consequence of what each declaration actually IS to the
> compiler, not an arbitrary rule.** An `interface Foo {...}`
> declaration doesn't create a type by itself — it **contributes** a
> set of members to whatever type is bound to the name `Foo` in that
> scope. When the checker sees a second `interface Foo {...}`, it
> doesn't see a conflict; it sees a second contribution, and combines
> both member sets into one shape before anyone uses `Foo`. A `type
> Foo = {...}` is different in kind: it's a single, one-time binding
> from the name `Foo` to one specific type, evaluated once. A second
> `type Foo = {...}` isn't "another contribution" — there's no
> mechanism for a type alias to contribute anything — it's an attempt
> to bind the same name a second time, which the checker correctly
> reports as a duplicate identifier, the same error you'd get
> re-declaring any other binding twice in one scope.

---

🔬 **Section Challenge — 3. Interfaces & Type Aliases**

**Challenge 1 (Reasoning):** You define `interface User { name: string }` in two separate files. What happens? Now try `type User = { name: string }` in two files. What's different?

<details><summary>Answer</summary>

Interfaces with the same name in the same scope MERGE automatically (declaration merging). The second `interface User` adds fields to the first. Types CANNOT merge — you get a "Duplicate identifier" error. This is why libraries use interfaces for extensibility (e.g., extending `Window` to add custom global properties). Use interfaces when you want consumers to extend your types.

</details>

## 4. Functions in TypeScript

```typescript
// TYPED FUNCTION DECLARATION:
function add(a: number, b: number): number {
  return a + b;
}

// ARROW FUNCTION:
const multiply = (a: number, b: number): number => a * b;

// FUNCTION TYPE:
type MathFn = (a: number, b: number) => number;
const divide: MathFn = (a, b) => a / b; // Types inferred from MathFn

// OPTIONAL & DEFAULT PARAMETERS:
function greet(name: string, greeting: string = "Hello"): string {
  return `${greeting}, ${name}!`;
}

// REST PARAMETERS:
function sum(...numbers: number[]): number {
  return numbers.reduce((a, b) => a + b, 0);
}

// OVERLOADS (different return types based on input):
function parse(input: string): number;
function parse(input: number): string;
function parse(input: string | number): number | string {
  if (typeof input === "string") return parseInt(input);
  return input.toString();
}
parse("42"); // TypeScript knows: returns number
parse(42); // TypeScript knows: returns string

// GENERIC FUNCTIONS:
function first<T>(arr: T[]): T | undefined {
  return arr[0];
}
first([1, 2, 3]); // T is inferred as number → returns number
first(["a", "b"]); // T is inferred as string → returns string

// GENERIC WITH CONSTRAINT:
function getLength<T extends { length: number }>(item: T): number {
  return item.length;
}
getLength("hello"); // ✅ string has .length
getLength([1, 2, 3]); // ✅ array has .length
// getLength(42);        // ❌ number doesn't have .length
```

---

🔬 **Section Challenge — 4. Functions in TypeScript**

**Challenge 1 (Reasoning):** What is the difference between `function f(x: string | number)` and function overloads `function f(x: string): string; function f(x: number): number;`?

<details><summary>Answer</summary>

Union parameter: caller gets back `string | number` regardless of input — must narrow the return value. Overloads: TypeScript tracks which input maps to which output. `f("hello")` returns `string`, `f(42)` returns `number` — no narrowing needed by the caller. Use overloads when return type depends on input type. The implementation signature must be compatible with ALL overload signatures.

</details>

## 5. Union & Intersection Types

```typescript
// UNION: "this OR that"
type StringOrNumber = string | number;
let value: StringOrNumber = "hello";
value = 42; // Also valid

// NARROWING (making TS know which type):
function format(value: string | number): string {
  if (typeof value === "string") {
    return value.toUpperCase(); // TS knows it's string here
  }
  return value.toFixed(2); // TS knows it's number here
}

// DISCRIMINATED UNION (the MOST IMPORTANT pattern):
type Shape =
  | { kind: "circle"; radius: number }
  | { kind: "rectangle"; width: number; height: number }
  | { kind: "triangle"; base: number; height: number };

function area(shape: Shape): number {
  switch (shape.kind) {
    case "circle":
      return Math.PI * shape.radius ** 2;
    case "rectangle":
      return shape.width * shape.height; // TS knows width exists
    case "triangle":
      return 0.5 * shape.base * shape.height;
    default:
      const _exhaustive: never = shape; // Ensures all cases handled!
      return _exhaustive;
  }
}

// REASONING: The `kind` field is the DISCRIMINANT.
// TS uses it to narrow the type in each case branch.
// This pattern is used EVERYWHERE: Redux actions, API responses,
// state machines, event handling. Master it.

// INTERSECTION: "this AND that"
type HasName = { name: string };
type HasAge = { age: number };
type Person = HasName & HasAge; // Must have BOTH name AND age

const p: Person = { name: "Harsha", age: 24 };
```

---

🔬 **Section Challenge — 5. Union & Intersection Types**

**Challenge 1 (Reasoning):** What is `string & number`? What is `string | never`? Why?

<details><summary>Answer</summary>

`string & number` = `never`. No value can be both a string AND a number simultaneously — the intersection is empty. `string | never` = `string`. `never` is the empty set — union with empty set changes nothing. This is why `never` appears in exhaustive switch defaults: if you reach the default case, the type has been narrowed to `never` (impossible), proving all cases were handled.

</details>

## 6. Type Narrowing — Making TS Smarter

> **The mechanism narrowing runs on: TypeScript tracks a type per
> VARIABLE-AT-A-PROGRAM-POINT, not one fixed type per variable for
> its whole lifetime.** Declaring `x: string | number` doesn't mean
> "x is permanently the union" — it means "at this point, all the
> checker knows is that x is one of these." When code branches on a
> runtime check (`typeof x === "string"`), the checker walks each
> branch of that `if` separately and asks the same question every
> guard below answers differently: "given that this specific
> condition is true, which members of the union could actually
> satisfy it?" Inside the `string` branch, only `string` satisfies
> `typeof x === "string"`, so the checker narrows `x`'s tracked type
> to just `string` for the rest of that branch — a NEW, more specific
> fact that only holds inside that one block, not a change to `x`'s
> declared type. This is why narrowing is called **control-flow
> analysis**: the same variable can hold a different tracked type in
> different branches of the same function, purely because the
> checker is following the control flow, not just the declaration.

```typescript
// TS narrows types using these guards:

// 1. typeof
function double(x: string | number) {
  if (typeof x === "string") return x.repeat(2);
  return x * 2;
}

// 2. instanceof
function formatDate(d: string | Date) {
  if (d instanceof Date) return d.toISOString();
  return new Date(d).toISOString();
}

// 3. 'in' operator
type Fish = { swim: () => void };
type Bird = { fly: () => void };
function move(animal: Fish | Bird) {
  if ("swim" in animal) animal.swim();
  else animal.fly();
}

// 4. Truthiness
function print(value: string | null | undefined) {
  if (value) {
    console.log(value.toUpperCase()); // TS knows: not null/undefined
  }
}

// 5. Custom type guard (TYPE PREDICATE):
function isString(value: unknown): value is string {
  return typeof value === "string";
}
// After isString(x) returns true, TS narrows x to string.

function isUser(obj: unknown): obj is User {
  return (
    typeof obj === "object" && obj !== null && "name" in obj && "email" in obj
  );
}

const data: unknown = await fetch("/api").then((r) => r.json());
if (isUser(data)) {
  console.log(data.name); // TS knows data is User!
}

// 6. Assertion function (ASSERT type):
function assertIsString(value: unknown): asserts value is string {
  if (typeof value !== "string") {
    throw new Error(`Expected string, got ${typeof value}`);
  }
}
let input: unknown = "hello";
assertIsString(input);
input.toUpperCase(); // TS narrows after assertion
```

---

🔬 **Section Challenge — 6. Type Narrowing — Making TS Smarter**

**Challenge 1 (Reasoning):** Your custom type guard `function isUser(x: unknown): x is User` returns `true` even for non-User objects. What happens?

<details><summary>Answer</summary>

TypeScript TRUSTS your type guard at compile time — it cannot verify the runtime logic. If your predicate lies (`return true` always), TS narrows the type to `User` but the actual value may lack `.name` or `.email`. You get runtime crashes that TS promised wouldn't happen. Type guards are an escape hatch — they shift the burden of correctness from the compiler to YOU. Always validate thoroughly inside the guard.

</details>

## 7. Literal Types & const Assertions

```typescript
// LITERAL TYPES: Exact values as types
let direction: "up" | "down" | "left" | "right" = "up";
let httpStatus: 200 | 404 | 500 = 200;
let truthy: true = true;

// AS CONST (makes everything readonly and literal):
const config = {
  api: "https://api.example.com",
  timeout: 5000,
  retries: 3,
} as const;
// Type is: { readonly api: "https://api.example.com"; readonly timeout: 5000; readonly retries: 3 }
// WITHOUT as const, it would be: { api: string; timeout: number; retries: number }

// USE CASE: Action types (Redux pattern)
const ACTIONS = {
  ADD: "ADD",
  REMOVE: "REMOVE",
  UPDATE: "UPDATE",
} as const;
type ActionType = (typeof ACTIONS)[keyof typeof ACTIONS]; // "ADD" | "REMOVE" | "UPDATE"

// Array as const:
const colors = ["red", "green", "blue"] as const;
type Color = (typeof colors)[number]; // "red" | "green" | "blue"
```

---

🔬 **Section Challenge — 7. Literal Types & const Assertions**

**Challenge 1 (Reasoning):** `const config = { url: "/api", method: "GET" }` — you pass `config.method` to a function expecting `"GET" | "POST"`. TypeScript errors. Why?

<details><summary>Answer</summary>

Without `as const`, TypeScript widens `"GET"` to `string` (because `config.method` could be reassigned to `"POST"` later — it's a `let`-like property). Fix 1: `as const` on the whole object. Fix 2: `method: "GET" as const` on just that property. Fix 3: `satisfies` to validate shape while preserving literal types. The root cause: TS assumes mutability by default for object properties.

</details>

## 8. Type Assertions & Non-Null Assertion

```typescript
// TYPE ASSERTION: "I know better than TS" (use sparingly!)
const input = document.getElementById("email") as HTMLInputElement;
input.value = "hello@test.com"; // TS knows it's an input now

// Alternative syntax (not in JSX/TSX files):
const input2 = <HTMLInputElement>document.getElementById("email");

// NON-NULL ASSERTION (!): "I promise this isn't null"
const element = document.getElementById("app")!;
// element is HTMLElement (not HTMLElement | null)
// ⚠ If it IS null, you get a runtime error. Use sparingly.

// BETTER PATTERN: Null check
const element2 = document.getElementById("app");
if (!element2) throw new Error("App element not found");
// After this, TS knows element2 is HTMLElement (narrowing)
element2.innerHTML = "Hello";

// SATISFIES operator (TS 4.9) — validate type WITHOUT widening:
const palette = {
  red: [255, 0, 0],
  green: "#00FF00",
  blue: [0, 0, 255],
} satisfies Record<string, string | number[]>;
// palette.red is still number[] (not string | number[])
// BUT TS validates it matches the Record type
```

---

🔬 **Section Challenge — 8. Type Assertions & Non-Null Assertion**

**Challenge 1 (Reasoning):** When would you use a double assertion `(value as unknown as TargetType)`? Why can't you do it in one step?

<details><summary>Answer</summary>

TypeScript prevents "impossible" assertions — you can't assert `string` as `number` directly because they have no overlap. The double assertion goes through `unknown` (which overlaps with everything): `string → unknown → number`. This is a code smell — it means you're fighting the type system. Legitimate uses: migrating JS to TS, working around incorrect library types, test mocks. Always add a comment explaining why.

</details>

## 9. TypeScript vs JavaScript — When Each is Better

**When TypeScript pays off vs when plain JavaScript is fine:**

| Use TypeScript when...                    | Use plain JavaScript when...          |
|-------------------------------------------|---------------------------------------|
| Team project with 2+ contributors         | One-off script or throwaway prototype |
| Codebase > ~1000 LOC                      | A dozen lines of automation           |
| API contracts across modules matter       | You're teaching / learning JS itself  |
| You refactor often                        | Config files (`vite.config.js`, etc.) |
| Code is long-lived                        | Tiny utility scripts                  |
| Complex state (Redux, forms, wizards)     | Browser-console debugging one-liners  |
| You're publishing a library                | —                                    |

**The mechanism, so you don't overrate TS.** TypeScript has *zero
runtime cost*. `tsc` type-checks your source, then erases every type
annotation and emits plain JavaScript — the same JS a hand-written
equivalent would produce. There is no runtime type check at all. So
TS buys you *pre-run* protection: bugs the checker catches before
your code ever executes. It buys you nothing against runtime data
(malformed API responses, external inputs) unless you also validate
at the boundary — that's what libraries like Zod / Yup do. Everywhere
inside your codebase where the compiler enforces the shapes, the
guarantee is total; everywhere data enters from outside, it isn't.
Draw the boundary and validate it, or accept that `any` will find you.

---

🔬 **Section Challenge — 9. TypeScript vs JavaScript — When Each is Better**

**Challenge 1 (Reasoning):** You join a team with a 50,000-line JavaScript codebase. They want to migrate to TypeScript. What's the strategy?

<details><summary>Answer</summary>

Incremental migration: (1) Add `tsconfig.json` with `allowJs: true, checkJs: false` — all JS files keep working. (2) Rename files `.js → .ts` one at a time, starting with leaf modules (no dependents). (3) Start with `strict: false`, fix errors, then enable strict flags one by one. (4) Add `.d.ts` declaration files for untyped third-party code. (5) Use `@ts-expect-error` for known issues you'll fix later. Never do a "big bang" rewrite — it always fails.

</details>

## Interview Quick-Fire

```
Q: What is TypeScript?
→ A statically-typed superset of JavaScript. It adds optional types
  that are checked at compile time. Compiles to plain JavaScript.

Q: Interface vs Type — when to use which?
→ Interface for object shapes (can extend, merge). Type for unions,
  intersections, primitives, tuples, mapped types.

Q: What is `unknown` vs `any`?
→ Both accept any value. `any` skips ALL type checking (unsafe).
  `unknown` requires narrowing before use (safe). Prefer unknown.

Q: What is a discriminated union?
→ A union type where each variant has a common literal property
  (discriminant) that TS uses to narrow the type in branches.

Q: What is `never` used for?
→ Functions that never return (throw/infinite loop). Exhaustive
  checks in switch statements. Nothing is assignable to never.

Q: How does TS narrowing work?
→ TS uses control flow analysis (typeof, instanceof, in, truthiness,
  custom type guards) to determine more specific types in branches.

Q: What is `as const`?
→ Makes values readonly and narrows types to literal types.
  { x: "hello" } as const → { readonly x: "hello" } instead of { x: string }.
```

---

[Index](../00_MASTER_INDEX.md) | [Next → Advanced Types](02_TS_Advanced_Types.md)


---

## Reality Check

**"TypeScript adds runtime type safety"** → Types are ERASED at compilation — zero runtime checking exists: an API returning the wrong shape flows through your perfectly-typed code and explodes three files later, because the annotation was a compile-time claim, not a guard. The boundary discipline this forces: validate at every trust edge (API responses, JSON.parse, localStorage, user input) with runtime validators (zod/valibot) that DERIVE the static type from the schema — one source of truth, checked once at the border, trusted inside. Typed code with unvalidated borders is confidence theater.

**"any is for when you don't know the type yet"** → any is CONTAGIOUS DISABLEMENT: it silences checking on everything it touches and spreads through every operation downstream — one any parameter and the function body is effectively JavaScript. The actual I-don't-know type is unknown: it accepts anything but forces narrowing before use, converting "trust me" into "prove it." The grep-able health metric is real: any-count trends measure how much of the codebase has opted out. noImplicitAny plus treating explicit any as a review flag is the floor, not zealotry.

**"Structural typing is duck typing with extra steps"** → Structural COMPATIBILITY is checked statically and completely — but its corners are the daily surprises: any object with the right shape passes (no branding — two semantically different IDs interchangeable unless you brand them), EXCESS property checking fires only on object LITERALS assigned directly (the same object via a variable passes — why inline props get flagged and extracted ones do not), and empty interfaces match everything. Nominal-typing habits from Java produce both false confidence (assuming names matter) and confusion (why did this literal error when the variable version didn't).

**"Type inference means annotations are optional style"** → Inference has a DIRECTION and annotations are its control points: parameters cannot be inferred (they are the input contract — annotate always), return types are inferred but annotating them converts silent contract drift into local errors (a refactor changing your return shape errors AT the function, not at forty call sites), and let widens literals ("GET" becomes string) where const and as const preserve them. The senior pattern is deliberate: annotate boundaries (exports, parameters, returns of public functions), infer internals — inference as implementation detail, annotation as contract.

**"strict mode is for greenfield projects"** → strict is a BUNDLE whose members pay differently, and knowing them beats all-or-nothing: strictNullChecks is the one that eliminates a whole production bug class (null is billion-dollar-mistake tracked in the types — without it, null is assignable to everything and the checker is lying to you), noImplicitAny stops silent unsoundness spread, strictFunctionTypes fixes variance holes. Migration is per-flag, per-directory viable — and the teams that "can't afford strict" are paying for it in the incident channel instead: every strictNullChecks error was a potential runtime TypeError the compiler had been forbidden to mention.
