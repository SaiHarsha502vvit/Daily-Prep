"""Three tables: descriptor -> open file description (offset) -> inode.  Run: python3 fd_tables.py"""
import os, tempfile

d = tempfile.mkdtemp(prefix="lab6_")
path = os.path.join(d, "f.txt")
with open(path, "w") as f:
    f.write("line1\nline2\nline3\n")                 # 18 bytes

def fdinfo(fd):
    info = dict(l.split(":\t") for l in open(f"/proc/self/fdinfo/{fd}").read().splitlines())
    return int(info["pos"]), int(info["ino"])

fd = os.open(path, os.O_RDONLY)
dup = os.dup(fd)                                    # second descriptor, SAME open file description
fd2 = os.open(path, os.O_RDONLY)                    # second open(): NEW open file description
print("-- dup shares the offset, a second open() does not")
print("read 3 via fd :      ", os.read(fd, 3))
print("read 3 via dup:      ", os.read(dup, 3))
print("read 3 via 2nd open: ", os.read(fd2, 3))
for name, x in (("fd", fd), ("dup", dup), ("2nd open", fd2)):
    pos, ino = fdinfo(x)
    print(f"fdinfo {name:8} pos={pos} ino={ino}")

print("-- fork shares the open file description too")
before = os.lseek(fd, 0, os.SEEK_CUR)
pid = os.fork()
if pid == 0:
    os.read(fd, 2)                                  # the child reads 2 bytes through the inherited fd
    os._exit(0)
os.waitpid(pid, 0)
print(f"parent offset before child read: {before}, after child read 2 bytes: {os.lseek(fd, 0, os.SEEK_CUR)}")

print("-- two children each write the line hi once")
def run(opener):
    p = os.path.join(d, "log.txt")
    open(p, "w").close()
    shared = os.open(p, os.O_WRONLY)
    kids = []
    for _ in range(2):
        pid = os.fork()
        if pid == 0:
            os.write(opener(p, shared), b"hi\n")
            os._exit(0)
        os.waitpid(pid, 0)                          # one after the other, so the result is deterministic
    return open(p, "rb").read()
print("inherited descriptor:      ", run(lambda p, s: s))
print("each opens the path itself:", run(lambda p, s: os.open(p, os.O_WRONLY)))
print("each opens with O_APPEND:  ", run(lambda p, s: os.open(p, os.O_WRONLY | os.O_APPEND)))
