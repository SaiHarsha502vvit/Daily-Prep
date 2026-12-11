public class Lab1Checks {
    private static int failures;

    public static void main(String[] args) {
        check("example", 19, 4, 4, 15, 3, 3);
        check("exact fit", 22, 6, 4, 16, 4, 0);
        check("one short", 13, 10, 4, 3, 0, 3);
        check("sold out", 10, 10, 5, 0, 0, 0);
        check("group of one", 25, 3, 1, 22, 22, 0);
        check("no capacity", 0, 0, 3, 0, 0, 0);

        System.out.println(failures == 0 ? "RESULT: ALL PASS" : "RESULT: SOME FAILED");
        if (failures != 0) {
            System.exit(1);
        }
    }

    private static void check(String name, int capacity, int reserved, int groupSize,
                              int available, int fullGroups, int looseSeats) {
        equal(name + " available", available, SeatCounts.available(capacity, reserved));
        equal(name + " full groups", fullGroups, SeatCounts.fullGroups(capacity, reserved, groupSize));
        equal(name + " loose seats", looseSeats, SeatCounts.looseSeats(capacity, reserved, groupSize));
    }

    private static void equal(String name, int expected, int actual) {
        if (actual == expected) {
            System.out.println("[PASS] " + name);
        } else {
            failures++;
            System.out.println("[FAIL] " + name + " expected " + expected + " but got " + actual);
        }
    }
}
