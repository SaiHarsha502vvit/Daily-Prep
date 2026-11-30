"""Names, inodes, hard and symbolic links, and what sed -i / rewrite-in-place do to them."""
import os, tempfile

d = tempfile.mkdtemp(prefix="lab6_"); os.chdir(d)
def show(*names):
    for n in names:
        try:
            st = os.stat(n, follow_symlinks=False)
            kind = "symlink -> " + os.readlink(n) if os.path.islink(n) else "file"
            print(f"  {n:7} inode={st.st_ino} links={st.st_nlink} size={st.st_size} ({kind})")
        except FileNotFoundError:
            print(f"  {n:7} (no such name)")

open("a.txt", "w").write("hello inode\n")
os.link("a.txt", "b.txt"); os.symlink("a.txt", "c.sym")
print("after ln a.txt b.txt ; ln -s a.txt c.sym"); show("a.txt", "b.txt", "c.sym")
os.unlink("a.txt")
print("after rm a.txt"); show("a.txt", "b.txt", "c.sym")
print("  cat b.txt ->", open("b.txt").read().strip())
try:
    open("c.sym").read()
except FileNotFoundError as e:
    print("  cat c.sym -> FileNotFoundError (the symlink names a PATH, which is gone)")

print("rewrite in place (open 'w' = O_TRUNC, same inode) versus replace (temp file + rename):")
open("s.txt", "w").write("one\n"); os.link("s.txt", "s.link")
open("s.txt", "w").write("two\n")
print("  in place: s.link reads", repr(open("s.link").read()), "inode", os.stat("s.txt").st_ino)
open("tmp", "w").write("three\n"); os.rename("tmp", "s.txt")
print("  replace:  s.txt reads", repr(open("s.txt").read()), "s.link still reads", repr(open("s.link").read()))
show("s.txt", "s.link")
