/**
 * Provided. The slot array of an open-addressing table. Keys and values are ints.
 * A probe is one call to state(i): that is the only operation that is counted.
 */
public final class ProbeTable {
    public static final byte EMPTY = 0, FULL = 1, DELETED = 2;

    private final byte[] st;
    private final int[] keys, vals;
    private final Probes probes;
    private int live = 0, dead = 0;

    public ProbeTable(int capacity, Probes probes) {
        if (capacity < 2 || (capacity & (capacity - 1)) != 0) throw new IllegalArgumentException("capacity must be a power of two, got " + capacity);
        st = new byte[capacity]; keys = new int[capacity]; vals = new int[capacity]; this.probes = probes;
    }

    public int capacity() { return st.length; }
    /** number of FULL slots */
    public int live() { return live; }
    /** number of DELETED slots (tombstones) */
    public int dead() { return dead; }

    /** Reads the state of slot i. COUNTS ONE PROBE. */
    public byte state(int i) { probes.hit(); return st[i]; }
    /** Key stored in slot i (meaningful only when the slot is FULL). Not counted: you have already probed this slot. */
    public int key(int i) { return keys[i]; }
    /** Value stored in slot i (meaningful only when the slot is FULL). Not counted. */
    public int value(int i) { return vals[i]; }

    /** Stores (key, value) in an EMPTY or DELETED slot and marks it FULL. */
    public void fill(int i, int key, int value) {
        if (st[i] == FULL) throw new IllegalStateException("fill() on a FULL slot " + i);
        if (st[i] == DELETED) dead--;
        st[i] = FULL; keys[i] = key; vals[i] = value; live++;
    }
    /** Replaces the value in a FULL slot. */
    public void setValue(int i, int value) {
        if (st[i] != FULL) throw new IllegalStateException("setValue() on a slot that is not FULL: " + i);
        vals[i] = value;
    }
    /** Turns a FULL slot into a tombstone (DELETED). */
    public void bury(int i) {
        if (st[i] != FULL) throw new IllegalStateException("bury() on a slot that is not FULL: " + i);
        st[i] = DELETED; live--; dead++;
    }
    /** Turns a slot back into EMPTY. A tombstone is the safe way to delete; read the lecture before you use this one. */
    public void clear(int i) {
        if (st[i] == FULL) live--; else if (st[i] == DELETED) dead--;
        st[i] = EMPTY;
    }
}
