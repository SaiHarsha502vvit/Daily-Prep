import os, time, subprocess
pid = os.fork()
if pid == 0:
    os._exit(0)                     # child exits immediately
time.sleep(0.5)                     # parent has NOT called wait yet
print(subprocess.run(["ps", "-o", "pid,ppid,stat,comm", "-p", str(pid)], capture_output=True, text=True).stdout.strip())
os.waitpid(pid, 0)                  # reap it
r = subprocess.run(["ps", "-o", "pid,stat", "-p", str(pid)], capture_output=True, text=True)
print("after waitpid:", "no such process" if r.returncode != 0 else r.stdout.strip())
