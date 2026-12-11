public class CapacityDemo {
    public static void main(String[] args) {
        int capacity = 19;
        int reserved = 4;
        int groupSize = 4;

        int available = capacity - reserved;
        int groups = available / groupSize;
        int looseSeats = available % groupSize;

        System.out.println("available=" + available);
        System.out.println("groups=" + groups);
        System.out.println("loose=" + looseSeats);
    }
}
