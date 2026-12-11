> [B1-PROG syllabus](../README.md) · [L04](../lectures/L04_Classes_Invariants_And_Interfaces.md)

# Lab 4. Keep two seat inventories valid

Use JDK 21.0.7 or another JDK 21 build. Allow 2 hours. Work in `labs/lab4/` with [SeatInventory.java](lab4/SeatInventory.java), the provided [PricePolicy](lab4/PricePolicy.java), and [Lab4Checks](lab4/Lab4Checks.java).

The constructor accepts nonnegative capacity and otherwise throws `IllegalArgumentException`. `reserve` and `release` return true only for a positive change that fits the current count. They must preserve a valid count after a refusal. `quote` takes a nonnegative quantity and a policy with a nonnegative unit price. It returns the total in cents as a `long` and leaves availability unchanged.

1. Predict the result for capacity three after `reserve(2)`, `release(3)`, and `reserve(1)`. Trace the return value and remaining count.
2. Create `build` if needed. Compile and run the grader. The starter returns `RESULT: SOME FAILED`.
3. Add private fields and implement the constructor and `available`. Add the reserve and release transitions one at a time. Then implement the quote. Re-run after each change.
4. Submit the passing result and an additional case that would fail if two inventories shared one reserved count.

```bash
javac -d build PricePolicy.java SeatInventory.java Lab4Checks.java
java -cp build Lab4Checks
```

The successful run ends in `RESULT: ALL PASS`. For the prediction, the calls return true, false, true and leave one, one, zero available. For the independent case, create two separate objects with capacity four. Reserve two on one and assert that the other still has four. Explain how shared state would produce an incorrect count on the second object.

<details><summary>Reference implementation</summary>

```java
public class SeatInventory {
    private final int capacity;
    private int reserved;

    public SeatInventory(int capacity) {
        if (capacity < 0) {
            throw new IllegalArgumentException("capacity must be nonnegative");
        }
        this.capacity = capacity;
    }

    public int available() {
        return capacity - reserved;
    }

    public boolean reserve(int quantity) {
        if (quantity <= 0 || quantity > available()) {
            return false;
        }
        reserved += quantity;
        return true;
    }

    public boolean release(int quantity) {
        if (quantity <= 0 || quantity > reserved) {
            return false;
        }
        reserved -= quantity;
        return true;
    }

    public long quote(int quantity, PricePolicy policy) {
        return (long) quantity * policy.centsPerSeat();
    }
}
```

</details>

The grader covers independent instances, invalid changes, exact fit, and a quoted total beyond the range of an `int`.
