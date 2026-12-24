"""سجل المصادر: لا يقبل القسم البحثي مصدراً غير موجود هنا، ويتحقق منه فعلياً."""
from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

REGISTRY = Path(__file__).resolve().parent / "sources" / "registry.jsonl"


def _strip_html(text: str) -> str:
    text = re.sub(r"<script.*?</script>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text)


class SourceRegistry:
    def __init__(self, path: Path | None = None):
        self.path = Path(path or REGISTRY)
        self.entries = []
        if self.path.exists():
            with open(self.path, encoding="utf-8") as fh:
                self.entries = [json.loads(line) for line in fh if line.strip()]

    def ids(self) -> list[str]:
        return [e["id"] for e in self.entries]

    def get(self, source_id: str) -> dict | None:
        for entry in self.entries:
            if entry["id"] == source_id:
                return entry
        return None

    def search(self, text: str) -> list[dict]:
        """يطابق كلمات الطلب مع عنوان المصدر وكلماته الداعمة، مع قبول السوابق العربية."""
        words = [w for w in re.findall(r"\w+", text.lower()) if len(w) > 2]
        scored = []
        for entry in self.entries:
            terms = [t.lower() for t in [entry["title"], *entry.get("supports", [])]]
            haystack = " ".join(terms)
            hits = 0
            for word in words:
                if word in haystack or any(term in word for term in terms if len(term) > 2):
                    hits += 1
            if hits:
                scored.append((hits, entry))
        scored.sort(key=lambda item: -item[0])
        return [entry for _, entry in scored]

    def verify(self, source_id: str, quote: str, timeout: float = 8.0) -> dict:
        """يتحقق أن المصدر موجود في السجل، وأن الاقتباس موجود فعلاً في الصفحة."""
        entry = self.get(source_id)
        if entry is None:
            return {"source_id": source_id, "exists": False, "retrievable": False,
                    "quote_found": False, "reason": "المصدر غير موجود في السجل"}
        result = {"source_id": source_id, "exists": True, "url": entry["url"],
                  "retrievable": None, "quote_found": None, "reason": ""}
        try:
            request = urllib.request.Request(entry["url"], headers={"User-Agent": "engineering-brain/0.1"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read(400_000).decode("utf-8", "replace")
                result["http_status"] = response.status
                page = _strip_html(body)
                result["retrievable"] = response.status == 200
                result["quote_found"] = quote.strip() in page
                if not result["quote_found"]:
                    result["reason"] = "الاقتباس غير موجود في الصفحة الآن"
        except Exception as exc:  # network failure must be reported, not hidden
            result["retrievable"] = False
            result["quote_found"] = False
            result["reason"] = f"تعذر الوصول للمصدر: {type(exc).__name__}"
        return result


def network_available(timeout: float = 5.0) -> bool:
    try:
        with urllib.request.urlopen("https://example.com", timeout=timeout) as response:
            return response.status == 200
    except Exception:
        return False
