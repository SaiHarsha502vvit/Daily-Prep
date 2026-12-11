#!/usr/bin/env python3
"""Lab 8, step 2: look at what YOUR engine writes.  Usage: python step2_inspect.py [lab8_student.py]
Plays three small transactions, prints your log and the counters of the simulated disk."""
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from disk import SimDisk  # noqa: E402

path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "lab8_student.py")
spec = importlib.util.spec_from_file_location("student", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
disk = SimDisk(npages=4)
e = mod.Engine(disk, 2)
e.recover()
a, b = e.begin(), e.begin()
e.add(a, 0, 5); e.add(b, 1, 7); e.add(a, 2, 1)
e.commit(a)
e.abort(b)
disk.flush()
for r in disk.durable_log():
    print("  LSN %-3d %s" % (r["lsn"], {k: v for k, v in r.items() if k != "lsn"}))
print("counters: %s" % disk.counters())
print("values now: %s" % {k: e.get(None, k) for k in range(4)})
