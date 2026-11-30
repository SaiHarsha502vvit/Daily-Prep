"""Checker for Lab 6. Usage: python3 check_lab6.py lab6_student.py
Each check runs in its own process with a time limit, so a hanging implementation FAILS instead of hanging.
The file-system checks run in a temporary directory under /tmp."""
import importlib.util, multiprocessing as mp, os, shutil, signal, sys, tempfile, time

LIMIT = 30.0   # seconds per check (the concurrent-reader check does 40 durable replacements)


def _load(path):
    spec = importlib.util.spec_from_file_location("student", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


# ---- instrumentation: installed BEFORE the student's module is imported, so `from os import fsync` is covered
EVENTS = []


def _install_tracing(fail_first_fsync=False):
    real_fsync, real_fdatasync, real_rename, real_replace = os.fsync, os.fdatasync, os.rename, os.replace
    state = {"failed": False}

    def sync(real):
        def wrapper(fd):
            try:
                target = os.path.realpath(os.readlink(f"/proc/self/fd/{fd}"))
                EVENTS.append(("sync", target, os.path.isdir(target), os.fstat(fd).st_size))
            except OSError:
                EVENTS.append(("sync", "?", False, -1))
            if fail_first_fsync and not state["failed"]:
                state["failed"] = True
                raise OSError(5, "injected I/O error")
            return real(fd)
        return wrapper

    def move(real):
        def wrapper(src, dst, *a, **k):
            full_dst = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(dst))), os.path.basename(dst))
            EVENTS.append(("rename", os.path.realpath(src), full_dst))
            return real(src, dst, *a, **k)
        return wrapper
    os.fsync, os.fdatasync, os.rename, os.replace = sync(real_fsync), sync(real_fdatasync), move(real_rename), move(real_replace)


def _reader(path, allowed, length, stop, q):
    good = bad = 0
    while not stop.is_set():
        try:
            data = open(path, "rb").read()
        except OSError:
            bad += 1; continue
        if len(data) == length and data[0] in allowed and data.count(data[:1]) == length:
            good += 1
        else:
            bad += 1
    q.put((good, bad))


def _holder(conn, base):
    """Child process for Task B: holds one deleted file, one live file, and one live file named like a deleted one."""
    deleted = os.path.join(base, "victim.log")
    fd_del = os.open(deleted, os.O_RDWR | os.O_CREAT, 0o644); os.write(fd_del, b"x" * 12345); os.unlink(deleted)
    live = os.path.join(base, "live.log")
    fd_live = os.open(live, os.O_RDWR | os.O_CREAT, 0o644); os.write(fd_live, b"live")
    trap = os.path.join(base, "trap (deleted)")
    fd_trap = os.open(trap, os.O_RDWR | os.O_CREAT, 0o644); os.write(fd_trap, b"trap")
    conn.send((os.getpid(), fd_del, deleted, fd_live, fd_trap)); conn.close()
    time.sleep(60)


def _with_holder(m, base):
    a, b = mp.Pipe(); child = mp.Process(target=_holder, args=(b, base)); child.start()
    pid, fd_del, deleted, fd_live, fd_trap = a.recv()
    try:
        found = [tuple(x) for x in m.find_deleted_open_files()]
    finally:
        os.kill(pid, signal.SIGKILL); child.join()
    return found, pid, fd_del, deleted, fd_live, fd_trap


def _worker(path, name, q):
    try:
        base = os.path.realpath(tempfile.mkdtemp(prefix="lab6check_"))
        if name.startswith("atomic_write: a failure"):
            _install_tracing(fail_first_fsync=True)
        elif name.startswith("atomic_write"):
            _install_tracing()
        m = _load(path)
        target = os.path.join(base, "config.json")

        if name == "atomic_write: new file has the right content":
            m.atomic_write(target, b"hello durable world")
            got = open(target, "rb").read()
            q.put((got == b"hello durable world", f"read back {got!r}"))
        elif name == "atomic_write: overwrite, and no temporary file left":
            open(target, "wb").write(b"old")
            m.atomic_write(target, b"new content, longer than the old one")
            got, listing = open(target, "rb").read(), sorted(os.listdir(base))
            q.put((got == b"new content, longer than the old one" and listing == ["config.json"], f"content {got!r}, directory {listing}"))
        elif name == "atomic_write: relative path in the current directory":
            os.chdir(base); m.atomic_write("rel.txt", b"relative")
            got, listing = open("rel.txt", "rb").read(), sorted(os.listdir(base))
            q.put((got == b"relative" and listing == ["rel.txt"], f"content {got!r}, directory {listing}"))
        elif name == "atomic_write: data fsynced before the rename":
            open(target, "wb").write(b"old"); data = b"D" * 3000          # smaller than a Python write buffer, so an unflushed buffer shows
            EVENTS.clear(); m.atomic_write(target, data)
            ren = [i for i, e in enumerate(EVENTS) if e[0] == "rename"]
            if not ren:
                q.put((False, "no rename or replace call: the target is not replaced atomically"))
            else:
                src = EVENTS[ren[0]][1]
                good = [e for e in EVENTS[:ren[0]] if e[0] == "sync" and e[1] == src and not e[2]]
                if not good:
                    q.put((False, f"no fsync of {os.path.basename(src)} before the rename"))
                else:
                    q.put((good[-1][3] == len(data),
                           f"fsync of {os.path.basename(src)} before the rename; its size at that moment was {good[-1][3]} of {len(data)} bytes"))
        elif name == "atomic_write: renamed over the target in the same directory":
            open(target, "wb").write(b"old"); EVENTS.clear(); m.atomic_write(target, b"new")
            ren = [e for e in EVENTS if e[0] == "rename"]
            ok = len(ren) == 1 and ren[0][2] == target and os.path.dirname(ren[0][1]) == base
            q.put((ok, f"rename calls: {[(os.path.basename(e[1]), os.path.basename(e[2])) for e in ren]}"))
        elif name == "atomic_write: directory fsynced after the rename":
            open(target, "wb").write(b"old"); EVENTS.clear(); m.atomic_write(target, b"new")
            ren = [i for i, e in enumerate(EVENTS) if e[0] == "rename"]
            after = [e for e in EVENTS[ren[0] + 1:] if e[0] == "sync" and e[2] and e[1] == base] if ren else []
            q.put((bool(after), "fsync of the directory after the rename" if after else "no fsync of the directory after the rename"))
        elif name == "atomic_write: a failure leaves the old content and no temporary file":
            open(target, "wb").write(b"old content")
            try:
                m.atomic_write(target, b"new content"); raised = False
            except OSError:                                  # the injected error must propagate, not be swallowed or replaced
                raised = True
            except Exception as e:
                raised = False
            got, listing = open(target, "rb").read(), sorted(os.listdir(base))
            q.put((raised and got == b"old content" and listing == ["config.json"], f"error propagated: {raised}, content {got!r}, directory {listing}"))
        elif name == "atomic_write: a concurrent reader never sees a partial file":
            ctx = mp.get_context("fork"); size = 2 << 20
            payloads = [bytes([65 + i]) * size for i in range(4)]
            open(target, "wb").write(payloads[0])
            stop, rq = ctx.Event(), ctx.Queue()
            p = ctx.Process(target=_reader, args=(target, {65, 66, 67, 68}, size, stop, rq), daemon=True); p.start(); time.sleep(0.1)
            try:
                for i in range(40):
                    m.atomic_write(target, payloads[(i + 1) % 4])
            finally:
                time.sleep(0.05); stop.set()
            good, bad = rq.get(timeout=10); p.join()
            q.put((bad == 0 and good > 0, f"reader saw {good} complete files and {bad} partial or missing ones"))

        elif name == "deleted files: the deleted file is found":
            found, pid, fd_del, deleted, fd_live, fd_trap = _with_holder(m, base)
            want = (pid, fd_del, deleted, 12345)
            q.put((want in found, f"want (pid, fd {fd_del}, {os.path.basename(deleted)}, 12345); entries of that pid: {[x for x in found if x[0] == pid]}"))
        elif name == "deleted files: live files are not reported":
            found, pid, fd_del, deleted, fd_live, fd_trap = _with_holder(m, base)
            wrong = [x for x in found if x[0] == pid and x[1] in (fd_live, fd_trap)]
            q.put((not wrong and any(x[0] == pid and x[1] == fd_del for x in found), f"entries of the holder process: {[x for x in found if x[0] == pid]}"))

        elif name == "raid5_rebuild: every missing position, 3 to 7 blocks":
            import random
            rnd = random.Random(7); fails = []
            for n in range(3, 8):
                data = [bytes(rnd.randrange(256) for _ in range(512)) for _ in range(n - 1)]
                parity = bytearray(512)
                for blk in data:
                    for i, x in enumerate(blk):
                        parity[i] ^= x
                stripe = data + [bytes(parity)]
                for lost in range(n):
                    damaged = [None if i == lost else b for i, b in enumerate(stripe)]
                    if m.raid5_rebuild(damaged) != stripe[lost]:
                        fails.append((n, lost))
            q.put((not fails, "all 25 cases rebuilt correctly" if not fails else f"wrong for (blocks, lost index): {fails}"))
        elif name == "raid5_rebuild: input unchanged, result is bytes":
            stripe = [b"\x01\x02", b"\x03\x04", b"\x02\x06"]; damaged = [stripe[0], None, stripe[2]]
            r = m.raid5_rebuild(damaged)
            q.put((type(r) is bytes and r == stripe[1] and damaged == [stripe[0], None, stripe[2]],
                   f"returned {r!r} of type {type(r).__name__}; input now {damaged!r}"))
        elif name == "raid5_rebuild: a bad stripe raises ValueError":
            bad = {"no block missing": [b"ab", b"cd", b"ef"], "two blocks missing": [b"ab", None, None], "lengths differ": [b"abc", None, b"ef"]}
            outcome = {}
            for label, stripe in bad.items():
                try:
                    r = m.raid5_rebuild(stripe); outcome[label] = f"returned {r!r}"
                except ValueError:
                    outcome[label] = "ValueError"
                except Exception as e:
                    outcome[label] = type(e).__name__
            q.put((all(v == "ValueError" for v in outcome.values()), str(outcome)))
        shutil.rmtree(base, ignore_errors=True)
    except Exception as e:
        q.put((False, f"raised {type(e).__name__}: {e}"))


CHECKS = ["atomic_write: new file has the right content",
          "atomic_write: overwrite, and no temporary file left",
          "atomic_write: relative path in the current directory",
          "atomic_write: data fsynced before the rename",
          "atomic_write: renamed over the target in the same directory",
          "atomic_write: directory fsynced after the rename",
          "atomic_write: a failure leaves the old content and no temporary file",
          "atomic_write: a concurrent reader never sees a partial file",
          "deleted files: the deleted file is found",
          "deleted files: live files are not reported",
          "raid5_rebuild: every missing position, 3 to 7 blocks",
          "raid5_rebuild: input unchanged, result is bytes",
          "raid5_rebuild: a bad stripe raises ValueError"]

if __name__ == "__main__":
    path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "lab6_student.py")
    sys.path.insert(0, os.path.dirname(path))
    passed = True
    for name in CHECKS:
        q = mp.Queue(); p = mp.Process(target=_worker, args=(path, name, q)); p.start(); p.join(LIMIT)
        if p.is_alive():
            p.kill(); p.join(); good, detail = False, f"did not finish within {LIMIT:.0f} s"
        else:
            try:
                good, detail = q.get(timeout=2)
            except Exception:
                good, detail = False, "no result (the check crashed)"
        passed &= good
        print(f"[{'PASS' if good else 'FAIL'}] {name}: {detail}")
    print("RESULT:", "ALL PASS" if passed else "SOME FAILED")
    sys.exit(0 if passed else 1)
