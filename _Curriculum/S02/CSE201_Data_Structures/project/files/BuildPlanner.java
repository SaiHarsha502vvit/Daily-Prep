import java.io.BufferedReader;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.PriorityQueue;

/**
 * Build planner (B2-ADS project) - write your code in this file only.
 *
 * Rules (the checker enforces them): no java.util HashMap, HashSet, LinkedHashMap, TreeMap, TreeSet, Hashtable or
 * similar, no Map or Set types at all (build your own hash table; ArrayList, arrays and PriorityQueue are allowed);
 * no threads, no reflection; no recursion that goes one level deeper per task (the checker runs with -Xss1m on
 * graphs of a million tasks); report every hash-table slot you inspect with OpCounter.probe(), every dependency
 * edge you read with OpCounter.edge(), every PriorityQueue offer or poll with OpCounter.heap().
 */
public class BuildPlanner implements Planner {

    @Override public void load(BufferedReader in) throws IOException {
        throw new UnsupportedOperationException("M1 (load) is not written yet");
    }

    @Override public int taskCount() {
        throw new UnsupportedOperationException("M1 (taskCount) is not written yet");
    }

    @Override public long totalWork() {
        throw new UnsupportedOperationException("M1 (totalWork) is not written yet");
    }

    @Override public List<List<String>> cycles() {
        throw new UnsupportedOperationException("M2 (cycles) is not written yet");
    }

    @Override public List<String> buildOrder() {
        throw new UnsupportedOperationException("M3 (buildOrder) is not written yet");
    }

    @Override public long criticalPathLength() {
        throw new UnsupportedOperationException("M3 (criticalPathLength) is not written yet");
    }

    @Override public List<String> criticalChain() {
        throw new UnsupportedOperationException("M3 (criticalChain) is not written yet");
    }

    @Override public Schedule schedule(int k) {
        throw new UnsupportedOperationException("M4 (schedule) is not written yet");
    }
}
