"""MUTANT: commit writes the pages of the transaction to disk (force)"""
"""Lab 8 reference solution: a small storage engine with write-ahead logging (steal, no-force), a fuzzy checkpoint and
ARIES-style recovery (analysis, redo, undo with compensation records)."""


class Engine:
    def __init__(self, disk, frames=4):
        self.disk = disk
        self.frames = frames
        self.pool = {}          # pid -> Page, least recently used first
        self.dirty = {}         # pid -> rec_lsn: the LSN of the first change since the page was last written
        self.att = {}           # transaction -> LSN of its latest record
        self.next_txn = 1

    # ---- the buffer pool: steal is allowed ------------------------------------------------------------------------
    def _page_of(self, key):
        return key % self.disk.npages

    def _write_back(self, pid):
        page = self.pool[pid]
        if self.disk.flushed_lsn() < page.lsn:          # the write-ahead rule
            self.disk.flush()
        self.disk.write_page(pid, page)
        self.dirty.pop(pid, None)

    def _fetch(self, pid):
        if pid in self.pool:
            self.pool[pid] = self.pool.pop(pid)         # most recently used goes last
            return self.pool[pid]
        if len(self.pool) >= self.frames:
            victim = next(iter(self.pool))
            if victim in self.dirty:
                self._write_back(victim)
            del self.pool[victim]
        self.pool[pid] = self.disk.read_page(pid)
        return self.pool[pid]

    def _apply(self, key, delta, lsn):
        pid = self._page_of(key)
        page = self._fetch(pid)
        value = page.rows.get(key, 0) + delta
        if value:
            page.rows[key] = value
        else:
            page.rows.pop(key, None)
        page.lsn = lsn
        self.dirty.setdefault(pid, lsn)

    # ---- transactions ---------------------------------------------------------------------------------------------
    def begin(self):
        t = self.next_txn
        self.next_txn += 1
        self.att[t] = 0
        return t

    def add(self, t, key, delta):
        lsn = self.disk.append({"type": "update", "txn": t, "prev": self.att[t], "key": key, "delta": delta})
        self.att[t] = lsn
        self._apply(key, delta, lsn)

    def get(self, t, key):
        return self._fetch(self._page_of(key)).rows.get(key, 0)

    def put(self, t, key, value):
        self.add(t, key, value - self.get(t, key))

    def commit(self, t):
        lsn = self.disk.append({"type": "commit", "txn": t, "prev": self.att[t]})
        for pid in list(self.dirty):
            self._write_back(pid)
        self.disk.sync_pages()
        self.disk.flush()                                # durable now: only then may we say "committed"
        self.disk.append({"type": "end", "txn": t, "prev": lsn})
        del self.att[t]

    def _undo(self, t, lsn):
        """Undo the chain of t from lsn backwards; every step is logged with a compensation record."""
        last = self.att[t]
        while lsn:
            r = self.disk.read_log(lsn)
            if r["type"] == "update":
                clr = self.disk.append({"type": "clr", "txn": t, "prev": last, "key": r["key"], "delta": -r["delta"],
                                        "undo_next": r["prev"]})
                self._apply(r["key"], -r["delta"], clr)
                last = clr
                lsn = r["prev"]
            elif r["type"] == "clr":
                lsn = r["undo_next"]
            else:
                lsn = r["prev"]
        self.att[t] = last

    def abort(self, t):
        self.att[t] = self.disk.append({"type": "abort", "txn": t, "prev": self.att[t]})
        self._undo(t, self.att[t])
        self.disk.append({"type": "end", "txn": t, "prev": self.att[t]})
        del self.att[t]

    # ---- checkpoint -----------------------------------------------------------------------------------------------
    def checkpoint(self, between=None):
        begin = self.disk.append({"type": "begin_checkpoint"})
        self.disk.flush()
        for pid in list(self.dirty):
            if pid in self.dirty:
                self._write_back(pid)
                if between:
                    between()
        self.disk.sync_pages()
        self.disk.append({"type": "end_checkpoint", "att": dict(self.att), "dpt": dict(self.dirty), "next_txn": self.next_txn})
        self.disk.flush()
        self.disk.set_master(begin)

    # ---- recovery -------------------------------------------------------------------------------------------------
    def recover(self):
        d = self.disk
        self.pool, self.dirty, self.att = {}, {}, {}
        last = d.last_lsn()
        # 1. analysis: from the checkpoint forwards, who was at work and which pages may be out of date
        att, dpt, status, finished = {}, {}, {}, set()
        biggest = 0
        for lsn in range(d.master() or 1, last + 1):
            r = d.read_log(lsn)
            t = r["type"]
            if t in ("update", "clr", "commit", "abort", "end"):
                biggest = max(biggest, r["txn"])
            if t in ("update", "clr"):
                att[r["txn"]] = lsn
                dpt.setdefault(self._page_of(r["key"]), lsn)
            elif t in ("abort",):
                att[r["txn"]] = lsn
            elif t == "commit":
                att[r["txn"]] = lsn
                status[r["txn"]] = "commit"
                finished.add(r["txn"])
            elif t == "end":
                att.pop(r["txn"], None)
                finished.add(r["txn"])
            elif t == "end_checkpoint":
                biggest = max([biggest, r["next_txn"] - 1] + list(r["att"]))
                for x, l in r["att"].items():
                    if x not in finished and l:
                        att[x] = max(att.get(x, 0), l)
                for pid, l in r["dpt"].items():
                    dpt[pid] = min(dpt.get(pid, l), l)
        # 2. redo: repeat history, but only where the page has not seen the record yet
        for lsn in range(min(dpt.values()) if dpt else last + 1, last + 1):
            r = d.read_log(lsn)
            if r["type"] in ("update", "clr"):
                pid = self._page_of(r["key"])
                if pid in dpt and dpt[pid] <= lsn:
                    page = self._fetch(pid)
                    if page.lsn < lsn:
                        self._apply(r["key"], r["delta"], lsn)
        # 3. undo: the losers, newest record first, every step logged
        self.att = {t: l for t, l in att.items() if l}
        for t in [t for t in att if status.get(t) == "commit"]:
            d.append({"type": "end", "txn": t, "prev": att[t]})
            del self.att[t]
        todo = dict(self.att)
        while todo:
            t = max(todo, key=todo.get)
            r = d.read_log(todo[t])
            if r["type"] == "update":
                clr = d.append({"type": "clr", "txn": t, "prev": self.att[t], "key": r["key"], "delta": -r["delta"],
                                "undo_next": r["prev"]})
                self.att[t] = clr
                self._apply(r["key"], -r["delta"], clr)
                nxt = r["prev"]
            elif r["type"] == "clr":
                nxt = r["undo_next"]
            else:
                nxt = r["prev"]
            if nxt:
                todo[t] = nxt
            else:
                d.append({"type": "end", "txn": t, "prev": self.att[t]})
                del self.att[t]
                del todo[t]
        d.flush()
        self.next_txn = biggest + 1
