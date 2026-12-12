"""Trace a fully associative, least-recently-used TLB."""
from collections import OrderedDict


def trace_translations(accesses, resident_pages, entries, *, tagged):
    tlb = OrderedDict()
    previous_context = None
    outcomes = []
    for context, page in accesses:
        if not tagged and context != previous_context:
            tlb.clear()
        previous_context = context
        key = context, page
        if key in tlb:
            outcomes.append("hit")
            tlb.move_to_end(key)
        elif key in resident_pages:
            outcomes.append("walk")
            if len(tlb) == entries:
                tlb.popitem(last=False)
            tlb[key] = None
        else:
            outcomes.append("fault")
    return tuple(outcomes)
