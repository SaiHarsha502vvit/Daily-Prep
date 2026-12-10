"""Lab 5, Part A: a B+ tree on pages. Read LAB5_B_Plus_Trees_And_Index_Choice.md, then fill in the methods.

Check your work with:  python check_lab5.py lab5_student.py lab5_indexes.sql
"""
from bisect import bisect_left, bisect_right   # you may use these

from lab5_support import PageStore, PageOverflow


class BPlusTree:
    """A B+ tree whose nodes are the pages of a PageStore (see lab5_support.py for the node formats).

    c = store.capacity is the maximum number of keys in any node, leaf or internal. Rules the grader checks in the stored pages:
      * keys are unique; keys inside a node are sorted; internal node with k keys has k + 1 children
      * separator rule: child i of an internal node holds keys s[i-1] <= key < s[i] (no lower bound for child 0, no upper
        bound for the last child)
      * every leaf is at the same depth
      * every node except the root holds at least c // 2 keys; an internal root holds at least 1 key (2 children)
      * the leaves form a chain: following "next" from the leftmost leaf visits every leaf once, left to right, then None
      * no page is leaked: every allocated page is reachable from the root (call store.free for pages you drop)
    Page accesses are counted: search <= height, insert <= height, delete <= 3 * height, and a range scan
    <= height + (number of leaves it needs) + 1 page reads, where height = number of levels (a lone leaf has height 1).
    """

    def __init__(self, store):
        self.store = store
        # If the store has no root yet, create an empty leaf and make it the root. If it has one, keep using it.
        raise NotImplementedError("BPlusTree.__init__ is not written yet")

    def search(self, key):
        """The value stored under `key`, or None."""
        raise NotImplementedError("BPlusTree.search is not written yet")

    def insert(self, key, value):
        """Insert, splitting full nodes (the root too). If the key exists, replace its value. Return True if the key is new."""
        raise NotImplementedError("BPlusTree.insert is not written yet")

    def delete(self, key):
        """Remove the key; if a node falls below c // 2 keys, borrow from a sibling or merge with one. Return True if it existed."""
        raise NotImplementedError("BPlusTree.delete is not written yet")

    def range(self, lo, hi):
        """All (key, value) pairs with lo <= key <= hi in ascending key order, following the leaf chain."""
        raise NotImplementedError("BPlusTree.range is not written yet")
