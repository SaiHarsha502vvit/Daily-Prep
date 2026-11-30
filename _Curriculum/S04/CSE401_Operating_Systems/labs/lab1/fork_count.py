import os
for i in range(3):
    os.fork()
print(f"pid {os.getpid()}", flush=True)
