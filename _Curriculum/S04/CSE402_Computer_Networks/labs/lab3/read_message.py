"""Read one length-prefixed message from a connected stream."""


def read_message(read):
    """Read a 2-byte unsigned length, then read exactly that many bytes."""
    # TODO: complete the header and payload even when an individual read is short.
    raise NotImplementedError
