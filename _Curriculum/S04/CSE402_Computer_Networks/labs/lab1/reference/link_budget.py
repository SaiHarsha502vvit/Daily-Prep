"""Calculate transmitted byte times for a simple Ethernet/IPv4/TCP path."""


def ethernet_sizes(payload_bytes):
    """Return (frame bytes, serialized bytes, byte times with following gap)."""
    if type(payload_bytes) is not int or not 0 <= payload_bytes <= 1460:
        raise ValueError("payload must be an integer from 0 through 1460")
    ethernet_header_and_fcs = 14 + 4
    ipv4_and_tcp_headers = 20 + 20
    frame = max(64, ethernet_header_and_fcs + ipv4_and_tcp_headers + payload_bytes)
    serialized = frame + 8
    return frame, serialized, serialized + 12


def link_delay_us(serialized_bytes, bit_rate, distance_m, speed_m_s):
    """Return (serialization time, propagation time) in microseconds."""
    if serialized_bytes < 0 or bit_rate <= 0 or distance_m < 0 or speed_m_s <= 0:
        raise ValueError("invalid link parameters")
    serialization = 8 * serialized_bytes / bit_rate
    propagation = distance_m / speed_m_s
    return serialization * 1_000_000, propagation * 1_000_000
