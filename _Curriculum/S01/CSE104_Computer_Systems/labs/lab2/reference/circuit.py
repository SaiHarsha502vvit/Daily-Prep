def full_adder(left, right, carry_in):
    """Return the sum bit and carry bit for three single-bit inputs."""
    partial = left ^ right
    return partial ^ carry_in, (left & right) | (partial & carry_in)


def clock_edge(state, enabled, reset):
    """Return the next four-bit counter value and its carry output."""
    if reset:
        return 0, 0
    if not enabled:
        return state, 0

    carry = 1
    next_state = 0
    for position in range(4):
        bit, carry = full_adder((state >> position) & 1, 0, carry)
        next_state |= bit << position
    return next_state, carry
