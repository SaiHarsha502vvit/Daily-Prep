> [B1-PROG syllabus](../README.md) · [L03](L03_Arrays_Strings_And_References.md) · [Lab 4](../labs/LAB4_Keep_Inventory_Valid.md)

# L04. Put the booking rule inside an object

| | |
| --- | --- |
| **Why this matters** | Morning and evening shows need separate seat counts and the same rules for changing them. |
| **What you can do afterwards** | Trace two class instances, enforce an invariant with private state and methods, and accept a price policy through an interface. |
| **Time and route** | Core 75 minutes, then Lab 4. Start with the state trace before writing the class. |
| **Verified on** | JDK 21.0.7 on Windows 11. The linked lab checks the transitions and prices. |

## Before you start

[L02](L02_Decisions_Loops_And_Methods.md) defines an invariant as a rule that stays true during a computation. [L03](L03_Arrays_Strings_And_References.md) separates a variable from the object to which it refers.

## The big picture

A class defines what every seat inventory stores and how a caller can change it. Each instance has its own capacity and reserved count. The constructor gives the count a valid starting state. Public methods check the proposed operation before changing private state. Pricing is a separate decision. An interface records what the inventory needs from a pricing object without making every show use the same price.

```mermaid
flowchart LR
    A["Reserve or release request"] --> B["Check the object's current count"]
    B --> C["Update or preserve reserved seats"]
    D["PricePolicy implementation"] --> E["Quote returns cents"]
```

**How to read this diagram.** The upper path is a state change. The price policy supplies a number to the lower path, which produces a quote and leaves the seat count alone.

## 1. Store facts and derive the rest

For any show the invariant is `0 <= reserved <= capacity`. Keep `capacity` as a private `final` field and initialise it in the constructor. Keep `reserved` private so callers use `reserve` and `release`. Start at zero reserved seats. Calculate `available` as `capacity - reserved` when asked. A second stored count would also need an update every time a reservation changes.

| Call | Morning capacity | Morning reserved | Morning available | Evening available |
| --- | --- | --- | --- | --- |
| Create morning with four and evening with eight | 4 | 0 | 4 | 8 |
| `morning.reserve(3)` | 4 | 3 | 1 | 8 |
| `morning.reserve(2)` | 4 | 3 | 1 | 8 |
| `morning.release(1)` | 4 | 2 | 2 | 8 |

At construction, reject negative capacity. Before reserving, check that the amount is positive and at most `available()`. Before releasing, check that it is positive and at most the reserved count. Decide before writing. A caller can keep using the object after a refused operation because that operation leaves the object in its previous valid state.

<details><summary>Predict the effect of releasing too many seats</summary>

After the last line the morning show has two reserved seats. Releasing three should return false and preserve two reserved seats. Subtracting first would make the counter negative.

</details>

## 2. Replace one pricing rule

The inventory needs a number of cents per seat. A pricing clerk can supply a member price or a standard price. The method accepts both through the same interface:

```java
public interface PricePolicy {
    int centsPerSeat();
}
```

Here is a complete implementation of the contract. This class can live in `MemberPrice.java` beside `PricePolicy.java`.

```java
public class MemberPrice implements PricePolicy {
    @Override
    public int centsPerSeat() {
        return 300;
    }
}
```

The `quote` method calls `policy.centsPerSeat()`. Java dispatches that call to the actual policy object. The two calls below use the same computation with different policy results.

| Policy | Unit price | Quantity | Quote |
| --- | --- | --- | --- |
| Member | 300 cents | 2 | 600 cents |
| Standard | 500 cents | 2 | 1,000 cents |

Cast the quantity to `long` before multiplication so the calculation can represent a total larger than an `int`.

<details><summary>Predict the object state after a quote</summary>

After the state trace, two seats are available. A quote for two at 300 cents returns 600. Availability stays two. A quote performs a calculation and does not reserve seats.

</details>

## Common misconceptions

- A field declared `static` is shared by all instances of the class. Keep the reserved count on each inventory instance.
- Private fields make direct writes from ordinary callers inaccessible. Each public operation still needs to enforce the object's rule.
- A price policy answers a price question. A seat reservation changes the state of inventory.

## Key terms

- **Instance** is an object created from a class.
- **Constructor** gives a newly created object its starting state.
- **Invariant** is a condition the object preserves across public operations.
- **Interface** defines methods that implementations agree to provide.

## The lesson on one page

Choose one object for each show. Store capacity and reserved count and derive availability. Check bounds before committing an in-memory change. Delegate pricing to the interface and keep the quote free from state changes.

## Self-test

Predict the answers before opening the solution.

1. Why derive availability?
2. How many available seats should a new zero-capacity instance report?
3. What should reserving exactly all available seats do?
4. How does `static int reserved` break the two-show design?
5. Does a quote for three at 300 cents reserve any seats?
6. Why use `long` in the multiplication before the operators run?

<details><summary>Worked answers</summary>

1. It follows from the stored capacity and reserved count. It cannot drift separately.
2. Zero.
3. Return true and leave zero available.
4. Every instance would access one shared count, so an update for one show could affect another.
5. No. It returns 900 cents and leaves the count alone.
6. If multiplication occurred in `int` first, assigning the result to `long` could preserve an already overflowed value.

</details>

**Next:** implement the transitions and the quote method in [Lab 4](../labs/LAB4_Keep_Inventory_Valid.md).

## Reading

- Java Language Specification, [Chapter 8 Classes](https://docs.oracle.com/javase/specs/jls/se21/html/jls-8.html) and [Chapter 9 Interfaces](https://docs.oracle.com/javase/specs/jls/se21/html/jls-9.html).
