#!/usr/bin/env python3
"""Checker for the B2-ADS project "Build planner".

  python check_project.py [BuildPlanner.java] [--quick] [--measure]

Copies your BuildPlanner.java and the provided Planner.java, Schedule.java, OpCounter.java and ProjectRun.java into a
temporary folder, compiles them (javac -d, so no .class file lands next to your source), and runs your planner on
hand-made and generated task files, one JVM per group of cases (-Xss1m, -Xmx1500m). Every answer is verified by a
CERTIFICATE computed here, independently of your code:
  cycles    compared with an independent iterative strongly-connected-components computation
  order     a permutation of all tasks in which every task follows all its dependencies
  critical  length equal to an independent longest-path computation; the chain is a real chain of that length
  schedule  valid (dependencies, worker numbers, no overlap) AND equal, task by task, to the schedule of the list
            scheduling rule stated on the project page, implemented independently here; Graham's inequality
            k*makespan <= work + (k-1)*critical_path is checked as well
  hashing   probes counted by OpCounter.probe() stay within PROBE_FACTOR per name operation (no wall-clock time)
Prints one [PASS]/[FAIL] line per check, then RESULT: ALL PASS or RESULT: SOME FAILED (exit code 0 / 1).
--quick uses smaller "large" inputs; --measure prints the operation-count table of the report instead of checking.
"""
import heapq
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_tasks  # noqa: E402

JVM_FLAGS = ["-Xss1m", "-Xmx1500m"]
TIMEOUT = 900            # seconds per group; it only stops endless loops, nothing is judged by time
PROBE_FACTOR = 8         # allowed hash probes per name operation (the reference solution needs about 2)
PROVIDED = ["Planner.java", "Schedule.java", "OpCounter.java", "ProjectRun.java"]
STAGES = "load,cycles,order,critical,schedule"
SAMPLE = """# a small build
fetch 2
gen 3 fetch
compile_a 5 gen
compile_b 4 gen
compile_c 6 fetch
link 2 compile_a compile_b compile_c
test 7 link
docs 3 gen
package 1 test docs
"""


# ------------------------------------------------------------------ the task model, built independently here
class Model:
    def __init__(self, text):
        self.names, self.dur, self.deps_n = [], [], []
        for line in text.splitlines():
            t = line.split()
            if not t or t[0].startswith("#"):
                continue
            self.names.append(t[0])
            self.dur.append(int(t[1]))
            self.deps_n.append(t[2:])
        self.n = len(self.names)
        self.idx = {nm: i for i, nm in enumerate(self.names)}
        self.pred = [[self.idx[d] for d in ds] for ds in self.deps_n]
        self.succ = [[] for _ in range(self.n)]
        for v, ps in enumerate(self.pred):
            for u in ps:
                self.succ[u].append(v)
        self.work = sum(self.dur)
        self.ops = self.n + sum(len(d) for d in self.deps_n)
        self._topo = 0

    def cyclic_groups(self):
        """Independent iterative Tarjan: the set of frozensets of names of every SCC with > 1 task or a self-loop."""
        n, succ = self.n, self.succ
        index, low, on = [-1] * n, [0] * n, [False] * n
        stack, out, counter = [], set(), 0
        for r in range(n):
            if index[r] != -1:
                continue
            work = [(r, 0)]
            index[r] = low[r] = counter
            counter += 1
            stack.append(r)
            on[r] = True
            while work:
                v, i = work.pop()
                if i < len(succ[v]):
                    work.append((v, i + 1))
                    w = succ[v][i]
                    if index[w] == -1:
                        index[w] = low[w] = counter
                        counter += 1
                        stack.append(w)
                        on[w] = True
                        work.append((w, 0))
                    elif on[w]:
                        low[v] = min(low[v], index[w])
                else:
                    if work:
                        u = work[-1][0]
                        low[u] = min(low[u], low[v])
                    if low[v] == index[v]:
                        comp = []
                        while True:
                            w = stack.pop()
                            on[w] = False
                            comp.append(w)
                            if w == v:
                                break
                        if len(comp) > 1 or v in succ[v]:
                            out.add(frozenset(self.names[c] for c in comp))
        return out

    def topo(self):
        if self._topo == 0:
            indeg = [len(p) for p in self.pred]
            q = [v for v in range(self.n) if indeg[v] == 0]
            for v in q:
                for w in self.succ[v]:
                    indeg[w] -= 1
                    if indeg[w] == 0:
                        q.append(w)
            self._topo = q if len(q) == self.n else None
        return self._topo

    def critical(self):
        f = [0] * self.n
        for v in self.topo():
            f[v] = self.dur[v] + max((f[u] for u in self.pred[v]), default=0)
        return max(f, default=0)

    def list_schedule(self, k):
        """The rule of the project page. Returns (makespan, start time by task index)."""
        rank = [0] * self.n
        for v in reversed(self.topo()):
            rank[v] = self.dur[v] + max((rank[w] for w in self.succ[v]), default=0)
        rem = [len(p) for p in self.pred]
        ready = [(-rank[v], v) for v in range(self.n) if rem[v] == 0]
        heapq.heapify(ready)
        free = list(range(min(k, max(self.n, 1))))      # a sorted list is a valid min-heap
        running, start, now, makespan = [], [0] * self.n, 0, 0
        while True:
            while ready and free:
                _, v = heapq.heappop(ready)
                w = heapq.heappop(free)
                start[v] = now
                heapq.heappush(running, (now + self.dur[v], w, v))
            if not running:
                break
            now = running[0][0]
            while running and running[0][0] == now:
                fin, w, v = heapq.heappop(running)
                makespan = max(makespan, fin)
                heapq.heappush(free, w)
                for s in self.succ[v]:
                    rem[s] -= 1
                    if rem[s] == 0:
                        heapq.heappush(ready, (-rank[s], s))
        return makespan, start


# ------------------------------------------------------------------ running the student's planner
def strip(src):
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    src = re.sub(r"//[^\n]*", " ", src)
    return re.sub(r'"(\\.|[^"\\])*"', '""', src)


def rule_violations(src):
    code = strip(src)
    bad = []
    for pat, label in [(r"\b(Hash|LinkedHash|Tree|Concurrent|Identity|Weak|Enum)(Map|Set)\b", "a java.util hash map/set/tree map"),
                       (r"\bHashtable\b", "Hashtable"), (r"\b(Map|Set|SortedMap|NavigableMap|NavigableSet)\b", "Map/Set types"),
                       (r"\bCollectors\b", "stream collectors"),
                       (r"\bThread\b", "Thread"), (r"\bExecutor\w*\b", "executors"), (r"\bForkJoin\w*\b", "fork/join"),
                       (r"\bparallelStream\b|\.parallel\s*\(", "parallel streams"),
                       (r"\bjava\.lang\.reflect\b|\bsetAccessible\b|\bgetDeclaredField\b|\bClass\.forName\b", "reflection")]:
        if re.search(pat, code):
            bad.append(label)
    return bad


class Runner:
    def __init__(self, student_src, work):
        self.work = work
        self.src = student_src
        self.java = shutil.which("java")
        self.n_runs = 0

    def compile(self):
        for f in PROVIDED:
            shutil.copy(os.path.join(HERE, f), os.path.join(self.work, f))
        with open(os.path.join(self.work, "BuildPlanner.java"), "w", encoding="utf-8") as f:
            f.write(self.src)
        os.makedirs(os.path.join(self.work, "classes"), exist_ok=True)
        try:
            c = subprocess.run([shutil.which("javac"), "-encoding", "UTF-8", "-nowarn", "-d", os.path.join(self.work, "classes")]
                               + PROVIDED + ["BuildPlanner.java"], cwd=self.work, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            return False, "javac timed out"
        msg = (c.stdout + c.stderr).strip()
        return c.returncode == 0, (msg.splitlines() or ["compile error"])[0]

    def run(self, cases, stages=STAGES):
        """cases: list of (text, ks). Returns a list of parsed result dicts, or raises RuntimeError."""
        self.n_runs += 1
        inp = os.path.join(self.work, "in%d.txt" % self.n_runs)
        outp = os.path.join(self.work, "out%d.txt" % self.n_runs)
        with open(inp, "w", encoding="utf-8", newline="") as f:
            for text, ks in cases:
                f.write("### k=%s\n" % ",".join(str(k) for k in ks))
                f.write(text if text.endswith("\n") or not text else text + "\n")
        cmd = [self.java] + JVM_FLAGS + ["-cp", os.path.join(self.work, "classes"), "ProjectRun", inp, "--stages", stages, "--full"]
        try:
            with open(outp, "w", encoding="utf-8") as fo:
                r = subprocess.run(cmd, cwd=self.work, stdout=fo, stderr=subprocess.PIPE, text=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            raise RuntimeError("timed out after %d s (an endless loop?)" % TIMEOUT)
        res = parse_output(outp)
        if len(res) < len(cases) or not res[-1].get("end"):
            err = (r.stderr.strip().splitlines() or ["no output"])[-1]
            raise RuntimeError("the JVM stopped early: " + err[:150])
        return res


def parse_output(path):
    res, cur = [], None
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n")
            tag, _, rest = line.partition(" ")
            if tag == "CASE":
                cur = {"err": {}, "stat": {}, "cycles": [], "order": None, "crit": None, "chain": None, "sched": {}, "end": False}
                res.append(cur)
            elif cur is None:
                continue
            elif tag == "TASKS":
                cur["tasks"] = int(rest)
            elif tag == "WORK":
                cur["work"] = int(rest)
            elif tag == "CYCLE":
                cur["cycles"].append(rest.split())
            elif tag == "CYCLES":
                cur["cycles_n"] = int(rest)
            elif tag == "ORDER":
                cur["order"] = "none" if rest == "none" else rest.split()
            elif tag == "CRITICAL":
                cur["crit"] = int(rest)
            elif tag == "CHAIN":
                cur["chain"] = "none" if rest == "none" else rest.split()
            elif tag == "SCHEDULE":
                k, _, m = rest.partition(" ")
                cur["sched"][int(k)] = (None if m == "none" else int(m), [])
                cur["last_k"] = int(k)
            elif tag == "S":
                nm, w, s = rest.split()
                cur["sched"][cur["last_k"]][1].append((nm, int(w), int(s)))
            elif tag == "STAT":
                parts = rest.split()
                key = parts[0] if parts[0] != "schedule" else "schedule " + parts[1].split("=")[1]
                cur["stat"][key] = dict(p.split("=") for p in parts[1:] if "=" in p)
            elif tag == "ERROR":
                stage, _, r2 = rest.partition(" ")
                if stage == "schedule":
                    kk, _, r2 = r2.partition(" ")
                    stage = "schedule " + kk
                cls, _, msg = r2.partition(" ")
                cur["err"][stage] = (cls, msg)
            elif tag == "END":
                cur["end"] = True
    return res


# ------------------------------------------------------------------ certificates (None = fine, text = the first problem)
def stage_error(res, stage):
    e = res["err"].get(stage)
    return "%s: %s" % (e[0], e[1][:100]) if e else None


def v_load(model, res):
    e = stage_error(res, "load")
    if e:
        return "load threw " + e
    if res.get("tasks") != model.n:
        return "taskCount %s, expected %d" % (res.get("tasks"), model.n)
    if res.get("work") != model.work:
        return "totalWork %s, expected %d" % (res.get("work"), model.work)
    return None


def v_probes(model, res):
    e = v_load(model, res)
    if e:
        return e
    probes = int(res["stat"]["load"]["probes"])
    if probes == 0:
        return "no probes were counted: call OpCounter.probe() for every slot or chain node you inspect"
    if probes > PROBE_FACTOR * model.ops + 100:
        return "%d probes for %d name operations (%.1f per operation, limit %d)" % (probes, model.ops, probes / model.ops, PROBE_FACTOR)
    return None


def v_cycles(model, res):
    e = stage_error(res, "cycles")
    if e:
        return "cycles() threw " + e
    got = res["cycles"]
    if len(got) != res.get("cycles_n", -1):
        return "inconsistent output"
    exp = model.cyclic_groups()
    seen, gs = set(), set()
    for g in got:
        for nm in g:
            if nm not in model.idx:
                return "reported name %r is not a task" % nm
            if nm in seen:
                return "task %s appears in two reported components" % nm
            seen.add(nm)
        gs.add(frozenset(g))
    for g in gs - exp:
        return "reported %d task(s) %s as a cycle component, but they are not exactly one strongly connected component with a cycle" % (len(g), sorted(g)[:4])
    for g in exp - gs:
        return "missed a cyclic component of %d task(s), for example %s" % (len(g), sorted(g)[:4])
    return None


def v_order(model, res):
    e = stage_error(res, "order")
    if e:
        return "buildOrder() threw " + e
    o = res["order"]
    if model.topo() is None:
        return None if o == "none" else "the dependencies are cyclic: buildOrder() must return null"
    if o == "none" or o is None:
        return "buildOrder() returned null for an acyclic build"
    if len(o) != model.n or len(set(o)) != model.n or any(x not in model.idx for x in o):
        return "the order is not a permutation of the %d tasks (it has %d entries, %d distinct)" % (model.n, len(o), len(set(o)))
    pos = {nm: i for i, nm in enumerate(o)}
    for v in range(model.n):
        for u in model.pred[v]:
            if pos[model.names[u]] >= pos[model.names[v]]:
                return "%s comes before its dependency %s" % (model.names[v], model.names[u])
    return None


def v_critical(model, res):
    e = stage_error(res, "critical")
    if e:
        return "critical path threw " + e
    if model.topo() is None:
        if res["crit"] == -1 and res["chain"] == "none":
            return None
        return "cyclic build: expected length -1 and a null chain, got length %s" % res["crit"]
    want = model.critical()
    if res["crit"] != want:
        return "critical path length %s, expected %d" % (res["crit"], want)
    ch = res["chain"]
    if ch in (None, "none"):
        return "criticalChain() returned null for an acyclic build"
    if any(x not in model.idx for x in ch):
        return "the chain contains an unknown task"
    for a, b in zip(ch, ch[1:]):
        if model.idx[a] not in model.pred[model.idx[b]]:
            return "chain step %s -> %s: %s is not a dependency of %s" % (a, b, a, b)
    total = sum(model.dur[model.idx[x]] for x in ch)
    if total != want:
        return "the chain's durations add up to %d, not %d" % (total, want)
    return None


def v_schedule(model, res, k):
    e = stage_error(res, "schedule %d" % k)
    if e:
        return "schedule(%d) threw %s" % (k, e)
    if k not in res["sched"]:
        return "no schedule output for k=%d" % k
    mk, rows = res["sched"][k]
    if model.topo() is None:
        return None if mk is None else "cyclic build: schedule must return null"
    if mk is None:
        return "schedule(%d) returned null for an acyclic build" % k
    if len(rows) != model.n or len({r[0] for r in rows}) != model.n:
        return "schedule has %d rows for %d tasks (every task exactly once)" % (len(rows), model.n)
    start, per_worker = {}, {}
    for nm, w, s in rows:
        if nm not in model.idx:
            return "unknown task %s" % nm
        if not 0 <= w < k:
            return "task %s on worker %d, but there are only %d workers (0..%d)" % (nm, w, k, k - 1)
        if s < 0:
            return "task %s starts at a negative time" % nm
        start[nm] = s
        per_worker.setdefault(w, []).append((s, model.dur[model.idx[nm]], nm))
    for v in range(model.n):
        for u in model.pred[v]:
            if start[model.names[v]] < start[model.names[u]] + model.dur[u]:
                return "%s starts at %d, before its dependency %s finishes (%d)" % (
                    model.names[v], start[model.names[v]], model.names[u], start[model.names[u]] + model.dur[u])
    for w, lst in per_worker.items():
        lst.sort()
        for (s1, d1, n1), (s2, d2, n2) in zip(lst, lst[1:]):
            if s1 + d1 > s2:
                return "worker %d runs %s and %s at the same time" % (w, n1, n2)
    real = max((start[model.names[v]] + model.dur[v] for v in range(model.n)), default=0)
    if mk != real:
        return "reported makespan %d, but the last task finishes at %d" % (mk, real)
    # Graham (1966): every list schedule satisfies  makespan <= work/k + (1 - 1/k) * critical path
    cp = model.critical()
    if k * mk > model.work + (k - 1) * cp:
        return "makespan %d exceeds work/k + (1-1/k)*critical path = %.1f: a worker idled while a task was ready" % (
            mk, model.work / k + (1 - 1 / k) * cp)
    want_mk, want_start = model.list_schedule(k)
    for v in range(model.n):
        if start[model.names[v]] != want_start[v]:
            return "the stated rule starts %s at %d, you start it at %d (makespan: rule %d, yours %d)" % (
                model.names[v], want_start[v], start[model.names[v]], want_mk, mk)
    return None


# ------------------------------------------------------------------ the inputs
def mk_case(name, text, ks=(1,)):
    return (name, Model(text), list(ks), text)


def hand_cases():
    forward = "app 3 lib util\nlib 2 core\nutil 4 core\ncore 5\n"
    messy = "# comment\n\n  a\t2  \r\nb 3 a\r\n   \n#another\nc 1 a b a\r\n"
    dup_deps = "x 2\ny 3 x x x\n"
    cyc = ("a 1 c\nb 1 a\nc 1 b\n"                  # a cycle of three
           "s 2 s\n"                                 # a task that depends on itself
           "p 1 q\nq 1 p r\nr 1 q\n"                 # two cycles sharing task q: one component {p, q, r}
           "down 3 a p\n"                            # depends on cycles but is on none
           "free1 4\nfree2 5 free1\n")
    two_cycles = "u 1 v\nv 1 u\nw 1 x\nx 1 w\nafter 2 u w\n"
    chain3 = "a 4\nb 3 a\nc 2 b\n"
    fan = "".join("t%d 3\n" % i for i in range(10)) + "end 1 " + " ".join("t%d" % i for i in range(10)) + "\n"
    ties = "".join("u%d 1\n" % i for i in range(6)) + "j 2 u0 u1 u2\nl 2 u3 u4 u5\nz 1 j l\n"
    return [
        mk_case("sample", SAMPLE, (1, 2, 3, 4)),
        mk_case("forward-references", forward, (1, 2, 8)),
        mk_case("whitespace-crlf-comments", messy, (1, 2)),
        mk_case("repeated-dependency", dup_deps, (1, 2)),
        mk_case("single-task", "only 7\n", (1, 3)),
        mk_case("empty-file", "", (1, 2)),
        mk_case("cycles-and-self-loop", cyc, (1, 2)),
        mk_case("two-separate-cycles", two_cycles, (2,)),
        mk_case("chain-k-larger-than-width", chain3, (1, 5)),
        mk_case("fan-in-k-1-and-large", fan, (1, 3, 10, 50)),
        mk_case("equal-priorities", ties, (1, 2, 3, 6)),
    ]


ERR_CASES = {
    "dup": [("gen", "fetch 1\ngen 2 fetch\ngen 3\n"), ("a", "a 1\nb 2 a\nc 1\na 5\n")],
    "missing": [("nosuch", "a 1 nosuch\n"), ("ghost", "a 1\nb 2 a\nc 3 b ghost\n"), ("zeta", "a 1 b\nb 2 zeta\n")],
    "duration": [("zero", "ok 1\nzero 0 ok\n"), ("neg", "neg -3\n"), ("text", "text abc\n"),
                 ("real", "real 2.5\n"), ("lonely", "fine 1\nlonely\n")],
}


def random_small_cases(count, seed):
    rng = random.Random(seed)
    out = []
    for i in range(count):
        n = rng.randint(1, 40)
        kind = rng.choice(["dag", "dag", "layered"])
        cyc = rng.choice([0, 0, 1, 2, 3])
        names, dur, dep = gen_tasks.make(kind, n, seed=seed * 1000 + i, deps=rng.randint(1, 4), window=rng.choice([3, 8, 50]),
                                         depth=rng.randint(1, 6), maxdur=rng.choice([1, 3, 9, 50]), cycles=cyc,
                                         cycle_len=rng.randint(1, 5))
        text = gen_tasks.render(names, dur, dep, True, seed * 1000 + i)
        out.append(mk_case("random-%d(n=%d,%s,cycles=%d)" % (i, n, kind, cyc), text, rng.sample([1, 2, 3, 4, 7, 20], 3)))
    return out


def tie_cases(count, seed):
    rng = random.Random(seed)
    out = []
    for i in range(count):
        n = rng.randint(50, 300)
        names, dur, dep = gen_tasks.make("dag", n, seed=seed * 77 + i, deps=3, window=rng.choice([5, 20, 60]),
                                         maxdur=rng.choice([1, 1, 2]))
        out.append(mk_case("ties-%d(n=%d)" % (i, n), gen_tasks.render(names, dur, dep, True, i), [1, 2, 4, 9]))
    return out


def big_case(name, kind, n, seed, ks, **kw):
    names, dur, dep = gen_tasks.make(kind, n, seed=seed, **kw)
    return mk_case(name, gen_tasks.render(names, dur, dep, True, seed), ks)


# ------------------------------------------------------------------ the checks
class Checker:
    def __init__(self, runner, quick):
        self.runner, self.quick = runner, quick
        self.cache = {}

    def group(self, key, builder, stages=STAGES):
        if key not in self.cache:
            try:
                cases = builder()
                res = self.runner.run([(c[3], c[2]) for c in cases], stages)
                self.cache[key] = ([(c[0], c[1], c[2]) for c in cases], res, None)
            except RuntimeError as e:
                self.cache[key] = (None, None, str(e))
        return self.cache[key]

    def verify(self, key, builder, per_case, ok_text, stages=STAGES):
        cases, res, err = self.group(key, builder, stages)
        if err:
            return False, err
        for (name, model, ks), r in zip(cases, res):
            msg = stage_error(r, "load") and "load threw " + stage_error(r, "load")
            msg = msg or per_case(model, r, ks)
            if msg:
                return False, "case %s: %s" % (name, msg)
        return True, ok_text

    @staticmethod
    def per_k(model, r, ks):
        for k in ks:
            m = v_schedule(model, r, k)
            if m:
                return "k=%d: %s" % (k, m)
        return None

    def err_check(self, kind):
        want = ERR_CASES[kind]
        for token, text in want:
            try:
                r = self.runner.run([(text, [1])], "load")[0]
            except RuntimeError as e:
                return False, str(e)
            e = r["err"].get("load")
            if not e:
                return False, "input %r: no exception (the input is invalid)" % text[:40]
            if e[0] != "IllegalArgumentException":
                return False, "input %r: %s instead of IllegalArgumentException (%s)" % (text[:40], e[0], e[1][:80])
            if token not in e[1]:
                return False, "input %r: the message %r does not contain %r" % (text[:40], e[1][:80], token)
        return True, "%d invalid inputs rejected with IllegalArgumentException naming the culprit" % len(want)

    def sample_values(self):
        cases, res, err = self.group("hand", hand_cases)
        if err:
            return False, err
        r = res[0]
        if stage_error(r, "load"):
            return False, "load threw " + stage_error(r, "load")
        if r.get("crit") != 20:
            return False, "the sample's critical path is 20, got %s" % r.get("crit")
        got = {k: r["sched"].get(k, (None,))[0] for k in (1, 2, 3, 4)}
        if got != {1: 33, 2: 22, 3: 20, 4: 20}:
            return False, "sample makespans for k=1,2,3,4 should be 33, 22, 20, 20; got %s" % got
        return True, "critical path 20; makespans 33, 22, 20, 20 for k = 1, 2, 3, 4"

    def checks(self):
        n_big = 1000000 if not self.quick else 200000
        n_mid = 300000 if not self.quick else 100000
        rnd = lambda: random_small_cases(150, 11)
        ties = lambda: tie_cases(25, 5)
        hash_b = lambda: [big_case("random-names", "dag", n_mid, 21, [4], deps=3, window=200)]

        def coll_b():
            names, dur, dep = gen_tasks.make("names", 32768, seed=3, deps=2, window=100)
            return [mk_case("equal-hashCode-names", gen_tasks.render(names, dur, dep, True, 3), [4])]

        def ring_b():
            return [big_case("ring-%d" % n_mid, "ring", n_mid, 5, [2]),
                    big_case("dag-with-20-long-cycles", "dag", n_mid, 6, [3], deps=2, window=100, cycles=20, cycle_len=1500)]

        chain_b = lambda: [big_case("chain-%d" % n_big, "chain", n_big, 1, [1, 3])]
        layer_b = lambda: [big_case("layered-%d" % n_big, "layered", n_big, 8, [8, 1000], deps=3, depth=1000)]
        wide_b = lambda: [big_case("wide", "wide", 100001, 2, [7, 1000])]
        V = self.verify

        def big_schedule():
            a = V("layer", layer_b, self.per_k, "x")
            b = V("wide", wide_b, self.per_k, "x")
            if not a[0]:
                return a
            if not b[0]:
                return b
            return True, "%d tasks with k = 8, 1000 and a 100,000-dependency line with k = 7, 1000: certified" % n_big

        return [
            ("M1 load: forward references, CRLF, tabs, comments, empty file, repeated dependencies",
             lambda: V("hand", hand_cases, lambda m, r, ks: v_load(m, r), "11 hand-made files parsed: counts and total work agree")),
            ("M1 errors: a duplicate task name raises IllegalArgumentException naming it", lambda: self.err_check("dup")),
            ("M1 errors: a dependency naming no task raises IllegalArgumentException naming it", lambda: self.err_check("missing")),
            ("M1 errors: a duration that is not a positive integer raises IllegalArgumentException naming the task",
             lambda: self.err_check("duration")),
            ("M1 hashing: %d tasks with random names, at most %d probes per name operation" % (n_mid, PROBE_FACTOR),
             lambda: V("hash", hash_b, lambda m, r, ks: v_probes(m, r), "probes within the bound", "load")),
            ("M1 hashing: 32,768 task names with the SAME String.hashCode, at most %d probes per name operation" % PROBE_FACTOR,
             lambda: V("coll", coll_b, lambda m, r, ks: v_probes(m, r), "probes within the bound", "load")),
            ("M2 cycles: self-dependency, two cycles sharing a task, separate cycles, tasks below a cycle (hand-made)",
             lambda: V("hand", hand_cases, lambda m, r, ks: v_cycles(m, r), "components equal the independent SCCs")),
            ("M2 cycles: 150 random small graphs with injected cycles, components certified",
             lambda: V("rnd", rnd, lambda m, r, ks: v_cycles(m, r), "150 graphs: reported components = independent SCCs")),
            ("M2 cycles: one cycle through %d tasks, and %d tasks with 20 long injected cycles (-Xss1m)" % (n_mid, n_mid),
             lambda: V("ring", ring_b, lambda m, r, ks: v_cycles(m, r), "components certified, no stack overflow")),
            ("M3 order: valid topological order on 150 random graphs (null for the cyclic ones)",
             lambda: V("rnd", rnd, lambda m, r, ks: v_order(m, r), "every dependency comes before its dependants")),
            ("M3 critical path: length = independent longest path, chain is a real chain of that length (150 graphs)",
             lambda: V("rnd", rnd, lambda m, r, ks: v_critical(m, r), "150 random graphs certified")),
            ("M3 deep chain of %d tasks: components, order and critical path without recursion (-Xss1m)" % n_big,
             lambda: V("chain", chain_b, lambda m, r, ks: v_cycles(m, r) or v_order(m, r) or v_critical(m, r),
                       "no stack overflow; answers certified")),
            ("M3 large DAG of %d tasks, depth 1000: order and critical path" % n_big,
             lambda: V("layer", layer_b, lambda m, r, ks: v_order(m, r) or v_critical(m, r), "certified")),
            ("M4 schedule: the sample build gives makespans 33, 22, 20, 20 for k = 1..4", self.sample_values),
            ("M4 schedule: hand-made files, k = 1 up to 50 (k larger than the width), valid, equal to the stated rule, within Graham's inequality",
             lambda: V("hand", hand_cases, self.per_k, "11 files, every k certified")),
            ("M4 schedule: 150 random small graphs, 3 values of k each, start times equal the stated rule",
             lambda: V("rnd", rnd, self.per_k, "450 schedules certified")),
            ("M4 schedule: 25 graphs with unit durations (many equal priorities: the tie-break matters)",
             lambda: V("ties", ties, self.per_k, "100 schedules certified")),
            ("M4 schedule: %d tasks and a sink with 100,000 dependencies on one line" % n_big, big_schedule),
        ]


def measure(runner):
    """The table of the report: operation counts on generated DAGs of growing size (k = 4)."""
    print("%-8s %-8s %-11s %-10s %-9s %-9s %-9s %-10s %s" % (
        "n", "m", "names+deps", "probes/op", "cyc e/m", "ord e/m", "crit e/m", "sched e/m", "heap ops/n"))
    for n in (1000, 4000, 16000, 64000, 256000):
        names, dur, dep = gen_tasks.make("dag", n, seed=1, deps=3, window=100)
        text = gen_tasks.render(names, dur, dep, True, 1)
        model = Model(text)
        r = runner.run([(text, [4])])[0]
        m = sum(len(d) for d in dep)
        st = r["stat"]
        print("%-8d %-8d %-11d %-10.2f %-9.2f %-9.2f %-9.2f %-10.2f %.2f" % (
            n, m, model.ops, int(st["load"]["probes"]) / model.ops, int(st["cycles"]["edges"]) / m,
            int(st["order"]["edges"]) / m, int(st["critical"]["edges"]) / m,
            int(st["schedule 4"]["edges"]) / m, int(st["schedule 4"]["heap"]) / n))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quick = "--quick" in sys.argv
    student = args[0] if args else os.path.join(HERE, "BuildPlanner.java")
    if not shutil.which("javac") or not shutil.which("java"):
        print("javac/java not found on the PATH: install a JDK 8 or newer")
        return 2
    try:
        with open(student, encoding="utf-8") as f:
            src = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print("cannot read %s: %s" % (student, e))
        return 2
    results = []
    bad = rule_violations(src)
    results.append(("Rules: no java.util hash map/set/tree map or Map/Set types, no threads, no reflection", not bad,
                    "ok" if not bad else "found " + ", ".join(bad)))
    work = tempfile.mkdtemp(prefix="buildplanner_")
    try:
        runner = Runner(src, work)
        ok, msg = runner.compile()
        if not ok:
            results.append(("Compile BuildPlanner.java with the provided classes", False, msg))
        elif "--measure" in sys.argv:
            measure(runner)
            return 0
        else:
            results.append(("Compile BuildPlanner.java with the provided classes", True, "ok"))
            ck = Checker(runner, quick)
            for title, fn in ck.checks():
                try:
                    good, detail = fn()
                except Exception as e:      # a bug in the checker must not look like a pass
                    good, detail = False, "checker error: %r" % (e,)
                results.append((title, good, detail))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    for title, good, detail in results:
        print(("[%s] %s: %s" % ("PASS" if good else "FAIL", title, detail)).encode("ascii", "replace").decode())
    allok = all(g for _, g, _ in results)
    print("RESULT: " + ("ALL PASS" if allok else "SOME FAILED"))
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main())
