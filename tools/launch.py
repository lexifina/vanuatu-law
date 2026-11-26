"""Start a runner detached, no console window, below-normal priority; PID to state/<name>.pid.
python -I tools/launch.py fetch_runner"""
import os, sys, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = sys.argv[1]
flags = 0x08000000 | 0x00000200 | 0x00004000  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP | BELOW_NORMAL_PRIORITY_CLASS
out = open(os.path.join(ROOT, "state", name + ".out"), "a")
p = subprocess.Popen([sys.executable, "-I", os.path.join(ROOT, "tools", name + ".py")] + sys.argv[2:], cwd=ROOT,
                     stdout=out, stderr=out, stdin=subprocess.DEVNULL, creationflags=flags, close_fds=True)
open(os.path.join(ROOT, "state", name + ".pid"), "w").write(str(p.pid))
print(name, p.pid)
