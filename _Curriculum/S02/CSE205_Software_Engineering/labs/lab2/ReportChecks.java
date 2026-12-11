import java.util.List;

public class ReportChecks {
    public static void main(String[] args) {
        var report = BatchCli.analyze(2, List.of("A,3", " ", "A,1", "B,2"));
        equal("summary", List.of(0, 1, 1, 1), List.of(report.remaining(), report.accepted(), report.refused(), report.invalid()));
        equal("decisions", List.of(
                new BatchCli.Outcome(1, "A", BatchCli.Status.REFUSED, 2),
                new BatchCli.Outcome(3, "A", BatchCli.Status.INVALID, 2),
                new BatchCli.Outcome(4, "B", BatchCli.Status.ACCEPTED, 0)), report.outcomes());

        var next = BatchCli.analyze(3, List.of("B,3", "no-comma"));
        equal("independent run", 1, next.accepted());
        equal("invalid syntax has no parsed ID", null, next.outcomes().get(1).id());
        equal("first report remains intact", 3, report.outcomes().size());
        try {
            report.outcomes().clear();
            throw new AssertionError("outcomes must be an immutable snapshot");
        } catch (UnsupportedOperationException expected) {
            System.out.println("[PASS] outcomes cannot be changed by callers");
        }
        System.out.println("RESULT: ALL PASS");
    }

    private static void equal(String name, Object expected, Object actual) {
        if (!java.util.Objects.equals(expected, actual)) {
            throw new AssertionError(name + " expected " + expected + " but got " + actual);
        }
        System.out.println("[PASS] " + name);
    }
}
