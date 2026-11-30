"""Three ways to wait for a condition that becomes true after 1 second. Run: python3 poll_vs_wait.py
Reports the CPU the waiter used (thread_time) and how long after the event it noticed (latency)."""
import threading, time

def measure(kind):
    flag, cv, cpu, noticed = [False], threading.Condition(), [0.0], [0.0]
    def waiter():
        c0 = time.thread_time()
        if kind == "spin":
            while not flag[0]: pass
        elif kind == "poll":
            while not flag[0]: time.sleep(0.07)      # check every 70 ms
        else:
            with cv:
                while not flag[0]: cv.wait()
        noticed[0] = time.perf_counter(); cpu[0] = time.thread_time() - c0
    t = threading.Thread(target=waiter); t.start()
    time.sleep(1.0)
    with cv:
        flag[0] = True; set_at = time.perf_counter(); cv.notify_all()
    t.join()
    return cpu[0], (noticed[0] - set_at) * 1000

print(f"{'waiter':32s} {'CPU used in 1 s':>16s} {'latency':>12s}")
for kind, label in (("spin", "spin on the flag"), ("poll", "sleep 70 ms, check again"), ("cv", "Condition.wait()")):
    cpu, lat = measure(kind)
    print(f"{label:32s} {cpu:14.4f} s {lat:9.3f} ms")
