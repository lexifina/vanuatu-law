"""Cached fetcher for parliament.gov.vu with adaptive concurrency.

Starts at 1 request in flight, 1 s apart. After 150 clean answers in a row it allows one more
in flight (up to MAX). A timeout or 5xx drops it to half and pauses 30 s; 429/503 drops it to 1
and pauses 120 s (doubling). 403 or a challenge page raises Refused: the runner stops.
"""
import os, time, hashlib, threading, urllib.request, urllib.error
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache")
LOGF = os.path.join(ROOT, "state", "requests.log")
MAX = 5
CHALLENGE = (b"cf-challenge", b"Just a moment...", b"challenge-platform", b"g-recaptcha", b"hcaptcha")


REFUSED = []


class Refused(Exception):
    def __init__(self, m):
        super().__init__(m); REFUSED.append(m)


class Pace:
    def __init__(self):
        self.level = 1
        self.ok = 0
        self.inflight = 0
        self.next_start = 0.0
        self.pause_until = 0.0
        self.backoff = 120
        self.cv = threading.Condition()

    def acquire(self):
        with self.cv:
            while True:
                now = time.time()
                if now < self.pause_until:
                    self.cv.wait(self.pause_until - now); continue
                if self.inflight >= self.level:
                    self.cv.wait(1); continue
                if now < self.next_start:
                    self.cv.wait(self.next_start - now); continue
                self.inflight += 1
                self.next_start = now + 1.0 / self.level
                return

    def release(self, kind):
        with self.cv:
            self.inflight -= 1
            if kind == "ok":
                self.ok += 1
                if self.ok >= 150 and self.level < MAX:
                    self.level += 1; self.ok = 0
                    _log(f"PACE up to {self.level} in flight")
            elif kind == "slow":
                self.ok = 0; old = self.level; self.level = max(1, self.level // 2)
                self.pause_until = time.time() + 30
                _log(f"PACE timeout/5xx: {old} -> {self.level}, pause 30 s")
            elif kind == "limit":
                self.ok = 0; self.level = 1
                self.pause_until = time.time() + self.backoff
                _log(f"PACE 429/503: 1 in flight, pause {self.backoff} s")
                self.backoff = min(self.backoff * 2, 3600)
            self.cv.notify_all()


PACE = Pace()
_lk = threading.Lock()


def _log(m):
    with _lk:
        with open(LOGF, "a", encoding="utf8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + m + "\n")


def cpath(url):
    return os.path.join(CACHE, hashlib.sha256(url.encode()).hexdigest())


def cached(url):
    p = cpath(url)
    return open(p, "rb").read() if os.path.exists(p) else None


def fetch(url, tries=6):
    """bytes, or None after repeated failures / a 404. Raises Refused on 403 or a challenge."""
    b = cached(url)
    if b is not None:
        return b
    if REFUSED:
        raise Refused("stopped after an earlier refusal")
    for t in range(tries):
        PACE.acquire(); kind = "ok"; t0 = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                b = r.read()
            el = time.time() - t0
            if not b.startswith(b"%PDF") and any(c in b[:6000] for c in CHALLENGE):
                _log(f"CHALLENGE {url}"); kind = "x"
                raise Refused(f"challenge page at {url}")
            os.makedirs(CACHE, exist_ok=True)
            p = cpath(url)
            with open(p + ".tmp", "wb") as f:
                f.write(b)
            os.replace(p + ".tmp", p)
            _log(f"200 {len(b)} {el:.1f}s {url}")
            if el > 30 and len(b) / el < 100000:
                kind = "slow"
            return b
        except urllib.error.HTTPError as e:
            _log(f"{e.code} {url}")
            if e.code == 403:
                kind = "x"; raise Refused(f"403 at {url}")
            if e.code in (429, 503):
                kind = "limit"; continue
            if e.code >= 500:
                kind = "slow"; continue
            kind = "ok"
            return None
        except Refused:
            raise
        except Exception as e:
            _log(f"ERR {type(e).__name__} {url}"); kind = "slow"
        finally:
            PACE.release(kind)
    return None
