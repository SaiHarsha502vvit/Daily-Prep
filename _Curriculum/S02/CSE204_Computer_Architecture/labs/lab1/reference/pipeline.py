"""Schedule a straight-line trace in the lab's five-stage pipeline."""


def schedule(instructions):
    ex_cycles = []
    stall_cycles = []
    next_ex = 3
    pending_load = None

    for operation, destination, sources in instructions:
        if pending_load is not None and pending_load in sources:
            stall_cycles.append(next_ex)
            next_ex += 1

        ex_cycles.append(next_ex)
        pending_load = destination if operation == "load" and destination != 0 else None
        next_ex += 1

    total_cycles = ex_cycles[-1] + 2 if ex_cycles else 0
    return total_cycles, tuple(ex_cycles), tuple(stall_cycles)
