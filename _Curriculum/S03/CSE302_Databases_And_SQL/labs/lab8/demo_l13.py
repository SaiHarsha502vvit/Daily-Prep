#!/usr/bin/env python3
"""Every number and live run of lecture L13.   Usage: python demo_l13.py <crash|combos|force|walorder|twice|group|aries|aries2|walinfo|syncoff|pitr>"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_l13_pg as d
import demo_l13_sim as sim

COMMANDS = {"crash": d.cmd_crash, "walinfo": d.cmd_walinfo, "syncoff": d.cmd_syncoff, "pitr": d.cmd_pitr, "combos": sim.cmd_combos, "force": sim.cmd_force,
            "walorder": sim.cmd_walorder, "twice": sim.cmd_twice, "group": sim.cmd_group, "aries": sim.cmd_aries, "aries2": sim.cmd_aries2}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    COMMANDS[sys.argv[1]]()
