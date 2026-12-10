#!/usr/bin/env python3
"""Lab 5 helper: build a tree with your BPlusTree and print its pages, level by level.

    python show_tree.py lab5_student.py CAPACITY KEY [KEY ...]       insert the keys in this order
    python show_tree.py lab5_student.py CAPACITY KEY ... --delete K [K ...]   then delete these keys
"""
import importlib.util
import os
import sys

sys.dont_write_bytecode = True


def show(store, title):
    pages = store._pages
    level = [store.get_root()]
    print(title)
    depth = 1
    while level:
        row = []
        for pid in level:
            node = pages[pid]
            row.append("p%d%s %s" % (pid, "" if node["leaf"] else "*", node["keys"]) + (" -> p%s" % node["next"] if node["leaf"] and node["next"] else ""))
        print("  level %d: " % depth + "   ".join(row))
        level = [c for pid in level if not pages[pid]["leaf"] for c in pages[pid]["children"]]
        depth += 1


def main(argv):
    if len(argv) < 4:
        print(__doc__)
        return 2
    path = os.path.abspath(argv[1])
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location("student", path)
    student = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(student)
    from lab5_support import PageStore
    store = PageStore(int(argv[2]))
    tree = student.BPlusTree(store)
    rest = argv[3:]
    deletes = []
    if "--delete" in rest:
        i = rest.index("--delete")
        rest, deletes = rest[:i], rest[i + 1:]
    for k in rest:
        tree.insert(int(k), "v" + k)
        show(store, "after insert %s:" % k)
    for k in deletes:
        tree.delete(int(k))
        show(store, "after delete %s:" % k)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
