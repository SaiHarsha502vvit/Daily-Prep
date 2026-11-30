"""Lab 7 starter: a container by hand. Implement run_in_container, then run:
    python3 check_lab7.py lab7_student.py
Use os.unshare (Python 3.12+), os.fork, os.execvp, socket.sethostname and the files
/proc/self/setgroups, /proc/self/uid_map and /proc/self/gid_map. No root needed."""
import os, sys, socket

def run_in_container(argv, hostname):
    """Run argv as PID 1 of new user, PID, mount, UTS and network namespaces, with a /proc that shows
    only the new PID namespace and the given hostname. The host must be unaffected.
    Return the exit status like a shell (exit code, or 128 + signal)."""
    raise NotImplementedError

if __name__ == "__main__":
    sys.exit(run_in_container(sys.argv[1:] or ["sh"], "box1"))
