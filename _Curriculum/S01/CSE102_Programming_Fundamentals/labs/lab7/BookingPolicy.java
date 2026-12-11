public class BookingPolicy {
    public static int seatsLeftAfter(int capacity, int[] requests) {
        int remaining = capacity;
        for (int request : requests) {
            if (request > 0 && request <= remaining) {
                remaining -= request;
            }
        }
        return remaining;
    }
}
