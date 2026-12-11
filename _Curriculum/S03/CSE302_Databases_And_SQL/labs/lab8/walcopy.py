#!/usr/bin/env python3
"""Copies one file: the archive_command and restore_command of the course demos, the same on every system.
Usage: python walcopy.py SOURCE DESTINATION     exit 0 if copied; exit 1 if the source is missing; a destination that exists
is never overwritten (an archive keeps what it has), and counts as success only if it is identical."""
import filecmp
import os
import shutil
import sys

src, dst = sys.argv[1], sys.argv[2]
if not os.path.exists(src):
    sys.exit(1)
if os.path.exists(dst):
    sys.exit(0 if filecmp.cmp(src, dst, shallow=False) else 1)
os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
shutil.copyfile(src, dst + ".part")
os.replace(dst + ".part", dst)
