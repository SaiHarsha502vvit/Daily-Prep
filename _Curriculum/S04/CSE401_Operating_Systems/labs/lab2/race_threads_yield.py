"""The same read-modify-write in threads, with one forced switch point between the read and the write."""
import threading, time
N, W = 2_000, 4
box = [0]
def work():
    for _ in range(N):
        tmp = box[0]        # load
        time.sleep(0)       # let the scheduler switch here (any blocking call, I/O or log line does the same)
        box[0] = tmp + 1    # store
ts = [threading.Thread(target=work) for _ in range(W)]
[t.start() for t in ts]; [t.join() for t in ts]
print(f"threads with a switch point: {box[0]:,} of {N*W:,}  lost {N*W-box[0]:,}")
