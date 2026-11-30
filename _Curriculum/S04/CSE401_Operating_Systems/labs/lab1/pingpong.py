"""Context-switch cost estimate: two processes bounce one byte through two pipes N times."""
import os, sys, time
N = 50_000
def pingpong():
    p2c_r, p2c_w = os.pipe(); c2p_r, c2p_w = os.pipe()
    pid = os.fork()
    if pid == 0:
        for _ in range(N):
            os.read(p2c_r, 1); os.write(c2p_w, b"x")
        os._exit(0)
    t0 = time.perf_counter_ns()
    for _ in range(N):
        os.write(p2c_w, b"x"); os.read(c2p_r, 1)
    dt = time.perf_counter_ns() - t0
    os.waitpid(pid, 0)
    return dt / N
print(f"round trip: {pingpong()/1000:.2f} us  ({sys.argv[1] if len(sys.argv)>1 else 'no pinning'})")
