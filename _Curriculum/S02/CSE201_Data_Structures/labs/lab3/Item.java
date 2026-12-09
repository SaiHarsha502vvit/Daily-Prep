/** Provided class: a record with a sort key and the position it had in the input (its id). */
public final class Item {
    public final int key;   // what the algorithms sort by (compare it only through CountingComparator)
    public final int id;    // original position; lets the grader check stability

    public Item(int key, int id) {
        this.key = key;
        this.id = id;
    }

    @Override
    public String toString() {
        return key + "#" + id;
    }
}
