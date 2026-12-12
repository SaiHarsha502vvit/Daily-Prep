"""Combine the existing CSE204 trace models into a serial timing budget."""
from pipeline import schedule
from policy_trace import cache_trace, predict
from translation_trace import trace_translations


def evaluate(instructions, branches, data_accesses, page_accesses, resident_pages, config):
    pipeline_cycles, _, _ = schedule(instructions)
    _, _, branch_misses = predict(branches, config["branch_initial"])
    _, read_bytes, write_bytes = cache_trace(
        data_accesses, config["line_bytes"], config["sets"], config["ways"],
        write_back=config["write_back"], write_allocate=config["write_allocate"],
    )
    translations = trace_translations(
        page_accesses, resident_pages, config["tlb_entries"], tagged=config["tagged"],
    )
    walks = translations.count("walk")
    faults = translations.count("fault")
    branch_cycles = branch_misses * config["branch_penalty"]
    cache_cycles = (read_bytes // config["line_bytes"]) * config["fill_cycles"]
    cache_cycles += write_bytes * config["write_byte_cycles"]
    translation_cycles = walks * config["walk_cycles"] + faults * config["fault_cycles"]
    total_cycles = pipeline_cycles + branch_cycles + cache_cycles + translation_cycles
    return {
        "branch_misses": branch_misses,
        "read_bytes": read_bytes,
        "write_bytes": write_bytes,
        "walks": walks,
        "faults": faults,
        "pipeline_cycles": pipeline_cycles,
        "branch_cycles": branch_cycles,
        "cache_cycles": cache_cycles,
        "translation_cycles": translation_cycles,
        "total_cycles": total_cycles,
        "elapsed_ps": total_cycles * config["clock_ps"],
    }
