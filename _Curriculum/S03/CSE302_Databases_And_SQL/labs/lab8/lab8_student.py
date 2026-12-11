"""Lab 8 (B3-DB): a small storage engine that survives power failures.  Write your code in this file only.
The lab page explains every task.  Check yourself with:  python check_lab8.py lab8_student.py

You work on a simulated disk (disk.py): look at its docstring first.  The values are integers; a key that was never
written has the value 0.  Keys live on pages: key k is on page k % disk.npages.  A page is a disk.Page with .lsn and .rows.

Log records are dicts that you design, with these names because the grader reads the log:
    {"type": "update", "txn": t, "prev": previous record of t (0 if none), "key": k, "delta": d}
    {"type": "clr",    "txn": t, "prev": ..., "key": k, "delta": -d, "undo_next": the "prev" of the undone update}
    {"type": "commit" | "abort" | "end", "txn": t, "prev": ...}
    {"type": "begin_checkpoint"} and {"type": "end_checkpoint", ...whatever you need...}
You may add fields. disk.append(record) returns the number (LSN) of the record; disk.read_log(lsn) returns it again.
"""


class Engine:
    def __init__(self, disk, frames=4):
        """`frames` is the number of pages your buffer pool may hold in memory. Everything you keep in attributes of
        this object is lost in a power failure; only what you gave to `disk` survives."""
        self.disk = disk
        self.frames = frames
        # Task 1: add whatever you need to remember in memory (the buffer pool, ...)

    # ---- Task 1: a buffer pool that is allowed to write out dirty pages of unfinished transactions (steal) ---------
    def begin(self):
        """Start a transaction and return its number (an int, different from all earlier ones, also after a crash)."""
        raise NotImplementedError("Task 1 (begin) is not written yet")

    def add(self, t, key, delta):
        """Add `delta` to the value of `key`, inside transaction t. Log it first, then change the page in memory."""
        raise NotImplementedError("Task 1 (add) is not written yet")

    def get(self, t, key):
        """The value of key as transaction t sees it (its own changes included). t may be None."""
        raise NotImplementedError("Task 1 (get) is not written yet")

    def put(self, t, key, value):
        """Set key to value. Provided: it is an add."""
        self.add(t, key, value - self.get(t, key))

    # ---- Task 2: commit and abort --------------------------------------------------------------------------------
    def commit(self, t):
        """When this returns, the transaction must survive any power failure. Do not write data pages for that."""
        raise NotImplementedError("Task 2 (commit) is not written yet")

    def abort(self, t):
        """Undo every change of t, newest first, and log each undo step as a compensation record."""
        raise NotImplementedError("Task 2 (abort) is not written yet")

    # ---- Task 3: a fuzzy checkpoint -------------------------------------------------------------------------------
    def checkpoint(self, between=None):
        """Write out the dirty pages without stopping the world. After each page you write, call between() if it is not
        None: the grader uses it to let another transaction work in the middle of your checkpoint."""
        raise NotImplementedError("Task 3 (checkpoint) is not written yet")

    # ---- Task 4: recovery ----------------------------------------------------------------------------------------
    def recover(self):
        """Called on a new Engine after every power failure (and on an empty disk): analysis, redo, undo."""
        raise NotImplementedError("Task 4 (recover) is not written yet")
