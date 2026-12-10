"""Lab 7 (B3-DB): transactions.  Write your code in this file only.  The lab page explains every task.

Check yourself with:  python check_lab7.py lab7_student.py
"""


# ------------------------------------------------------------------------------------------ Part A: on paper, in code

def conflict_graph(schedule):
    """Task 1. `schedule` is a list of steps (transaction, op, item) with op 'r' or 'w', in the order they happened.
    Return the set of arrows (a, b): some step of a comes before a conflicting step of another transaction b."""
    raise NotImplementedError("Task 1 (conflict_graph) is not written yet")


def serial_order(schedule):
    """Task 2. A list with every transaction of the schedule exactly once, in an order that respects all arrows of the
    conflict graph; None if there is no such order."""
    raise NotImplementedError("Task 2 (serial_order) is not written yet")


def is_visible(version, snapshot, status, me):
    """Task 3. Does a transaction see this row version?
      version  = (creator, ender): transaction numbers; ender is None if nobody has ended the version
      snapshot = (low, high, running): every number below `low` was finished when the snapshot was taken, every number
                 from `high` on had not started, and `running` is the set of those still at work in between
      status   = a function: status(x) is 'committed', 'aborted' or 'running', as of NOW (not as of the snapshot)
      me       = the reader's own transaction number: it sees its own changes
    """
    raise NotImplementedError("Task 3 (is_visible) is not written yet")


# ------------------------------------------------------------------------------------------ Part B: a lock manager

class LockManager:
    """Task 4. Shared ('S') and exclusive ('X') locks with first-come-first-served waiting and deadlock detection.
    The exact rules are on the lab page."""

    def __init__(self):
        raise NotImplementedError("Task 4 (LockManager) is not written yet")

    def acquire(self, t, item, mode):
        """Return 'granted', 'wait' or 'deadlock'."""
        raise NotImplementedError("Task 4 (LockManager.acquire) is not written yet")

    def release_all(self, t):
        """Transaction t ends. Return the list of requests (transaction, item, mode) that are granted because of it."""
        raise NotImplementedError("Task 4 (LockManager.release_all) is not written yet")


# ------------------------------------------------------------------------------------------ Part C: real sessions
# `session.run(sql)` runs one statement and returns its rows as lists of text (None for NULL).
# A failed statement raises an exception with the attribute .sqlstate, for example '40001' or '40P01'.
# Each function starts with no transaction open and must leave none open, whatever happens.

def transfer(session, source, target, amount):
    """Task 5. Move `amount` from account `source` to account `target`: table account(id, balance).
    Return True if it was done, False if the source has too little money. A balance must never become negative."""
    raise NotImplementedError("Task 5 (transfer) is not written yet")


def sign_off(session, doctor):
    """Task 6. Take a doctor off call: table doctor(name, on_call). At least one doctor must stay on call.
    Return True if the doctor is now off call, False if that was not possible."""
    raise NotImplementedError("Task 6 (sign_off) is not written yet")


def book_seat(session, event, holder):
    """Task 7. Book one seat: tables event(id, capacity) and seat(event_id, holder). Never more seats than capacity.
    Return True if booked, False if the event is full."""
    raise NotImplementedError("Task 7 (book_seat) is not written yet")
