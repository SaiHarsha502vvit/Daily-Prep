import java.util.Arrays;

public class SeatLabelsDemo {
    private static void changeFirst(String[] labels) {
        labels[0] = "B1";
        labels = new String[]{"C1", "C2"};
        System.out.println("inside=" + Arrays.toString(labels));
    }

    public static void main(String[] args) {
        String[] original = {"A1", "A2"};
        String[] snapshot = Arrays.copyOf(original, original.length);
        changeFirst(original);

        System.out.println("original=" + Arrays.toString(original));
        System.out.println("snapshot=" + Arrays.toString(snapshot));
        String typedLabel = new String("A2");
        System.out.println("same reference=" + (original[1] == typedLabel));
        System.out.println("same text=" + original[1].equals(typedLabel));
    }
}
