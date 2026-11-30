"""Lab 1 starter: a tiny shell core. Implement both functions, then run:
    python3 check_lab1.py lab1_student.py
Use only the os and signal modules (no subprocess)."""
import os, signal

def run(argv):
    """Run one program (argv[0] looked up in PATH) and wait for it.
    Return its exit code, or 128 + N if it was killed by signal N (the shell convention)."""
    raise NotImplementedError

def run_pipeline(cmds, stdout_path=None):
    """Run cmds[0] | cmds[1] | ... | cmds[-1] with all stages running at the same time.
    If stdout_path is given, the last stage's output goes to that file (created or truncated).
    Return the status of the LAST stage, using the same convention as run()."""
    raise NotImplementedError
