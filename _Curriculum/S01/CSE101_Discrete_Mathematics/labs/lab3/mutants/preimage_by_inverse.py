# Wrong on purpose: uses the inverse where none exists
def preimage(f, outputs):
    back = {b: a for a, b in f.items()}
    return {back[b] for b in outputs if b in back}
