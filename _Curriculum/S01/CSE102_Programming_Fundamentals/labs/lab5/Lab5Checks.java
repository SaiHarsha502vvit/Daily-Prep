import java.util.ArrayList;
import java.util.List;
import java.util.Map;

public class Lab5Checks {
    private static int failures;

    public static void main(String[] args) {
        List<String> sections = List.of("floor", "balcony", "floor", "box");
        var counts = BatchCounter.countBySection(sections);
        check("section counts", counts.equals(Map.of("floor", 2, "balcony", 1, "box", 1)));
        check("insert order", new ArrayList<>(counts.keySet()).equals(List.of("floor", "balcony", "box")));
        check("empty sections", BatchCounter.countBySection(List.of()).isEmpty());
        check("repeat order", new ArrayList<>(BatchCounter.repeatedIds(List.of("B", "A", "A", "B", "A")))
                .equals(List.of("A", "B")));
        check("same text is repeated", BatchCounter.repeatedIds(List.of("Q", new String("Q"))).contains("Q"));
        check("unique IDs", BatchCounter.repeatedIds(List.of("A", "B")).isEmpty());
        check("empty IDs", BatchCounter.repeatedIds(List.of()).isEmpty());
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
