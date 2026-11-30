"""Two processes, one virtual address, two different values: the address space is private."""
import ctypes, os

buf = ctypes.create_string_buffer(b"parent says hello")
addr = ctypes.addressof(buf)
print(f"parent pid {os.getpid()}: buffer at virtual address {addr:#x}: {buf.value!r}", flush=True)
pid = os.fork()
if pid == 0:
    ctypes.memmove(addr, b"child wrote this!", 17)
    print(f"child  pid {os.getpid()}: buffer at virtual address {addr:#x}: {buf.value!r}", flush=True)
    os._exit(0)
os.waitpid(pid, 0)
print(f"parent after child exits: address {addr:#x} still holds {buf.value!r}")
