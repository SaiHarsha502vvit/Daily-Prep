"""Workloads and MLFQ parameters for the project. Do not edit; check_project.py reads them by name.
A job is Job(name, arrival, bursts) with bursts = [cpu, io, cpu, io, ..., cpu] in ticks (see sched_sim.py)."""
from sched_sim import Job

# levels, per-level time slice, per-level allotment of CPU ticks before demotion (None = bottom level),
# and the boost period S: every S ticks (S, 2S, ...) every job returns to level 0 with a fresh allotment.
PARAMS = {"levels": 3, "quantum": [2, 4, 8], "allotment": [4, 8, None], "boost": 40}

# An interactive job (1 tick of CPU, then 3 ticks of I/O, ten times) mixed with two CPU-bound jobs.
MIXED = [Job("I", 0, [1, 3] * 10 + [1]), Job("C1", 0, [60]), Job("C2", 0, [60])]

# An adversary G computes 1 tick of its 2-tick top-level slice, then does 1 tick of I/O, 50 times,
# hoping to look "interactive" forever. C1 and C2 are honest CPU-bound jobs.
GAMING = [Job("G", 0, [1, 1] * 49 + [1]), Job("C1", 0, [60]), Job("C2", 0, [60])]

# A long CPU-bound job L, and from tick 10 a new 1-tick job arrives EVERY tick for 100 ticks:
# the top queue is never empty, so without a boost L starves until the stream ends.
STARVE = [Job("L", 0, [40])] + [Job(f"S{k}", 10 + k, [1]) for k in range(100)]

WORKLOADS = {"mixed": MIXED, "gaming": GAMING, "starve": STARVE}
