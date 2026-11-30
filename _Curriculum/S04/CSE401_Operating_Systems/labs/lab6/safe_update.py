"""The safe-update recipe, traced; and what a concurrent reader sees with and without it.
  python3 safe_update.py trace      show every system call the recipe makes, in order
  python3 safe_update.py readers    a reader polls the file while a writer replaces it 40 times"""
import multiprocessing as mp, os, sys, tempfile, time

CALLS = []
def traced(name, fn, show):
    def wrapper(*a, **k):
        r = fn(*a, **k)
        CALLS.append(show(a, k, r)); return r
    return wrapper

def write_in_place(path, data):                       # the tempting version: truncates the target, then fills it
    with open(path, "wb") as f:
        f.write(data)

def write_safely(path, data):                         # the recipe
    directory = os.path.dirname(os.path.abspath(path))
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)   # 1. a NEW name, in the SAME directory
    try:
        os.write(fd, data)                            # 2. all the bytes
        os.fsync(fd)                                  # 3. bytes durable BEFORE the name can point at them
    finally:
        os.close(fd)
    os.rename(tmp, path)                              # 4. atomic switch: old file or new file, never a mix
    dfd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(dfd)                                 # 5. the rename itself (a directory change) durable
    finally:
        os.close(dfd)

def trace():
    d = tempfile.mkdtemp(prefix="lab6_"); path = os.path.join(d, "config.json")
    base = lambda p: os.path.basename(p) if isinstance(p, str) else p
    def fdname(fd):
        return os.readlink(f"/proc/self/fd/{fd}")
    os.open  = traced("open",  os.open,  lambda a, k, r: f"open({base(a[0])!r}, flags={a[1]:#o}) = {r}")
    os.write = traced("write", os.write, lambda a, k, r: f"write(fd {a[0]}, {len(a[1])} bytes) = {r}")
    real_fsync = os.fsync
    def fsync(fd):
        name = base(fdname(fd)); real_fsync(fd); CALLS.append(f"fsync(fd {fd})   <- {name}"); 
    os.fsync = fsync
    os.close  = traced("close",  os.close,  lambda a, k, r: f"close(fd {a[0]})")
    os.rename = traced("rename", os.rename, lambda a, k, r: f"rename({base(a[0])!r}, {base(a[1])!r})")
    write_safely(path, b'{"v": 2}\n')
    print("\n".join(CALLS))
    print("directory afterwards:", sorted(os.listdir(d)))

def reader(path, stop, q):
    seen = {"old": 0, "new": 0, "bad": 0}
    old, new = b"O" * (4 << 20), b"N" * (4 << 20)
    while not stop.is_set():
        try:
            data = open(path, "rb").read()
        except FileNotFoundError:
            seen["bad"] += 1; continue
        seen["old" if data == old else "new" if data == new else "bad"] += 1
    q.put(seen)

def readers():
    old, new = b"O" * (4 << 20), b"N" * (4 << 20)
    for label, writer in (("in place (open 'wb')", write_in_place), ("temp file + rename", write_safely)):
        d = tempfile.mkdtemp(prefix="lab6_"); path = os.path.join(d, "data.bin")
        with open(path, "wb") as f: f.write(old)
        stop, q = mp.Event(), mp.Queue()
        p = mp.Process(target=reader, args=(path, stop, q)); p.start(); time.sleep(0.1)
        for i in range(40):
            writer(path, new if i % 2 == 0 else old)
        stop.set(); seen = q.get(); p.join()
        print(f"{label:22} reader saw old={seen['old']:5} new={seen['new']:5}  torn or missing={seen['bad']}")

if __name__ == "__main__":
    {"trace": trace, "readers": readers}[sys.argv[1] if len(sys.argv) > 1 else "trace"]()
