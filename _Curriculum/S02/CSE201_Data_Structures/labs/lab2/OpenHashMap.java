/**
 * Lab 2 starter. An open-addressing hash map from int to int: linear probing, resizing, tombstone deletion.
 * Rules (the checker tests all of them):
 *   1. Slots live in a ProbeTable; read a slot's state ONLY through table.state(i), so every probe is counted.
 *   2. Start every probe sequence from Lab2Hash.hash(key) (it can be negative), then step +1, wrapping around.
 *   3. The capacity is always a power of two; the initial capacity is 16.
 *   4. remove() leaves a tombstone (table.bury). A lookup must go past tombstones and stop only at an EMPTY slot.
 *   5. Before adding a NEW key, if live + dead + 1 > capacity / 2, rebuild the table: the new capacity is twice the
 *      current one if live + 1 > capacity / 4, otherwise the same; copy every live entry into it, re-placed with the
 *      new capacity (tombstones are dropped).
 */
public class OpenHashMap {
    private static final int INITIAL_CAPACITY = 16;
    private final Probes probes;
    private ProbeTable table;

    public OpenHashMap(Probes probes) {
        this.probes = probes;
        this.table = new ProbeTable(INITIAL_CAPACITY, probes);
    }

    /** The value stored for key, or null when the key is absent. */
    public Integer get(int key) {
        throw new UnsupportedOperationException("TODO: get");
    }

    /** Stores the value; returns the previous value, or null when the key was absent. */
    public Integer put(int key, int value) {
        throw new UnsupportedOperationException("TODO: put");
    }

    /** Removes the key; returns the removed value, or null when the key was absent. */
    public Integer remove(int key) {
        throw new UnsupportedOperationException("TODO: remove");
    }

    public boolean containsKey(int key) { return get(key) != null; }

    /** number of keys stored */
    public int size() { return table.live(); }

    /** current number of slots */
    public int capacity() { return table.capacity(); }
}
