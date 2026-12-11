"""Calculate transmitted byte times for a simple Ethernet/IPv4/TCP path."""


def ethernet_sizes(payload_bytes):
    """Return (frame bytes, serialized bytes, byte times with following gap)."""
    if type(payload_bytes) is not int or not 0 <= payload_bytes <= 1460:
        raise ValueError("payload must be an integer from 0 through 1460")
    # TODO: account for headers, minimum frame size, preamble and idle gap.
    raise NotImplementedError


def link_delay_us(serialized_bytes, bit_rate, distance_m, speed_m_s):
    """Return (serialization time, propagation time) in microseconds."""
    if serialized_bytes < 0 or bit_rate <= 0 or distance_m < 0 or speed_m_s <= 0:
        raise ValueError("invalid link parameters")
    # TODO: convert bytes to bits and seconds to microseconds.
    raise NotImplementedError
