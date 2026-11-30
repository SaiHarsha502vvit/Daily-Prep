"""Crash outcomes of four ways to replace a file, under the GUARANTEES the system calls give (a model, not a measurement).
Assumptions, stated so you can attack them:
  * name operations (truncate, create, rename) reach the disk in program order: some PREFIX of them survives a crash;
  * file data reaches the disk independently of names, chunk by chunk, unless fsync(file) has returned;
  * a name operation is only guaranteed durable once fsync(directory) has returned.
Real ext4 is often kinder than this (it has heuristics for rename-over-existing); a program must not rely on that.
Run: python3 recipe_model.py"""
from itertools import combinations

# the new content is two chunks, c1 and c2
VARIANTS = {
    "A  open(target, 'w'); write":              [("name", "truncate")] + [("data", "target", c) for c in ("c1", "c2")],
    "B  write tmp; rename":                     [("name", "create")] + [("data", "tmp", c) for c in ("c1", "c2")] + [("name", "rename")],
    "C  write tmp; fsync tmp; rename":          [("name", "create")] + [("data", "tmp", c) for c in ("c1", "c2")] + [("fsync", "tmp"), ("name", "rename")],
    "D  C, then fsync(directory)":              [("name", "create")] + [("data", "tmp", c) for c in ("c1", "c2")] + [("fsync", "tmp"), ("name", "rename"), ("fsyncdir",)],
}

def outcomes(steps, i):
    """Every state the target name can be in if the machine crashes after the first i steps."""
    done = steps[:i]
    names = [s[1] for s in done if s[0] == "name"]
    forced_names = 0
    forced_data = set()
    seen_names = 0
    for s in done:
        if s[0] == "name": seen_names += 1
        elif s[0] == "fsyncdir": forced_names = seen_names
        elif s[0] == "fsync": forced_data |= {(d[1], d[2]) for d in done[:done.index(s)] if d[0] == "data" and d[1] == s[1]}
    written = [(s[1], s[2]) for s in done if s[0] == "data"]
    free = [w for w in written if w not in forced_data]
    result = set()
    for k in range(forced_names, len(names) + 1):
        table = {"target": "OLD"}
        for n in names[:k]:
            if n == "truncate": table["target"] = "target"
            elif n == "rename": table["target"] = "tmp"
        for r in range(len(free) + 1):
            for extra in combinations(free, r):
                persisted = {c for f, c in forced_data | set(extra) if f == table["target"]}
                if table["target"] == "OLD": result.add("OLD")
                else: result.add({0: "EMPTY", 1: "PARTIAL", 2: "NEW"}[len(persisted)])
    return result

print(f"{'variant':34} {'outcomes at any crash point':30} {'after it returns':20} atomic? durable?")
for name, steps in VARIANTS.items():
    anywhere = set().union(*(outcomes(steps, i) for i in range(len(steps) + 1)))
    after = outcomes(steps, len(steps))
    print(f"{name:34} {','.join(sorted(anywhere)):30} {','.join(sorted(after)):20} {'yes' if anywhere <= {'OLD', 'NEW'} else 'NO':7} {'yes' if after == {'NEW'} else 'NO'}")
