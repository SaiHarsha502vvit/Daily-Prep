/**
 * Provided class for Lab 5 (B2-ADS). Do not edit.
 *
 * One node of a binary search tree. The grader walks your tree through these public fields, so build your
 * tree out of Node objects and keep `height` up to date: the height of a node is the number of EDGES on the
 * longest downward path from it, so a leaf has height 0 and a missing child (null) counts as height -1.
 */
public final class Node {
    public int key;
    public int value;
    public int height;      // a new node is a leaf: height 0
    public Node left, right;

    public Node(int key, int value) {
        this.key = key;
        this.value = value;
    }
}
