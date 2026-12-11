#!/usr/bin/env python3
"""Execute the numeric and collection examples from the B1-PROG exam."""

from pathlib import Path
import re
import subprocess
import tempfile


def main():
    exam = Path(__file__).with_name("EXAM.md").read_text(encoding="utf-8")
    snippet, = re.findall(r"^```java\n(.*?)^```$", exam, re.M | re.S)
    source = """import java.util.*;
public class ExamTrace {
    public static void main(String[] args) {
""" + snippet + """
        String[] a = {"A", "B"};
        String[] b = Arrays.copyOf(a, a.length);
        rename(a);
        System.out.println(Arrays.toString(a) + " " + Arrays.toString(b));
        Map<String, Integer> counts = new LinkedHashMap<>();
        Set<String> repeats = new LinkedHashSet<>();
        for (String id : List.of("R2", "R1", "R1", "R2", "R2", "R3")) {
            int previous = counts.getOrDefault(id, 0);
            counts.put(id, previous + 1);
            if (previous > 0) repeats.add(id);
        }
        System.out.println(counts + " " + repeats);
    }
    static void rename(String[] labels) {
        labels[1] = "C";
        labels = new String[]{"D"};
    }
}
"""
    with tempfile.TemporaryDirectory(prefix="b1-java-exam-") as folder:
        root = Path(folder).resolve(strict=True)
        if root.parent != Path(tempfile.gettempdir()).resolve(strict=True) or not root.name.startswith("b1-java-exam-"):
            raise RuntimeError("Could not validate exam scratch directory")
        path = root / "ExamTrace.java"
        path.write_text(source, encoding="utf-8")
        subprocess.run(["javac", "-d", root, path], check=True, timeout=30)
        result = subprocess.run(["java", "-cp", root, "ExamTrace"], check=True, capture_output=True, text=True, timeout=30)
        expected = ["0 2.0", "[A, C] [A, B]", "{R2=3, R1=2, R3=1} [R1, R2]"]
        if result.stdout.splitlines() != expected:
            raise AssertionError(f"unexpected exam trace: {result.stdout}")
    print("RESULT: ALL PASS (expressions, call-by-value and collection order)")


if __name__ == "__main__":
    main()
