"""جلب المصادر: وكيل مستخدم معلن، احترام robots، حد معدل لكل مضيف، وذاكرة تخزين."""
from __future__ import annotations

import hashlib
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

USER_AGENT = "EngineeringBrainBot/0.1 (local engineering test; respects robots.txt)"
MAX_BYTES = 20_000_000  # سقف واضح لا يقطع المصادر التقنية الطويلة


class HttpFetcher:
    def __init__(self, cache_dir: Path | str, min_interval_seconds: float = 1.0,
                 timeout: float = 15.0):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.min_interval = min_interval_seconds
        self.timeout = timeout
        self._last_request: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self.requests_made: list[dict] = []

    # ---------- robots ----------

    def robots_allowed(self, url: str) -> bool | None:
        parsed = urllib.parse.urlparse(url)
        host = f"{parsed.scheme}://{parsed.netloc}"
        if host in self._robots:
            parser = self._robots[host]
        else:
            parser = urllib.robotparser.RobotFileParser()
            parser.set_url(host + "/robots.txt")
            try:
                parser.read()
            except Exception:
                parser = None
            self._robots[host] = parser
        if parser is None:
            return None  # robots unavailable: reported, not assumed
        try:
            return parser.can_fetch(USER_AGENT, url)
        except Exception:
            return None

    # ---------- cache ----------

    def _cache_path(self, url: str) -> Path:
        return self.cache_dir / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".html")

    def cached(self, url: str) -> str | None:
        path = self._cache_path(url)
        return path.read_text(encoding="utf-8", errors="replace") if path.exists() else None

    # ---------- fetch ----------

    def fetch(self, url: str, force: bool = False, respect_robots: bool = True) -> dict:
        host = urllib.parse.urlparse(url).netloc
        robots = self.robots_allowed(url) if respect_robots else None
        if respect_robots and robots is False:
            self.requests_made.append({"url": url, "host": host, "status": None,
                                       "robots_allowed": False, "cached": False})
            return {"url": url, "host": host, "status": None, "text": "", "bytes": 0,
                    "robots_allowed": False, "cached": False,
                    "error": "robots.txt يمنع الجلب الآلي"}
        if not force:
            cached = self.cached(url)
            if cached is not None:
                self.requests_made.append({"url": url, "host": host, "status": 200,
                                           "robots_allowed": robots, "cached": True})
                return {"url": url, "host": host, "status": 200, "text": cached,
                        "bytes": len(cached.encode()), "robots_allowed": robots,
                        "cached": True, "error": ""}
        wait = self.min_interval - (time.monotonic() - self._last_request.get(host, 0.0))
        if wait > 0:
            time.sleep(wait)
        self._last_request[host] = time.monotonic()
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                # سقف القراءة كان 1,500,000 بايت، فكان يقطع الصفحات الأكبر بصمت.
                # صفحة lang_select عند SQLite نحو 2.5MB، وضاع منها بند LIMIT بالكامل.
                body = response.read(MAX_BYTES).decode("utf-8", "replace")
                status = response.status
            self._cache_path(url).write_text(body, encoding="utf-8")
            result = {"url": url, "host": host, "status": status, "text": body,
                      "bytes": len(body.encode()), "robots_allowed": robots,
                      "cached": False, "error": ""}
        except urllib.error.HTTPError as exc:
            result = {"url": url, "host": host, "status": exc.code, "text": "", "bytes": 0,
                      "robots_allowed": robots, "cached": False, "error": f"HTTP {exc.code}"}
        except Exception as exc:
            result = {"url": url, "host": host, "status": None, "text": "", "bytes": 0,
                      "robots_allowed": robots, "cached": False,
                      "error": f"{type(exc).__name__}: {exc}"}
        self.requests_made.append({"url": url, "host": host, "status": result["status"],
                                   "robots_allowed": robots, "cached": False})
        return result
