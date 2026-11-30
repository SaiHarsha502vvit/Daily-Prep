> **Navigation**: [← B3-OS syllabus](../README.md) · Week 12 · Lecture: [L12 Isolation](../lectures/L12_Isolation_Virtual_Machines_And_Containers.md) · Exercises: [Sheet 6](../exercises/SHEET6_Isolation.md)

# Lab 7 — A Container by Hand

| | |
| --- | --- |
| **Goal** | Take an ordinary process and, with a handful of unprivileged system calls, give it its own process tree, hostname, network and root user; then limit what it can consume. Prove at each step what changed and what did not. |
| **Outcomes tested** | B3-OS outcome 10 |
| **Time** | about 3 hours |
| **Environment** | Linux or WSL2 Ubuntu 24.04, Python **3.12** (for `os.unshare`), `unshare`, `ip`, `ps`, `mount` and `systemd-run` (all part of a standard Ubuntu install). An ordinary user account: **no `sudo` needed**. Unprivileged user namespaces must be enabled (`cat /proc/sys/user/max_user_namespaces` must print a number above 0). |
| **Files** | Everything is in [`lab7/`](lab7/): your starter `lab7_student.py`, the checker `check_lab7.py`, and `startup_cost.py` |
| **Graded by** | `python3 check_lab7.py lab7_student.py` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | WSL2 Ubuntu 24.04, kernel 6.6.87, Python 3.12.3, uid 1000. Process counts and timings differ on your machine; the checks must not. |

## Setup

From this course's `labs/` folder (in WSL the repository is under `/mnt/<drive>/...`):

```bash
cp -r lab7 ~/os-lab7 && cd ~/os-lab7
python3 --version                           # expected: Python 3.12.x or newer
cat /proc/sys/user/max_user_namespaces      # expected: a number greater than 0
```

## Step 1 — What kind of machine is this?

```bash
systemd-detect-virt; grep -c hypervisor /proc/cpuinfo; uname -r
```

**Expected on WSL2:** `wsl`, a count equal to your number of CPUs, and a kernel version ending in `-microsoft-standard-WSL2`. On bare metal `systemd-detect-virt` prints `none`. **Check:** write one sentence saying whether you are inside a virtual machine and how you know.

## Step 2 — One namespace at a time, with the `unshare` tool

```bash
unshare -r id                                  # a user namespace: who am I inside?
unshare -rn ip -br link                        # + a network namespace
unshare -rpfm --mount-proc ps -o pid,ppid,comm # + PID and mount namespaces, with a fresh /proc
unshare -ru sh -c 'hostname box1; hostname'; hostname   # + a UTS namespace
```

**Expected:**

```text
uid=0(root) gid=0(root) groups=0(root),65534(nogroup)
lo               DOWN           00:00:00:00:00:00 <LOOPBACK>
    PID    PPID COMMAND
      1       0 ps
box1
<your real hostname>
```

**Check:** for each line, name the namespace that produced the effect. Why is `ps` PID 1?

## Step 3 — Graded task: build `run_in_container`

Open `lab7_student.py` and implement `run_in_container(argv, hostname)`. It must run `argv` as **PID 1** of new **user, PID, mount, UTS and network** namespaces, with a `/proc` that shows only the new PID namespace and the given hostname, leave the host unchanged, and return the exit status like a shell (exit code, or 128 + signal).

The steps, in the order the kernel needs them (L12, Section 3.1):

1. `fork`. In the child, `os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNS | os.CLONE_NEWUTS | os.CLONE_NEWNET | os.CLONE_NEWPID)`.
2. Write `deny` to `/proc/self/setgroups`, then `0 <your uid> 1` to `/proc/self/uid_map` and `0 <your gid> 1` to `/proc/self/gid_map`.
3. `socket.sethostname(hostname)`.
4. `fork` **again**: this second child is PID 1 of the new PID namespace.
5. In that child: make mounts private (`mount --make-rprivate /`), mount a fresh `proc` on `/proc`, then `os.execvp(argv[0], argv)`.
6. Each parent waits for its child and passes the status up.

**Check:**

```bash
python3 check_lab7.py lab7_student.py ; echo "exit=$?"
```

**Expected when done:**

```text
[PASS] command ran (exit 0): returned 0
[PASS] it is PID 1 of a new PID namespace: pid inside = 1
[PASS] /proc shows only the container's processes: 4 visible inside, 32 on the host
[PASS] own hostname, host unchanged: inside 'box-lab7', host 'Sai-Harsha'
[PASS] root inside, ordinary user outside: uid inside 0, outside 1000
[PASS] own network namespace (only lo): interfaces inside: lo,
[PASS] exit status passes through: sh -c 'exit 5' gave 5
RESULT: ALL PASS
exit=0
```

The checker runs a probe command inside your container and compares it with the host, with a 10-second limit per run. It was tested five ways: the empty starter fails every check; a version **without the PID namespace** fails (mounting `/proc` is then refused, and the command never runs); a version that **forgets to mount `/proc`** fails only the process-count check (39 visible inside against 33 on the host — the host's processes show through); a version **without the network namespace** fails only the interface check (`eth0,lo,`); the reference solution passes all seven, also when limited to two CPUs (`taskset -c 0,1`).

## Step 4 — Look around inside

Once your checker passes, compare the host and your container:

```bash
python3 lab7_student.py sh -c 'echo "pid $$"; hostname; id -u; ip -br link | cut -d" " -f1; ls /proc | grep -c "^[0-9]"'
for n in pid net uts mnt user; do echo "$n host $(readlink /proc/self/ns/$n) container $(python3 lab7_student.py readlink /proc/self/ns/$n)"; done
uname -r; python3 lab7_student.py uname -r
python3 lab7_student.py sh -c 'cat /etc/shadow > /dev/null 2>&1 && echo readable || echo "cannot read /etc/shadow"; ls /sys/class/net'
```

**Expected:** PID 1, `box1`, uid 0, only `lo`, a handful of processes; every namespace identifier different; the **same** kernel version twice; `/etc/shadow` unreadable; and `/sys/class/net` still listing the host's interfaces.

**Check:** explain the last line. (L12, Section 3.2: which mount is the container still using?)

## Step 5 — Predict, then measure, the cost of isolation

Predict how many milliseconds five new namespaces add to starting a process. Then:

```bash
python3 startup_cost.py lab7_student.py
```

**Expected shape** (reference machine):

```text
plain `true`:                                     1.02 ms per start
`true` in new user+pid+mount+uts+net namespaces:   3.72 ms per start
`true` in the lab's Python mini container:        35.96 ms per start
Python interpreter start alone (for comparison):  19.06 ms per start
```

**Check:** subtract the first line from the second for your machine. Explain why your Python container is much slower than `unshare` although it makes the same system calls.

## Step 6 — Limits: CPU and memory

Run your container inside a cgroup with a CPU quota, then with a memory limit:

```bash
systemd-run --user --scope -q -p CPUQuota=50% python3 lab7_student.py python3 -c "
import time
t0 = time.monotonic(); c0 = time.process_time()
while time.monotonic() - t0 < 2: pass
print(f'wall {time.monotonic()-t0:.2f} s, CPU used {time.process_time()-c0:.2f} s')"

systemd-run --user --scope -q -p MemoryMax=64M -p MemorySwapMax=0 -p OOMPolicy=continue sh -c '
python3 lab7_student.py python3 -c "a = bytearray(200 * 1024 * 1024)"; echo "container exit status: $?"
cat /sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)/memory.events'
```

**Expected:** `wall 2.00 s, CPU used 1.00 s`; then `container exit status: 137` and a `memory.events` line with `oom_kill 1`.

**Check:** explain 137, and why only the process in the limited group was killed. Then repeat the memory run **without** `-p OOMPolicy=continue` and explain the different status you see (on the reference machine: 143).

<details><summary>Reference solution (open only after your checker passes or after a real attempt)</summary>

```python
import os, sys, socket

def _write(path, text):
    with open(path, "w") as f:
        f.write(text)

def run_in_container(argv, hostname):
    """Run argv in new user, PID, mount, UTS and network namespaces, as PID 1, with its own /proc.
    Returns the exit status like a shell would (code, or 128 + signal)."""
    uid, gid = os.getuid(), os.getgid()
    pid = os.fork()
    if pid == 0:
        os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNS | os.CLONE_NEWUTS | os.CLONE_NEWNET | os.CLONE_NEWPID)
        _write("/proc/self/setgroups", "deny")            # required before writing gid_map as an unprivileged user
        _write("/proc/self/uid_map", f"0 {uid} 1")        # root inside = my user outside
        _write("/proc/self/gid_map", f"0 {gid} 1")
        socket.sethostname(hostname)                      # only this UTS namespace sees it
        init = os.fork()                                  # the first child in the new PID namespace is its PID 1
        if init == 0:
            os.system("mount --make-rprivate / 2>/dev/null")          # do not leak mounts back to the host
            if os.system("mount -t proc proc /proc") != 0:            # a /proc that shows only this namespace
                os._exit(125)
            os.execvp(argv[0], argv)
        _, raw = os.waitpid(init, 0)
        os._exit(os.WEXITSTATUS(raw) if os.WIFEXITED(raw) else 128 + os.WTERMSIG(raw))
    _, raw = os.waitpid(pid, 0)
    return os.WEXITSTATUS(raw) if os.WIFEXITED(raw) else 128 + os.WTERMSIG(raw)

if __name__ == "__main__":
    sys.exit(run_in_container(sys.argv[1:] or ["sh"], "box1"))
```

Why it works. The user namespace comes first in effect: once `uid_map` maps 0 inside to your own uid outside, the process holds capabilities over the namespaces it just created, so it may set their hostname and mount within them without real root. `setgroups` must be denied before `gid_map` can be written by an unprivileged user. `unshare` of the PID namespace does not change the caller's own PID; it makes the **next** child PID 1, which is why there is a second `fork`. That child makes its mounts private, so nothing it mounts propagates to the host, mounts a `/proc` that reflects the new PID namespace, and becomes the command. The two waits pass the command's status out to the caller.

</details>

## Questions for your lab notes

1. Why must the second `fork` happen *after* `unshare`, and what PID does the first child have inside the new namespace?
2. Your container is "root". Name one thing it could do in its own namespaces and one thing it still cannot do on the host, and say which kernel check stops it.
3. What does the measured start-up cost suggest about using a fresh container for every test case in a CI pipeline? What would a virtual machine per test case cost?

## Clean-up

```bash
cd ~ && rm -rf ~/os-lab7
```

Nothing persists: the namespaces disappear when their last process exits, and the `systemd-run` scopes are removed when their command ends.
