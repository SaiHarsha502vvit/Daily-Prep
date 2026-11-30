"""Lottery scheduling: each tick, draw a random ticket; the holder runs. Compare with the deterministic
virtual-runtime scheduler in fair_share_sim.py. Usage: python3 lottery_demo.py [tickets_a] [tickets_b]"""
import random, sys
ta = int(sys.argv[1]) if len(sys.argv) > 1 else 1024
tb = int(sys.argv[2]) if len(sys.argv) > 2 else 335
print(f"tickets {ta} and {tb}: expected share of A = {100 * ta / (ta + tb):.1f}%")
for n in (100, 1_000, 100_000):
    rng = random.Random(n)
    wins = sum(rng.randrange(ta + tb) < ta for _ in range(n))
    print(f"  {n:>7} draws: A got {100 * wins / n:5.1f}%")
