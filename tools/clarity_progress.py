#!/usr/bin/env python3
"""Progress of the clarity rewrite (every page explained step by step, as rule 7 of the authoring guide describes).

Usage:  python tools/clarity_progress.py            (writes _Curriculum/CLARITY_PROGRESS.md)

Teaching pages are the files with the role lecture, exercise, lab or project in 00_CURRICULUM/audit/file_roles.csv, plus the
pages inside rebuilt courses.  A page counts as done only when its path stands in _Curriculum/clarity_done.txt, which is
written by hand after a second reader (not the author) has read it in good part, run its examples and found the tables equal.
"""
import collections
import csv
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
rows = list(csv.DictReader(open(os.path.join(ROOT, "00_CURRICULUM/audit/file_roles.csv"), encoding="utf-8")))
pages = {r["path"]: r["course"] for r in rows if r["role"] in ("lecture", "exercise", "lab", "project") and os.path.exists(os.path.join(ROOT, r["path"]))}
done = [x.strip() for x in open(os.path.join(ROOT, "_Curriculum/clarity_done.txt"), encoding="utf-8") if x.strip() and not x.startswith("#")]
for d in done:
    assert os.path.exists(os.path.join(ROOT, d)), "listed as done but missing: " + d
    pages.setdefault(d, next((c for p, c in pages.items() if os.path.dirname(p).split("/")[:3] == os.path.dirname(d).split("/")[:3]), "B3-DB"))
total, ok = collections.Counter(pages.values()), collections.Counter(pages[d] for d in done)
out = ["# Clarity Rewrite — Progress", "",
       "Goal (asked for on 2026-12-10): every teaching page explains step by step, one idea at a time, with the data before and after each step. "
       "The recipe is rule 7 of the [authoring guide](TEMPLATES/course_authoring_guide.md); the model page is "
       "[L01 of the databases course](S03/CSE302_Databases_And_SQL/lectures/L01_Relational_Model_And_Algebra.md).", "",
       "**%d of %d pages done.** A page is counted only after its examples have been run and compared with the page, and a second reader has checked the explanation in sections taken from all its parts. "
       "This page is written by `tools/clarity_progress.py`; do not edit it by hand." % (len(done), len(pages)), "",
       "| Course | Pages | Done |", "| --- | --- | --- |"]
out += ["| %s | %d | %d |" % (c or "(no course)", n, ok[c]) for c, n in sorted(total.items())]
out += ["", "## Finished pages", ""] + ["- [%s](%s)" % (os.path.basename(d)[:-3].replace("_", " "), os.path.relpath(os.path.join(ROOT, d), os.path.join(ROOT, "_Curriculum")).replace("\\", "/")) for d in done]
open(os.path.join(ROOT, "_Curriculum/CLARITY_PROGRESS.md"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("%d of %d pages done" % (len(done), len(pages)))
