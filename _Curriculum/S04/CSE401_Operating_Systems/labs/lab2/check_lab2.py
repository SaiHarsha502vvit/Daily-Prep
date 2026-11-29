"""Checker for Lab 2. Usage: python3 check_lab2.py lab2_student.py"""
import importlib.util, sys, time

N, W = 200_000, 4

def timed(fn):
    t0 = time.perf_counter()
    try:
        return fn(N, W), time.perf_counter() - t0
    except Exception as e:
        print(f"       {fn.__name__} raised {type(e).__name__}: {e}")
        return None, None

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "lab2_student.py"
    spec = importlib.util.spec_from_file_location("student", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    results = []
    a, ta = timed(m.safe_increment_all)
    results.append(("A exact with a lock", a == N * W, f"got {a}, expected {N * W}"))
    b, tb = timed(m.fast_safe_increment_all)
    results.append(("B exact", b == N * W, f"got {b}, expected {N * W}"))
    fast = ta is not None and tb is not None and tb * 10 <= ta
    results.append(("B at least 10x faster than A", fast,
                    f"A {ta:.2f}s, B {tb:.2f}s" if ta is not None and tb is not None else "not measured"))
    for name, good, detail in results:
        print(f"[{'PASS' if good else 'FAIL'}] {name}: {detail}")
    passed = all(good for _, good, _ in results)
    print("RESULT:", "ALL PASS" if passed else "SOME FAILED")
    sys.exit(0 if passed else 1)
