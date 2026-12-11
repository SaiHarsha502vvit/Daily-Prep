#!/usr/bin/env python3
"""Run the ticket-office acceptance checks in a disposable PostgreSQL cluster."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import os
from pathlib import Path
import socket
import sys
import tempfile
from threading import Barrier

HERE = Path(__file__).resolve().parent
DB = "ticket_check"
sys.path[:0] = [str(HERE.parent / "labs"), str(HERE / "files")]
from gen_data import T0, build, load_inserts, small


def same(actual, expected):
    if actual != expected:
        raise AssertionError(f"expected {expected!r}, got {actual!r}")


def configure_cluster(folder):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        os.environ["DBCOURSE_PORT"] = str(listener.getsockname()[1])
    os.environ["DBCOURSE_HOME"] = str(folder / "pg")


def load(pg, submission, data):
    pg.query("create role ticket_app nologin", db="postgres")
    pg.recreate_db(DB)
    pg.run_file(submission / "schema.sql", DB)
    pg.query(load_inserts(data), DB)
    pg.run_file(submission / "load.sql", DB)


def owner(pg, sql):
    return pg.query(sql, DB)


def app_session(pg):
    session = pg.Session(DB)
    try:
        session.run("set role ticket_app")
    except Exception:
        session.close()
        raise
    return session


def race(pg, *actions):
    start = Barrier(len(actions), timeout=15)

    def worker(action):
        with app_session(pg) as session:
            start.wait()
            return action(session)

    with ThreadPoolExecutor(max_workers=len(actions)) as pool:
        return list(pool.map(worker, actions))


def acceptance(pg, submission, module):
    load(pg, submission, small())
    pg.run_file(submission / "indexes.sql", DB)
    extra = owner(pg, """
        select i.indexrelid::regclass::text from pg_index i
        join pg_class t on t.oid = i.indrelid
        join pg_namespace n on n.oid = t.relnamespace
        where n.nspname = 'public' and not exists (
            select 1 from pg_constraint c where c.conindid = i.indexrelid
              and c.contype in ('p', 'u', 'x')
        ) order by 1
    """)
    if len(extra) > 5:
        raise AssertionError(f"expected at most five added indexes, found {extra}")
    same(owner(pg, "select seat_id, state from v_seat where event_id=1 and seat_id <= 4 order by seat_id"),
         [["1", "sold"], ["2", "sold"], ["3", "sold"], ["4", "free"]])
    same(owner(pg, "select count(*), sum(amount_cents) from v_money"), [["2", "24300"]])
    print("[PASS] Historical load, view contract and index budget")

    with app_session(pg) as session:
        customer = module.register_customer(session, "A. Student", "new@uni.example")
        if customer <= 40:
            raise AssertionError(f"new ID must follow the imported IDs, got {customer}")
        same(module.register_customer(session, "New display name", "new@uni.example"), customer)
        same(module.reserve(session, customer, 2, [31], T0), None)
        same(module.reserve(session, customer, 2, [1, 1], T0), None)
    print("[PASS] Registration, imported identities and seat validation")

    competing = race(pg, lambda s: module.reserve(s, 3, 2, [1, 2], T0),
                     lambda s: module.reserve(s, 4, 2, [1, 2], T0))
    same(sum(order is not None for order in competing), 1)
    held_order = next(order for order in competing if order is not None)
    competing = race(pg, lambda s: module.reserve(s, 5, 2, [3, 4, 5], T0),
                     lambda s: module.reserve(s, 5, 2, [6, 7, 8], T0))
    same(sum(order is not None for order in competing), 1)
    with app_session(pg) as session:
        same(module.reserve(session, 6, 2, [2, 9], T0), None)
    same(owner(pg, "select seat_id,state from v_seat where event_id=2 and seat_id=9"), [["9", "free"]])
    same(owner(pg, "select count(*) from v_order where event_id=2"), [["2"]])
    print("[PASS] Overlapping reservations, customer quota and rollback of partial holds")

    with app_session(pg) as session:
        module.change_price(session, 2, "A", 9000, T0 + 1, "desk")
        module.change_price(session, 2, "A", 9000, T0 + 2, "desk")
        same(module.pay(session, held_order, "refund-1", 16400, T0 + 2), "invalid_reference")
        same(module.pay(session, held_order, "receipt-1", 18000, T0 + 2), "wrong_amount")
    competing = race(pg, lambda s: module.pay(s, held_order, "receipt-1", 16400, T0 + 2),
                     lambda s: module.pay(s, held_order, "receipt-1", 16400, T0 + 2))
    same(sorted(competing), ["already_paid", "paid"])
    with app_session(pg) as session:
        left = module.reserve(session, 7, 3, [31], T0)
        right = module.reserve(session, 8, 3, [32], T0)
    competing = race(pg, lambda s: module.pay(s, left, "receipt-shared", 8300, T0 + 2),
                     lambda s: module.pay(s, right, "receipt-shared", 8300, T0 + 2))
    same(sorted(competing), ["paid", "reference_used"])
    same(owner(pg, "select old_cents,new_cents,changed_at,changed_by from v_price_audit"),
         [["8200", "9000", str(T0 + 1), "desk"]])
    print("[PASS] Held price, audit, payment replay and cross-order reference race")

    with app_session(pg) as session:
        order = module.reserve(session, 11, 4, [31, 32, 33, 34], T0)
        remaining = module.reserve(session, 12, 4, [35, 36], T0 + 1)
        same(module.pay(session, order, "receipt-4", 33600, T0 + 1), "paid")
        same(module.join_waiting_list(session, 13, 4, "A", 3, T0 + 2), 1)
        same(module.join_waiting_list(session, 14, 4, "A", 1, T0 + 3), 2)
        same(module.cancel(session, remaining, T0 + 4), 0)
        same(session.run("select customer_id,position from v_waiting order by position"), [["13", "1"], ["14", "2"]])
        same(module.cancel(session, order, T0 + 5), 16800)
        same(module.cancel(session, order, T0 + 6), 0)
        same(session.run("select customer_id from v_order where event_id=4 and state='reserved' order by customer_id"),
             [["13"], ["14"]])
        same(session.run("select count(*) from v_waiting"), [["0"]])
        same(module.pay(session, left if competing[0] != "paid" else right, "receipt-late", 8300, T0 + 15), "expired")
        same(module.expire(session, T0 + 20), 4)
        same(module.expire(session, T0 + 20), 0)
        same(module.daily_report(session, T0 // 1440), [(1, 3, 24300, 0), (2, 2, 16400, 0), (3, 1, 8300, 0), (4, 4, 33600, 16800)])
        for sql in ("delete from payment where false", "update price_audit set changed_at=0 where false"):
            try:
                session.run(sql)
            except pg.PgError as error:
                same(error.sqlstate, "42501")
            else:
                raise AssertionError(f"ticket_app unexpectedly allowed: {sql}")
    print("[PASS] FIFO allocation, refund, expiry, reporting and privileges")

    pg.run_file(submission / "migration.sql", DB)
    with app_session(pg) as session:
        another = module.register_customer(session, "Other", "another@mail.example")
        same(session.run(f"select segment from v_customer_segment where customer_id in (4,{customer},{another}) order by customer_id"),
             [["student"], ["student"], ["standard"]])
    print("[PASS] Migration backfill and inserts through the application after migration")

    with pg.Session(DB) as pending:
        pending.run("begin")
        pending.run("update event_price set price_cents=1 where event_id=2 and category='A'")
        pg.crash()
    pg.start()
    same(owner(pg, "select price_cents from event_price where event_id=2 and category='A'"), [["9000"]])
    same(owner(pg, "select kind,amount_cents from v_money where ref='receipt-1'"), [["paid", "16400"]])
    with app_session(pg) as session:
        same(module.pay(session, held_order, "receipt-1", 16400, T0 + 30), "already_paid")
    same(owner(pg, "select count(*) from v_money where ref='receipt-1'"), [["1"]])
    print("[PASS] Recovery preserves the committed receipt and discards the uncommitted price")


def plans(pg, submission):
    load(pg, submission, build(3, 30, 16, 20, 10000, 0.35, 7))
    queries = {
        "customer history": "select * from v_order where customer_id=2 order by created_at desc, order_id desc limit 20",
        "daily ledger": f"select * from v_money where at >= {T0 - 3000} and at < {T0 - 1560}",
    }
    baseline = {}
    print("Query | Phase | Nodes | Returned rows | Shared page accesses")
    for phase in ("before", "after"):
        if phase == "after":
            pg.run_file(submission / "indexes.sql", DB)
        for label, query in queries.items():
            plan = pg.explain(query, DB)
            root = plan["Plan"]
            nodes = ", ".join(n["Node Type"] for n in pg.plan_nodes(plan))
            pages = root.get("Shared Hit Blocks", 0) + root.get("Shared Read Blocks", 0)
            print(f'{label} | {phase} | {nodes} | {root["Actual Rows"]} | {pages}')
            rows = sorted(owner(pg, query))
            if phase == "before":
                baseline[label] = rows
            else:
                same(rows, baseline[label])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submission", type=Path, help="folder containing the five project files")
    parser.add_argument("--plans", action="store_true", help="compare plans on the larger fixture")
    args = parser.parse_args()
    submission = args.submission.resolve()
    with tempfile.TemporaryDirectory(prefix="b3-db-ticket-") as folder:
        path = Path(folder).resolve(strict=True)
        if path.parent != Path(tempfile.gettempdir()).resolve(strict=True) or not path.name.startswith("b3-db-ticket-"):
            raise RuntimeError("Could not validate the scratch directory")
        configure_cluster(path)
        import pgcourse as pg

        try:
            pg.start()
            if args.plans:
                plans(pg, submission)
            else:
                spec = importlib.util.spec_from_file_location("ticket_office", submission / "ticket_office.py")
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                acceptance(pg, submission, module)
        finally:
            pg.stop()
    print("RESULT: ALL PASS")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, FileNotFoundError) as error:
        print(f"[FAIL] {error}")
        print("RESULT: SOME FAILED")
        sys.exit(1)
