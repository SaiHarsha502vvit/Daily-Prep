#!/usr/bin/env python3
"""Reproduce the computed results of the B3-DB exam."""

from collections import OrderedDict
from math import ceil
from pathlib import Path
import re
import sqlite3


def check_sql():
    page = Path(__file__).with_name("EXAM.md").read_text(encoding="utf-8")
    answers = re.findall(r"^```sql\n(.*?)^```$", page, re.M | re.S)
    with sqlite3.connect(":memory:") as db:
        db.executescript("""
            create table event (event_id integer primary key);
            insert into event values (1),(2),(3);
            create table booking (booking_id integer primary key, event_id integer, amount integer);
            insert into booking values (10,1,90),(11,1,120),(12,2,null),(13,null,60);
            create table payment (id integer primary key, minute integer, cents integer);
            insert into payment values (1,20,40),(2,20,60),(3,30,50);
            create table prereq (module text, requires text);
            insert into prereq values ('adv','db'),('adv','os'),('db','prog'),('os','prog');
        """)
        expected = [
            [(1, 2, 2, 210), (2, 1, 0, None), (3, 0, 0, None)],
            [(3,)],
            [(1, 40), (2, 100), (3, 150)],
            [("db",), ("os",), ("prog",)],
        ]
        assert len(answers) == len(expected)
        for query, rows in zip(answers, expected):
            assert db.execute(query).fetchall() == rows, query
        assert db.execute("select event_id from event where event_id not in (select event_id from booking)").fetchall() == []
        assert db.execute("select sum(cents) over (order by minute) from payment order by id").fetchall() == [(100,), (100,), (150,)]


def check_derivations():
    dependencies = {
        frozenset({"ticket"}): {"event", "seat"},
        frozenset({"event"}): {"venue"},
        frozenset({"venue", "seat"}): {"category"},
    }
    closure = {"ticket"}
    while True:
        expanded = closure.union(*(rhs for lhs, rhs in dependencies.items() if lhs <= closure))
        if expanded == closure:
            break
        closure = expanded
    assert closure == {"ticket", "event", "venue", "seat", "category"}

    rows_per_page = (4096 - 64) // 48
    assert rows_per_page == 84 and ceil(850 / rows_per_page) == 11
    buffer = OrderedDict()
    evictions, misses = [], 0
    for page in "ABCADBA":
        if page in buffer:
            buffer.move_to_end(page)
            continue
        misses += 1
        if len(buffer) == 3:
            evictions.append(buffer.popitem(last=False)[0])
        buffer[page] = None
    assert misses == 5 and evictions == ["B", "C"]
    assert 200 + ceil(200 / (22 - 2)) * 1000 == 10200
    assert 3 * (200 + 1000) == 3600

    actions = [("r", 1, "A"), ("r", 1, "B"), ("r", 2, "A"), ("r", 2, "B"), ("w", 1, "A"), ("w", 2, "B")]
    edges = {
        (tx, later_tx)
        for i, (op, tx, item) in enumerate(actions)
        for later_op, later_tx, later_item in actions[i + 1:]
        if tx != later_tx and item == later_item and "w" in (op, later_op)
    }
    assert edges == {(1, 2), (2, 1)}


if __name__ == "__main__":
    check_sql()
    check_derivations()
    print("RESULT: ALL PASS (SQL rows, attribute closure, page counts and conflict graph)")
