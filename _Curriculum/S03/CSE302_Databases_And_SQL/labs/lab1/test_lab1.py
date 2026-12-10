#!/usr/bin/env python3
"""Tests the Lab 1 grader as the course standard asks: the empty starter fails every task, every wrong solution in
mutants/ fails exactly its own task, the reference solution on the lab page passes.  Takes a few minutes."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sqlgrade as G  # noqa: E402

IDS = ["q%02d" % i for i in range(1, 14)]
sys.exit(G.self_test(os.path.join(HERE, "..", "LAB1_SQL_Queries.md"), os.path.join(HERE, "lab1_student.sql"),
                     os.path.join(HERE, "mutants"), os.path.join(HERE, "check_lab1.py"), IDS))
