def decode_signed(bits, width):
    """Return the signed value of a valid width-bit pattern."""
    sign_bit = 1 << (width - 1)
    return bits - (1 << width) if bits & sign_bit else bits


def add_words(left, right, width):
    """Return (result_bits, unsigned_carry, signed_overflow)."""
    modulus = 1 << width
    total = left + right
    bits = total & (modulus - 1)
    sign_bit = modulus >> 1
    same_input_sign = ((left ^ right) & sign_bit) == 0
    changed_sign = ((left ^ bits) & sign_bit) != 0
    return bits, total >= modulus, same_input_sign and changed_sign
