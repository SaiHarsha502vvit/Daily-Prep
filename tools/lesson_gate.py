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


FRAME = [r"\*\*The whole lecture in a few sentences\.\*\*.*?\n\n", r"^#+ [^\n]*big picture.*?(?=^## )", r"^#+ [^\n]*Before you start.*?(?=^## )",
         r"^#+ [^\n]*misconception.*?(?=^## )", r"^#+ [^\n]*Key terms.*?(?=^## )", r"^#+ [^\n]*on one page.*?(?=^## |\*\*Next|\Z)", r"^#+ [^\n]*Self-test.*?(?=^## |\*\*Next|\Z)"]
LIMITS = {"selftest": 10, "misconceptions": 8, "terms": 12}       # section 6 and 7 of the standard: "a few", "avoid repeating the whole lesson"


def section(s, pat):
    m = re.search(pat, s, re.M | re.S | re.I)
    return m.group(0) if m else ""


def words(text):
    return set(w for w in re.findall(r"[a-zα-ω0-9]{4,}", text.lower()))


def size(s):
    """The orientation and revision layer may not outgrow the lesson, and the self-test may not repeat the challenges."""
    out, total = [], len(s.split())
    frame = sum(len(section(s, p).split()) for p in FRAME[1:])
    if section(s, FRAME[0]) not in section(s, FRAME[1]):           # count the summary once: it usually sits inside the big picture
        frame += len(section(s, FRAME[0]).split())
    limit = max(900, min(2100, total // 4))          # the reviewed ADS lectures L01-L07 run 1,326 to 1,852 words
    if frame > limit:
        out.append(("size", "orientation and revision parts are %d words (limit %d: a quarter of the lesson, at most 2,100)" % (frame, limit)))
    read = re.search(r"^\*\*How to read this diagram\.\*\*.*", section(s, FRAME[1]), re.M)
    if read and len(read.group(0).split()) > 70:          # it should say how to read the map, not retell the lesson
        out.append(("size", "the big picture's reading paragraph has %d words (limit 70): say where to start and which part is where" % len(read.group(0).split())))
    test = section(s, FRAME[6]).split("<details>")[0]
    tasks = re.findall(r"^\d+\. (.*)", test, re.M)
    rows = {"misconceptions": section(s, FRAME[3]).count("\n|") - 2, "terms": section(s, FRAME[4]).count("\n|") - 2, "selftest": len(tasks)}
    for k, n in rows.items():
        if n > LIMITS[k]:
            out.append(("size", "%s has %d entries (limit %d): keep the ones a learner most needs" % (k, n, LIMITS[k])))
    challenges = re.findall(r"\*\*(?:Section )?Challenge[^*]*\*\*:?(.*?)(?=<details>|\n\n)", s, re.S)
    for task in tasks:
        w = words(task)
        for c in challenges:
            if len(w) >= 5 and len(w & words(c)) >= 0.8 * len(w):      # near-copies only; same skill with new numbers needs a reader
                out.append(("size", "self-test task repeats a challenge: %s" % task[:70]))
                break
    return out


def gate(path):
    s = open(path, encoding="utf-8").read()
    prose = re.sub(r"```.*?```|`[^`\n]*`", "", s, flags=re.S)
    missing = [(k, t) for k, t, f in ITEMS if not f(s)]
    for pat, what in FORBIDDEN:
        for m in re.finditer(pat, prose, re.I if what == "filler word" else 0):
            missing.append(("text", "%s: ...%s..." % (what, " ".join(prose[max(0, m.start() - 25):m.end() + 15].split()))))
    missing += size(s)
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
            print("| %s | %s | %d |" % (name[:44], " | ".join("-" if k in keys else "ok" for k, _, _ in ITEMS), sum(k in ("text", "format", "size") for k in keys)))
        else:
            print("%s: %s" % (name, "ok" if not m else ""))
            for _, t in m:
                print("   missing or wrong: " + t)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
