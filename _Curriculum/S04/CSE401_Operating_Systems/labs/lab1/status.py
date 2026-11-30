"""What a parent learns from wait(): normal exit vs death by signal."""
import os, signal
def child(action):
    pid = os.fork()
    if pid == 0:
        if action == "exit3":
            os._exit(3)
        os.kill(os.getpid(), signal.SIGKILL)
    _, status = os.waitpid(pid, 0)
    if os.WIFEXITED(status):
        return f"exited with code {os.WEXITSTATUS(status)} (raw status {status:#06x})"
    sig = os.WTERMSIG(status)
    return f"killed by signal {sig} ({signal.Signals(sig).name}), raw status {status:#06x}"
print("child that calls _exit(3):", child("exit3"))
print("child that gets SIGKILL:  ", child("kill"))
