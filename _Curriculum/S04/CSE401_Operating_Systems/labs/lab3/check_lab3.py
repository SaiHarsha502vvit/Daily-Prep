"""Checker for Lab 3. Usage: python3 check_lab3.py lab3_student.py
Prints one [PASS]/[FAIL] line per check, then RESULT: ALL PASS or RESULT: SOME FAILED (exit code 0 or 1).
Every blocking operation runs in a daemon thread with a timeout, so a broken implementation fails instead of hanging."""
import ast, importlib.util, inspect, sys, textwrap, threading, time, collections

TOTAL_TIME_LIMIT = 10          # seconds allowed for any one stress run


def short(x, n=70):
    t = repr(x)
    return t if len(t) <= n else t[:n] + f"... ({len(t)} characters)"


def run_with_timeout(fn, timeout):
    """Run fn() in a daemon thread. Returns (finished, result, exception)."""
    box = {}

    def target():
        try:
            box["r"] = fn()
        except BaseException as e:
            box["e"] = e
    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(timeout)
    return (not t.is_alive()), box.get("r"), box.get("e")


# ---------------------------------------------------------------- Task A
def a_fifo(m):
    def go():
        b = m.BoundedBuffer(3)
        for x in (1, 2, 3):
            b.put(x)
        return [b.get(), b.get(), b.get()]
    done, r, e = run_with_timeout(go, 5)
    if e:
        return False, f"raised {type(e).__name__}: {e}"
    if not done:
        return False, "hung"
    return r == [1, 2, 3], f"got {r}, expected [1, 2, 3]"


def a_uses_condition_no_polling(m):
    """Static check of the stated rule: a Condition, and no time.sleep polling (docstrings and comments are ignored)."""
    tree = ast.parse(textwrap.dedent(inspect.getsource(m.BoundedBuffer)))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            names.add(f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", ""))
    if "Condition" not in names:
        return False, "BoundedBuffer never creates a threading.Condition"
    if "sleep" in names:
        return False, "BoundedBuffer calls sleep(): polling is not allowed, wait on the Condition"
    return True, "uses threading.Condition and never calls sleep()"


def a_get_blocks_and_sleeps(m):
    b = m.BoundedBuffer(2)
    out = []
    t = threading.Thread(target=lambda: out.append(b.get()), daemon=True)
    t.start()
    cpu0 = time.process_time()
    time.sleep(0.5)
    cpu = time.process_time() - cpu0
    if not t.is_alive():
        return False, f"get() on an empty buffer returned {out} instead of blocking"
    if cpu > 0.25:
        return False, f"get() is spinning: used {cpu:.2f} s of CPU while waiting 0.5 s (use Condition.wait)"
    b.put(7)
    t.join(3)
    if t.is_alive():
        return False, "get() did not wake up after put(7) (missing notify?)"
    return out == [7], f"blocked using {cpu:.3f} s of CPU, then returned {out}"


def a_put_blocks_when_full(m):
    b = m.BoundedBuffer(2)
    b.put(1)
    b.put(2)
    done = []
    t = threading.Thread(target=lambda: (b.put(3), done.append(1)), daemon=True)
    t.start()
    time.sleep(0.5)
    if done:
        return False, "put() into a full buffer returned instead of blocking (no capacity check)"
    first = b.get()
    t.join(3)
    if t.is_alive():
        return False, "put() did not wake up after a get() made room (missing notify?)"
    rest = [b.get(), b.get()]
    return (first, rest) == (1, [2, 3]), f"first={first}, rest={rest}, expected 1 and [2, 3]"


def stress(m, producers, consumers, per_producer, capacity, sample=True):
    """Returns (finished, consumed list, max length seen, errors)."""
    b = m.BoundedBuffer(capacity)
    total = producers * per_producer
    assert total % consumers == 0
    got, errors, maxlen, stop = [], [], [0], threading.Event()
    lock = threading.Lock()

    def produce(pid):
        try:
            for i in range(per_producer):
                b.put(pid * per_producer + i)
        except BaseException as e:
            errors.append(f"producer {type(e).__name__}: {e}")

    def consume():
        mine = []
        try:
            for _ in range(total // consumers):
                mine.append(b.get())
        except BaseException as e:
            errors.append(f"consumer {type(e).__name__}: {e}")
        with lock:
            got.extend(mine)

    def monitor():
        while not stop.is_set():
            n = len(b.items)
            if n > maxlen[0]:
                maxlen[0] = n
            time.sleep(0.0002)
    ts = [threading.Thread(target=produce, args=(p,), daemon=True) for p in range(producers)]
    ts += [threading.Thread(target=consume, daemon=True) for _ in range(consumers)]
    if sample:
        threading.Thread(target=monitor, daemon=True).start()
    for t in ts:
        t.start()
    deadline = time.time() + TOTAL_TIME_LIMIT
    for t in ts:
        t.join(max(0, deadline - time.time()))
    finished = not any(t.is_alive() for t in ts)
    stop.set()
    return finished, got, maxlen[0], errors


def a_exactly_once_and_capacity(m):
    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-5)
    try:
        finished, got, maxlen, errors = stress(m, 4, 4, 500, 3)
    finally:
        sys.setswitchinterval(old)
    res = []
    res.append(("A no exceptions under load", not errors, "; ".join(sorted(set(errors))[:2]) or "none"))
    res.append(("A no hang under load (4 producers, 4 consumers)", finished,
                "all 8 threads finished" if finished else f"still running after {TOTAL_TIME_LIMIT} s (hang)"))
    exp = sorted(range(2000))
    ok = finished and sorted(got) == exp
    if not ok and finished:
        c = collections.Counter(got)
        dup = [k for k, v in c.items() if v > 1][:3]
        detail = f"consumed {len(got)} items; duplicates {dup}, {len(set(exp) - set(c))} missing"
    else:
        detail = "every one of the 2000 items consumed exactly once" if ok else "not all items consumed"
    res.append(("A every item consumed exactly once", ok, detail))
    res.append(("A buffer never exceeded capacity 3", maxlen <= 3, f"largest length seen {maxlen}"))
    return res


def a_many_consumers_one_producer(m):
    """The scenario that exposes `if` instead of `while`: many consumers racing for each item."""
    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-5)
    bad, msg = 0, ""
    try:
        for _ in range(3):
            if bad:
                break
            finished, got, _, errors = stress(m, 1, 8, 800, 4, sample=False)
            if errors or not finished or sorted(got) != list(range(800)):
                bad += 1
                msg = msg or (errors[0] if errors else ("hung" if not finished else "wrong items"))
    finally:
        sys.setswitchinterval(old)
    return bad == 0, ("3 rounds of 1 producer and 8 consumers all correct" if bad == 0
                      else f"a round failed: {msg}")


# ---------------------------------------------------------------- Task B
def valid_cycle(graph, c):
    if not isinstance(c, list) or not c or len(set(c)) != len(c):
        return False
    return all(c[(i + 1) % len(c)] in set(graph.get(c[i], ())) for i in range(len(c)))


def b_cases(m):
    f = m.find_deadlock
    out = []

    def case(name, graph, expect_cycle):
        done, r, e = run_with_timeout(lambda: f({k: list(v) for k, v in graph.items()}), 10)
        if e:
            out.append((name, False, f"raised {type(e).__name__}: {e}"))
            return
        if not done:
            out.append((name, False, "hung"))
            return
        if expect_cycle:
            ok = valid_cycle(graph, r)
            detail = f"returned {short(r)}" + ("" if ok else " (not a valid cycle)")
        else:
            ok, detail = r is None, f"returned {short(r)}, expected None"
        out.append((name, ok, detail))
    case("B empty graph has no cycle", {}, False)
    case("B chain a->b->c has no cycle", {"a": ["b"], "b": ["c"]}, False)
    case("B diamond a->{b,c}->d is not a cycle", {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}, False)
    case("B two threads waiting for each other", {"T1": ["T2"], "T2": ["T1"]}, True)
    case("B a thread waiting for itself", {"a": ["a"]}, True)
    case("B cycle reached through a tail (a,b,c,d,b)", {"a": ["b"], "b": ["c"], "c": ["d"], "d": ["b"]}, True)
    case("B cycle in the second component", {"x": ["y"], "p": ["q"], "q": ["r"], "r": ["p"]}, True)
    case("B cycle with extra edges", {"a": ["b", "c"], "b": [], "c": ["d"], "d": ["a"]}, True)
    chain = {i: [i + 1] for i in range(5000)}
    case("B chain of 5,000 nodes, no cycle (no RecursionError)", chain, False)
    chain_c = dict(chain)
    chain_c[5000] = [2500]
    case("B chain of 5,000 nodes closing into a cycle", chain_c, True)
    g = {"t": ["a"], "a": ["b"], "b": ["a"]}
    done, r, e = run_with_timeout(lambda: f(g), 5)
    ok = done and e is None and r is not None and set(r) == {"a", "b"}
    out.append(("B tail node t is not part of the returned cycle", ok, f"returned {r}"))
    return out


# ---------------------------------------------------------------- main
def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "lab3_student.py"
    spec = importlib.util.spec_from_file_location("student", path)
    m = importlib.util.module_from_spec(spec)
    sys.modules["student"] = m          # lets inspect.getsource find the class
    spec.loader.exec_module(m)
    results = []

    def single(name, fn):
        try:
            ok, detail = fn(m)
        except BaseException as e:
            ok, detail = False, f"raised {type(e).__name__}: {e}"
        results.append((name, ok, detail))

    def multi(fn, names):
        try:
            results.extend(fn(m))
        except BaseException as e:
            results.extend((n, False, f"raised {type(e).__name__}: {e}") for n in names)
    single("A single-thread FIFO order", a_fifo)
    single("A uses a Condition, no sleep() polling", a_uses_condition_no_polling)
    single("A get() sleeps on an empty buffer (no spinning)", a_get_blocks_and_sleeps)
    single("A put() sleeps on a full buffer", a_put_blocks_when_full)
    multi(a_exactly_once_and_capacity, ["A no exceptions under load", "A no hang under load (4 producers, 4 consumers)",
                                        "A every item consumed exactly once", "A buffer never exceeded capacity 3"])
    single("A 1 producer, 8 consumers (needs `while`)", a_many_consumers_one_producer)
    try:
        results.extend(b_cases(m))
    except BaseException as e:
        results.append(("B find_deadlock", False, f"raised {type(e).__name__}: {e}"))
    for name, ok, detail in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    passed = all(ok for _, ok, _ in results)
    print("RESULT:", "ALL PASS" if passed else "SOME FAILED")
    sys.stdout.flush()
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
