"""Keep Claude Code and Codex in contact: unread messages, claims, and staged files that belong to the other agent.

Run it before you claim a path, before you commit, and when you finish:

    python tools/agent_board.py claude            # or: codex
    python tools/agent_board.py claude --watch    # print one line whenever the other agent changes its page

A message counts as read when your own page mentions its number or a later one, for example "answer to X-5".
The program only reads. Exit code 1 means: something needs your attention first.
"""
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(ROOT, "00_CONTEXT", "agents")
LETTER = {"claude": "C", "codex": "X"}


def page(agent):
    with open(os.path.join(BOARD, agent + ".md"), encoding="utf-8") as f:
        return f.read()


def messages(agent):
    """[(number, title line)] of the messages that this agent wrote, oldest first."""
    found = re.findall(r"^### %s-(\d+)\b(.*)$" % LETTER[agent], page(agent), re.M)
    return sorted((int(n), title.strip(" ·")) for n, title in found)


def claims(agent):
    """The paths in the table 'Working on now'."""
    part = re.search(r"^## Working on now\n(.*?)(?=^## |\Z)", page(agent), re.M | re.S)
    rows = [line.split("|")[2] for line in part.group(1).split("\n") if line.startswith("|") and line.count("|") >= 4] if part else []
    return [p.rstrip("/") for cell in rows for p in re.findall(r"`([^`]+)`", cell)]


def covers(claim, path):
    return path == claim or path.startswith(claim + "/")


def unread(me, other):
    seen = max([int(n) for n in re.findall(r"\b%s-(\d+)\b" % LETTER[other], page(me))] or [0])
    return [(n, title) for n, title in messages(other) if n > seen]


def staged():
    out = subprocess.run(["git", "diff", "--cached", "--name-only", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def report(me, other):
    new, mine, theirs = unread(me, other), claims(me), claims(other)
    both = [(a, b) for a in mine for b in theirs if covers(a, b) or covers(b, a)]
    foreign = [p for p in staged() if any(covers(c, p) for c in theirs)]
    print("%s has claimed:" % other, *(theirs or ["nothing"]), sep="\n  ")
    print("you (%s) have claimed:" % me, *(mine or ["nothing"]), sep="\n  ")
    for n, title in new:
        print("UNREAD   %s-%d %s" % (LETTER[other], n, title))
    for a, b in both:
        print("CONFLICT both claim: %s and %s" % (a, b))
    for p in foreign:
        print("CONFLICT staged, but claimed by %s: %s" % (other, p))
    count = len(new) + len(both) + len(foreign)
    print("RESULT: %s" % ("nothing waiting" if not count else "%d POINT(S) NEED ATTENTION" % count))
    return 1 if count else 0


def watch(other):
    old = (messages(other), claims(other))
    while True:
        time.sleep(5)
        try:
            new = (messages(other), claims(other))
        except OSError:             # the other agent is saving the file just now
            continue
        for n, title in new[0]:
            if (n, title) not in old[0]:
                print("%s wrote %s-%d %s" % (other, LETTER[other], n, title), flush=True)
        for word, a, b in (("claimed", new[1], old[1]), ("released", old[1], new[1])):
            paths = [p for p in a if p not in b]
            if paths:
                print("%s %s: %s" % (other, word, ", ".join(paths)), flush=True)
        old = new


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2 or sys.argv[1] not in LETTER:
        sys.exit(__doc__)
    ME = sys.argv[1]
    OTHER = "codex" if ME == "claude" else "claude"
    if "--watch" in sys.argv[2:]:
        watch(OTHER)
    sys.exit(report(ME, OTHER))
