def classify(addresses, line_bytes, sets):
    """Return one hit Boolean per byte address for a cold direct-mapped cache."""
    lines = [None] * sets
    hits = []
    for address in addresses:
        block = address // line_bytes
        tag, index = divmod(block, sets)
        hits.append(lines[index] == tag)
        lines[index] = tag
    return hits
