"""Acceptance checker for the MLFQ project.  Usage:  python3 check_project.py TRACE_FILE [TRACE_FILE ...]

A trace file looks like
    # mlfq-trace v1
    # workload=mixed levels=3 quantum=2,4,8 allotment=4,8,- boost=40
    start,end,job,level
    0,1,I,0
    ...
(one line per run segment: ticks start..end-1 ran `job` at queue `level`; ticks with no line are idle).
The checker rebuilds the schedule tick by tick and verifies the MLFQ rules from the trace alone.
Prints one [PASS]/[FAIL] line per check and RESULT: ALL PASS / SOME FAILED; exit status 0 or 1."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workloads import WORKLOADS

def parse(path):
    meta, rows = {}, []
    for ln, line in enumerate(open(path, encoding="utf8"), 1):
        line = line.strip()
        if not line or line == "start,end,job,level":
            continue
        if line.startswith("#"):
            for kv in line[1:].split():
                if "=" in kv:
                    k, v = kv.split("=", 1); meta[k] = v
            continue
        s, e, job, lv = line.split(",")
        rows.append((int(s), int(e), job, int(lv)))
    allot = [None if a == "-" else int(a) for a in meta["allotment"].split(",")]
    return {"workload": meta["workload"], "levels": int(meta["levels"]),
            "quantum": [int(x) for x in meta["quantum"].split(",")], "allotment": allot,
            "boost": int(meta["boost"])}, rows

def expected_level(cum, allot):
    """Level of a job that has run `cum` ticks since the last boost: the allotments are used up in order."""
    edge = 0
    for L, a in enumerate(allot):
        if a is None or cum < edge + a:
            return L
        edge += a
    return len(allot) - 1

def check(path):
    out = []                                   # (name, ok, detail)
    def rec(name, ok, detail=""): out.append((name, bool(ok), detail))
    try:
        p, rows = parse(path)
        jobs = {j.name: j for j in WORKLOADS[p["workload"]]}
    except Exception as e:
        rec("trace file parses (header, columns, known workload)", False, f"{type(e).__name__}: {e}")
        return out
    rec("trace file parses (header, columns, known workload)", True, f"workload {p['workload']}, {len(rows)} segments")
    bad = [r for r in rows if r[1] <= r[0] or r[2] not in jobs or not 0 <= r[3] < p["levels"]]
    ordered = all(rows[i][1] <= rows[i + 1][0] for i in range(len(rows) - 1))
    rec("segments are well formed, in order and do not overlap", not bad and ordered,
        f"bad row {bad[0]}" if bad else ("" if ordered else "segments overlap or are out of order"))
    if bad or not ordered:
        return out
    end = rows[-1][1] if rows else 0
    run = [None] * end                         # run[t] = (job, level)
    for s, e, j, lv in rows:
        for t in range(s, e):
            run[t] = (j, lv)
    # per-job script: cpu bursts and io bursts
    cpu = {n: j.bursts[0::2] for n, j in jobs.items()}
    io = {n: j.bursts[1::2] for n, j in jobs.items()}
    done = {n: 0 for n in jobs}                # cpu ticks run so far
    burst = {n: 0 for n in jobs}               # index of current cpu burst
    in_burst = {n: 0 for n in jobs}
    block_until = {n: -1 for n in jobs}
    finished = {n: False for n in jobs}
    cum = {n: 0 for n in jobs}                 # ticks since last boost
    S, A, Q0 = p["boost"], p["allotment"], p["quantum"][0]
    err = {k: None for k in ("arrival", "io", "idle", "prio", "level", "extra")}
    wait = {n: 0 for n in jobs}; wait_max_active = {n: 0 for n in jobs}; starve = None
    for t in range(end):
        if S and t > 0 and t % S == 0:
            cum = {n: 0 for n in jobs}
        ready = [n for n, j in jobs.items() if j.arrival <= t and not finished[n] and block_until[n] <= t]
        r = run[t]
        if r is None:
            if ready and not err["idle"]:
                err["idle"] = f"tick {t}: CPU idle but {ready} ready"
            for n in ready: wait[n] += 1
            continue
        n, lv = r
        if n not in ready:
            why = "before its arrival" if jobs[n].arrival > t else ("after it finished" if finished[n] else "while in I/O")
            if not err["arrival"]: err["arrival"] = f"tick {t}: {n} ran {why}"
        lvls = {m: expected_level(cum[m], A) for m in ready}
        if lv != expected_level(cum[n], A) and not err["level"]:
            err["level"] = (f"tick {t}: {n} ran at level {lv} but after {cum[n]} ticks since the last boost "
                            f"the allotments {A} say level {expected_level(cum[n], A)}")
        mn = min(lvls.values()) if lvls else lv
        if lvls.get(n, lv) > mn and not err["prio"]:
            err["prio"] = f"tick {t}: {n} (level {lvls.get(n)}) ran while {min(lvls, key=lvls.get)} was ready at level {mn}"
        for m in ready:
            if m == n: wait[m] = 0; wait_max_active[m] = 0
            else:
                wait[m] += 1; wait_max_active[m] = max(wait_max_active[m], len(ready))
                if S and wait[m] > S + Q0 * wait_max_active[m] and not starve:
                    starve = f"tick {t}: {m} has been ready but not running for {wait[m]} ticks (bound S + q0*active = {S + Q0 * wait_max_active[m]})"
        cum[n] += 1; done[n] += 1; in_burst[n] += 1
        if in_burst[n] == cpu[n][burst[n]]:
            in_burst[n] = 0
            if burst[n] == len(cpu[n]) - 1:
                finished[n] = True
            else:
                block_until[n] = t + 1 + io[n][burst[n]]; burst[n] += 1
    # end-of-trace tests
    total = {n: sum(cpu[n]) for n in jobs}
    short = {n: (done[n], total[n]) for n in jobs if done[n] != total[n]}
    rec("every job gets exactly its CPU time and every job finishes", not short,
        f"(ran, needs): {short}" if short else "")
    rec("no job runs before it arrives, after it finishes, or during its I/O", err["arrival"] is None, err["arrival"] or "")
    rec("the CPU is never idle while a job is ready (work conserving)", err["idle"] is None, err["idle"] or "")
    rec("the job that runs is always at the highest ready level (priority rule)", err["prio"] is None, err["prio"] or "")
    rec("levels follow the allotments, counted over all slices, and reset at each boost", err["level"] is None, err["level"] or "")
    rec("a boost period is declared (boost > 0)", S > 0, "" if S > 0 else "boost=0: nothing returns jobs to the top queue")
    rec("no ready job waits longer than the boost period plus one lap of the top queue", S > 0 and starve is None,
        starve or ("" if S > 0 else "cannot be bounded without a boost"))
    return out

if __name__ == "__main__":
    allok = True
    for path in (sys.argv[1:] or ["trace.txt"]):
        print(f"== {path}")
        for name, ok, detail in check(path):
            allok &= ok
            print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  <- {detail}" if detail else ""))
    print("RESULT:", "ALL PASS" if allok else "SOME FAILED")
    sys.exit(0 if allok else 1)
