"""An invalid access: the page fault is not recoverable, so the kernel delivers SIGSEGV."""
import subprocess, sys, signal
code = "import ctypes; ctypes.string_at(0x1000, 1)"            # read address 0x1000: no mapping
p = subprocess.run([sys.executable, "-c", code])
print("returncode", p.returncode, "=", signal.Signals(-p.returncode).name, "(shell would show", 128 - p.returncode, ")")
