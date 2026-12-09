import java.util.Comparator;

/**
 * Provided class: compares two Items by key and COUNTS every call.
 * Every comparison your algorithm makes must go through compare(); the grader reads the counter.
 * If the count exceeds the limit the grader set, compare() throws, so a quadratic
 * algorithm is stopped early instead of running for minutes.
 */
public final class CountingComparator implements Comparator<Item> {

    /** Thrown when an algorithm makes more comparisons than the grader allows. */
    public static final class LimitExceeded extends RuntimeException {
        public LimitExceeded(long limit) {
            super("more than " + limit + " comparisons");
        }
    }

    private long count = 0;
    private final long limit;

    public CountingComparator() {
        this(Long.MAX_VALUE);
    }

    public CountingComparator(long limit) {
        this.limit = limit;
    }

    @Override
    public int compare(Item a, Item b) {
        if (++count > limit) {
            throw new LimitExceeded(limit);
        }
        return a.key < b.key ? -1 : (a.key == b.key ? 0 : 1);
    }

    public long count() {
        return count;
    }

    public void reset() {
        count = 0;
    }
}
