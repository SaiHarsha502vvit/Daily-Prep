import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

public class Lab6Checks {
    private static int failures;

    public static void main(String[] args) throws IOException {
        Path directory = Files.createTempDirectory("booking-file-lab-");
        Path data = directory.resolve("quantities.txt");
        try {
            Files.writeString(data, " 3\n\n2 \n1\n");
            check("ordered positive quantities", BookingFile.readQuantities(data).equals(List.of(3, 2, 1)));
            Files.writeString(data, "\n  \n");
            check("blank file", BookingFile.readQuantities(data).isEmpty());
            invalid(data, "1\n\n0\n", 3);
            invalid(data, "1\n-4\n", 2);
            invalid(data, "seat\n", 1);
            invalid(data, "1\n2147483648\n", 2);
            try {
                BookingFile.readQuantities(directory.resolve("absent.txt"));
                check("missing file reports IO failure", false);
            } catch (IOException expected) {
                check("missing file reports IO failure", true);
            }
        } finally {
            Files.deleteIfExists(data);
            Files.deleteIfExists(directory);
        }
        System.out.println(failures == 0 ? "RESULT: ALL PASS" : "RESULT: SOME FAILED");
        if (failures != 0) {
            System.exit(1);
        }
    }

    private static void invalid(Path path, String contents, int line) throws IOException {
        Files.writeString(path, contents);
        boolean rejected = false;
        try {
            BookingFile.readQuantities(path);
        } catch (IllegalArgumentException expected) {
            rejected = ("line " + line).equals(expected.getMessage());
        }
        check("invalid input reports physical line " + line, rejected);
    }

    private static void check(String name, boolean passed) {
        System.out.println((passed ? "[PASS] " : "[FAIL] ") + name);
        if (!passed) {
            failures++;
        }
    }
}
