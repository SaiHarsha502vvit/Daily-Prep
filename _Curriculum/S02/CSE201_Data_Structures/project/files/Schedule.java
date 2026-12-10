/** Result of Planner.schedule(k): parallel arrays indexed by position, one entry per task, any order. */
public final class Schedule {
    public final long makespan;     // finish time of the last task
    public final String[] task;     // task names
    public final int[] worker;      // worker number 0..k-1 that runs task[i]
    public final long[] start;      // start time of task[i]; it finishes at start[i] + duration

    public Schedule(long makespan, String[] task, int[] worker, long[] start) {
        this.makespan = makespan;
        this.task = task;
        this.worker = worker;
        this.start = start;
    }
}
