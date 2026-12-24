"""المحرك: جمع، تقسيم، استرجاع، تحقق، وثقة — كل عملية مسجلة."""
from __future__ import annotations

from pathlib import Path

from .chunker import chunk, extract
from .confidence import build_answer
from .fetcher import HttpFetcher
from .retriever import Retriever
from .store import KnowledgeStore
from .verifier import EvidenceVerifier

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "knowledge"


class KnowledgeEngine:
    def __init__(self, project: str = "general", actor: str = "kb.engine",
                 db_path: Path | str | None = None,
                 allowed_projects: tuple[str, ...] | None = None,
                 min_interval: float = 1.0):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.project = project
        self.store = KnowledgeStore(db_path or (DATA_DIR / "knowledge.db"), project,
                                    actor=actor, allowed_projects=allowed_projects)
        self.fetcher = HttpFetcher(DATA_DIR / "cache", min_interval_seconds=min_interval)
        self.retriever = Retriever(self.store)
        self.verifier = EvidenceVerifier(self.store, self.fetcher)

    # ---------- collect ----------

    def collect(self, url: str, published: str | None = None, license_hint: str = "",
                note: str = "") -> dict:
        fetched = self.fetcher.fetch(url)
        self.store.log_fetch(url, fetched["host"], fetched["status"] or 0, fetched["bytes"],
                             fetched["robots_allowed"], fetched["cached"], fetched["error"])
        if not fetched["status"] or fetched["status"] >= 400:
            return {"collected": False, "url": url, "status": fetched["status"],
                    "error": fetched["error"], "robots_allowed": fetched["robots_allowed"]}
        page = extract(fetched["text"])
        source = self.store.upsert_source(
            url=url, title=page["title"], text=page["text"],
            author=page["author"], published=published or page["published"],
            date_source="caller" if published else "page",
            license=license_hint or page["license"], host=fetched["host"],
            status="ok", notes=note,
        )
        added = 0
        if not source["duplicate"]:
            for ordinal, piece in enumerate(chunk(page["text"])):
                if self.store.add_chunk(source["id"], ordinal, piece, page["title"]):
                    added += 1
        return {
            "collected": True,
            "url": url,
            "source_id": source["id"],
            "duplicate": source["duplicate"],
            "chunks_added": added,
            "chunks_total": self.store.count_chunks(source["id"]),
            "title": page["title"],
            "published": published or page["published"],
            "license": license_hint or page["license"],
            "robots_allowed": fetched["robots_allowed"],
            "cached": fetched["cached"],
        }

    # ---------- retrieve ----------

    def search(self, query: str, limit: int = 5) -> dict:
        return self.retriever.search(query, limit=limit)

    # ---------- verify ----------

    def verify(self, claim: str, url: str, quote: str | None = None) -> dict:
        return self.verifier.verify(claim, url, quote)

    def answer(self, claim: str, url: str, quote: str | None = None) -> dict:
        verification = self.verify(claim, url, quote)
        return build_answer(claim, verification)

    # ---------- reporting ----------

    def sources(self) -> list[dict]:
        return self.store.sources()

    def request_log(self) -> dict:
        fetches = self.store.fetches()
        hosts: dict[str, int] = {}
        for entry in fetches:
            hosts[entry["host"]] = hosts.get(entry["host"], 0) + 1
        return {"total_requests": len(fetches), "hosts": hosts,
                "fetches": fetches, "verifications": self.store.verifications()}
