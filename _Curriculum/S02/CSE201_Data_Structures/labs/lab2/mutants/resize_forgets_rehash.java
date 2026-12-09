/** MUTANT resize_forgets_rehash: a plausible wrong implementation. rebuild() copies every entry to the same slot number in the bigger table instead of re-placing it with the new capacity. */
public class OpenHashMap {
    private static final int INITIAL_CAPACITY = 16;
    private final Probes probes;
    private ProbeTable table;

    public OpenHashMap(Probes probes) {
        this.probes = probes;
        this.table = new ProbeTable(INITIAL_CAPACITY, probes);
    }

    /** Where the probe sequence of key starts. The hash may be negative; masking with capacity - 1 makes the index non-negative. */
    private static int start(int key, int capacity) {
        int h = Lab2Hash.hash(key);
        h ^= h >>> 16;                       // let the high bits influence the low bits that the mask keeps
        return h & (capacity - 1);
    }

    /** Slot holding key, or -1. Stops at the first EMPTY slot and walks over tombstones. */
    private int find(int key) {
        int mask = table.capacity() - 1;
        int i = start(key, table.capacity());
        while (true) {
            byte s = table.state(i);
            if (s == ProbeTable.EMPTY) return -1;
            if (s == ProbeTable.FULL && table.key(i) == key) return i;
            i = (i + 1) & mask;
        }
    }

    public Integer get(int key) {
        int i = find(key);
        return i < 0 ? null : table.value(i);
    }

    public Integer put(int key, int value) {
        int mask = table.capacity() - 1;
        int i = start(key, table.capacity());
        int firstTombstone = -1;
        while (true) {
            byte s = table.state(i);
            if (s == ProbeTable.EMPTY) break;                          // the key is not in the table
            if (s == ProbeTable.DELETED) {
                if (firstTombstone < 0) firstTombstone = i;            // remember it, but keep looking for the key
            } else if (table.key(i) == key) {
                Integer old = table.value(i);
                table.setValue(i, value);
                return old;
            }
            i = (i + 1) & mask;
        }
        if (table.live() + table.dead() + 1 > table.capacity() / 2) {
            rebuild();
            return put(key, value);                                    // the key is new: this call adds it
        }
        table.fill(firstTombstone >= 0 ? firstTombstone : i, key, value);
        return null;
    }

    public Integer remove(int key) {
        int i = find(key);
        if (i < 0) return null;
        Integer old = table.value(i);
        table.bury(i);
        return old;
    }

    public boolean containsKey(int key) { return find(key) >= 0; }

    public int size() { return table.live(); }

    public int capacity() { return table.capacity(); }

    /** New table (doubled when live + 1 > capacity / 4, else the same size); every live entry is re-placed with the NEW capacity; tombstones vanish. */
    private void rebuild() {
        ProbeTable old = table;
        // grow (double) when the live keys alone take more than a quarter of the table; otherwise only clear the tombstones
        int newCapacity = old.live() + 1 > old.capacity() / 4 ? 2 * old.capacity() : old.capacity();
        ProbeTable fresh = new ProbeTable(newCapacity, probes);
        int mask = newCapacity - 1;
        for (int j = 0; j < old.capacity(); j++) {
            if (old.state(j) != ProbeTable.FULL) continue;
            int i = j;                      // wrong: the start index depends on the capacity
            while (fresh.state(i) != ProbeTable.EMPTY) i = (i + 1) & mask;
            fresh.fill(i, old.key(j), old.value(j));
        }
        table = fresh;
    }
}
