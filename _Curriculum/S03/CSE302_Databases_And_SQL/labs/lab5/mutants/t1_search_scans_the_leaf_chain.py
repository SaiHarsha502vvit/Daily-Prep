"""Lab 5, Part A reference solution."""
from bisect import bisect_left, bisect_right

from lab5_support import PageStore, PageOverflow


class BPlusTree:
    def __init__(self, store):
        self.store = store
        self.min = store.capacity // 2
        if store.get_root() is None:
            pid = store.alloc()
            store.write(pid, {"leaf": True, "keys": [], "vals": [], "next": None})
            store.set_root(pid)

    def _descend(self, key):
        """the path from the root to the leaf for `key`: a list of [pid, node, index of the child taken]"""
        path, pid = [], self.store.get_root()
        while True:
            node = self.store.read(pid)
            if node["leaf"]:
                path.append([pid, node, None])
                return path
            i = bisect_right(node["keys"], key)         # keys equal to a separator belong to the RIGHT child
            path.append([pid, node, i])
            pid = node["children"][i]

    def search(self, key):
        node = self.store.read(self.store.get_root())
        while not node["leaf"]:
            node = self.store.read(node["children"][0])
        while True:
            if key in node["keys"]:
                return node["vals"][node["keys"].index(key)]
            if node["next"] is None:
                return None
            node = self.store.read(node["next"])

    def insert(self, key, value):
        store, cap = self.store, self.store.capacity
        path = self._descend(key)
        pid, leaf, _ = path[-1]
        i = bisect_left(leaf["keys"], key)
        if i < len(leaf["keys"]) and leaf["keys"][i] == key:
            leaf["vals"][i] = value
            store.write(pid, leaf)
            return False
        leaf["keys"].insert(i, key)
        leaf["vals"].insert(i, value)
        if len(leaf["keys"]) <= cap:
            store.write(pid, leaf)
            return True
        # split the leaf: the right half gets a new page; the first key of the right half is COPIED up
        mid = (len(leaf["keys"]) + 1) // 2
        new = store.alloc()
        right = {"leaf": True, "keys": leaf["keys"][mid:], "vals": leaf["vals"][mid:], "next": leaf["next"]}
        leaf["keys"], leaf["vals"], leaf["next"] = leaf["keys"][:mid], leaf["vals"][:mid], new
        store.write(pid, leaf)
        store.write(new, right)
        sep, child = right["keys"][0], new
        for level in range(len(path) - 2, -2, -1):
            if level < 0:                                # the root split: the tree grows one level
                root = store.alloc()
                store.write(root, {"leaf": False, "keys": [sep], "children": [path[0][0], child]})
                store.set_root(root)
                return True
            ppid, parent, ci = path[level]
            parent["keys"].insert(ci, sep)
            parent["children"].insert(ci + 1, child)
            if len(parent["keys"]) <= cap:
                store.write(ppid, parent)
                return True
            m = len(parent["keys"]) // 2                 # split an internal node: the middle key MOVES up
            up = parent["keys"][m]
            new = store.alloc()
            right = {"leaf": False, "keys": parent["keys"][m + 1:], "children": parent["children"][m + 1:]}
            parent["keys"], parent["children"] = parent["keys"][:m], parent["children"][:m + 1]
            store.write(ppid, parent)
            store.write(new, right)
            sep, child = up, new
        return True

    def delete(self, key):
        store = self.store
        path = self._descend(key)
        pid, leaf, _ = path[-1]
        i = bisect_left(leaf["keys"], key)
        if i >= len(leaf["keys"]) or leaf["keys"][i] != key:
            return False
        del leaf["keys"][i]
        del leaf["vals"][i]
        store.write(pid, leaf)
        for level in range(len(path) - 1, 0, -1):
            pid, node, _ = path[level]
            if len(node["keys"]) >= self.min:
                break
            ppid, parent, ci = path[level - 1]
            kids = parent["children"]
            left = right = None
            if ci > 0:
                lpid = kids[ci - 1]
                left = store.read(lpid)
                if len(left["keys"]) > self.min:                       # borrow the last entry of the left sibling
                    if node["leaf"]:
                        node["keys"].insert(0, left["keys"].pop())
                        node["vals"].insert(0, left["vals"].pop())
                        parent["keys"][ci - 1] = node["keys"][0]
                    else:
                        node["keys"].insert(0, parent["keys"][ci - 1])
                        node["children"].insert(0, left["children"].pop())
                        parent["keys"][ci - 1] = left["keys"].pop()
                    store.write(lpid, left); store.write(pid, node); store.write(ppid, parent)
                    break
            if ci < len(kids) - 1:
                rpid = kids[ci + 1]
                right = store.read(rpid)
                if len(right["keys"]) > self.min:                      # borrow the first entry of the right sibling
                    if node["leaf"]:
                        node["keys"].append(right["keys"].pop(0))
                        node["vals"].append(right["vals"].pop(0))
                        parent["keys"][ci] = right["keys"][0]
                    else:
                        node["keys"].append(parent["keys"][ci])
                        node["children"].append(right["children"].pop(0))
                        parent["keys"][ci] = right["keys"].pop(0)
                    store.write(rpid, right); store.write(pid, node); store.write(ppid, parent)
                    break
            # merge with a sibling that has exactly the minimum: the right node of the pair is absorbed by the left one
            if left is not None:
                a_pid, a, b_pid, b, s = lpid, left, pid, node, ci - 1
            else:
                a_pid, a, b_pid, b, s = pid, node, rpid, right, ci
            if a["leaf"]:
                a["keys"] += b["keys"]
                a["vals"] += b["vals"]
                a["next"] = b["next"]
            else:
                a["keys"] += [parent["keys"][s]] + b["keys"]
                a["children"] += b["children"]
            del parent["keys"][s]
            del parent["children"][s + 1]
            store.write(a_pid, a)
            store.write(ppid, parent)
            store.free(b_pid)
        root_pid, root, _ = path[0]
        if not root["leaf"] and not root["keys"]:                      # the root has one child left: the tree shrinks
            store.set_root(root["children"][0])
            store.free(root_pid)
        return True

    def range(self, lo, hi):
        out = []
        _, node, _ = self._descend(lo)[-1]
        while True:
            for k, v in zip(node["keys"], node["vals"]):
                if k > hi:
                    return out
                if k >= lo:
                    out.append((k, v))
            if node["next"] is None:
                return out
            node = self.store.read(node["next"])
