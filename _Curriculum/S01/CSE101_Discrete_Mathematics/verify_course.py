#!/usr/bin/env python3
"""Reruns every check of this course and prints one line for each.

  python verify_course.py            everything
  python verify_course.py labs       the labs only (also: claims, homework, portfolio, exam)

What it does
  claims     labs/audit/check_claims.py: statements of the old text; check_chapters.py: the chapters as they are now
  labs       for each lab: the empty starter must FAIL, the reference solution on the lab page must PASS,
             every wrong version in labN/mutants/ must FAIL (a mutant file holds only the wrong functions; they replace
             those of the reference), and the commands printed on the page must give the printed output in four runs with
             different hash seeds
  homework   exercises/check_sheets.py: the numbers in the worked solutions; then each bold number is changed in a copy, and
             the checker must notice it (the same for the exam)
  portfolio  portfolio/test_claims.py: no small counterexample for slots 1 to 8, one for each claim of slots 9 and 10
  exam       exam/check_exam.py: the numbers in the model answers

A green run means that these programs agree with these pages. Claims about infinitely many cases are proved in the text.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
BAD = []


def run(args, cwd, seed="0"):
    p = subprocess.run([sys.executable] + args, cwd=cwd, env=dict(ENV, PYTHONHASHSEED=seed), capture_output=True, text=True, encoding="utf-8", timeout=600)
    return p.returncode, p.stdout, p.stderr


def report(ok, text):
    print("[%s] %s" % ("ok" if ok else "PROBLEM", text), flush=True)
    if not ok:
        BAD.append(text)


def script(path, name, *args):
    code, out, err = run([os.path.basename(path)] + list(args), os.path.dirname(path))
    last = (out.strip().splitlines() or [err.strip()[-200:]])[-1]
    report(code == 0 and last == "RESULT: ALL PASS", "%s: %s" % (name, last))


def reference(page):
    blocks = re.findall(r"```python\n(# reference solution\n.*?)```", open(page, encoding="utf-8").read(), re.S)
    assert len(blocks) == 1, page
    return blocks[0]


def lab(n):
    page, = glob.glob(os.path.join(HERE, "labs", "LAB%d_*.md" % n))
    folder = os.path.join(HERE, "labs", "lab%d" % n)
    ref = reference(page)
    with tempfile.TemporaryDirectory() as tmp:
        def grade(text):
            path = os.path.join(tmp, "submission.py")
            open(path, "w", encoding="utf-8").write(text)
            code, out, err = run(["check_lab%d.py" % n, path], folder)
            return code, out.count("[PASS]"), out.count("[FAIL]"), (out.strip().splitlines() or [err])[-1]
        code, ok, bad, last = grade(open(os.path.join(folder, "lab%d_student.py" % n), encoding="utf-8").read())
        report(code == 1 and ok == 0 and last == "RESULT: SOME FAILED", "Lab %d: empty starter fails (%d of %d checks)" % (n, bad, ok + bad))
        code, ok, bad, last = grade(ref)
        report(code == 0 and bad == 0 and last == "RESULT: ALL PASS", "Lab %d: reference solution passes (%d checks, %d failed)" % (n, ok, bad))
        mutants = sorted(glob.glob(os.path.join(folder, "mutants", "*.py")))
        survivors = [os.path.basename(m) for m in mutants
                     if (lambda r: r[0] != 1 or r[2] < 1 or r[3] != "RESULT: SOME FAILED")(grade(ref + "\n\n" + open(m, encoding="utf-8").read()))]
        report(bool(mutants) and not survivors, "Lab %d: %d of %d wrong versions fail%s" % (n, len(mutants) - len(survivors), len(mutants), " SURVIVED: " + ", ".join(survivors) if survivors else ""))
        # the commands on the page, run with the reference in place of the student's file
        work = os.path.join(tmp, "w")
        shutil.copytree(folder, work)
        open(os.path.join(work, "lab%d_student.py" % n), "w", encoding="utf-8").write(ref)
        text, good, wrong = open(page, encoding="utf-8").read(), 0, []
        for cmd, want in re.findall(r"```powershell\npython -c \"(.*?)\"\n(?:python check_lab\d\.py\n)?```\n\nExpected output[^\n]*\n\n```text\n(.*?)```", text, re.S):
            for seed in "0123":                                            # the order of a set of strings depends on the seed
                code, out, err = run(["-c", cmd], work, seed)
                if out != want:
                    wrong.append(cmd[:70] + " -> " + (out or err)[:300])
                    break
            else:
                good += 1
        report(good > 0 and not wrong, "Lab %d: %d commands of the page print what the page shows%s" % (n, good, "".join("\n     " + w for w in wrong)))


def tamper(folder, checker):
    """Change each number in bold on the pages, one at a time, in a copy. The checker must notice every change."""
    caught, missed = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, "c")
        shutil.copytree(os.path.join(HERE, folder), copy)
        for page in sorted(glob.glob(os.path.join(copy, "*.md"))):
            text = open(page, encoding="utf-8").read()
            for m in re.finditer(r"\*\*(?=\S)([^*\n]+)\*\*", text):
                digits = [m.start(1) + i for i, c in enumerate(m.group(1)) if c in "0123456789"]
                if not digits:
                    continue
                at = digits[-1]
                open(page, "w", encoding="utf-8").write(text[:at] + str((int(text[at]) + 1) % 10) + text[at + 1:])
                if run([checker], copy)[0]:
                    caught += 1
                else:
                    missed.append("%s: %s" % (os.path.basename(page), m.group(0)))
            open(page, "w", encoding="utf-8").write(text)
    report(caught > 0 and not missed, "%s notices %d of %d changed numbers%s" % (checker, caught, caught + len(missed), "".join("\n     missed " + x for x in missed)))


PARTS = {"claims": lambda: [script(os.path.join(HERE, "labs", "audit", "check_claims.py"), "Statements of the old text"),
                            script(os.path.join(HERE, "labs", "audit", "check_chapters.py"), "Chapters as they are now")],
         "labs": lambda: [lab(n) for n in range(1, 6)],
         "homework": lambda: [script(os.path.join(HERE, "exercises", "check_sheets.py"), "Homework"), tamper("exercises", "check_sheets.py")],
         "portfolio": lambda: script(os.path.join(HERE, "portfolio", "test_claims.py"), "Portfolio claims", "--check"),
         "exam": lambda: [script(os.path.join(HERE, "exam", "check_exam.py"), "Exam"), tamper("exam", "check_exam.py")]}

if __name__ == "__main__":
    for part in sys.argv[1:] or PARTS:
        PARTS[part]()
    print("RESULT: " + ("ALL PASS" if not BAD else "%d PROBLEM(S)" % len(BAD)))
    sys.exit(1 if BAD else 0)
