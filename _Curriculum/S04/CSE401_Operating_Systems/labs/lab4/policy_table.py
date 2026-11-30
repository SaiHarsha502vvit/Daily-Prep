"""Average turnaround and average response time of every policy on a workload, read from the grader's
exact expectations (check_lab4.EXPECTED). Usage: python3 policy_table.py [workload ...]"""
import sys
from check_lab4 import EXPECTED, WORKLOADS

def main():
    names = sys.argv[1:] or ["convoy", "staggered"]
    for w in names:
        print(f"{w}: " + ", ".join(f"{j.name}(arrive {j.arrival}, {'+'.join(map(str, j.bursts))})" for j in WORKLOADS[w]))
        print(f"  {'policy':10}{'avg turnaround':>16}{'avg response':>14}")
        for (wl, p, q), res in EXPECTED.items():
            if wl != w: continue
            n = len(res)
            ta = sum(v[1] for v in res.values()) / n; rt = sum(v[2] for v in res.values()) / n
            label = p.upper() + ("" if q is None else f" q={q}")
            print(f"  {label:10}{ta:16.2f}{rt:14.2f}")

if __name__ == "__main__":
    main()
