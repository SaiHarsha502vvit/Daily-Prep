> **Navigation**: [← B3-OS syllabus](../README.md) · Weeks 1–2 · Lectures: [L01](../lectures/L01_The_Operating_System_And_The_System_Call_Boundary.md), [L02](../lectures/L02_Processes_Fork_Exec_Wait_And_Signals.md) · Exercises: [Sheet 1](../exercises/SHEET1_The_OS_And_Processes.md)

# Lab 1 — Inside the System-Call Boundary, and a Mini Shell

| | |
| --- | --- |
| **Goal** | Measure what crossing into the kernel costs, watch the kernel preempt a program, then build the core of a shell: running programs and wiring pipelines with `fork`, `exec`, `wait`, `pipe` and `dup2`. |
| **Outcomes tested** | B3-OS outcomes 1 and 2 |
| **Time** | about 4 hours |
| **Environment** | Linux or WSL2 Ubuntu 24.04, Python 3.12, `taskset` and `ps` (both part of a standard Ubuntu install). Nothing to download. |
| **Files** | Everything is in [`lab1/`](lab1/): `syscall_cost.py`, `preempt.py`, `pingpong.py`, `fork_count.py`, `status.py`, `zombie.py`, `pipe_hang.py`, your starter `lab1_student.py` and the checker `check_lab1.py` |
| **Graded by** | `python3 check_lab1.py lab1_student.py` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | WSL2 Ubuntu 24.04, kernel 6.6.87, Python 3.12.3, 12 logical CPUs. Timings on your machine will differ; the counts and statuses must not. |

## Setup

From this course's `labs/` folder (in WSL the repository is under `/mnt/<drive>/...`):

```bash
cp -r lab1 ~/os-lab1 && cd ~/os-lab1
python3 --version        # expected: Python 3.12.x (3.10 or newer works)
```

## Step 1 — Predict, then measure, a system call

Before running anything, write down your guess: how many times slower is a real system call than a Python function call that stays in user space? Then run:

```bash
python3 syscall_cost.py
```

**Expected shape** (reference machine):

```text
python function call (no kernel):           33.0 ns per call
os.getppid()  (real system call):           298.8 ns per call
time.clock_gettime_ns (vDSO, user space):   129.8 ns per call
```

**Check:** the system-call line must be clearly the largest. Compute "system call minus function call" for your machine and keep the number; you need it for Sheet 1, Exercise 4.

## Step 2 — Watch the kernel take the CPU away

```bash
taskset -c 3 python3 preempt.py alone
taskset -c 3 python3 preempt.py shared
```

**Expected shape:**

```text
  alone: voluntary    0, involuntary    1  (2 s busy loop on CPU 3)
 shared: voluntary    0, involuntary  247  (2 s busy loop on CPU 3)
```

**Check:** the `shared` run must show many more involuntary switches than the `alone` run. Explain in one sentence which hardware feature from L01 makes that possible. (If your machine has fewer than four CPUs, replace `3` by `0` in both the command and the script.)

## Step 3 — The cost of switching between processes

```bash
taskset -c 0 python3 pingpong.py "both on CPU 0"
taskset -c 0,1 python3 pingpong.py "CPUs 0-1"
```

**Expected shape:** a round trip of roughly ten microseconds on one CPU, and *more* when the two processes may run on different CPUs (77.73 µs on the reference machine, which is a virtual machine). **Check:** write down both numbers and give one reason the cross-CPU case can be slower.

## Step 4 — Predict the fork count

Read `fork_count.py` (three `os.fork()` calls in a loop, then one `print`). Write down how many lines it will print. Then:

```bash
python3 fork_count.py | wc -l
```

**Expected:** `8`. **Check:** your prediction matched, and you can say why it is 2³.

## Step 5 — What `wait` tells a parent

```bash
python3 status.py
bash -c 'sh -c "kill -9 \$\$"; echo "shell reports \$? = $?"'
```

**Expected:**

```text
child that calls _exit(3): exited with code 3 (raw status 0x0300)
child that gets SIGKILL:   killed by signal 9 (SIGKILL), raw status 0x0009
shell reports $? = 137
```

(The second command also prints a `Killed` line from bash.) **Check:** explain 137 in one line.

## Step 6 — A zombie, and the pipe rule

```bash
python3 zombie.py
python3 pipe_hang.py
```

**Expected:**

```text
PID    PPID STAT COMMAND
    582     581 Z+   python3
after waitpid: no such process
parent closes its write end:   reader finished after 0.010 s
parent forgets to close it:    reader still blocked after 2 s (killed): it never saw end-of-file
```

The PIDs differ on your machine. **Check:** the `STAT` column shows `Z`, and the second `pipe_hang` line shows the reader blocked.

## Step 7 — Graded task: the core of a shell

Open `lab1_student.py` and implement, using only the `os` and `signal` modules:

- **`run(argv)`** — start the program `argv[0]` (searched in `PATH`) with arguments `argv`, wait for it, and return its exit code, or **128 + N** if it was killed by signal N. If the program cannot be started, the child must exit with **127** (what shells report for "command not found").
- **`run_pipeline(cmds, stdout_path=None)`** — run `cmds[0] | cmds[1] | … | cmds[-1]` with all stages running **at the same time**. If `stdout_path` is given, the last stage writes to that file (created or truncated). Return the status of the **last** stage, with the same convention.

Hints, in the order you will need them: `os.fork`, `os.execvp`, `os.waitpid` with `os.WIFEXITED`/`os.WEXITSTATUS`/`os.WTERMSIG`; `os.pipe` and `os.dup2`; `os.open` with `O_WRONLY | O_CREAT | O_TRUNC`. Restore the default SIGPIPE action in each child before `exec` (Python ignores it, L02 §5). And close every pipe end you are not using, **in the parent too**.

**Check:**

```bash
python3 check_lab1.py lab1_student.py ; echo "exit=$?"
```

**Expected when done:**

```text
[PASS] run: exit codes: true/false/exit 7 gave [0, 1, 7], expected [0, 1, 7]
[PASS] run: killed by a signal: got 137, expected 137 (128 + SIGKILL)
[PASS] run: command not found: got 127, expected 127
[PASS] pipeline: two stages into a file: file 'a\nb\nc\n', status 0
[PASS] pipeline: three stages match sh: got '542', sh gives '542'
[PASS] pipeline: status is the last stage's: true|false and false|true gave [1, 0], expected [1, 0]
[PASS] pipeline: early exit of the reader (yes | head): file 'y\ny\ny\n', status 0
RESULT: ALL PASS
exit=0
```

Each check runs in its own process with a 5-second limit, so a hanging pipeline fails instead of hanging the checker. The checker was tested four ways: the empty starter fails all seven checks; a version whose parent **never closes its pipe ends** passes the three `run` checks and the status check but fails the other three by timing out; a version that runs the **stages one after another** fails the `yes | head` check (the pipe fills and `yes` blocks forever); the reference solution passes all seven, also when limited to two CPUs (`taskset -c 0,1`).

<details><summary>Reference solution (open only after your checker passes or after a real attempt)</summary>

```python
import os, signal

def _status(raw):
    if os.WIFEXITED(raw):
        return os.WEXITSTATUS(raw)
    return 128 + os.WTERMSIG(raw)

def _exec(argv):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)   # Python ignores SIGPIPE; restore the default for the program
    try:
        os.execvp(argv[0], argv)
    except OSError:
        os._exit(127)                               # "command not found", as a shell reports it

def run(argv):
    pid = os.fork()
    if pid == 0:
        _exec(argv)
    _, raw = os.waitpid(pid, 0)
    return _status(raw)

def run_pipeline(cmds, stdout_path=None):
    pids, prev_read = [], None
    for i, argv in enumerate(cmds):
        last = i == len(cmds) - 1
        if not last:
            r, w = os.pipe()
        pid = os.fork()
        if pid == 0:
            if prev_read is not None:               # stdin from the previous stage
                os.dup2(prev_read, 0); os.close(prev_read)
            if not last:                            # stdout into the next stage
                os.dup2(w, 1); os.close(w); os.close(r)
            elif stdout_path is not None:
                fd = os.open(stdout_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
                os.dup2(fd, 1); os.close(fd)
            _exec(argv)
        pids.append(pid)
        if prev_read is not None:
            os.close(prev_read)                     # the parent must not keep pipe ends open
        if not last:
            os.close(w)
            prev_read = r
    status = 0
    for pid in pids:
        _, raw = os.waitpid(pid, 0)
        if pid == pids[-1]:
            status = _status(raw)
    return status
```

Why it is correct. Every stage is forked before the parent waits for any of them, so data flows while all stages run and no pipe can fill up with nobody reading. Each child moves its pipe ends onto descriptors 0 and 1 with `dup2` and closes the originals; the parent closes the write end of each pipe as soon as the next stage has been forked and the read end once it has been handed on, so when the writer exits **no** write end remains and the reader sees end-of-file. The status comes from the last stage, as in `sh`, using the 128 + N convention for signals.

</details>

## Questions for your lab notes

1. In Step 2 the `alone` run still showed one involuntary switch. Give a plausible reason.
2. Why does the 127 for "command not found" have to be produced by the **child**, not the parent?
3. Remove the `os.close(w)` line from the reference `run_pipeline` and predict which checks fail before running the checker. Were you right?

## Clean-up

```bash
cd ~ && rm -rf ~/os-lab1
```
