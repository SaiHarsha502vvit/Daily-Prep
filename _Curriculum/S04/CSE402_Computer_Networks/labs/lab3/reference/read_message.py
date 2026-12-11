"""Read one length-prefixed message from a connected stream."""


def read_exactly(read, size):
    result = bytearray()
    while len(result) < size:
        chunk = read(size - len(result))
        if not chunk:
            raise EOFError("stream ended inside a message")
        result.extend(chunk)
    return bytes(result)


def read_message(read):
    """Read a 2-byte unsigned length, then read exactly that many bytes."""
    header = read_exactly(read, 2)
    length = int.from_bytes(header, "big")
    if length > 1024:
        raise ValueError("message exceeds 1024 bytes")
    return read_exactly(read, length)
