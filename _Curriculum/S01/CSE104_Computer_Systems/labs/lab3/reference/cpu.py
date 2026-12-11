"""Executable model for the ADDI, ADD and BEQ subset of RV32I."""
MASK = 0xFFFFFFFF


def signed(bits, width):
    return bits - (1 << width) if bits & (1 << (width - 1)) else bits


def step(pc, registers, instruction):
    """Execute a supported instruction and return the updated program counter."""
    opcode = instruction & 0x7F
    rd = (instruction >> 7) & 31
    funct3 = (instruction >> 12) & 7
    rs1 = (instruction >> 15) & 31
    rs2 = (instruction >> 20) & 31

    if opcode == 0x63 and funct3 == 0:
        if registers[rs1] != registers[rs2]:
            return (pc + 4) & MASK
        displacement = (
            ((instruction >> 31) & 1) << 12
            | ((instruction >> 7) & 1) << 11
            | ((instruction >> 25) & 63) << 5
            | ((instruction >> 8) & 15) << 1
        )
        target = (pc + signed(displacement, 13)) & MASK
        if target % 4:
            raise ValueError("taken branch target must be aligned")
        return target

    if opcode == 0x13 and funct3 == 0:
        result = registers[rs1] + signed(instruction >> 20, 12)
    elif opcode == 0x33 and funct3 == 0 and instruction >> 25 == 0:
        result = registers[rs1] + registers[rs2]
    else:
        raise ValueError("unsupported instruction")

    if rd != 0:
        registers[rd] = result & MASK
    return (pc + 4) & MASK
