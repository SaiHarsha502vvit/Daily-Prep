"""Lab 6, Part A: write these three functions.  Read engine.py first (five minutes): it is the whole machine you work on.

You may use eng.read, eng.new_page, eng.write, eng.release, eng.sort_pages, eng.temp, eng.delete, eng.num_pages, eng.page_size,
eng.memory (B, the number of frames) and eng.h(key, level).  You must never hold more than B pages at one time (the engine
stops you with OutOfMemory), and you must release every page you read.  Tuples are Python tuples; column `col` of a tuple t is t[col].
"""


def external_sort(eng, src, dst, col):
    """Sort the file `src` by column `col` and write the result as the file `dst` (full pages, the last one possibly shorter).
    Pass 0 makes sorted runs of B pages; every later pass merges B-1 runs into one.  Expected cost: 2 * N * passes page
    transfers, N = number of pages of src (0 if src is empty)."""
    raise NotImplementedError("external_sort is not written yet")


def sort_merge_join(eng, r, s, rcol, scol):
    """Join the files r and s on r[rcol] == s[scol].  A generator: yield r_tuple + s_tuple for every pair that matches
    (duplicates on both sides give every pair).  Sort both inputs into temporary files first (with your external_sort), then
    merge.  Expected cost: sort(R) + sort(S) + N_R + N_S page transfers, plus a few re-reads when a group of equal keys
    is read again for the next duplicate on the other side."""
    raise NotImplementedError("sort_merge_join is not written yet")


def grace_hash_join(eng, r, s, rcol, scol):
    """Join the files r (the build side) and s (the probe side) on r[rcol] == s[scol].  A generator: yield r_tuple + s_tuple.
    If r fits in memory (N_R <= B-1 pages) build a hash table and probe: cost N_R + N_S.  Otherwise split both files
    into B-1 partitions with eng.h(key, level) % (B-1), write them, and join the partition pairs; a pair that is still too
    big is split again with the next level.  A pair that cannot get smaller (one key repeated) needs another method: say in a comment which."""
    raise NotImplementedError("grace_hash_join is not written yet")
