"""Why every unused pipe end must be closed: the reader sees end-of-file only when NO process holds the write end."""
import os, sys, time
def demo(close_parent_write_end):
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:                         # child: the reader, like `cat`
        os.close(w)                      # the child closes its own copy of the write end
        data = b""
        while chunk := os.read(r, 1024):  # returns b"" only at end-of-file
            data += chunk
        os._exit(0 if data == b"hello" else 1)
    os.close(r)
    os.write(w, b"hello")
    if close_parent_write_end:
        os.close(w)
    t0 = time.monotonic()
    while time.monotonic() - t0 < 2:     # wait up to 2 s for the reader to finish
        done, _ = os.waitpid(pid, os.WNOHANG)
        if done: return f"reader finished after {time.monotonic()-t0:.3f} s"
        time.sleep(0.01)
    os.kill(pid, 9); os.waitpid(pid, 0)
    return "reader still blocked after 2 s (killed): it never saw end-of-file"
print("parent closes its write end:  ", demo(True))
print("parent forgets to close it:   ", demo(False))
