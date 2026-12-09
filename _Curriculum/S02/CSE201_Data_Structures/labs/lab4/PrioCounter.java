/**
 * Provided class for Lab 4 (B2-ADS). Do not edit.
 *
 * Every comparison of two priorities in your heap must go through PrioCounter.less(); the grader reads the
 * counter to check your comparison budgets. If a check's limit is exceeded, less() throws LimitExceeded, so an
 * algorithm that makes far too many comparisons is stopped early instead of running for minutes.
 */
public final class PrioCounter {

    /** Thrown when the code under test makes more comparisons than the grader allows. */
    public static final class LimitExceeded extends RuntimeException {
        public LimitExceeded(long limit) {
            super("more than " + limit + " comparisons");
        }
    }

    private static long count = 0;
    private static long limit = Long.MAX_VALUE;

    private PrioCounter() { }

    /** a &lt; b, counted as one comparison. */
    public static boolean less(long a, long b) {
        if (++count > limit) throw new LimitExceeded(limit);
        return a < b;
    }

    public static long count() { return count; }

    /** Sets the counter to 0 and the limit to "none". */
    public static void reset() { count = 0; limit = Long.MAX_VALUE; }

    /** Sets the counter to 0 and allows at most max further comparisons. */
    public static void reset(long max) { count = 0; limit = max; }
}
