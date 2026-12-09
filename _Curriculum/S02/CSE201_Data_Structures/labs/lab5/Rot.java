/**
 * Provided class for Lab 5 (B2-ADS). Do not edit.
 *
 * The only way your code may rotate: every call is counted in Rot.count, and the grader uses the count to
 * check how many rotations an insertion may need (lecture L09, section 6). A rotation re-links two nodes and
 * returns the new root of the rotated subtree. It does NOT update any height: that is your job, and the order
 * matters, because the node that moved down is now a child of the node that moved up.
 *
 *   rotateRight(y):            y                x
 *                             / \              / \
 *                            x   C    ==>     A   y        (A, B, C are subtrees; x = y.left)
 *                           / \                  / \
 *                          A   B                B   C
 *
 *   rotateLeft(x) is the mirror image (y = x.right).
 */
public final class Rot {
    /** Number of single rotations performed so far (a double rotation is two single rotations). */
    public static long count;

    private Rot() { }

    public static Node rotateRight(Node y) {
        Node x = y.left;
        y.left = x.right;
        x.right = y;
        count++;
        return x;
    }

    public static Node rotateLeft(Node x) {
        Node y = x.right;
        x.right = y.left;
        y.left = x;
        count++;
        return y;
    }
}
