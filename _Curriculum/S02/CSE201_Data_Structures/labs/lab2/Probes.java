/** Provided. A shared probe counter. ProbeTable adds one for every slot state it is asked to read. */
public final class Probes {
    /** Thrown when the budget set by the checker is used up: your code is looping or scanning far too much. */
    public static class BudgetExceeded extends RuntimeException {
        public BudgetExceeded(long limit) { super("probe budget of " + limit + " exceeded (an endless or far too long probe sequence?)"); }
    }
    private long count = 0;
    private long limit = Long.MAX_VALUE;

    public long count() { return count; }
    public void reset() { count = 0; }
    public void setLimit(long limit) { this.limit = limit; }
    void hit() { if (++count > limit) throw new BudgetExceeded(limit); }
}
