/**
 * Provided interface for Lab 5 (B2-ADS). Do not edit. Your class Lab5Student implements it.
 * The grader creates one instance with `new Lab5Student()` per test and calls these methods.
 */
public interface AvlMap {
    /** Inserts the key with the value, or replaces the value if the key is already present. */
    void put(int key, int value);

    /** The value stored for the key, or null if the key is absent. */
    Integer get(int key);

    /** Removes the key; returns true if it was present. */
    boolean remove(int key);

    /** Number of keys stored. */
    int size();

    /** The smallest key, or null if the map is empty. */
    Integer min();

    /** The smallest key that is greater than or equal to the argument, or null if there is none. */
    Integer ceiling(int key);

    /** All keys in increasing order. */
    int[] keys();

    /** The root node (null if empty). The grader inspects the tree through it. */
    Node root();
}
