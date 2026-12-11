public class BookingPolicy {
    public static boolean canAccept(int remaining, int requested) {
        return false;
    }

    public static int seatsLeftAfter(int capacity, int[] requests) {
        return capacity;
    }
}
