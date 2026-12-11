import java.util.*;

/** What a HashSet does when equals() is not transitive, and what a TreeSet does with ties. Chapter 06. */
public class NearIntDemo {
    static final class NearInt {
        final int v;
        NearInt(int v) { this.v = v; }
        @Override public boolean equals(Object o) { return o instanceof NearInt && Math.abs(v - ((NearInt) o).v) <= 1; }
        @Override public int hashCode() { return 0; }
        @Override public String toString() { return "" + v; }
    }

    static Set<NearInt> insert(int... values) {
        Set<NearInt> set = new HashSet<>();
        for (int v : values) set.add(new NearInt(v));
        return set;
    }

    static final class Task {
        final String name; final int rank; final long id;
        Task(String name, int rank, long id) { this.name = name; this.rank = rank; this.id = id; }
        @Override public String toString() { return name; }
    }

    static Set<Task> tasks(Comparator<Task> order, Task... all) {
        Set<Task> set = new TreeSet<>(order);
        Collections.addAll(set, all);
        return set;
    }

    public static void main(String[] args) {
        System.out.println("inserted 1, 2, 3: size " + insert(1, 2, 3).size() + " " + insert(1, 2, 3));
        System.out.println("inserted 2, 1, 3: size " + insert(2, 1, 3).size() + " " + insert(2, 1, 3));

        Task a = new Task("fix login", 2, 1), b = new Task("fix payment", 2, 2), c = new Task("new icon", 0, 3);
        Comparator<Task> broken = (x, y) -> x.rank > y.rank ? -1 : 0;
        Comparator<Task> byPriority = (x, y) -> Integer.compare(y.rank, x.rank);
        Comparator<Task> withTieBreak = byPriority.thenComparingLong(t -> t.id);
        System.out.println("broken, login first:  " + tasks(broken, a, c));
        System.out.println("broken, icon first:   " + tasks(broken, c, a));
        System.out.println("by priority:          " + tasks(byPriority, a, b, c));
        System.out.println("with tie-break:       " + tasks(withTieBreak, a, b, c));
        System.out.println("subtracting salaries: " + (Integer.MAX_VALUE - (-1)) + "  Integer.compare: " + Integer.compare(Integer.MAX_VALUE, -1));
    }
}
