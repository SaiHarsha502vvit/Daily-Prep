#!/usr/bin/env python3
"""Check that relative Markdown links AND their #anchors resolve.

  python tools/check_md_links.py <file-or-folder> [...]     (default: whole repo, excluding _archive)

Anchors use GitHub's slug rule: lower-case, drop punctuation except '-' and '_', spaces become '-',
and repeated headings get '-1', '-2', ... suffixes. Links inside fenced code blocks are ignored.
Exit code 1 if anything is broken.
"""
import os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SKIP = {"node_modules", ".git", ".kimchi", ".claude", "_archive", "dist", "__pycache__"}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
INLINE_CODE = r"(?P<ticks>`+)(?P<code>[^\n]+?)(?P=ticks)"
MARKUP = re.compile(INLINE_CODE + r"|</?[a-zA-Z][^>]*>")
_slug_cache = {}


def slugify(text):
    text = MARKUP.sub(lambda match: match.group("code") or "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links keep their text
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors(path):
    if path in _slug_cache:
        return _slug_cache[path]
    seen, out, fence = {}, set(), False
    for line in open(path, encoding="utf-8", errors="ignore"):
        if re.match(r"^\s*(```|~~~)", line):
            fence = not fence
            continue
        if fence:
            continue
        m = re.match(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            s = slugify(m.group(2))
            n = seen.get(s, 0)
            out.add(s if n == 0 else f"{s}-{n}")
            seen[s] = n + 1
        for a in re.findall(r'<a\s+(?:name|id)="([^"]+)"', line):
            out.add(a)
    _slug_cache[path] = out
    return out


def md_files(paths):
    for p in paths:
        p = os.path.abspath(p)
        if os.path.isfile(p):
            yield p
            continue
        for d, dirs, fs in os.walk(p):
            dirs[:] = [x for x in dirs if x not in SKIP and not x.startswith(".")]
            for f in fs:
                if f.endswith(".md"):
                    yield os.path.join(d, f)


def check(path):
    bad, fence = [], False
    for no, line in enumerate(open(path, encoding="utf-8", errors="ignore"), 1):
        if re.match(r"^\s*(```|~~~)", line):
            fence = not fence
            continue
        if fence:
            continue
        # Code examples can contain bracket and parenthesis pairs that resemble links.
        for target in LINK.findall(re.sub(INLINE_CODE, "", line)):
            if re.match(r"^(https?:|mailto:)", target):
                continue
            file_part, _, anchor = target.partition("#")
            dest = path if not file_part else os.path.normpath(os.path.join(os.path.dirname(path), file_part))
            if not os.path.exists(dest):
                bad.append((no, target, "missing file"))
            elif anchor and dest.endswith(".md") and anchor not in anchors(dest):
                bad.append((no, target, "missing anchor"))
    return bad


def main():
    paths = sys.argv[1:] or [ROOT]
    total = 0
    for f in sorted(set(md_files(paths))):
        for no, target, why in check(f):
            total += 1
            print(f"{os.path.relpath(f, ROOT)}:{no}: {why}: {target}")
    print(f"{total} broken link(s)")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
