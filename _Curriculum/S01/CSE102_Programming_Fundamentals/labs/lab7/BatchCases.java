public class BatchCases {
    public static void main(String[] args) {
        expect("empty queue", 5, BookingPolicy.seatsLeftAfter(5, new int[]{}));
    }

    private static void expect(String label, int expected, int actual) {
        if (expected != actual) {
            throw new AssertionError(label + " expected " + expected + " but got " + actual);
        }
    }
}
