#!/usr/bin/env python3
"""A private PostgreSQL server for the B3-DB labs, plus a small library the lab scripts and graders use.

The server lives in its own folder (default: ~/.dbcourse), listens only on localhost, uses port 54329, and has one
user, `student`, without a password.  It never touches a PostgreSQL server you may already run.

Command line:
    python pgcourse.py start            create the server if needed, and start it
    python pgcourse.py status           is it running, and which version
    python pgcourse.py psql [db]        open an interactive psql (default database: lab)
    python pgcourse.py run FILE [db]    run an SQL file and print the result
    python pgcourse.py crash            stop it as a power failure would (no checkpoint, no clean shutdown)
    python pgcourse.py stop             clean shutdown
    python pgcourse.py reset            stop and delete the server and all its data

Environment: PG_BIN (folder with psql, initdb, pg_ctl), DBCOURSE_HOME, DBCOURSE_PORT.

Library:
    import pgcourse as pg
    pg.ensure_started()
    pg.recreate_db("lab1")
    rows = pg.query("select 1, null, 'x'", db="lab1")        # [['1', None, 'x']]: text values, None for NULL
    a = pg.Session("lab1"); b = pg.Session("lab1")           # two live connections for concurrency experiments
    a.run("begin"); r = b.start("update t set v = 1"); r.blocked(); r.result()

No third-party package is needed: everything goes through psql.
"""
import glob
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import uuid

HOME = os.environ.get("DBCOURSE_HOME") or os.path.join(os.path.expanduser("~"), ".dbcourse")
PORT = os.environ.get("DBCOURSE_PORT", "54329")
DATA = os.path.join(HOME, "pgdata")
LOG = os.path.join(HOME, "server.log")
MARKER = "dbcourse.marker"                    # `reset` deletes only a folder that holds this file
USER = "student"
EXE = ".exe" if os.name == "nt" else ""
NULL = "\\N~null~"
FS, RS = "\x1f", "\x1e"                       # field and record separators that do not occur in normal data


class PgError(RuntimeError):
    """An SQL statement failed. `.sqlstate` holds the five-character error code when the server sent one."""
    def __init__(self, message, sqlstate=None):
        super().__init__(message)
        self.sqlstate = sqlstate


def bin_dir():
    candidates = []
    if os.environ.get("PG_BIN"):
        candidates.append(os.environ["PG_BIN"])
    found = shutil.which("initdb")
    if found:
        candidates.append(os.path.dirname(found))
    patterns = [r"C:\Program Files\PostgreSQL\*\bin", "/usr/lib/postgresql/*/bin", "/opt/homebrew/opt/postgresql@*/bin",
                "/usr/local/opt/postgresql@*/bin", "/usr/pgsql-*/bin"]
    for p in patterns:
        def version(path):
            digits = "".join(c if c.isdigit() else " " for c in path).split()
            return int(digits[-1]) if digits else 0
        candidates += sorted(glob.glob(p), key=version, reverse=True)
    for c in candidates:
        if all(os.path.exists(os.path.join(c, t + EXE)) for t in ("initdb", "pg_ctl", "psql")):
            return c
    raise SystemExit("PostgreSQL programs not found. Install PostgreSQL 15 or newer, or set PG_BIN to its bin folder.")


def tool(name):
    return os.path.join(bin_dir(), name + EXE)


def client_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG") or k == "PG_BIN"}
    env.update(PGCLIENTENCODING="UTF8", PGOPTIONS="-c client_min_messages=warning")
    return env


def running():
    if not os.path.exists(os.path.join(DATA, "PG_VERSION")):
        return False
    return subprocess.run([tool("pg_ctl"), "-D", DATA, "status"], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


def start(options=""):
    """Create the server if needed and start it. `options` are extra server settings, e.g. "-c work_mem=64kB"."""
    if not os.path.exists(os.path.join(DATA, "PG_VERSION")):
        os.makedirs(HOME, exist_ok=True)
        r = subprocess.run([tool("initdb"), "-D", DATA, "-U", USER, "-A", "trust", "-E", "UTF8", "--locale=C", "--data-checksums"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            raise SystemExit("initdb failed:\n" + r.stdout + r.stderr)
        with open(os.path.join(DATA, "postgresql.conf"), "a", encoding="utf-8") as f:
            f.write("\n# B3-DB course settings: quiet, predictable, local only\nlisten_addresses = 'localhost'\nport = %s\n"
                    "unix_socket_directories = ''\nshared_buffers = 128MB\nmax_connections = 50\nautovacuum = off\njit = off\n"
                    "max_parallel_workers_per_gather = 0\nlc_messages = 'C'\ntimezone = 'UTC'\n" % PORT)
        with open(os.path.join(HOME, MARKER), "w") as f:
            f.write("created by pgcourse.py\n")
    if not running():
        # the server must not inherit our pipes, or a caller that reads our output would wait for the server to end
        r = subprocess.run([tool("pg_ctl"), "-D", DATA, "-l", LOG, "-w", "-t", "60"]
                           + (["-o", options] if options else []) + ["start"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if r.returncode:
            raise SystemExit("the server did not start; see " + LOG)
    if not query("select 1 from pg_database where datname = 'lab'", db="postgres"):
        query("create database lab", db="postgres")


def ensure_started():
    if not running():
        start()


def stop(mode="fast"):
    if running():
        subprocess.run([tool("pg_ctl"), "-D", DATA, "-m", mode, "-w", "stop"], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def crash():
    """Immediate shutdown: no checkpoint is written, so the next start has to recover from the write-ahead log."""
    stop("immediate")


def reset():
    if os.path.exists(DATA) and not os.path.exists(os.path.join(HOME, MARKER)):
        raise SystemExit("refusing to delete %s: it was not created by pgcourse.py" % DATA)
    stop("immediate")
    shutil.rmtree(DATA, ignore_errors=True)
    for f in (LOG, os.path.join(HOME, MARKER)):
        if os.path.exists(f):
            os.remove(f)


def psql_args(db):
    return [tool("psql"), "-X", "-h", "localhost", "-p", PORT, "-U", USER, "-d", db]


def _error(text):
    """Turn psql's verbose error output into a PgError with its SQLSTATE."""
    for line in text.splitlines():
        head, sep, rest = line.partition("ERROR:")
        if not sep:
            head, sep, rest = line.partition("FATAL:")
        if sep:
            rest = rest.strip()
            code = rest[:5] if len(rest) > 6 and rest[5] == ":" else None
            return PgError(rest[6:].strip() if code else rest, code)
    return PgError(text.strip() or "psql failed")


def _rows(text):
    if not text:
        return []
    if text.endswith(RS):
        text = text[:-1]
    return [[None if f == NULL else f for f in rec.split(FS)] for rec in text.split(RS)]


def query(sql, db="lab", timeout=120, settings=None):
    """Run one statement (or several; the result of the last one is returned). Values are text, NULL is None."""
    args = psql_args(db) + ["-q", "-A", "-t", "-F", FS, "-R", RS, "-P", "null=" + NULL, "-v", "ON_ERROR_STOP=1",
                            "-v", "VERBOSITY=verbose", "-f", "-"]
    pre = "".join("set %s = '%s';\n" % kv for kv in (settings or {}).items())
    r = subprocess.run(args, input=(pre + sql.rstrip().rstrip(";") + "\n;\n").encode("utf-8"), capture_output=True, timeout=timeout,
                       env=client_env())
    out, err = r.stdout.decode("utf-8", "replace").replace("\r\n", "\n"), r.stderr.decode("utf-8", "replace")
    if r.returncode:
        raise _error(err)
    return _rows(out[:-1] if out.endswith("\n") else out)


def value(sql, db="lab", **kw):
    rows = query(sql, db, **kw)
    return rows[0][0] if rows else None


def run_file(path, db="lab", timeout=600):
    """Run an SQL file; raises PgError at the first failing statement. Returns what psql printed."""
    r = subprocess.run(psql_args(db) + ["-q", "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose", "-f", path],
                       capture_output=True, timeout=timeout, env=client_env())
    if r.returncode:
        raise _error(r.stderr.decode("utf-8", "replace"))
    return r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")


def recreate_db(db):
    query('drop database if exists "%s" with (force)' % db, db="postgres")
    query('create database "%s"' % db, db="postgres")


def explain(sql, db="lab", analyze=True, settings=None):
    """The plan of one SELECT as a Python dict (EXPLAIN in JSON format; with analyze also actual rows and buffers)."""
    import json
    opts = "analyze, buffers, timing off, format json" if analyze else "format json"
    return json.loads("\n".join(r[0] for r in query("explain (%s) %s" % (opts, sql), db, settings=settings)))[0]


def plan_nodes(plan):
    """All nodes of a plan returned by explain(), top first."""
    stack, out = [plan["Plan"]], []
    while stack:
        n = stack.pop()
        out.append(n)
        stack.extend(reversed(n.get("Plans", [])))
    return out


class Pending:
    """A statement sent to a Session that may still be running (for example, waiting for a lock)."""
    def __init__(self, session, token):
        self.session, self.token, self.lines, self.done = session, token, [], False

    def _pump(self, deadline):
        while not self.done:
            left = deadline - time.monotonic()
            try:
                line = self.session._q.get(timeout=max(0.0, left)) if left > 0 else self.session._q.get_nowait()
            except queue.Empty:
                return
            if line is None:
                self.done = True
                self.lines.append("FATAL:  the connection was closed")
            elif line == self.token:
                self.done = True
            else:
                self.lines.append(line)

    def blocked(self, wait=10.0):
        """True once the server reports that this session waits for a lock; False if the statement finished."""
        end = time.monotonic() + wait
        while time.monotonic() < end:
            self._pump(time.monotonic() + 0.05)
            if self.done:
                return False
            if value("select count(*) from pg_stat_activity where pid = %d and wait_event_type = 'Lock'" % self.session.pid,
                     db="postgres") == "1":
                return True
        raise TimeoutError("statement neither finished nor waits for a lock after %.0f s" % wait)

    def result(self, timeout=30.0):
        """Rows of the statement; raises PgError if it failed, TimeoutError if it is still running."""
        self._pump(time.monotonic() + timeout)
        if not self.done:
            raise TimeoutError("statement still running after %.0f s" % timeout)
        self.session._pending = None
        text = "\n".join(self.lines)
        if any(l.startswith(("ERROR:", "FATAL:")) or ": ERROR:" in l for l in self.lines):
            raise _error(text)
        return _rows(text)


class Session:
    """One live connection, kept open between statements, so several sessions can interleave and block each other."""
    def __init__(self, db="lab", name=""):
        self.name = name
        self._pending = None
        self._q = queue.Queue()
        self._p = subprocess.Popen(psql_args(db) + ["-q", "-A", "-t", "-F", FS, "-R", RS, "-P", "null=" + NULL, "-v", "VERBOSITY=verbose"],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=client_env())
        threading.Thread(target=self._read, daemon=True).start()
        self.pid = int(self.run("select pg_backend_pid()")[0][0])

    def _read(self):
        for raw in self._p.stdout:
            self._q.put(raw.decode("utf-8", "replace").rstrip("\r\n"))
        self._q.put(None)

    def start(self, sql):
        """Send one statement and return at once. Use .blocked() and .result() on what comes back."""
        if self._pending is not None:
            raise RuntimeError("session %s still has a statement running: call .result() first" % self.name)
        token = "done-" + uuid.uuid4().hex
        self._p.stdin.write((sql.rstrip().rstrip(";") + "\n;\n\\echo " + token + "\n").encode("utf-8"))
        self._p.stdin.flush()
        self._pending = Pending(self, token)
        return self._pending

    def run(self, sql, timeout=30.0):
        """Send one statement and wait for its rows."""
        return self.start(sql).result(timeout)

    def close(self):
        """End the connection (an open transaction is rolled back by the server)."""
        try:
            self._p.stdin.close()
            self._p.wait(5)
        except (OSError, subprocess.TimeoutExpired):
            self._p.kill()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "start":
        start()
        print("running on localhost:%s, user %s, database lab: PostgreSQL %s" % (PORT, USER, value("show server_version")))
    elif cmd == "status":
        print("running: PostgreSQL %s on localhost:%s" % (value("show server_version"), PORT) if running() else "not running")
        return 0 if running() else 1
    elif cmd == "psql":
        ensure_started()
        return subprocess.run(psql_args(argv[2] if len(argv) > 2 else "lab"), env=client_env()).returncode
    elif cmd == "run" and len(argv) > 2:
        ensure_started()
        try:
            print(run_file(argv[2], argv[3] if len(argv) > 3 else "lab"), end="")
        except PgError as e:
            print("ERROR %s: %s" % (e.sqlstate, e))
            return 1
    elif cmd in ("stop", "crash", "reset"):
        {"stop": stop, "crash": crash, "reset": reset}[cmd]()
        print({"stop": "stopped", "crash": "crashed (no checkpoint written)", "reset": "server and data deleted"}[cmd])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
