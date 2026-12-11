"""The live multi-cluster and two-phase-commit parts of lecture L14: a physical standby, failover, PREPARE TRANSACTION."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clusters as cl  # noqa: E402
pg = cl.pg
from demo_l14_data import table  # noqa: E402

DB = "l14s"
STANDBY = lambda: cl.folder("standby")
SPORT = lambda: cl.PORT + 1001


def q(sql, db=DB):
    return pg.query(sql, db=db)


def on_standby(sql, db=DB):
    with cl.On(SPORT()):
        return pg.query(sql, db=db)


def make_standby(application_name="standby1"):
    cl.drop_cluster(STANDBY())
    cl.base_backup(STANDBY(), extra=["-R"])
    cl.configure(STANDBY(), primary_conninfo="host=localhost port=%d user=%s application_name=%s" % (cl.PORT, pg.USER, application_name))
    cl.start_cluster(STANDBY(), SPORT())
    with cl.On(SPORT()):
        cl.wait_until("select pg_is_in_recovery()")


def wait_streaming():
    return cl.wait_until("select exists (select 1 from pg_stat_replication where state = 'streaming')")


def caught_up(n, table_name="note"):
    for _ in range(100):
        try:
            if on_standby("select count(*) from %s" % table_name)[0][0] == str(n):
                return True
        except pg.PgError:
            pass
        time.sleep(0.1)
    return False


def cmd_standby():
    pg.ensure_started()
    pg.recreate_db(DB)
    q("create table note (id int primary key, txt text)")
    q("insert into note values (1, 'a'), (2, 'b'), (3, 'c')")
    q("checkpoint")
    try:
        make_standby()
        print("a physical standby was made with pg_basebackup -R and started on its own port")
        wait_streaming()
        row = q("select state, sync_state from pg_stat_replication", db="postgres")[0]
        print("pg_stat_replication on the primary: state = %s, sync_state = %s" % tuple(row))
        caught_up(3)
        try:
            on_standby("insert into note values (99, 'x')")
        except pg.PgError as e:
            print("an INSERT on the standby: ERROR %s: %s" % (e.sqlstate, e))
        rows = []
        on_standby("select pg_wal_replay_pause()", db="postgres")
        q("insert into note values (4, 'd')")
        lag = int(pg.value("select pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) from pg_stat_replication", db="postgres"))
        rows.append(["1", "the primary commits row 4 (standby replay is paused)", q("select count(*) from note")[0][0], on_standby("select count(*) from note")[0][0]])
        print("replication lag (primary position minus standby replay position) is greater than 0 bytes: %s" % ("yes" if lag > 0 else "no"))
        on_standby("select pg_wal_replay_resume()", db="postgres")
        caught_up(4)
        rows.append(["2", "replay resumes", q("select count(*) from note")[0][0], on_standby("select count(*) from note")[0][0]])
        lag = int(pg.value("select pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) from pg_stat_replication", db="postgres"))
        print("lag after the standby has caught up: %d bytes" % lag)
        table(rows, ["step", "what happens", "rows the primary sees", "rows the standby sees"])
        on_standby("select pg_promote()", db="postgres")
        with cl.On(SPORT()):
            cl.wait_until("select not pg_is_in_recovery()")
        on_standby("insert into note values (5, 'written on the promoted standby')")
        q("insert into note values (6, 'written on the old primary')")
        print("after the promotion both machines accept writes:")
        table([["old primary", ", ".join(r[0] for r in q("select id from note order by id"))],
               ["promoted standby", ", ".join(r[0] for r in on_standby("select id from note order by id"))]], ["machine", "ids it holds"])
    finally:
        cl.drop_cluster(STANDBY())
    print("clean-up done: the standby is deleted")


def cmd_failover():
    pg.ensure_started()
    pg.recreate_db(DB)
    q("create table note (id int primary key, txt text)")
    q("insert into note values (1, 'a')")
    s = None
    try:
        make_standby("standby1")
        wait_streaming()
        cl.server_settings(synchronous_standby_names="standby1")
        pg.query("select pg_reload_conf()", db="postgres")
        cl.wait_until("select exists (select 1 from pg_stat_replication where sync_state = 'sync')")
        q("insert into note values (2, 'committed with a synchronous standby')")
        print("1. synchronous standby attached: sync_state = %s; a commit returns" % q("select sync_state from pg_stat_replication", db="postgres")[0][0])
        cl.stop_cluster(STANDBY())
        time.sleep(0.5)
        s = pg.Session(DB, "client")
        pending = s.start("insert into note values (3, 'committed while the standby is gone')")
        time.sleep(0.5)
        wait = pg.value("select wait_event from pg_stat_activity where pid = %d" % s.pid, db="postgres")
        print("2. the standby is stopped; a commit on the primary now waits: wait_event = %s, answer received = %s" % (wait, "yes" if pending.done else "no"))
        cl.reset_settings("synchronous_standby_names")
        pg.query("select pg_reload_conf()", db="postgres")
        pending.result()
        print("3. the synchronous requirement is removed (asynchronous replication): the waiting commit returns")
        q("insert into note values (4, 'committed, standby still away')")
        print("4. one more commit is answered at once; rows on the primary: %s" % ", ".join(r[0] for r in q("select id from note order by id")))
        pg.crash()
        print("5. the primary fails (power cut)")
        cl.configure(STANDBY(), primary_conninfo="")
        cl.start_cluster(STANDBY(), SPORT())
        on_standby("select pg_promote()", db="postgres")
        with cl.On(SPORT()):
            cl.wait_until("select not pg_is_in_recovery()")
        got = [r[0] for r in on_standby("select id from note order by id")]
        print("6. the standby is promoted. Rows on the new primary: %s" % ", ".join(got))
        lost = [i for i in ("2", "3", "4") if i not in got]
        print("   commits the clients were told about, and the new primary does not have: %s" % (", ".join(lost) if lost else "none"))
        pg.start()
        print("7. the old primary comes back and still holds: %s" % ", ".join(r[0] for r in q("select id from note order by id")))
    finally:
        cl.drop_cluster(STANDBY())
        if s:
            s.close()
        cl.reset_settings("synchronous_standby_names")
        if not pg.running():
            pg.start()
        pg.query("select pg_reload_conf()", db="postgres")
    print("clean-up done")


# ------------------------------------------------------------------------------------------------ two-phase commit

STEPS = [
    "1 coordinator sends PREPARE to A",
    "2 A answers yes",
    "3 coordinator sends PREPARE to B",
    "4 B answers yes",
    "5 coordinator writes COMMIT in its own log (the decision)",
    "6 coordinator sends COMMIT to A",
    "7 coordinator sends COMMIT to B",
]


def two_pc_states(dies_after):
    """State of A and B and what the recovery must do, if the coordinator dies after step `dies_after` (0 = before step 1)."""
    a = "prepared" if dies_after >= 2 else ("active" if dies_after >= 1 else "active")
    b = "prepared" if dies_after >= 4 else "active"
    if dies_after >= 6:
        a = "committed"
    if dies_after >= 7:
        b = "committed"
    decided = dies_after >= 5
    if decided:
        action = "commit everywhere that is not yet committed"
    elif dies_after >= 2:
        action = "no decision logged: abort (rollback prepared where it is prepared)"
    else:
        action = "nobody is prepared: both just roll back"
    return a, b, decided, action


def cmd_twopc():
    pg.ensure_started()
    cl.server_settings(max_prepared_transactions="10")
    cl.restart_course_server()
    try:
        for db in ("bank_a", "bank_b"):
            pg.recreate_db(db)
            q("create table account (id int primary key, balance int)", db)
            q("insert into account values (1, 1000)", db)
        print("two databases, each with one account of 1000. A transfer of 100 from bank_a to bank_b has to change both or none.")
        rows = []
        for k in range(0, 8):
            a, b, decided, action = two_pc_states(k)
            rows.append([("before step 1" if k == 0 else "after step %d" % k), a, b, "yes" if decided else "no", action])
        table(rows, ["the coordinator dies", "bank_a is", "bank_b is", "decision logged", "what the recovery does"])
        print("\nthe steps: " + "; ".join(STEPS))
        # real run, 1: the coordinator dies after step 4
        a, b = pg.Session("bank_a", "A"), pg.Session("bank_b", "B")
        a.run("begin"); a.run("update account set balance = balance - 100 where id = 1"); a.run("prepare transaction 'transfer7_bank_a'")
        b.run("begin"); b.run("update account set balance = balance + 100 where id = 1"); b.run("prepare transaction 'transfer7_bank_b'")
        a.close(); b.close()
        print("\nREAL RUN: both banks are prepared; the coordinator dies (its sessions are gone). pg_prepared_xacts:")
        table(q("select database, gid from pg_prepared_xacts order by database", "postgres"), ["database", "transaction"])
        print("the sessions are closed, yet the changes are neither committed nor rolled back:")
        table([[db, q("select balance from account where id = 1", db)[0][0]] for db in ("bank_a", "bank_b")], ["database", "balance seen by a new session"])
        w = pg.Session("bank_a", "W")
        p = w.start("update account set balance = balance + 1 where id = 1")
        print("another client wants to change the same account in bank_a: waits for the lock of the prepared transaction: %s" % ("yes" if p.blocked() else "no"))
        print("a crash of the whole server does not remove the prepared transactions:")
        pg.crash()
        pg.start()
        table(q("select database, gid from pg_prepared_xacts order by database", "postgres"), ["database", "transaction after the restart"])
        # recovery by a new coordinator that finds the decision "commit" in its log
        q("commit prepared 'transfer7_bank_a'", "bank_a")
        print("the new coordinator knows the decision was commit: COMMIT PREPARED in bank_a, then in bank_b")
        q("commit prepared 'transfer7_bank_b'", "bank_b")
        table([[db, q("select balance from account where id = 1", db)[0][0]] for db in ("bank_a", "bank_b")], ["database", "balance"])
        print("pending prepared transactions: %s" % q("select count(*) from pg_prepared_xacts", "postgres")[0][0])
        w.close()
    finally:
        for gid_db in q("select database, gid from pg_prepared_xacts", "postgres"):
            q("rollback prepared '%s'" % gid_db[1], gid_db[0])
        cl.reset_settings("max_prepared_transactions")
        cl.restart_course_server()
    print("clean-up done")
