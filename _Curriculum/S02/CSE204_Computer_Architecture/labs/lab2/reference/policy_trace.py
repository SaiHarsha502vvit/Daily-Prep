"""Run the deterministic prediction and cache models in Lab 2."""
from collections import OrderedDict


def predict(outcomes, initial):
    predictions = []
    states_after = []
    misses = 0
    state = initial
    for outcome in outcomes:
        prediction = "T" if state >= 2 else "N"
        predictions.append(prediction)
        misses += prediction != outcome
        state = min(3, state + 1) if outcome == "T" else max(0, state - 1)
        states_after.append(state)
    return tuple(predictions), tuple(states_after), misses


def cache_trace(accesses, line_bytes, sets, ways, *, write_back, write_allocate):
    entries = [OrderedDict() for _ in range(sets)]
    hits = []
    read_bytes = write_bytes = 0

    for operation, address in accesses:
        block = address // line_bytes
        lines = entries[block % sets]
        hit = block in lines
        hits.append(hit)
        is_write = operation == "W"
        if is_write and not hit and not write_allocate:
            write_bytes += 1
            continue

        if hit:
            lines.move_to_end(block)
        else:
            if len(lines) == ways:
                _, dirty = lines.popitem(last=False)
                if dirty:
                    write_bytes += line_bytes
            lines[block] = False
            read_bytes += line_bytes

        if is_write:
            if write_back:
                lines[block] = True
            else:
                write_bytes += 1

    return tuple(hits), read_bytes, write_bytes
