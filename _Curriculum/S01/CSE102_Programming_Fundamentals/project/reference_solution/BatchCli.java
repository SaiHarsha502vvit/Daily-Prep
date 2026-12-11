import java.io.IOException;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.InvalidPathException;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

public class BatchCli {
    private record Request(String id, int quantity) {
    }

    public static void main(String[] args) {
        System.exit(run(args, System.out, System.err));
    }

    static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length != 2) {
            err.println("usage: BatchCli CAPACITY FILE");
            return 2;
        }
        int capacity;
        try {
            capacity = Integer.parseInt(args[0]);
        } catch (NumberFormatException badCapacity) {
            err.println("invalid capacity");
            return 2;
        }
        if (capacity < 0) {
            err.println("invalid capacity");
            return 2;
        }
        List<String> lines;
        try {
            lines = Files.readAllLines(Path.of(args[1]));
        } catch (IOException | InvalidPathException unreadable) {
            err.println("cannot read file");
            return 2;
        }
        process(capacity, lines, out);
        return 0;
    }

    private static void process(int remaining, List<String> lines, PrintStream out) {
        Set<String> seen = new HashSet<>();
        int accepted = 0;
        int refused = 0;
        int invalid = 0;
        for (int index = 0; index < lines.size(); index++) {
            String line = lines.get(index).strip();
            if (line.isEmpty()) {
                continue;
            }
            Request request = parseRequest(line);
            if (request == null || !seen.add(request.id())) {
                invalid++;
                out.println("ERROR line " + (index + 1));
            } else if (request.quantity() <= remaining) {
                remaining -= request.quantity();
                accepted++;
                out.println(request.id() + " ACCEPTED " + remaining);
            } else {
                refused++;
                out.println(request.id() + " REFUSED " + remaining);
            }
        }
        out.printf("remaining=%d accepted=%d refused=%d invalid=%d%n", remaining, accepted, refused, invalid);
    }

    private static Request parseRequest(String line) {
        String[] fields = line.split(",", -1);
        if (fields.length != 2) {
            return null;
        }
        String id = fields[0].strip();
        if (!id.matches("[A-Za-z][A-Za-z0-9_-]*")) {
            return null;
        }
        try {
            int quantity = Integer.parseInt(fields[1].strip());
            return quantity > 0 ? new Request(id, quantity) : null;
        } catch (NumberFormatException invalidQuantity) {
            return null;
        }
    }
}
