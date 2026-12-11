# Wrong on purpose: letters that should be 0 are skipped
def evaluate_sop(terms, row):
    return int(any(all(v for w, v in zip(t, row) if w) for t in terms))
