#!/usr/bin/env python3
"""Grader for Lab 8 Part B (B3-DB).  Usage:  python check_lab8b.py [lab8_prediction.txt]

Plays the scenario of partb.py itself on the course server (crash included), looks at the WAL of two updates, and compares
with the predictions in your file.  Prediction file format, one `name = value` per line, `#` starts a comment:
    survivors = 1,2,3         the ids of the rows that exist after the restart, in order
    note_of_1 = x             the note of row 1 after the restart
    versions_on_page = 4      row versions physically on page 0 of the table after the restart (aborted ones included)
    first_update_page_image = yes|no     does the WAL record of the first update after a checkpoint carry a page image?
    second_update_page_image = yes|no    and the second update of the same page?
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import partb  # noqa: E402

KEYS = ["survivors", "note_of_1", "versions_on_page", "first_update_page_image", "second_update_page_image"]


def parse(path):
    got = {}
    for line in open(path, encoding="utf-8"):
        line = line.split("#")[0].strip()
        if "=" in line:
            k, v = line.split("=", 1)
            got[k.strip()] = v.strip().replace(" ", "")
    return got


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "lab8_prediction.txt")
    if not os.path.exists(path):
        print("[FAIL] B prediction file: %s does not exist; write your predictions first (see the lab page)" % os.path.basename(path))
        print("RESULT: SOME FAILED")
        return 1
    pred = parse(path)
    actual = dict(partb.scenario())
    upd = partb.wal_facts()
    actual["first_update_page_image"] = "yes" if any(int(r[3]) > 0 for r in upd[0]) else "no"
    actual["second_update_page_image"] = "yes" if any(int(r[3]) > 0 for r in upd[1]) else "no"
    actual = {k: str(v).replace(" ", "") for k, v in actual.items()}
    bad = 0
    for k in KEYS:
        if k not in pred:
            print("[FAIL] B %s: no prediction in the file" % k)
            bad += 1
        elif pred[k].lower() != actual[k].lower():
            hint = {"survivors": "think about which transactions had a commit record in the flushed log",
                    "note_of_1": "who changed row 1, and did that transaction commit?",
                    "versions_on_page": "redo repeats history: what does PostgreSQL do with the versions of transactions that never committed?",
                    "first_update_page_image": "what protects a page against a torn write after a checkpoint?",
                    "second_update_page_image": "has the page been covered since the checkpoint?"}[k]
            print("[FAIL] B %s: you predicted %s, the run gave %s (%s)" % (k, pred[k], actual[k], hint))
            bad += 1
        else:
            print("[PASS] B %s: %s" % (k, actual[k]))
    print("RESULT: " + ("SOME FAILED" if bad else "ALL PASS"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
