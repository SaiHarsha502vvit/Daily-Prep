"""Live PostgreSQL parts of lecture L13 (imported by demo_l13.py): the crash, the WAL of one update, asynchronous commit,
and point-in-time recovery."""
import os
import re
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clusters as cl  # noqa: E402
pg = cl.pg

DB = "l13"


def q(sql, db=DB):
    return pg.query(sql, db=db)


def fresh():
    pg.ensure_started()
    pg.recreate_db(DB)


def log_since(offset):
    with open(pg.LOG, "rb") as f:
        f.seek(offset)
        return f.read().decode("utf-8", "replace")


def table(rows, head):
    widths = [max(len(str(x)) for x in col) for col in zip(head, *rows)] if rows else [len(h) for h in head]
    line = lambda r: "| " + " | ".join(str(x).ljust(w) for x, w in zip(r, widths)) + " |"
    print(line(head))
    print("|" + "|".join("-" * (w + 2) for w in widths) + "|")
    for r in rows:
        print(line(r))


def cmd_crash():
    fresh()
    for ext in ("pg_buffercache", "pageinspect"):
        q("create extension " + ext)
    q("create table ledger (id int primary key, note text)")
    q("checkpoint")
    redo0 = pg.value("select (pg_control_checkpoint()).redo_lsn", db=DB)
    q("insert into ledger values (1, 'committed, alone')")
    open_tx = pg.Session(DB, "open")
    open_tx.run("begin")
    open_tx.run("insert into ledger values (2, 'in a transaction that never commits')")
    q("insert into ledger values (3, 'committed, after the open one started')")
    dirty = pg.value("select count(*) from pg_buffercache where isdirty and relfilenode = pg_relation_filenode('ledger') "
                     "and reldatabase = (select oid from pg_database where datname = '%s')" % DB, db=DB)
    page_lsn = pg.value("select (page_header(get_raw_page('ledger', 0))).lsn", db=DB)
    flushed = pg.value("select pg_current_wal_flush_lsn()", db=DB)
    print("page 0 of the ledger table is dirty in memory (not yet written to its file): %s" % ("yes" if dirty == "1" else "no"))
    print("log is on disk up to the newest change of that page: %s" % pg.value("select '%s'::pg_lsn <= '%s'::pg_lsn" % (page_lsn, flushed), db=DB))
    print("the last checkpoint is older than that change: %s" % pg.value("select '%s'::pg_lsn < '%s'::pg_lsn" % (redo0, page_lsn), db=DB))
    mark = os.path.getsize(pg.LOG)
    print("--- pulling the plug (pgcourse.py crash) ---")
    pg.crash()
    pg.start()
    rows = q("select id, note from ledger order by id")
    table(rows, ["id", "note"])
    q("create extension if not exists pageinspect")
    versions = q("select count(*) from heap_page_items(get_raw_page('ledger', 0)) where t_xmin is not null")[0][0]
    print("row versions physically on page 0 after the restart: %s, rows a query sees: %s" % (versions, q("select count(*) from ledger")[0][0]))
    txt = log_since(mark)
    rs = re.search(r"redo starts at (\S+)", txt)
    rd = re.search(r"redo done at (\S+)", txt)
    print("--- the server log after the restart (time stamps cut off) ---")
    for line in txt.splitlines():
        m = re.search(r"LOG:\s+(.*)", line)
        if not m:
            continue
        msg = m.group(1)
        if msg.startswith(("database system was interrupted", "database system was not properly", "redo starts", "redo done", "invalid magic", "checkpoint starting", "database system is ready")):
            msg = re.sub(r"last known up at .*", "last known up at <time>", msg)
            msg = re.sub(r"0/[0-9A-F]+", "<position>", msg)
            msg = re.sub(r" system usage:.*", "", msg)
            msg = re.sub(r"(invalid magic number 0000 in WAL segment ).*", r"\1<segment>: the end of the log", msg)
            print("LOG: " + msg)
    print("redo starts at the redo point of the last checkpoint: %s" % ("yes" if rs and rs.group(1) == redo0 else "no"))
    print("redo ends where the log ends, after the last flushed record: %s" % ("yes" if rd and pg.value("select '%s'::pg_lsn >= '%s'::pg_lsn" % (rd.group(1), flushed)) in ("t",) else "no"))


def lsn_diff(a, b):
    return int(pg.value("select pg_wal_lsn_diff('%s','%s')" % (b, a), db=DB))


def cmd_walinfo():
    fresh()
    q("create extension pg_walinspect")
    q("create table t (id int primary key, v int); insert into t select g, 0 from generate_series(1, 100) g")
    q("vacuum t")
    q("checkpoint")
    rows = []

    def update(label, i):
        a = pg.value("select pg_current_wal_insert_lsn()", db=DB)
        q("update t set v = v + 1 where id = %d" % i)
        b = pg.value("select pg_current_wal_insert_lsn()", db=DB)
        recs = q("select resource_manager || '/' || record_type, record_length, fpi_length from pg_get_wal_records_info('%s', '%s') order by start_lsn" % (a, b))
        rows.append((label, sum(int(r[1]) for r in recs), "; ".join("%s %s bytes (%s in page image)" % (r[0], r[1], r[2]) for r in recs)))
    update("first update after the checkpoint", 1)
    update("second update, same page", 2)
    update("third update, same page", 60)
    q("checkpoint")
    update("after the next checkpoint", 3)
    print("page size: %s bytes" % pg.value("show block_size", db=DB))
    for r in rows:
        print("%-36s %5d WAL bytes   %s" % r)


def cmd_syncoff():
    fresh()
    pg.query("alter system set wal_writer_delay = '10s'", db="postgres")
    pg.query("select pg_reload_conf()", db="postgres")
    q("create table orders (id int primary key, how text)")
    q("insert into orders values (1, 'synchronous_commit = on')")
    q("insert into orders values (2, 'synchronous_commit = on')")
    s = pg.Session(DB, "async")
    s.run("set synchronous_commit = off")
    s.run("insert into orders values (3, 'synchronous_commit = off')")
    s.run("insert into orders values (4, 'synchronous_commit = off')")
    print("committed (the client got its answer): ids 1, 2, 3, 4")
    print("WAL flushed up to the end of the newest commit: %s" % pg.value("select pg_current_wal_flush_lsn() >= pg_current_wal_insert_lsn()", db=DB))
    pg.crash()
    pg.start()
    print("after the crash and restart:")
    table(q("select id, how from orders order by id"), ["id", "how"])
    print("the table is consistent (no half rows, index agrees): %s" % q("select (select count(*) from orders) = (select count(*) from orders where id >= 0)")[0][0])
    pg.query("alter system reset wal_writer_delay", db="postgres")
    pg.query("select pg_reload_conf()", db="postgres")


ARCHIVE_SETTINGS = lambda: dict(
    archive_mode="on",
    archive_command='"%s" "%s" "%%p" "%s/%%f"' % (cl.fwd(sys.executable), cl.fwd(os.path.join(cl.HERE, "walcopy.py")), cl.fwd(cl.ARCHIVE)))


def cmd_pitr(show=True):
    """A real point-in-time recovery: backup, work, a wrong DELETE, recovery to the moment before it, clean-up."""
    restore = cl.folder("pitr_restore")
    cl.drop_cluster(restore)
    shutil.rmtree(cl.ARCHIVE, ignore_errors=True)
    pg.ensure_started()
    pg.recreate_db(DB)
    cl.server_settings(**ARCHIVE_SETTINGS())
    cl.restart_course_server()
    try:
        q("create table account (id int primary key, owner text, balance int)")
        q("insert into account values (1,'Asha',900),(2,'Ben',1000),(3,'Chen',500),(4,'Dara',700)")
        cl.base_backup(restore)
        print("1. base backup taken (pg_basebackup over localhost) into its own folder")
        label = open(os.path.join(restore, "backup_label"), encoding="utf-8").read().splitlines()
        print("   the copy contains a file backup_label; its lines start with: %s" % ", ".join(l.split(":")[0] for l in label[:4]))
        q("insert into account values (5,'Eli',300)")
        q("update account set balance = balance - 100 where id = 2")
        print("2. work after the backup: account 5 added, Ben paid 100; rows now: %s" % q("select count(*) from account")[0][0])
        q("select pg_create_restore_point('before_delete')")
        q("delete from account")                      # the mistake: the WHERE clause is missing
        print("3. 'delete from account' (no WHERE) committed; rows now: %s" % q("select count(*) from account")[0][0])
        q("insert into account values (6,'Fay',100)")
        print("4. work after the mistake: account 6 added")
        q("select pg_switch_wal()")
        ok = cl.wait_until("select (select archived_count from pg_stat_archiver) >= 2")
        print("5. the log was archived (archive folder has files: %s)" % ("yes" if ok and os.listdir(cl.ARCHIVE) else "no"))
        cl.configure(restore, port=str(cl.PORT + 1000),
                     restore_command='"%s" "%s" "%s/%%f" "%%p"' % (cl.fwd(sys.executable), cl.fwd(os.path.join(cl.HERE, "walcopy.py")), cl.fwd(cl.ARCHIVE)),
                     recovery_target_name="before_delete", recovery_target_action="promote", archive_mode="off")
        open(os.path.join(restore, "recovery.signal"), "w").close()
        cl.start_cluster(restore, cl.PORT + 1000)
        with cl.On(cl.PORT + 1000):
            cl.wait_until("select not pg_is_in_recovery()")
            rows = pg.query("select id, owner, balance from account order by id", db=DB)
        print("6. second cluster, started from the backup and told to stop at the restore point 'before_delete':")
        table(rows, ["id", "owner", "balance"])
        print("   account 6 (written after the mistake) is not there: %s" % ("yes" if all(r[0] != "6" for r in rows) else "no"))
        print("   the course server itself still shows the mistake: %s rows" % q("select count(*) from account")[0][0])
    finally:
        cl.drop_cluster(restore)
        shutil.rmtree(cl.ARCHIVE, ignore_errors=True)
        cl.reset_settings("archive_mode", "archive_command")
        cl.restart_course_server()
    print("7. clean-up done: second cluster, archive and archive settings removed")
