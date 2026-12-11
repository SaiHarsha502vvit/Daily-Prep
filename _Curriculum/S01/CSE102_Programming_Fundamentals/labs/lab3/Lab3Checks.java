import java.util.Arrays;

public class Lab3Checks {
    private static int failures;

    public static void main(String[] args) {
        String[] labeledSeats = {"A1", null, "A2", "A1"};
        check("equal contents", SeatLabels.firstIndex(labeledSeats, new String("A2")) == 2);
        check("first match", SeatLabels.firstIndex(labeledSeats, new String("A1")) == 0);
        check("missing label", SeatLabels.firstIndex(labeledSeats, "Z9") == -1);
        check("empty array", SeatLabels.firstIndex(new String[]{}, "A1") == -1);

        String[] renamed = SeatLabels.withFirstReplaced(labeledSeats, new String("A1"), "B1");
        check("replace only the first match", Arrays.equals(renamed, new String[]{"B1", null, "A2", "A1"}));
        check("original is unchanged", Arrays.equals(labeledSeats, new String[]{"A1", null, "A2", "A1"}));
        check("output has a new array", renamed != labeledSeats);
        String[] missing = SeatLabels.withFirstReplaced(labeledSeats, "Z9", "B1");
        check("missing target still copies", missing != labeledSeats && Arrays.equals(missing, labeledSeats));

        System.out.println(failures == 0 ? "RESULT: ALL PASS" : "RESULT: SOME FAILED");
        if (failures != 0) {
            System.exit(1);
        }
    }

    private static void check(String name, boolean passed) {
        if (passed) {
            System.out.println("[PASS] " + name);
        } else {
            failures++;
            System.out.println("[FAIL] " + name);
        }
    }
}
