"""Split a virtual address into page-table indices and offset (x86-64 style: 4 levels of 9 bits, 12-bit offset)."""
import sys

def split48(va):
    off = va & 0xFFF
    idx = [(va >> s) & 0x1FF for s in (39, 30, 21, 12)]   # L4 (top), L3, L2, L1 (leaf)
    return idx, off

if __name__ == "__main__":
    for text in sys.argv[1:] or ["0x7ffd1c2a9f48", "0x400000", "0x1000"]:
        va = int(text, 0)
        idx, off = split48(va)
        print(f"va={va:#016x}  L4={idx[0]:3d} L3={idx[1]:3d} L2={idx[2]:3d} L1={idx[3]:3d}  offset={off:#05x} ({off})")
