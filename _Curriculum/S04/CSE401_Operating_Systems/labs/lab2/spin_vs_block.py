"""A waiter that spins burns a CPU; a waiter that blocks sleeps. Measure the CPU time each one uses while waiting 1 s."""
import threading, time
def spinner(flag, out):
    t0 = time.thread_time()
    while not flag["go"]:
        pass
    out["cpu"] = time.thread_time() - t0
def blocker(ev, out):
    t0 = time.thread_time(); ev.wait(); out["cpu"] = time.thread_time() - t0
flag, ev, a, b = {"go": False}, threading.Event(), {}, {}
ts = threading.Thread(target=spinner, args=(flag, a)); tb = threading.Thread(target=blocker, args=(ev, b))
ts.start(); tb.start(); time.sleep(1.0); flag["go"] = True; ev.set(); ts.join(); tb.join()
print(f"spinning waiter used {a['cpu']:.3f} s of CPU while waiting 1 s")
print(f"blocking waiter used {b['cpu']:.6f} s of CPU while waiting 1 s")
