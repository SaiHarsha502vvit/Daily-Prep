#!/usr/bin/env python3
"""Every number and live run of lecture L14.
Usage: python demo_l14.py <partition|shardkey|reshard|quorum|colstore|docs|standby|failover|twopc>"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_l14_data as dd

COMMANDS = {"partition": dd.cmd_partition, "shardkey": dd.cmd_shardkey, "reshard": dd.cmd_reshard, "quorum": dd.cmd_quorum,
            "colstore": dd.cmd_colstore, "docs": dd.cmd_docs}
try:
    import demo_l14_dist as ds
    COMMANDS.update({"standby": ds.cmd_standby, "failover": ds.cmd_failover, "twopc": ds.cmd_twopc})
except ImportError:
    pass

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    COMMANDS[sys.argv[1]]()
