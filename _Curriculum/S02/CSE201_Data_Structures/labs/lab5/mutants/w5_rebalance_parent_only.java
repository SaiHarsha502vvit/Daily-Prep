/** Lab 5 mutant: a plausible WRONG solution for testing the grader (see LAB5, "How the grader was tested"). After an insertion only the lowest ancestors are rebalanced; higher ones just update their height. */
public class Lab5Student implements AvlMap {
    private Node root;
    private int size;
    private boolean removed;   // set by remove(Node, int) when a node was really unlinked
    private int[] out;         // output array and write position of keys()
    private int pos;

    // ---- height bookkeeping and rebalancing -------------------------------------------------------

    private static int h(Node x) { return x == null ? -1 : x.height; }

    private static void fix(Node x) { x.height = 1 + Math.max(h(x.left), h(x.right)); }

    /** Rotation plus height repair. The node that moved DOWN is a child of the one that moved UP,
     *  so it must be repaired first. */
    private static Node rotR(Node y) { Node x = Rot.rotateRight(y); fix(y); fix(x); return x; }

    private static Node rotL(Node x) { Node y = Rot.rotateLeft(x); fix(x); fix(y); return y; }

    /** Restores the AVL invariant at x, given that both subtrees are AVL trees whose heights differ by at most 2. */
    private static Node rebalance(Node x) {
        fix(x);
        int balance = h(x.left) - h(x.right);
        if (balance > 1) {                                   // left side too tall
            if (h(x.left.left) < h(x.left.right)) x.left = rotL(x.left);   // left-right case: straighten first
            return rotR(x);
        }
        if (balance < -1) {                                  // right side too tall
            if (h(x.right.right) < h(x.right.left)) x.right = rotR(x.right);   // right-left case
            return rotL(x);
        }
        return x;
    }

    // ---- operations -------------------------------------------------------------------------------

    public void put(int key, int value) { root = put(root, key, value); }

    private Node put(Node x, int key, int value) {
        if (x == null) { size++; return new Node(key, value); }
        if (key < x.key) x.left = put(x.left, key, value);
        else if (key > x.key) x.right = put(x.right, key, value);
        else { x.value = value; return x; }                  // existing key: nothing above can change
        if (x.left != null && x.left.left == null && x.left.right == null || x.right != null && x.right.left == null && x.right.right == null || x.left == null || x.right == null) return rebalance(x);
        fix(x);
        return x;
    }

    public Integer get(int key) {
        Node x = root;
        while (x != null) {
            if (key < x.key) x = x.left; else if (key > x.key) x = x.right; else return x.value;
        }
        return null;
    }

    public boolean remove(int key) {
        removed = false;
        root = remove(root, key);
        if (removed) size--;
        return removed;
    }

    private Node remove(Node x, int key) {
        if (x == null) return null;
        if (key < x.key) x.left = remove(x.left, key);
        else if (key > x.key) x.right = remove(x.right, key);
        else {
            removed = true;
            if (x.left == null) return x.right;              // zero or one child: the child takes its place
            if (x.right == null) return x.left;
            Node m = x.right;                                // two children: copy the successor, delete it below
            while (m.left != null) m = m.left;
            x.key = m.key; x.value = m.value;
            x.right = removeMin(x.right);
        }
        return rebalance(x);
    }

    private Node removeMin(Node x) {
        if (x.left == null) return x.right;
        x.left = removeMin(x.left);
        return rebalance(x);
    }

    public int size() { return size; }

    public Integer min() {
        if (root == null) return null;
        Node x = root;
        while (x.left != null) x = x.left;
        return x.key;
    }

    public Integer ceiling(int key) {
        Node x = root;
        Integer best = null;
        while (x != null) {
            if (key == x.key) return x.key;
            if (key < x.key) { best = x.key; x = x.left; } else x = x.right;
        }
        return best;
    }

    public int[] keys() {
        out = new int[size];
        pos = 0;
        inorder(root);
        return out;
    }

    private void inorder(Node x) {                           // recursion depth = tree height, never n
        if (x == null) return;
        inorder(x.left);
        out[pos++] = x.key;
        inorder(x.right);
    }

    public Node root() { return root; }
}
