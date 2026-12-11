def run(program, step_limit, step, classify):
    """Trace fetches and classify instruction-cache accesses."""
    pc = 0
    registers = [0] * 32
    visited = []
    while len(visited) < step_limit and pc in program:
        visited.append(pc)
        pc = step(pc, registers, program[pc])

    reason = "no_instruction" if pc not in program else "step_limit"
    return {
        "pc": pc,
        "registers": registers,
        "visited": visited,
        "cache_hits": classify(visited, 8, 2),
        "reason": reason,
    }
