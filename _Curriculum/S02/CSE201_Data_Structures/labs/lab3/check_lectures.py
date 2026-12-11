#!/usr/bin/env python3
"""Compare lectures L06 and L07 with the programs of this folder.

Usage:  python check_lectures.py            (from labs/lab3; needs javac and java; takes about 30 seconds)

  tables   every row of a table that a program prints must occur in a fresh run of the command named before the table.
           SortTrace prints Markdown, so its rows must be equal. DemoL06 and DemoL07 print plain text, so the numbers of
           a row must occur in the same order in one line of the output.
  numbers  statements in the text that a program can recompute (the list FACTS below); each one is tied to the page:
           the quoted words must still be there
  code     the Java blocks of each page are compiled as they are printed and tested on random arrays

What it cannot check: the proofs, and whether an explanation is good. It works in a temporary folder and changes nothing.
"""
import glob
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LECTURES = os.path.join(HERE, "..", "..", "lectures")
# Tables that no program prints: advice, definitions, and the symptom tables. Named by their first header cells.
BY_HAND = ("", "Symptom", "Tempting idea", "Term")
DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉−", "0123456789-")
problems = []


def report(ok, text):
    print("[%s] %s" % ("ok" if ok else "PROBLEM", text))
    if not ok:
        problems.append(text)


def clean(row):
    cells = [" ".join(c.replace("**", "").replace("`", "").translate(DIGITS).split()) for c in re.split(r"(?<!\\)\|", row.strip())[1:-1]]
    return tuple(cells)


def numbers(text):
    return [x.replace(",", "") for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text.translate(DIGITS))]


def in_order(want, line):
    rest = iter(line)
    return all(any(x == y for y in rest) for x in want)


def java(out, *args):
    p = subprocess.run(["java", "-cp", out] + list(args), capture_output=True, text=True, encoding="utf-8", timeout=300)
    if p.returncode or p.stderr.strip():
        report(False, "java %s ended with an error: %s" % (" ".join(args), p.stderr.strip()[:200]))
    return p.stdout


# ---------------------------------------------------------------- tables
def tables(page):
    """(line number, command before the table, header cells, data rows)"""
    command, found, lines, i = None, [], page.split("\n"), 0
    while i < len(lines):
        for m in re.finditer(r"java -cp out (SortTrace \w+|DemoL0[67])", lines[i]):
            command = m.group(1)
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"\|[ :|-]+\|$", lines[i + 1].strip()):
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            found.append((i + 1, command, clean(lines[i]), lines[i + 2:j]))
            i = j
        else:
            i += 1
    return found


def check_tables(name, page, out, cache):
    rows, by_hand = 0, 0
    for line, command, header, body in tables(page):
        if header[0] in BY_HAND and (header[0] or line < 12):
            by_hand += 1
            continue
        if command is None:
            report(False, "%s line %d: a table without a command before it" % (name, line))
            continue
        if command not in cache:
            cache[command] = java(out, *command.split())
        text = cache[command]
        exact = {clean(x) for x in text.splitlines() if x.startswith("|")}
        loose = [numbers(x) for x in text.splitlines()]
        for r in body:
            c = clean(r)
            ok = c in exact if command.startswith("SortTrace") else any(in_order(numbers(r), x) for x in loose)
            rows += 1
            if not ok:
                report(False, "%s line %d, %s: this row is not in the output: %s" % (name, line, command, " | ".join(c)))
    report(rows > 0, "%s: %d table rows compared with the programs, %d tables are written by hand" % (name, rows, by_hand))


# ---------------------------------------------------------------- numbers in the text
def lg_factorial(n):
    return math.lgamma(n + 1) / math.log(2)


def merge_worst(n):
    return 0 if n < 2 else merge_worst(n // 2) + merge_worst(n - n // 2) + n - 1


def quick_best(n, known={0: 0, 1: 0}):
    if n not in known:
        known[n] = n - 1 + quick_best((n - 1) // 2) + quick_best(n - 1 - (n - 1) // 2)
    return known[n]


def quick_mean(n):
    return 2 * (n + 1) * sum(1 / k for k in range(1, n + 1)) - 4 * n


def select_worst(n, k):
    """Quickselect as printed in L07 when the pivot is always the smallest key of the part: n comparisons per partition."""
    total, part = 0, n
    while part > 1:
        total += part
        if k == 0:
            break
        part, k = part - 1, k - 1
    return total


def heap_bound_holds(limit):
    """Heap sort makes at most 2 * (sum of heights) + 2 * (sum of floor(lg m)) comparisons. Is that at most 2 n lg n?"""
    down = 0
    for n in range(2, limit):
        down += int(math.log2(n - 1)) if n > 2 else 0                      # sift in a heap of n - 1 slots
        if 2 * down + 2 * (n - bin(n).count("1")) > 2 * n * math.log2(n) + 1e-9:
            return n
    return None


def few_keys(k):
    """Average comparisons per element of three-way quicksort when k values are equally frequent."""
    return 2 * (1 + 1 / k) * sum(1 / i for i in range(1, k + 1)) - 3


def radix(keys, stable):
    """LSD radix sort on three decimal digits; stable tells for each pass whether it keeps the order of equal digits."""
    for place, keep in zip((1, 10, 100), stable):
        keys = sorted(keys if keep else keys[::-1], key=lambda x: x // place % 10)
    return keys


def first_pass_may_be_unstable():
    r = random.Random(5)
    lists = [[r.randrange(1000) for _ in range(r.randrange(2, 12))] for _ in range(3000)]
    wrong = [sum(radix(a, s) != sorted(a) for a in lists) for s in ((False, True, True), (True, False, True), (True, True, False))]
    return wrong[0] == 0 and wrong[1] > 0 and wrong[2] > 0


LATE = [6, 7, 8, 9, 10, 1, 2, 3, 4, 5]
def median_of_three_cost(compare, n):
    """Quicksort of the items 0..n-1 with the median of the first, middle and last element as pivot; returns the order and the comparisons."""
    a, count, work = list(range(n)), [0], [(0, n - 1)]

    def less(x, y):
        count[0] += 1
        return compare(x, y) < 0

    while work:
        lo, hi = work.pop()
        if lo >= hi:
            continue
        x, y, z = lo, (lo + hi) // 2, hi
        if less(a[x], a[y]):
            m = y if less(a[y], a[z]) else z if less(a[x], a[z]) else x
        else:
            m = x if less(a[x], a[z]) else z if less(a[y], a[z]) else y
        a[m], a[hi] = a[hi], a[m]
        i = lo
        for j in range(lo, hi):
            if less(a[j], a[hi]):
                a[i], a[j] = a[j], a[i]
                i += 1
        a[i], a[hi] = a[hi], a[i]
        work += [(lo, i - 1), (i + 1, hi)]
    return a, count[0]


def input_against_median_of_three(n):
    """Decide each key as late as possible and make every pivot as small as possible (an idea of M. D. McIlroy, 1999)."""
    key, state = [None] * n, {"next": 0, "candidate": None}

    def fix(x):
        key[x] = state["next"]
        state["next"] += 1

    def compare(x, y):
        if key[x] is None and key[y] is None:
            fix(x if x == state["candidate"] else y)
        for item, answer in ((x, 1), (y, -1)):
            if key[item] is None:       # an open key counts as larger than every fixed one
                state["candidate"] = item
                return answer
        return key[x] - key[y]

    median_of_three_cost(compare, n)
    for x in range(n):
        if key[x] is None:
            fix(x)
    return key


def median_of_three_is_fooled():
    key = input_against_median_of_three(1000)
    order, cost = median_of_three_cost(lambda x, y: key[x] - key[y], 1000)
    return [key[x] for x in order] == list(range(1000)) and cost == 251000


FACTS = [   # lecture, words that must be on the page, the recomputation
    ("L06", "1,997 comparisons", lambda: 999 + 999 - 1 == 1997),
    ("L06", "lg 40,320 = 15.3", lambda: round(math.log2(40320), 1) == 15.3),
    ("L06", "has 25 inversions, more than half of the maximum 45", lambda: sum(x > y for i, x in enumerate(LATE) for y in LATE[i:]) == 25 and 10 * 9 // 2 == 45),
    ("L06", "5% above", lambda: round(merge_worst(1000) / math.ceil(lg_factorial(1000)), 2) == 1.05),
    ("L06", "2.5% above", lambda: round(merge_worst(10 ** 6) / math.ceil(lg_factorial(10 ** 6)), 3) == 1.025),
    ("L06", "2⁻²⁹", lambda: -30 < 8500 - lg_factorial(1000) < -29),
    ("L07", "17,964", lambda: quick_best(2000) == 17964),
    ("L07", "37,507,500", lambda: select_worst(10000, 5000) == 37507500),
    ("L07", "155,772", lambda: round(quick_mean(10000)) == 155772),
    ("L07", "8,097,152", lambda: 2 * (3 * 10 ** 6 + 2 ** 20) == 8097152),
    ("L07", "524,288", lambda: 2 * (3 * 2 ** 16 + 2 ** 16) == 524288 and 4 * (3 * 2 ** 16 + 256) == 787456),
    ("L07", "3.44n for k = 10 and 8.81n for k = 200", lambda: round(few_keys(10), 2) == 3.44 and round(few_keys(200), 2) == 8.81),
    ("L07", "for n = 1,000 it costs 251,000 comparisons", median_of_three_is_fooled),
    ("L07", "every pass *after the first* needs it", first_pass_may_be_unstable),
    ("L07", "never more than 2n lg n", lambda: heap_bound_holds(20000) is None),
]


def check_numbers(name, page):
    facts = [f for f in FACTS if name.startswith(f[0])]
    for _, words, test in facts:
        if words not in page:
            report(False, "%s: the page no longer says %r" % (name, words))
        elif not test():
            report(False, "%s: %r is wrong" % (name, words))
    report(bool(facts), "%s: %d numbers of the text recomputed" % (name, len(facts)))


# ---------------------------------------------------------------- the code printed on the pages
SHELL = """import java.util.*;
public class Page {
    static Random rnd = new Random(1);
    static boolean less(int a, int b) { return a < b; }
    static int compare(int a, int b) { return Integer.compare(a, b); }
    static void swap(int[] a, int i, int j) { int t = a[i]; a[i] = a[j]; a[j] = t; }
%s
    static void same(int[] got, int[] want, String what) { if (!Arrays.equals(got, want)) throw new AssertionError(what + " " + Arrays.toString(got)); }
    public static void main(String[] args) {
        Random r = new Random(2);
        for (int t = 0; t < 4000; t++) {
            int n = r.nextInt(30), k = 1 + r.nextInt(40);
            int[] a = new int[n];
            for (int i = 0; i < n; i++) a[i] = r.nextInt(k);
            int[] e = a.clone(), b;
            Arrays.sort(e);
%s
        }
        System.out.println("fine");
    }
}
"""
TESTS = {"L06": ['b = a.clone(); mergeSort(b); same(b, e, "mergeSort");'],
         "L07": ['b = a.clone(); quickLast(b, 0, n - 1); same(b, e, "quickLast");',
                 'b = a.clone(); quick3(b, 0, n - 1); same(b, e, "quick3");',
                 'b = a.clone(); heapSort(b); same(b, e, "heapSort");',
                 'same(countingSort(a, k), e, "countingSort");',
                 'for (int q = 0; q < n; q++) if (quickSelect(a.clone(), q) != e[q]) throw new AssertionError("quickSelect");']}


def check_code(name, page, tmp):
    blocks = re.findall(r"```java\n(.*?)```", page, re.S)
    folder = os.path.join(tmp, "code_" + name[:3])
    os.makedirs(folder)
    path = os.path.join(folder, "Page.java")
    with open(path, "w", encoding="utf-8") as f:
        f.write(SHELL % ("\n".join(blocks), "\n".join(TESTS[name[:3]])))
    c = subprocess.run(["javac", "-encoding", "UTF-8", "-d", folder, path], capture_output=True, text=True)
    if c.returncode:
        report(False, "%s: the code on the page does not compile: %s" % (name, c.stderr[:400]))
        return
    report(java(folder, "Page").strip() == "fine", "%s: %d code blocks compile, and %d methods are right on 4,000 random arrays" % (name, len(blocks), len(TESTS[name[:3]])))


def main():
    tmp, cache = tempfile.mkdtemp(prefix="lectures_"), {}
    try:
        out = os.path.join(tmp, "out")
        os.makedirs(out)
        c = subprocess.run(["javac", "-encoding", "UTF-8", "-d", out] + [os.path.join(HERE, x) for x in ("SortTrace.java", "DemoL06.java", "DemoL07.java")], capture_output=True, text=True)
        report(c.returncode == 0, "the three programs compile" + (": " + c.stderr[:300] if c.returncode else ""))
        commands = set()
        for path in sorted(glob.glob(os.path.join(LECTURES, "L0[67]_*.md"))):
            name, page = os.path.basename(path), open(path, encoding="utf-8").read()
            commands |= set(re.findall(r"java -cp out SortTrace (\w+)", page))
            check_tables(name, page, out, cache)
            check_numbers(name, page)
            check_code(name, page, tmp)
        listed = java(out, "SortTrace").split(":", 1)[-1].split()
        report(sorted(listed) == sorted(commands), "the lectures use all %d commands of SortTrace%s" % (len(listed), "" if sorted(listed) == sorted(commands) else "; difference: %s" % sorted(set(listed) ^ commands)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("RESULT: " + ("ALL PASS" if not problems else "%d PROBLEM(S)" % len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
