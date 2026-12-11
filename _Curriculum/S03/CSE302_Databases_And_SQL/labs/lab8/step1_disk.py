#!/usr/bin/env python3
"""Lab 8, step 1: what does a power failure leave on the simulated disk?  Predict each line, then run."""
from disk import SimDisk, Page

d = SimDisk(npages=4)
d.append({"type": "update", "txn": 1, "key": 0, "delta": 5})
d.flush()
d.append({"type": "commit", "txn": 1})                      # appended, not flushed
d.write_page(0, Page(1, {0: 5}))                             # handed to the disk, not synced
d.write_page(1, Page(0, {1: 7}))
d.sync_pages()                                               # now both are durable
d.write_page(2, Page(0, {2: 9}))                             # not synced
print("before the power failure: log has %d records (%d flushed), %d page writes, %d log flushes"
      % (d.last_lsn(), d.flushed_lsn(), d.page_writes, d.log_flushes))
d.power_cycle()
print("after:  log has %d records" % d.last_lsn())
print("after:  page 0 = %s" % d.read_page(0))
print("after:  page 2 = %s" % d.read_page(2))
d2 = SimDisk(npages=2)
d2.write_page(0, Page(5, {0: 1}))                            # the page claims LSN 5, but the log is empty
print("write-ahead violations after writing a page with LSN 5 while the log is empty: %d" % d2.wal_violations)
