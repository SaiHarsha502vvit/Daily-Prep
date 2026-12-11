# Wrong on purpose: != 0 asks for at least one bit
def has_all(permissions, needed):
    return permissions & needed != 0
