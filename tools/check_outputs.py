#!/usr/bin/env python3
"""Compare the program outputs shown in a Markdown page with fresh runs of the programs.

Usage:  python tools/check_outputs.py PAGE.md FOLDER [FOLDER ...]

Every ```text block that starts with a line `$ python script.py args` is checked: the script is looked up in the given
folders and run there, and every line of the block must occur in its output (a line `...` stands for lines left out).
Blocks without a command line are compared with the outputs of all commands of the page; lines found nowhere are listed
as "unchecked" so that a person can look at them. Exit code 1 if a block with a command differs.
"""
import os
import re
import subprocess
import sys


def main():
    page, folders = sys.argv[1], sys.argv[2:]
    text = open(page, encoding="utf-8").read()
    blocks = re.findall(r"```text\n(.*?)```", text, re.S)
    outputs, bad, loose = {}, 0, []

    def run(cmd):
        if cmd not in outputs:
            args = cmd.split()[1:]
            folder = next((f for f in folders if os.path.exists(os.path.join(f, args[0]))), None)
            if folder is None:
                outputs[cmd] = None
            else:
                r = subprocess.run([sys.executable, "-B"] + args, cwd=folder, capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", timeout=900)
                outputs[cmd] = [x.rstrip() for x in (r.stdout + r.stderr).splitlines()]
        return outputs[cmd]
    for b in blocks:
        lines = b.splitlines()
        if not lines or not re.match(r"\$ python3? \S+\.py", lines[0]):
            loose.append(lines)
            continue
        cmd, body = lines[0][2:].split("#")[0].strip(), [x.rstrip() for x in lines[1:]]
        got = run(cmd)
        if got is None:
            print("SKIP  %s: script not found in the given folders" % cmd)
            continue
        miss = [x for x in body if x.strip() and x.strip() not in ("...", "[...]") and x not in got]
        bad += bool(miss)
        print("%s  %s" % ("DIFF" if miss else "ok  ", cmd))
        for x in miss[:6]:
            print("        not in a fresh run: %r" % x)
    everything = {x for o in outputs.values() if o for x in o}
    for lines in loose:
        miss = [x for x in lines if x.strip() and x.rstrip() not in everything]
        if miss:
            print("unchecked block (%d of %d lines not printed by the page's commands): %r" % (len(miss), len(lines), miss[0][:90]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
