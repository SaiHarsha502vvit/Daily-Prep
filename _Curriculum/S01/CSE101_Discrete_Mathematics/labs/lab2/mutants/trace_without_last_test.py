# Wrong on purpose: records only before each iteration, not at the last test
def sum_trace(arr):
    total, trace = 0, []
    for i, x in enumerate(arr):
        trace.append((i, total))
        total += x
    return trace
