"""Lab 3 starter. Implement both tasks; run: python3 check_lab3.py lab3_student.py"""
import threading, collections


class BoundedBuffer:
    """A FIFO queue of at most `capacity` items, safe for many producers and many consumers.

    put(x): add x; if the buffer is full, SLEEP until there is room (no spinning).
    get():  remove and return the oldest item; if the buffer is empty, SLEEP until there is one.

    Rules the checker relies on:
      * keep the items in `self.items` (a collections.deque or a list), so the checker can read len(self.items);
      * use threading.Condition (not time.sleep polling);
      * test every condition in a `while` loop, as Section 4 of lecture L05 proves you must.
    """

    def __init__(self, capacity):
        raise NotImplementedError

    def put(self, x):
        raise NotImplementedError

    def get(self):
        raise NotImplementedError


def find_deadlock(wait_for):
    """wait_for maps each thread name to an iterable of the thread names it waits for
    (a thread with nothing to wait for may be missing from the dict or map to an empty list).

    Return a deadlock cycle as a list of distinct nodes [n0, n1, ..., nk-1] such that n0 waits for n1,
    n1 waits for n2, ..., and nk-1 waits for n0 (a single node that waits for itself is [n]).
    Return None if the graph has no cycle. Threads that merely wait for a cycle are NOT part of it.

    Hint: depth-first search that remembers which nodes are on the CURRENT path and which are finished.
    The checker gives you a chain of 5,000 nodes: a recursive solution hits Python's recursion limit,
    so use an explicit stack.
    """
    raise NotImplementedError
