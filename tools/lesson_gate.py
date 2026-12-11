#!/usr/bin/env python3
"""The part of the quality gate (LEARNING_DOC_STANDARD.md, section 10) that a program can check.

Usage:  python tools/lesson_gate.py PAGE.md [PAGE.md ...]      one line per missing item; exit code 1 if anything is missing
        python tools/lesson_gate.py --table PAGE.md ...        a summary table

It finds what is ABSENT. It cannot judge whether an explanation is good or a claim is true: a person (or a second reader)
has to do the rest of the gate.
"""
import re
import sys

ITEMS = [
    ("why", "header row 'Why this matters'", lambda s: re.search(r"^\| \*\*Why this matters", s, re.M)),
    ("outcomes", "header row with outcomes", lambda s: re.search(r"^\| \*\*(What you can do afterwards|Learning outcomes|Outcomes)", s, re.M)),
    ("route", "header row with time and route (core path, deep dives, practice)", lambda s: re.search(r"^\| \*\*(Time and route|Route and time)", s, re.M)),
    ("tested", "header row with the verified environment", lambda s: re.search(r"^\| \*\*(Verified on|Tested with)", s, re.M)),
    ("refresh", "section 'Before you start' (prerequisite refresh)", lambda s: re.search(r"^#+ .*Before you start", s, re.M)),
    ("map", "section 'The big picture' with a map", lambda s: re.search(r"^#+ .*big picture[^#]*?```mermaid", s, re.M | re.S | re.I)),
    ("example", "at least one table (example, trace or comparison)", lambda s: s.count("\n| --- ") + s.count("\n|---") >= 3),
    ("predict", "a prediction question before a result", lambda s: re.search(r"guess|predict", s, re.I)),
    ("practice", "practice with worked answers", lambda s: s.count("<details>") >= 3),
    ("misconceptions", "section 'Common misconceptions'", lambda s: re.search(r"^#+ .*misconception", s, re.M | re.I)),
    ("terms", "section 'Key terms'", lambda s: re.search(r"^#+ .*Key terms", s, re.M)),
    ("selftest", "section 'Self-test' with an answer key", lambda s: re.search(r"^#+ .*Self-test.*?<details>", s, re.M | re.S)),
    ("recap", "one-page recap", lambda s: re.search(r"on one page", s, re.I)),
    ("next", "a link to what comes next", lambda s: re.search(r"\*\*Next:\*\*", s)),
]
FORBIDDEN = [(r"\b(TODO|FIXME|TBD|XXX)\b", "drafting note"), (r"<<[A-Z]+>>|@@\w+@@", "placeholder"),
             (r"\b(obviously|simply|trivially|as everyone knows)\b", "filler word"), (r"\b(I ran|in my sandbox)\b", "diary voice")]


def gate(path):
    s = open(path, encoding="utf-8").read()
    prose = re.sub(r"```.*?```|`[^`\n]*`", "", s, flags=re.S)
    missing = [(k, t) for k, t, f in ITEMS if not f(s)]
    for pat, what in FORBIDDEN:
        for m in re.finditer(pat, prose, re.I if what == "filler word" else 0):
            missing.append(("text", "%s: ...%s..." % (what, " ".join(prose[max(0, m.start() - 25):m.end() + 15].split()))))
    if s.count("```") % 2 or s.count("<details>") != s.count("</details>"):
        missing.append(("format", "code fences or <details> not balanced"))
    if not re.search(r"[.!?)|`*:]\s*$", s.rstrip() + "\n"):
        missing.append(("format", "the page does not end with a complete sentence"))
    return missing


def main():
    args = [a for a in sys.argv[1:] if a != "--table"]
    table, bad = "--table" in sys.argv, 0
    if table:
        print("| Page | " + " | ".join(k for k, _, _ in ITEMS) + " | text |\n| --- |" + " --- |" * (len(ITEMS) + 1))
    for p in args:
        m = gate(p)
        bad += bool(m)
        name = re.split(r"[\\/]", p)[-1]
        if table:
            keys = [k for k, _ in m]
            print("| %s | %s | %d |" % (name[:44], " | ".join("-" if k in keys else "ok" for k, _, _ in ITEMS), sum(k in ("text", "format") for k in keys)))
        else:
            print("%s: %s" % (name, "ok" if not m else ""))
            for _, t in m:
                print("   missing or wrong: " + t)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
