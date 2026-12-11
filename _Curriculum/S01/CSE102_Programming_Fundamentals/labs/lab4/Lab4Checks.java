public class Lab4Checks {
    private static int failures;

    public static void main(String[] args) {
        SeatInventory morning = new SeatInventory(4);
        SeatInventory evening = new SeatInventory(8);
        check("initial availability", morning.available() == 4 && evening.available() == 8);
        check("reserve reduces availability", morning.reserve(3) && morning.available() == 1);
        check("separate instances", evening.available() == 8);
        check("oversize reservation is unchanged", !morning.reserve(2) && morning.available() == 1);
        check("exact fit", morning.reserve(1) && morning.available() == 0);
        check("partial release", morning.release(2) && morning.available() == 2);
        check("release too many is unchanged", !morning.release(3) && morning.available() == 2);
        check("zero and negative quantities fail", !morning.reserve(0) && !morning.release(-1));
        check("different policies", morning.quote(2, () -> 500) == 1000 && morning.quote(2, () -> 300) == 600);
        check("quote preserves availability", morning.available() == 2);
        check("quote uses long multiplication", evening.quote(100_000, () -> 100_000) == 10_000_000_000L);
        try {
            new SeatInventory(-1);
            check("negative capacity is refused", false);
        } catch (IllegalArgumentException expected) {
            check("negative capacity is refused", true);
        }
        System.out.println(failures == 0 ? "RESULT: ALL PASS" : "RESULT: SOME FAILED");
        if (failures != 0) {
            System.exit(1);
        }
    }

    private static void check(String name, boolean passed) {
        System.out.println((passed ? "[PASS] " : "[FAIL] ") + name);
        if (!passed) {
            failures++;
        }
    }
}
