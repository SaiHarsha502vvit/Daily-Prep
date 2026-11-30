"""A fair scheduler in 20 lines: always run the task with the smallest virtual runtime (vruntime);
while it runs, its vruntime grows by (ticks run) * 1024 / weight, so a heavy task's clock runs slowly.
Usage: python3 fair_share_sim.py [nice_a] [nice_b] [ticks]      (defaults 0 5 100000; 1 tick = 1 ms)
WEIGHT: the kernel's nice-to-weight table, entries for nice 0..10 (each step about 1.25x; nice 0 = 1024).
Not re-verified here against the kernel source; the measurements in this lab agree with it."""
import sys
WEIGHT = {0: 1024, 1: 820, 2: 655, 3: 526, 4: 423, 5: 335, 6: 272, 7: 215, 8: 172, 9: 137, 10: 110}

def shares(nices, ticks):
    vrun = [0.0] * len(nices); got = [0] * len(nices)
    for _ in range(ticks):
        i = min(range(len(nices)), key=lambda k: (vrun[k], k))   # smallest vruntime runs (ties: lower index)
        got[i] += 1
        vrun[i] += 1024 / WEIGHT[nices[i]]
    return got

if __name__ == "__main__":
    na = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    nb = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    ticks = int(sys.argv[3]) if len(sys.argv) > 3 else 100_000
    got = shares([na, nb], ticks)
    wa, wb = WEIGHT[na], WEIGHT[nb]
    print(f"weights {wa} and {wb}: predicted share {100 * wa / (wa + wb):.1f}% / {100 * wb / (wa + wb):.1f}%")
    print(f"simulated over {ticks} ticks: {100 * got[0] / ticks:.1f}% / {100 * got[1] / ticks:.1f}%   ratio {got[0] / got[1]:.2f}")
