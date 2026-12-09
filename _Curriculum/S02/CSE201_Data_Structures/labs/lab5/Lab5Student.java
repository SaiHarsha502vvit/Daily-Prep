/**
 * Lab 5 (B2-ADS) — write your code in this file only.
 *
 * An AVL tree map from int keys to int values, built from Node objects (see Node.java).
 *
 * Rules (the grader checks them):
 *  - After every operation the tree must satisfy the AVL invariant: for every node, the heights of its two
 *    subtrees differ by at most 1, and node.height is the true height (a leaf has height 0, null has -1).
 *  - Rotate only with Rot.rotateLeft and Rot.rotateRight (they are counted). They do not update heights.
 *  - An insertion of a NEW key may use at most 2 single rotations (that is one rebalancing step: one single
 *    or one double rotation). Replacing the value of an existing key must not rotate at all.
 *  - Tree depth is logarithmic, so recursion along one root-to-leaf path is fine, but keys() must not use
 *    more than that (the grader runs Java with a 1 MB stack and a million keys).
 *  - Do not use java.util.TreeMap, TreeSet or any other library tree, threads or reflection.
 */
public class Lab5Student implements AvlMap {

    public void put(int key, int value) {
        throw new UnsupportedOperationException("put is not written yet");
    }

    public Integer get(int key) {
        throw new UnsupportedOperationException("get is not written yet");
    }

    public boolean remove(int key) {
        throw new UnsupportedOperationException("remove is not written yet");
    }

    public int size() {
        throw new UnsupportedOperationException("size is not written yet");
    }

    public Integer min() {
        throw new UnsupportedOperationException("min is not written yet");
    }

    public Integer ceiling(int key) {
        throw new UnsupportedOperationException("ceiling is not written yet");
    }

    public int[] keys() {
        throw new UnsupportedOperationException("keys is not written yet");
    }

    public Node root() {
        throw new UnsupportedOperationException("root is not written yet");
    }
}
