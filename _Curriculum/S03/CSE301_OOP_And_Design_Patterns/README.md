# CSE301 — OOP & Design Patterns

## Start here

CSE301 is the [object-oriented design elective](../../PROGRAMME.md#b5b6--third-year). The schedule uses the existing OOP module as its reading route. The assessments below are ready to run. The course stays in rebuild while the remaining linked explanations and examples are reviewed. Start with the [first worked exercise](#week-1--encapsulation-inheritance-polymorphism), then use the [OOP principles chapter](../../../06_OOP_Design/01_OOPS_Principles.md) and the [existing problem sets](../../../06_OOP_Design/06b_PROBLEM_SETS.md).

Allow about 130 hours over 16 weeks, including the labs, written work, and capstone. Use JDK 21 for the graded code.

### Outcomes

- State and test a type's preconditions and postconditions.
- Select a design pattern from the change it needs to support and explain its cost.
- Keep order and booking state consistent across valid, rejected, and concurrent operations.
- Defend a design using a hand trace, executable checks, and a review of its storage boundary.

## Prerequisites

- [B1-PROG](../../S01/CSE102_Programming_Fundamentals/README.md) for Java and tests.
- [B2-ADS](../../S02/CSE201_Data_Structures/README.md) for reasoning about collection operations and their cost.
- [B2-SE](../../S02/CSE205_Software_Engineering/README.md) for refactoring and review.
- [B3-DB](../CSE302_Databases_And_SQL/README.md) for the capstone's shared-storage justification.

---

## Weekly plan

The readings below are the existing teaching pages. Start each unit by predicting an example, then work through the reading and verify your answer in the associated assessment. Code blocks labelled as sketches illustrate a design. Use the lab or named demo command for executable practice.

| Weeks | Hours | Read | Work |
| --- | ---: | --- | --- |
| 1–2 | 16 | [OOP from first principles](../../../06_OOP_Design/01_OOPS_Principles/02_oop_from_first_principles.md) and [composition and inheritance](../../../06_OOP_Design/01_OOPS_Principles/03_composition_vs_inheritance.md) | State the contract for each interface in the [worked substitution example](#week-1--encapsulation-inheritance-polymorphism). Verify what Java accepts. |
| 3–4 | 16 | [SOLID principles](../../../06_OOP_Design/01_OOPS_Principles/04_solid_principles.md), [Strategy](../../../06_OOP_Design/08_Design_Patterns_Java/03_behavioral_patterns.md#8-strategy--swap-algorithms-at-runtime), and [OOP-PS1](../../../06_OOP_Design/06b_PROBLEM_SETS.md#problem-set-oop-ps1--solid-principles) | Complete Lab 1. Add a strategy and show whether the caller contract changes. |
| 5 | 8 | [Creational patterns](../../../06_OOP_Design/02_Design_Patterns/02_creational_patterns.md) and [remaining GoF patterns](../../../06_OOP_Design/12_Remaining_GoF_Patterns.md) for Prototype and Abstract Factory | Compare a constructor, a factory, and a builder for one required field and two optional fields. State what each caller must supply. |
| 6 | 8 | [Structural patterns in Java](../../../06_OOP_Design/08_Design_Patterns_Java/02_structural_patterns.md) and the [DDD Order walkthrough](../../../06_OOP_Design/09_Domain_Driven_Design_Essentials.md#4-walkthrough) | Complete Lab 2 and Sheet 1. Separate a format conversion from the rule that rejects a state change. |
| 7–8 | 16 | [Behavioral patterns in Java](../../../06_OOP_Design/08_Design_Patterns_Java/03_behavioral_patterns.md) and [OOP-PS2](../../../06_OOP_Design/06b_PROBLEM_SETS.md#problem-set-oop-ps2--design-patterns-gof) | Complete Lab 3 and Sheet 2. Trace a failed observer and a repeated operation. |
| 9–12 | 30 | [Parking lot, movie booking, expense sharing, and elevator cases](../../../06_OOP_Design/07_LLD_Solved_Problems/01_the_lld_interview_framework.md) and the [LRU case](../../../02_Data_Structures/01c_LinkedList/04_proof_corner_three_derivations_from_first.md#problem-1-lru-cache--o1-get-and-put) | For each case, draw state ownership and trace an operation. Start the parking capstone in Week 9 and revisit the concurrency boundary after studying booking. |
| 13–15 | 24 | [Request flow and replication](../../../06_OOP_Design/03_System_Design/05_practice_exercises.md) and [database integrity](../CSE302_Databases_And_SQL/lectures/L06_Integrity_Views_Triggers_And_Application_Access.md) | Trace a second application process through the same reservation policy. Explain where a shared constraint preserves the invariant and where a delayed read can disagree with the writer. |
| 16 | 12 | [Parking-lot capstone](project/PROJECT_Refactor_A_Parking_Lot.md) and [90-minute final](exam/EXAM.md) | Finish the implementation and evidence, then take the exam. |

## Week 1 — Encapsulation, Inheritance, Polymorphism

**Section Challenge (Liskov Substitution failure):**

> A `Bird` class has a `fly()` method. You add `Penguin extends Bird`. Penguins can't fly, so you throw `UnsupportedOperationException`. A caller uses `fly()` to move each bird to an enclosure. It crashes when it reaches a Penguin. What does this reveal about the design, and what is the actual fix?

<details>
<summary>Answer</summary>

The base type promises that a caller can request flight on any `Bird`. The subtype violates that promise when it throws for a supported call. Feeding uses a different capability. Give the feeding operation the `Bird` interface and give the flight operation the narrower `Flyable` interface.

Run this as `java SubstitutionDemo.java` with JDK 21. The feeding calls use both objects through the same interface. The flight call accepts the eagle through a separate interface.

```java
import java.util.List;

class SubstitutionDemo {
    interface Bird { String eat(); }
    interface Flyable { String fly(); }

    record Eagle() implements Bird, Flyable {
        public String eat() { return "eagle fed"; }
        public String fly() { return "eagle in flight"; }
    }

    record Penguin() implements Bird {
        public String eat() { return "penguin fed"; }
    }

    static void feed(List<Bird> birds) {
        for (Bird bird : birds) {
            System.out.println(bird.eat());
        }
    }

    static void moveByFlight(Flyable bird) {
        System.out.println(bird.fly());
    }

    public static void main(String[] args) {
        var eagle = new Eagle();
        var penguin = new Penguin();
        feed(List.of(eagle, penguin));
        moveByFlight(eagle);
    }
}
```

Expected output is `eagle fed`, `penguin fed`, and `eagle in flight`, on separate lines. Substitute `penguin` in the last call and predict what the compiler will report. Feeding still accepts the penguin because it provides the contract that method needs.

</details>

---

## Assessed practice

| Work | Weight | When to use it |
| --- | ---: | --- |
| [Lab 1. Route strategies](labs/LAB1_Register_And_Route_Strategies.md) | 10% | After the SOLID and Strategy readings. |
| [Lab 2. Adapt quotes and protect orders](labs/LAB2_Adapt_Quotes_And_Protect_Orders.md) | 10% | After Adapter and Decorator. |
| [Lab 3. Publish a placed order](labs/LAB3_Publish_A_Placed_Order.md) | 10% | After Observer. |
| [Two worked sheets](exercises/WORKED_SHEETS.md) | 15% | Sheet 1 after Lab 2. Sheet 2 after Lab 3. |
| [Parking-lot capstone](project/PROJECT_Refactor_A_Parking_Lot.md) | 30% | After the low-level design cases. |
| [Final exam](exam/EXAM.md) | 25% | After the capstone. |

Use the [existing problem sets](../../../06_OOP_Design/06b_PROBLEM_SETS.md) for more SOLID, pattern-selection, and low-level design practice.

## Verification

The three lab references, parking-lot reference, and named Substitution, Adapter, GoF, and DDD examples ran on JDK 21. The capstone checker exercises 40 races for the last spot, rejects reused ticket IDs, and checks cancellations using all retired IDs in a 50-session trace. The routing lab checks case-sensitive gateway lookup.

The Spring scope and PostgreSQL replication explanations were checked against their official documentation. Those checks used the published contracts. They did not run a Spring or replicated database fixture. The additional examples in the linked reading pages still need a line-by-line review.
