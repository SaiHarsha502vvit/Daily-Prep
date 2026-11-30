"""Checker for Lab 7. Usage: python3 check_lab7.py lab7_student.py
Runs probes inside the student's container and compares with the host."""
import importlib.util, multiprocessing as mp, os, socket, subprocess, sys, tempfile

LIMIT = 10.0
PROBE = ('echo "pid=$$"; echo "host=$(hostname)"; echo "uid=$(id -u)"; '
         'echo "links=$(ip -br link | cut -d" " -f1 | sort | tr "\n" ",")"; '
         'echo "procs=$(ls /proc | grep -c "^[0-9]")"')

def _worker(path, name, outfile, q):
    try:
        spec = importlib.util.spec_from_file_location("student", path)
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        if name == "exit status passes through":
            q.put(m.run_in_container(["sh", "-c", "exit 5"], "box1")); return
        fd = os.open(outfile, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
        os.dup2(fd, 1)                                  # the container inherits this as its stdout
        q.put(m.run_in_container(["sh", "-c", PROBE], "box-lab7"))
    except Exception as e:
        q.put(f"raised {type(e).__name__}: {e}")

def _run(path, name):
    out = os.path.join(tempfile.mkdtemp(), "probe.txt")
    q = mp.Queue(); p = mp.Process(target=_worker, args=(path, name, out, q)); p.start(); p.join(LIMIT)
    if p.is_alive():
        p.kill(); p.join(); return None, f"did not finish within {LIMIT:.0f} s"
    res = q.get() if not q.empty() else "no result"
    data = {}
    if os.path.exists(out):
        for line in open(out):
            if "=" in line:
                k, v = line.strip().split("=", 1); data[k] = v
    return res, data

if __name__ == "__main__":
    path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "lab7_student.py")
    host_name = socket.gethostname()
    host_procs = sum(1 for d in os.listdir("/proc") if d.isdigit())
    res, d = _run(path, "probe")
    if not isinstance(d, dict):
        d = {}
    checks = [
        ("command ran (exit 0)", res == 0, f"returned {res}"),
        ("it is PID 1 of a new PID namespace", d.get("pid") == "1", f"pid inside = {d.get('pid')}"),
        ("/proc shows only the container's processes", d.get("procs", "").isdigit() and int(d["procs"]) < 10 and int(d["procs"]) < host_procs,
         f"{d.get('procs')} visible inside, {host_procs} on the host"),
        ("own hostname, host unchanged", d.get("host") == "box-lab7" and socket.gethostname() == host_name,
         f"inside {d.get('host')!r}, host {socket.gethostname()!r}"),
        ("root inside, ordinary user outside", d.get("uid") == "0" and os.getuid() != 0, f"uid inside {d.get('uid')}, outside {os.getuid()}"),
        ("own network namespace (only lo)", d.get("links") == "lo,", f"interfaces inside: {d.get('links')}"),
    ]
    res2, _ = _run(path, "exit status passes through")
    checks.append(("exit status passes through", res2 == 5, f"sh -c 'exit 5' gave {res2}"))
    for name, good, detail in checks:
        print(f"[{'PASS' if good else 'FAIL'}] {name}: {detail}")
    ok = all(g for _, g, _ in checks)
    print("RESULT:", "ALL PASS" if ok else "SOME FAILED"); sys.exit(0 if ok else 1)
