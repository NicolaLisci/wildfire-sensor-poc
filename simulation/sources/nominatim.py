"""Place search via OpenStreetMap Nominatim (usage policy: identifying
User-Agent, at most one request per second, no bulk geocoding)."""
from __future__ import annotations

import json
import threading
import time
import urllib.parse
import urllib.request

from simulation.sources.osm import USER_AGENT

URL = "https://nominatim.openstreetmap.org/search"
_lock = threading.Lock()
_last = [0.0]


def search(q: str, lang: str = "en", limit: int = 6) -> list[dict]:
    with _lock:  # one request per second
        wait = 1.0 - (time.monotonic() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.monotonic()
    params = urllib.parse.urlencode({"q": q, "format": "jsonv2", "limit": limit, "accept-language": lang})
    req = urllib.request.Request(f"{URL}?{params}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)
