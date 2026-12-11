public class BookingQueueDemo {
    static boolean canAccept(int remaining, int requested) {
        return requested > 0 && requested <= remaining;
    }

    public static void main(String[] args) {
        int[] requests = {4, 6, 0, 5, 1};
        int remaining = 9;

        for (int requested : requests) {
            int before = remaining;
            boolean accepted = canAccept(remaining, requested);
            if (accepted) {
                remaining -= requested;
            }
            System.out.println("requested=" + requested + " before=" + before
                    + " accepted=" + accepted + " after=" + remaining);
        }
        System.out.println("remaining=" + remaining);
    }
}
