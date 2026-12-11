"""Helpers for the demos of L13, L14 and Lab 8: extra PostgreSQL clusters next to the course server.
A second cluster lives in a folder below the course server's home and listens on the course port + 1000 (or + 1001).
Everything is created by the demo and deleted again by it."""
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pgcourse as pg  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(pg.PORT)
ARCHIVE = os.path.join(pg.HOME, "wal_archive")


def folder(name):
    return os.path.join(pg.HOME, name)


def fwd(path):
    return path.replace("\\", "/")


def run_tool(name, *args, check=True):
    r = subprocess.run([pg.tool(name)] + [str(a) for a in args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       stdin=subprocess.DEVNULL, env=pg.client_env())
    if check and r.returncode:
        raise SystemExit("%s failed:\n%s%s" % (name, r.stdout, r.stderr))
    return r


def base_backup(dest, extra=()):
    """pg_basebackup over localhost (trust): a consistent copy of the course server's files. -X stream: the WAL needed for consistency."""
    shutil.rmtree(dest, ignore_errors=True)
    run_tool("pg_basebackup", "-h", "localhost", "-p", PORT, "-U", pg.USER, "-D", dest, "-X", "stream", "-c", "fast", *extra)


def configure(data, **settings):
    with open(os.path.join(data, "postgresql.auto.conf"), "a", encoding="utf-8") as f:
        for k, v in settings.items():
            f.write("%s = '%s'\n" % (k, v))


def start_cluster(data, port, wait=True):
    log = data + ".log"
    r = subprocess.run([pg.tool("pg_ctl"), "-D", data, "-l", log, "-w", "-t", "60", "-o", "-p %d" % port, "start"],
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if r.returncode:
        raise SystemExit("cluster in %s did not start; see %s" % (data, log))


def stop_cluster(data, mode="fast"):
    subprocess.run([pg.tool("pg_ctl"), "-D", data, "-m", mode, "-w", "stop"], stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def drop_cluster(data):
    if os.path.exists(os.path.join(data, "PG_VERSION")):
        stop_cluster(data, "immediate")
    shutil.rmtree(data, ignore_errors=True)
    if os.path.exists(data + ".log"):
        os.remove(data + ".log")


class On:
    """Run queries on the cluster with another port:  with On(55345): pg.query(...)"""
    def __init__(self, port):
        self.port = str(port)

    def __enter__(self):
        self.old, pg.PORT = pg.PORT, self.port
        return self

    def __exit__(self, *e):
        pg.PORT = self.old


def wait_until(sql, db="postgres", tries=100):
    for _ in range(tries):
        if pg.value(sql, db=db) in ("t", "true", "1"):
            return True
        time.sleep(0.1)
    return False


def server_settings(**kv):
    """ALTER SYSTEM on the course server (your own, private one)."""
    for k, v in kv.items():
        pg.query("alter system set %s = '%s'" % (k, v), db="postgres")


def reset_settings(*names):
    for k in names:
        pg.query("alter system reset %s" % k, db="postgres")


def restart_course_server():
    pg.stop()
    pg.start()
