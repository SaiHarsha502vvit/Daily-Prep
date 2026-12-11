def translate(address, page_size, page_table, write=False):
    """Return (outcome, physical_address) for one access."""
    page, offset = divmod(address, page_size)
    entry = page_table.get(page)
    if entry is None:
        return "absent", None
    frame, writable = entry
    if write and not writable:
        return "protection", None
    return "ok", frame * page_size + offset
