"""Provided for Lab 5, Part A: a page store that counts every page read and write. Do not edit."""


class PageOverflow(Exception):
    """A node with more keys than the store's capacity was written."""


class PageStore:
    """Pages are numbered 1, 2, 3 ...; each holds one tree node (a dict). A node is a copy: changing the dict you got from
    read() changes nothing until you write() it back. Every read() and write() costs one page access.

    Node formats (the grader reads them from the store, so they are fixed):
        leaf:      {"leaf": True,  "keys": [k0, k1, ...], "vals": [v0, v1, ...], "next": pid or None}
        internal:  {"leaf": False, "keys": [s0, s1, ...], "children": [c0, c1, ..., c_len(keys)]}
    A node holds at most `capacity` keys. The root page number is kept in the store (set_root / get_root).
    """

    def __init__(self, capacity):
        if capacity < 3:
            raise ValueError("capacity must be at least 3")
        self.capacity = capacity
        self.reads = 0
        self.writes = 0
        self._pages = {}
        self._next = 1
        self._root = None

    def alloc(self):
        """Reserve a new, empty page number (no access is counted until you write to it)."""
        pid = self._next
        self._next += 1
        self._pages[pid] = None
        return pid

    def free(self, pid):
        """Release a page that is no longer part of the tree."""
        if pid not in self._pages:
            raise KeyError("page %r is not allocated" % (pid,))
        del self._pages[pid]

    def read(self, pid):
        if self._pages.get(pid) is None:
            raise KeyError("page %r is not allocated or was never written" % (pid,))
        self.reads += 1
        return self._copy(self._pages[pid])

    def write(self, pid, node):
        if pid not in self._pages:
            raise KeyError("page %r is not allocated" % (pid,))
        if not isinstance(node, dict) or not isinstance(node.get("keys"), list):
            raise ValueError("a node is a dict with a list under 'keys'")
        if len(node["keys"]) > self.capacity:
            raise PageOverflow("page %d holds %d keys, the capacity is %d" % (pid, len(node["keys"]), self.capacity))
        if node.get("leaf"):
            if len(node.get("vals", [])) != len(node["keys"]):
                raise ValueError("a leaf needs one value per key")
        elif len(node.get("children", [])) != len(node["keys"]) + 1:
            raise ValueError("an internal node with %d keys needs %d children, got %d" % (len(node["keys"]), len(node["keys"]) + 1, len(node.get("children", []))))
        self.writes += 1
        self._pages[pid] = self._copy(node)

    def set_root(self, pid):
        self._root = pid

    def get_root(self):
        return self._root

    @staticmethod
    def _copy(node):
        return {k: (list(v) if isinstance(v, list) else v) for k, v in node.items()}
