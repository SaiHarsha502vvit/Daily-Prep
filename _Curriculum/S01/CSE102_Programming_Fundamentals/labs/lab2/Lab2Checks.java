public class Lab2Checks {
    private static int failures;

    public static void main(String[] args) {
        equal("exact fit", true, BookingPolicy.canAccept(4, 4));
        equal("excess", false, BookingPolicy.canAccept(4, 5));
        equal("zero", false, BookingPolicy.canAccept(4, 0));
        equal("negative", false, BookingPolicy.canAccept(4, -1));
        equal("mixed queue", 0, BookingPolicy.seatsLeftAfter(9, new int[]{4, 6, 0, 5, 1}));
        equal("continue after refusal", 0, BookingPolicy.seatsLeftAfter(3, new int[]{4, 3}));
        equal("negative changes nothing", 1, BookingPolicy.seatsLeftAfter(4, new int[]{-2, 3}));
        equal("empty queue", 7, BookingPolicy.seatsLeftAfter(7, new int[]{}));
        equal("first and last count", 2, BookingPolicy.seatsLeftAfter(8, new int[]{2, 3, 1}));

        System.out.println(failures == 0 ? "RESULT: ALL PASS" : "RESULT: SOME FAILED");
        if (failures != 0) {
            System.exit(1);
        }
    }

    private static void equal(String name, Object expected, Object actual) {
        if (expected.equals(actual)) {
            System.out.println("[PASS] " + name);
        } else {
            failures++;
            System.out.println("[FAIL] " + name + " expected " + expected + " but got " + actual);
        }
    }
}
