"""Shared helper of the five graders. You do not need to read it to do the labs."""
import importlib.util
import os
import sys


def load(path):
    spec = importlib.util.spec_from_file_location("submission", os.path.abspath(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Grader:
    def __init__(self, title, default):
        path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), default)
        print("%s: checking %s" % (title, os.path.basename(path)))
        self.s, self.failed = load(path), 0

    def check(self, name, test):
        """test() returns None if all is well, or a text that names one failing case."""
        try:
            problem = test()
        except NotImplementedError:
            problem = "not written yet"
        except Exception as e:                                       # a crash is a failed check, not a failed grader
            problem = "%s: %s" % (type(e).__name__, e)
        print("[%s] %s%s" % ("FAIL" if problem else "PASS", name, "" if not problem else "\n       " + problem))
        self.failed += bool(problem)

    def done(self):
        print("RESULT: " + ("SOME FAILED" if self.failed else "ALL PASS"))
        sys.exit(1 if self.failed else 0)


def same(got, want, what):
    """None if equal, otherwise a readable difference."""
    return None if got == want and type(got) is type(want) else "%s: expected %r, got %r" % (what, want, got)


def first(problems):
    """The first problem of a generator of 'None or text'."""
    return next((p for p in problems if p), None)
