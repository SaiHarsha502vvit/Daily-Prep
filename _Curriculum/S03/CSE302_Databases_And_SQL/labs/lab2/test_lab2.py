#!/usr/bin/env python3
"""Tests the Lab 2 grader: the empty starter fails every task, every wrong solution in mutants/ fails exactly its own
task, the reference solution on the lab page passes.  Takes a few minutes."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lab1"))
import sqlgrade as G  # noqa: E402

IDS = ["t%02d" % i for i in range(1, 11)]
sys.exit(G.self_test(os.path.join(HERE, "..", "LAB2_Advanced_SQL.md"), os.path.join(HERE, "lab2_student.sql"),
                     os.path.join(HERE, "mutants"), os.path.join(HERE, "check_lab2.py"), IDS))
