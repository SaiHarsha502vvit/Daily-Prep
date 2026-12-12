"""Starter for the branch prediction and cache policy lab."""


def predict(outcomes, initial):
    """Return (predictions, states_after, mispredictions)."""
    raise NotImplementedError


def cache_trace(accesses, line_bytes, sets, ways, *, write_back, write_allocate):
    """Return (hits, read_bytes, write_bytes)."""
    raise NotImplementedError
