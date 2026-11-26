"""Every ~15 minutes: vu_build.py appends newly fetched law to vanuatu-law main, then push fast-forward
(never forced) and check with ls-remote. One build/push at a time. Stop: touch state/ship.stop"""
import os, sys, subprocess, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(os.path.dirname(ROOT), "vanuatu-law-pub")
LOG = os.path.join(ROOT, "progress.log")
NOWIN = 0x08000000


def log(m):
    with open(LOG, "a", encoding="utf8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + "ship " + m + "\n")


def run(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN, **k)


while True:
    if os.path.exists(os.path.join(ROOT, "state", "ship.stop")):
        log("stop file"); break
    r = run(sys.executable, "-I", os.path.join(ROOT, "tools", "vu_build.py"), REPO, env={**os.environ, "PYTHONIOENCODING": "utf8"})
    out = r.stdout.strip() or r.stderr.strip()[-600:]
    log("vu_build: " + out)
    run("git", "-C", REPO, "reset", "-q", "--hard", "main")
    loc = run("git", "-C", REPO, "rev-parse", "main").stdout.strip()
    rem = run("git", "-C", REPO, "ls-remote", "origin", "refs/heads/main").stdout.split()
    if not (rem and rem[0] == loc):
        for attempt in range(4):
            p = run("git", "-C", REPO, "push", "-q", "origin", "main")
            rem = run("git", "-C", REPO, "ls-remote", "origin", "refs/heads/main").stdout.split()
            if rem and rem[0] == loc:
                break
            time.sleep(60)
        log(f"push {'OK' if rem and rem[0] == loc else 'MISMATCH'} {loc[:10]} {p.stderr.strip()[-200:]}")
    done = open(LOG, encoding="utf8").read()
    if ("fetch DONE" in done or "REFUSED" in done) and "nothing new" in out:
        log("all fetched and shipped"); break
    time.sleep(900)
