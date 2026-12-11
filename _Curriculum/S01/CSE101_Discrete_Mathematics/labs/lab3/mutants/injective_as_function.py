# Wrong on purpose: "every input has one output" is taken for injective
def is_injective(f):
    return len(set(f)) == len(f)
