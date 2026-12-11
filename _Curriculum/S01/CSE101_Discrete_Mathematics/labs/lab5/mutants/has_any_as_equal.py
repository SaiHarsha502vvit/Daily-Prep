# Wrong on purpose: compares with the whole mask
def has_any(permissions, needed):
    return permissions & needed == needed
