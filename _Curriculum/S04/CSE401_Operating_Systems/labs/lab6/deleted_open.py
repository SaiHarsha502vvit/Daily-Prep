"""A deleted file that still owns its space, and how to get the space back. Run: python3 deleted_open.py"""
import os, signal, tempfile, time

MIB = 64
d = tempfile.mkdtemp(prefix="lab6_")
path = os.path.join(d, "app.log")
r, w = os.pipe()
pid = os.fork()
if pid == 0:                                                   # the "service": writes a log and keeps it open
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    for _ in range(MIB):
        os.write(fd, os.urandom(1 << 20))
    os.fsync(fd)
    os.write(w, b"x")
    time.sleep(30)
    os._exit(0)
os.read(r, 1)
service_fd = max(int(x) for x in os.listdir(f"/proc/{pid}/fd") if os.readlink(f"/proc/{pid}/fd/{x}") == path)


def used_mib():
    st = os.statvfs(d)
    return (st.f_blocks - st.f_bfree) * st.f_frsize / 2**20


def show(label):
    print(f"{label:34} file system used = {used_mib():9.1f} MiB   files in directory: {sorted(os.listdir(d))}")


show("service has written the log")
before = used_mib()
os.unlink(path)
os.sync()
show("after rm app.log (and sync)")
link = os.readlink(f"/proc/{pid}/fd/{service_fd}")
st = os.stat(f"/proc/{pid}/fd/{service_fd}")
print(f"/proc/PID/fd/{service_fd} -> {os.path.basename(link)}   (inode {st.st_ino}, links {st.st_nlink}, size {st.st_size >> 20} MiB)")
with open(f"/proc/{pid}/fd/{service_fd}", "wb"):                # truncate the deleted file THROUGH the process's descriptor
    pass
os.sync()
show("after truncating via /proc")
print(f"space returned to the file system: {before - used_mib():.1f} MiB while the service keeps running")
os.kill(pid, signal.SIGKILL)
os.waitpid(pid, 0)
