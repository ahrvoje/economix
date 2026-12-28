"""Network access. Every request has a time limit, and no host gets too many requests at once."""
import sqlite3
import tempfile
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

import requests

AGENT = "Mozilla/5.0 (compatible; personal-dashboard/1.0)"   # generic on purpose: no personal data
TIMEOUT = (8, 20)             # seconds to connect, seconds without data
LONGEST = 90                  # seconds for one complete answer: a server that sends slowly must not hold the run
PER_HOST = 4                  # parallel requests to one host
RETRY = {500, 502, 503, 504}


def _reserve(url, interval):
    """Share request times between collector and check processes. Never store responses here."""
    path = Path(tempfile.gettempdir()) / "economix_request_times.sqlite"
    with closing(sqlite3.connect(path, timeout=3)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS requests (url TEXT PRIMARY KEY, sent REAL)")
        now = time.time()
        return db.execute("INSERT INTO requests VALUES (?, ?) ON CONFLICT(url) DO UPDATE SET sent=excluded.sent WHERE sent<=?",
                          (url, now, now - interval)).rowcount == 1


class Net:
    """One run. Equal requests are sent once; the answer is shared."""

    def __init__(self, seconds=600):
        self.deadline = time.monotonic() + seconds
        self.count = 0
        self._cache, self._lock = {}, threading.Lock()
        self._host = defaultdict(lambda: threading.Semaphore(PER_HOST))
        self._local = threading.local()

    def get(self, url, *, headers=None, data=None, json=None, interval=0):
        """Bytes of the answer. Raises an error for a bad status."""
        key = (url, repr(data), repr(json))
        with self._lock:
            slot = self._cache.setdefault(key, [threading.Lock(), None])
        with slot[0]:
            if slot[1] is None:
                slot[1] = self._load(url, headers, data, json, interval)
        if isinstance(slot[1], Exception):
            raise slot[1]
        return slot[1]

    def text(self, url, encoding="utf-8-sig", **kw):
        return self.get(url, **kw).decode(encoding, "replace")

    def _load(self, url, headers, data, json, interval):
        host = urlsplit(url).netloc
        error = None
        for wait in ((0,) if interval else (0, 2, 6)):
            if time.monotonic() + wait > self.deadline:
                return TimeoutError(f"time limit of the run: {host}")
            time.sleep(wait)
            try:
                with self._host[host]:
                    if interval and not _reserve(url, interval):
                        return RuntimeError(f"minimum request interval of {interval} seconds for {host}")
                    s = getattr(self._local, "s", None) or requests.Session()
                    self._local.s, self.count = s, self.count + 1
                    end = min(time.monotonic() + LONGEST, self.deadline)
                    with s.request("POST" if data or json else "GET", url, data=data, json=json, timeout=TIMEOUT, stream=True,
                                   headers={"User-Agent": AGENT, "Accept": "*/*", **(headers or {})}) as r:
                        body = bytearray()
                        for part in r.iter_content(8192):
                            body += part
                            if time.monotonic() > end:
                                return TimeoutError(f"the answer takes too long: {host}")
                if r.status_code == 200:
                    return bytes(body)
                error = RuntimeError(f"HTTP {r.status_code} from {host}")
                if r.status_code not in RETRY:
                    return error
            except requests.RequestException as e:
                error = RuntimeError(f"{type(e).__name__} from {host}")
        return error


def each(keys, fn, workers=8):
    """Run fn for each key. An error belongs to its key only: it is returned, not raised."""
    def one(k):
        try:
            return fn(k)
        except Exception as e:   # a source can fail in any way; the other keys must continue
            return e
    keys = list(keys)
    with ThreadPoolExecutor(min(workers, len(keys)) or 1) as ex:
        return dict(zip(keys, ex.map(one, keys)))
