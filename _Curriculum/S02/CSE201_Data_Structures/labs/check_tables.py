#!/usr/bin/env python3
"""Compare the tables of the lectures with a fresh run of the programs that the lectures name.

Usage:  python check_tables.py L01 L02          (needs python, javac and java)

For each lecture it runs every command that the page names (`java -cp out X ...`, `python x.py ...`) in the lab folders
that the page links. Then it looks for each table of the page in the output:

  Markdown output   if at least half of the rows stand in one output table, all rows and the numbers of the header must stand there
  plain output      a row of numbers is confirmed by an output line with the same numbers in the same order,
                    found after the line that confirmed the row above it;
                    if at least half of the rows are confirmed, all must be

All other tables are written by hand. The program lists them with their line number: nothing has checked them but a reader.
L06 and L07 have their own checker in lab3/check_lectures.py.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉−⁰¹²³⁴⁵⁶⁷⁸⁹×", "0123456789-0123456789x")


def clean(row):
    """The cells of a row without differences of notation: n² and n^2, ≤ and <=, c·n and c*n."""
    row = row.replace("≤", "<=").replace("≥", ">=").replace("⁺", "+").translate(DIGITS)
    return tuple(re.sub(r"[\s*`^·]", "", c) for c in re.split(r"(?<!\\)\|", row.strip())[1:-1])


def markdown_tables(lines):
    """(index of the header, header, rows) of every Markdown table"""
    i, found = 0, []
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"\|[ :|-]+\|$", lines[i + 1].strip()):
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            found.append((i, lines[i], lines[i + 2:j]))
            i = j
        else:
            i += 1
    return found


def numbers(text):
    return [x.replace(",", "") for x in re.findall(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?", text.translate(DIGITS))]


def in_order(want, line):
    rest = iter(line)
    return all(any(x == y for y in rest) for x in want)


def is_numeric(row):
    """Only rows of numbers may be confirmed by their numbers alone (the first cell may be a name); a sentence may not."""
    if re.search(r"[OΘΩ]\(", row):          # O(1) is a bound, not the number 1
        return False
    return len(numbers(row)) > 1 and all(len(re.sub(r"[\d,./%+() n-]", "", c)) <= 2 and re.search(r"\d|^-?$", c) for c in clean(row)[1:])


def outputs(page, tmp):
    """Run every command that the page names, in the first linked folder that has the program."""
    folders = [os.path.join(HERE, x) for x in sorted(set(re.findall(r"\.\./labs/(lab\d+)/", page)))]
    text, problems = [], []
    commands = sorted(set(re.findall(r"java -cp out [A-Z]\w+(?: [\w.]+)*|python [a-z]\w+\.py(?: [\w./]+)*", page)) - {"python check_tables.py " + x for x in re.findall(r"check_tables\.py (\w+)", page)})
    for number, folder in enumerate(folders):
        out = os.path.join(tmp, "out%d" % number)
        os.makedirs(out, exist_ok=True)
    for command in commands:
        words = command.split()
        program = words[3] + ".java" if words[0] == "java" else words[1]
        homes = [(i, f) for i, f in enumerate(folders) if os.path.exists(os.path.join(f, program))]
        if not homes:
            problems.append("%s: no linked lab folder has %s" % (command, program))
            continue
        i, folder = homes[0]
        if words[0] == "java":
            out = os.path.join(tmp, "out%d" % i)
            if not os.path.exists(os.path.join(out, words[3] + ".class")):
                c = subprocess.run(["javac", "-encoding", "UTF-8", "-d", out, "-sourcepath", folder, os.path.join(folder, program)], capture_output=True, text=True)
                if c.returncode:
                    problems.append("%s does not compile: %s" % (program, c.stderr[:200]))
                    continue
            run = ["java", "-cp", out] + words[3:]
        else:
            run = [sys.executable] + words[1:]
        p = subprocess.run(run, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=folder, timeout=600)
        if p.returncode and not p.stdout.strip():          # a grader run on a wrong solution may fail, but must print
            problems.append("%s ended with code %d: %s" % (command, p.returncode, p.stderr.strip()[-200:]))
        text += p.stdout.splitlines() + [""]        # the empty line keeps the tables of two commands apart
    return commands, text, problems


def check(path, tmp):
    name, page = os.path.basename(path)[:3], open(path, encoding="utf-8").read()
    commands, text, problems = outputs(page, tmp)
    printed = [(clean(h), {clean(r) for r in rows}) for _, h, rows in markdown_tables(text)]
    plain = [numbers(x) for x in text if not x.startswith("|")]
    confirmed, by_hand, programs = 0, [], 0
    for i, header, rows in markdown_tables(page.split("\n")):
        best = max(printed, key=lambda p: (sum(clean(r) in p[1] for r in rows), p[0] == clean(header)), default=((), set()))
        good = [clean(r) in best[1] or clean(r)[0] == "..." for r in rows]
        if 2 * sum(good) >= len(rows):
            if re.findall(r"\d+", " ".join(best[0])) != re.findall(r"\d+", " ".join(clean(header))):      # Φ and phi may differ
                problems.append("line %d: the header differs from the output: %s" % (i + 1, header[:150]))
        else:
            good, at = [], -1          # the rows must appear in the output in the same order as on the page
            for r in rows:
                hit = next((k for k in range(at + 1, len(plain)) if is_numeric(r) and in_order(numbers(r), plain[k])), None)
                good.append(hit is not None)
                at = hit if hit is not None else at
        if 2 * sum(good) >= len(rows):
            programs += 1
            confirmed += sum(good)
            problems += ["line %d is not in the output: %s" % (i + 3 + k, rows[k][:150]) for k in range(len(rows)) if not good[k]]
        else:
            by_hand.append("%d %s" % (i + 1, " / ".join(c.strip() for c in header.split("|") if c.strip())[:60]))
    print("%s: %d commands, %d rows in %d tables confirmed, %d tables by hand" % (name, len(commands), confirmed, programs, len(by_hand)))
    for x in by_hand:
        print("    by hand, line " + x)
    for x in problems:
        print("    PROBLEM " + x)
    return len(problems)


def main():
    names = sys.argv[1:] or sys.exit(__doc__)
    tmp, total = tempfile.mkdtemp(prefix="tables_"), 0
    try:
        for name in names:
            paths = glob.glob(os.path.join(HERE, "..", "lectures", name + "_*.md"))
            if len(paths) != 1:
                sys.exit("no lecture " + name)
            total += check(paths[0], os.path.join(tmp, name))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("RESULT: " + ("ALL PASS" if not total else "%d PROBLEM(S)" % total))
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
