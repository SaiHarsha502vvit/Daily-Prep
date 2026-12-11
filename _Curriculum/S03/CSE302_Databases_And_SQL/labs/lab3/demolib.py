"""Helpers shared by the Lab 3 lecture demos: run SQL the way a terminal shows it, narrate two sessions."""
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import pgcourse as pg  # noqa: E402


def sql(db, text, echo=True):
    """Run SQL text through psql and print what a terminal would show (statements echoed, errors included, ASCII only)."""
    args = pg.psql_args(db) + (["-a"] if echo else ["-q"]) + ["-f", "-"]
    r = subprocess.run(args, input=text.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=pg.client_env())
    out = r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    out = re.sub(r"psql:<stdin>:\d+: ", "", out)
    out = "".join(c if ord(c) < 128 else "?" for c in out)
    if out.strip():
        print(out.rstrip("\n"))


def md(db, text, upper=False):
    """Run ONE query and print its result as a Markdown table (header, rows; NULL shown as NULL; ASCII only)."""
    args = pg.psql_args(db) + ["-q", "-A", "-F", "\t", "-P", "footer=off", "-P", "null=NULL", "-v", "ON_ERROR_STOP=1", "-c", text]
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=pg.client_env())
    out = r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    out = "".join(c if ord(c) < 128 or c == "\t" else "?" for c in out)
    lines = out.rstrip("\n").split("\n")
    if r.returncode:
        print(out.rstrip("\n"))
        return
    cells = [ln.split("\t") for ln in lines]
    if upper:
        cells[0] = [h.upper() if len(h) == 1 else h for h in cells[0]]   # psql folds the one-letter aliases A, P, E ... to lower case
    print("| " + " | ".join(cells[0]) + " |")
    print("| " + " | ".join("---" for _ in cells[0]) + " |")
    for c in cells[1:]:
        print("| " + " | ".join(x.replace("|", "\\|") for x in c) + " |")
    print()


def rows(db, text):
    """Plain rows (text values) of the last statement."""
    return pg.query(text, db)


def fresh(db, schema=True):
    pg.ensure_started()
    pg.recreate_db(db)
    if schema:
        pg.run_file(os.path.join(HERE, "clinic_schema.sql"), db)


def load_basic(db):
    """Two sites, three doctors, two nurses, five patients, one drug, rooms; the foreign keys are checked at COMMIT."""
    sql(db, """
begin;
set constraints all deferred;
insert into site values (1, 'Harbour', 10), (2, 'Hill', 12);
insert into staff values (10, 'Dr Okafor', '2015-03-01', 'doctor'), (11, 'Dr Lindqvist', '2018-09-01', 'doctor'),
                         (12, 'Dr Moreau', '2020-01-15', 'doctor'), (20, 'Nurse Aziz', '2019-05-01', 'nurse'),
                         (21, 'Nurse Brandt', '2021-02-01', 'nurse'), (30, 'Ms Clark', '2012-06-01', 'admin');
insert into doctor values (10, 'doctor', 'L-1001', 'general', 1), (11, 'doctor', 'L-1002', 'cardiology', 1),
                          (12, 'doctor', 'L-1003', 'general', 2);
insert into nurse values (20, 'nurse', 3), (21, 'nurse', 4);
insert into room values (1, 1, 2), (1, 2, 1), (2, 1, 1);
commit;
insert into patient (name, born, email) values ('Ada', '1980-04-02', 'ada@example.org'), ('Bo', '1975-11-30', null),
       ('Cy', '1999-07-21', 'cy@example.org'), ('Di', '1990-01-09', null), ('Ed', '1962-12-25', 'ed@example.org');
insert into drug values ('ASP', 'Aspirin'), ('STA', 'Statin'), ('AMX', 'Amoxicillin');
""", echo=False)


def title(text):
    print("== " + text)


class Narrator:
    """A Session whose statements and results are printed as   A> statement / result lines."""
    def __init__(self, label, db):
        self.label, self.s = label, pg.Session(db, label)

    def run(self, text, show=True):
        if show:
            print("%s> %s" % (self.label, text))
        try:
            res = self.s.run(text)
        except pg.PgError as e:
            print("%s  ERROR: %s (SQLSTATE %s)" % (" " * len(self.label), e, e.sqlstate))
            return None
        if not res and not text.lstrip().lower().startswith(("begin", "commit", "set", "prepare", "rollback", "insert", "update", "delete", "create", "alter", "lock")):
            print("%s  (0 rows)" % (" " * len(self.label)))
        for r in res:
            print("%s  %s" % (" " * len(self.label), " | ".join("NULL" if v is None else v for v in r)))
        return res

    def start(self, text):
        print("%s> %s" % (self.label, text))
        return self.s.start(text)

    def finish(self, pending):
        try:
            res = pending.result()
        except pg.PgError as e:
            print("%s  ERROR: %s (SQLSTATE %s)" % (" " * len(self.label), e, e.sqlstate))
            return None
        for r in res:
            print("%s  %s" % (" " * len(self.label), " | ".join("NULL" if v is None else v for v in r)))
        return res

    def close(self):
        self.s.close()
