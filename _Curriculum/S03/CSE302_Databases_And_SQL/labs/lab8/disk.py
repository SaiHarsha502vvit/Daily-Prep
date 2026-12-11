"""A simulated disk for Lab 8 (B3-DB): pages and an append-only log, each with a volatile cache that a crash throws away.
Provided code: do not edit it (the grader brings its own copy).

What is where
    log     append(record) -> lsn   puts the record at the end of the log, but only in the volatile tail
            flush()                 makes everything appended so far durable (one flush, whatever the number of records)
            read_log(lsn)           one record (a dict that also carries its "lsn"); counted
            last_lsn()              number of the last record (durable ones after a crash)
    pages   write_page(pid, page)   hands a copy of the page to the volatile cache of the disk (counted as one page write)
            sync_pages()            makes every cached page durable
            read_page(pid)          the newest copy: cache first, then the durable one (counted as one page read)
    master  set_master(lsn) / master()   one number that survives crashes and is written atomically; used to find a checkpoint
    crash   crash_after(n)          the n-th disk operation from now on (and every tick(), see below) raises Crash AFTER it was done
            power_cycle()           the power comes back: volatile tails and caches are gone, counters of the log reads stay

A record number (LSN) is the position in the log, counted from 1; 0 means "none". A page is a `Page` with its own lsn.
The write-ahead rule is watched here: write_page() of a page whose lsn is not yet durable in the log is counted in
`wal_violations`.
"""
import random


class Crash(BaseException):
    """The power failed. (A BaseException on purpose: `except Exception` in your code must not swallow it.)"""


class TornPage(Exception):
    """A page whose write was cut off: its checksum does not match its content."""


class Page:
    def __init__(self, lsn=0, rows=None):
        self.lsn = lsn
        self.rows = dict(rows or {})            # key -> value (an int); a key that is not there has the value 0

    def copy(self):
        return Page(self.lsn, self.rows)

    def checksum(self):
        return hash((self.lsn, tuple(sorted(self.rows.items())))) & 0xFFFFFFFF

    def __repr__(self):
        return "Page(lsn=%d, rows=%r)" % (self.lsn, self.rows)


class SimDisk:
    def __init__(self, npages=6, torn=False, seed=0):
        self.npages = npages
        self.torn = torn
        self._rnd = random.Random(seed)
        self._pages = {}                        # pid -> (Page, checksum): durable
        self._cache = {}                        # pid -> Page: volatile
        self._log = []                          # durable records
        self._tail = []                         # volatile records
        self._master = 0
        self._crash_at = None
        self.ops = 0                            # operations since the last crash_after()
        self.page_reads = self.page_writes = self.log_reads = self.log_appends = self.log_flushes = self.syncs = 0
        self.wal_violations = 0

    # ---- crash control -------------------------------------------------------------------------------------------
    def crash_after(self, n):
        """The n-th operation (counted from now) is carried out, and then Crash is raised. None switches it off."""
        self.ops = 0
        self._crash_at = n

    def tick(self):
        """Counts as an operation without doing anything: the grader calls it between two calls of your code."""
        self._op()

    def _op(self):
        self.ops += 1
        if self._crash_at is not None and self.ops == self._crash_at:
            self._crash_at = None
            raise Crash("power failure after operation %d" % self.ops)

    def power_cycle(self):
        """Volatile data is lost. With torn=True, pages that were still in the cache may reach the disk half written."""
        if self.torn:
            for pid, page in sorted(self._cache.items()):
                how = self._rnd.choice(["lost", "whole", "torn"])
                if how == "whole":
                    self._pages[pid] = (page.copy(), page.checksum())
                elif how == "torn":
                    old = self._pages.get(pid, (Page(), 0))[0]
                    keys = sorted(set(old.rows) | set(page.rows))
                    mixed = Page(page.lsn, {k: (page if i < len(keys) // 2 else old).rows.get(k, 0) for i, k in enumerate(keys)})
                    self._pages[pid] = (mixed, page.checksum())   # the checksum of the NEW page: it cannot match
        self._cache = {}
        self._tail = []
        self._crash_at = None

    # ---- the log -------------------------------------------------------------------------------------------------
    def append(self, record):
        self._tail.append(dict(record))
        self.log_appends += 1
        lsn = len(self._log) + len(self._tail)
        self._op()
        return lsn

    def flush(self):
        self._log.extend(self._tail)
        self._tail = []
        self.log_flushes += 1
        self._op()

    def flushed_lsn(self):
        return len(self._log)

    def last_lsn(self):
        return len(self._log) + len(self._tail)

    def read_log(self, lsn):
        if not 1 <= lsn <= self.last_lsn():
            raise IndexError("no log record %r" % (lsn,))
        self.log_reads += 1
        rec = dict((self._log + self._tail)[lsn - 1])
        rec["lsn"] = lsn
        return rec

    # ---- the pages -----------------------------------------------------------------------------------------------
    def read_page(self, pid):
        if not 0 <= pid < self.npages:
            raise IndexError("no page %r" % (pid,))
        self.page_reads += 1
        if pid in self._cache:
            return self._cache[pid].copy()
        if pid in self._pages:
            page, check = self._pages[pid]
            if page.checksum() != check:
                raise TornPage("page %d is torn: its checksum does not match" % pid)
            return page.copy()
        return Page()

    def write_page(self, pid, page):
        if not 0 <= pid < self.npages:
            raise IndexError("no page %r" % (pid,))
        if page.lsn > self.flushed_lsn():
            self.wal_violations += 1
        self.page_writes += 1
        self._cache[pid] = page.copy()
        self._op()

    def sync_pages(self):
        for pid, page in self._cache.items():
            self._pages[pid] = (page.copy(), page.checksum())
        self._cache = {}
        self.syncs += 1
        self._op()

    # ---- the master record ---------------------------------------------------------------------------------------
    def set_master(self, lsn):
        self._master = lsn
        self._op()

    def master(self):
        return self._master

    # ---- for the grader and the demos (not counted, not an operation) ---------------------------------------------
    def durable_pages(self):
        return {pid: p[0].copy() for pid, p in self._pages.items()}

    def durable_log(self):
        return [dict(r, lsn=i + 1) for i, r in enumerate(self._log)]

    def counters(self):
        return dict(page_reads=self.page_reads, page_writes=self.page_writes, log_reads=self.log_reads,
                    log_appends=self.log_appends, log_flushes=self.log_flushes, syncs=self.syncs,
                    wal_violations=self.wal_violations)
