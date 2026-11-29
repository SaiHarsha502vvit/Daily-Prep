"""Lab 2 starter. Implement both functions; run: python3 check_lab2.py lab2_student.py"""
import multiprocessing as mp

def safe_increment_all(n, workers):
    """Start `workers` processes; each adds 1 to ONE shared counter n times. Return the final value.
    Must be exact. Hint: mp.RawValue("q", 0) for the counter, mp.Lock() to protect it."""
    raise NotImplementedError

def fast_safe_increment_all(n, workers):
    """Same result as above, at least 10x faster, still exact. Hint: how often do you really need the lock?"""
    raise NotImplementedError
