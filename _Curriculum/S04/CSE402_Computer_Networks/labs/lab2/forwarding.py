"""Choose a route in a fixed teaching table using the destination address."""


def next_hop(destination, routes):
    """Return the selected next hop, 'on-link', or None when no route matches."""
    # The route table contains (CIDR prefix, next hop) pairs.
    # TODO: match address families, then choose the longest matching prefix.
    raise NotImplementedError
