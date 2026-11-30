"""Small helpers shared by the Lecture 8 / Lab 5 measurement scripts."""
import resource, os

PAGE = os.sysconf("SC_PAGE_SIZE")

def faults(who=resource.RUSAGE_SELF):
    r = resource.getrusage(who)
    return r.ru_minflt, r.ru_majflt

def status(fields=("VmSize", "VmRSS", "RssAnon", "RssFile"), pid="self"):
    out = {}
    with open(f"/proc/{pid}/status") as f:
        for line in f:
            key, _, rest = line.partition(":")
            if key in fields:
                out[key] = int(rest.split()[0])          # kB
    return out

def rollup(pid="self"):
    out = {}
    with open(f"/proc/{pid}/smaps_rollup") as f:
        for line in f.readlines()[1:]:
            key, _, rest = line.partition(":")
            out[key] = int(rest.split()[0])              # kB
    return out
