"""What does a thread share? What does a forked child get? Run: python3 shared_or_private.py"""
import os, threading, time

counter = {"n": 0}          # a global object
box = [0]                   # a heap object

def bump():
    counter["n"] += 1
    box[0] = 42

# 1. A thread writes; the parent sees it immediately after join.
t = threading.Thread(target=bump)
t.start(); t.join()
print(f"after a THREAD ran bump():  counter={counter['n']}  box={box[0]}", flush=True)   # flush: a forked child would inherit (and re-print) unflushed output

# 2. A forked child writes; the parent never sees it (copy-on-write copy).
counter["n"], box[0] = 0, 0
pid = os.fork()
if pid == 0:
    bump()
    print(f"inside the CHILD (pid {os.getpid()}): counter={counter['n']}  box={box[0]}  id(box)={id(box):#x}", flush=True)
    os._exit(0)
os.waitpid(pid, 0)
print(f"after a CHILD ran bump():   counter={counter['n']}  box={box[0]}  id(box)={id(box):#x}")

# 3. Same pid for all threads, different thread ids; the kernel lists them under /proc/<pid>/task
def show():
    print(f"  thread {threading.current_thread().name}: os.getpid()={os.getpid()}  native_id (kernel tid)={threading.get_native_id()}")
    time.sleep(0.3)
ts = [threading.Thread(target=show, name=f"T{i}") for i in range(3)]
for t in ts: t.start()
time.sleep(0.1)
print(f"main thread:   os.getpid()={os.getpid()}  native_id={threading.get_native_id()}")
print("tasks listed in /proc/self/task:", sorted(int(x) for x in os.listdir("/proc/self/task")))
for t in ts: t.join()

# 4. Thread-local storage: same name, one slot per thread
tls = threading.local()
def work(k):
    tls.value = k
    time.sleep(0.05)
    print(f"  thread {k} reads tls.value = {tls.value}")
tls.value = "main"
ts = [threading.Thread(target=work, args=(k,)) for k in (1, 2)]
for t in ts: t.start()
for t in ts: t.join()
print(f"main reads tls.value = {tls.value}")
