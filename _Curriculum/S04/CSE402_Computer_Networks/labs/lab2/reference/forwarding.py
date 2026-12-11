"""Choose a route in a fixed teaching table using the destination address."""

from ipaddress import ip_address, ip_network


def next_hop(destination, routes):
    """Return the selected next hop, 'on-link', or None when no route matches."""
    address = ip_address(destination)
    best_length = -1
    selected = None
    for prefix, hop in routes:
        network = ip_network(prefix)
        if address in network and network.prefixlen > best_length:
            best_length = network.prefixlen
            selected = hop
    return selected
