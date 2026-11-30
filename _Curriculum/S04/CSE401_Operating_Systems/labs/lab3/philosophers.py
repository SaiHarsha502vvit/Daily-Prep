"""Five dining philosophers. Everyone takes the LEFT fork, then tries the RIGHT fork with a timeout.
Run: python3 philosophers.py"""
import threading, time

N = 5
def dine(order, meals=3, patience=1.0):
    forks = [threading.Lock() for _ in range(N)]
    start, giveup = threading.Barrier(N), threading.Barrier(N)
    stuck, eaten = [], [0] * N
    def philosopher(i):
        left, right = i, (i + 1) % N
        first, second = (left, right) if order == "left-first" else (min(left, right), max(left, right))
        for _ in range(meals):
            forks[first].acquire()
            if order == "left-first" and eaten[i] == 0:
                try: start.wait(timeout=2)            # force the unlucky schedule: all hold one fork
                except threading.BrokenBarrierError: pass
            if not forks[second].acquire(timeout=patience):
                stuck.append(i)
                try: giveup.wait(timeout=2)           # everyone keeps their fork until all have timed out
                except threading.BrokenBarrierError: pass
                forks[first].release(); return
            eaten[i] += 1
            forks[second].release(); forks[first].release()
    ts = [threading.Thread(target=philosopher, args=(i,)) for i in range(N)]
    t0 = time.perf_counter()
    for t in ts: t.start()
    for t in ts: t.join()
    return eaten, sorted(stuck), time.perf_counter() - t0

for order in ("left-first", "lowest-number-first"):
    eaten, stuck, dt = dine(order)
    print(f"{order:20s} meals eaten {eaten}  gave up: {stuck if stuck else 'nobody'}  ({dt:.2f} s)")
