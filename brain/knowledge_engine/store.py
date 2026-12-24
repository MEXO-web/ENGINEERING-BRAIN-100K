"""مخزن المعرفة: مصادر ومقاطع وتحقق وسجل عمليات، في قاعدة SQLite واحدة.

المعرفة العامة منفصلة عن ذاكرة الأقسام، ولكل مشروع مساحة معرفة مستقلة،
ومحاولة الوصول لمساحة مشروع آخر تُرفض وتُسجل.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY, url TEXT NOT NULL, title TEXT, author TEXT, published TEXT,
    date_source TEXT, license TEXT, host TEXT, accessed_at TEXT, status TEXT,
    sha256 TEXT, duplicate_of TEXT, project TEXT NOT NULL, notes TEXT
);
CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY, source_id TEXT NOT NULL, ordinal INTEGER, text TEXT NOT NULL,
    sha256 TEXT NOT NULL, project TEXT NOT NULL,
    UNIQUE(source_id, sha256)
);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(chunk_id UNINDEXED, text, title);
CREATE TABLE IF NOT EXISTS fetches (
    id INTEGER PRIMARY KEY AUTOINCREMENT, url TEXT, host TEXT, ts TEXT, status INTEGER,
    bytes INTEGER, robots_allowed INTEGER, cached INTEGER, project TEXT, error TEXT
);
CREATE TABLE IF NOT EXISTS verifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT, claim TEXT, url TEXT, quote TEXT, ts TEXT,
    verdict TEXT, detail TEXT, project TEXT
);
CREATE TABLE IF NOT EXISTS retrievals (
    id INTEGER PRIMARY KEY AUTOINCREMENT, query TEXT, ts TEXT, project TEXT,
    result_count INTEGER, mode TEXT, interpretations TEXT
);
CREATE TABLE IF NOT EXISTS access_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, actor TEXT, action TEXT, target TEXT,
    outcome TEXT, detail TEXT
);
"""


class KnowledgeAccessError(Exception):
    """محاولة وصول غير مصرح بها إلى المعرفة."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class KnowledgeStore:
    def __init__(self, db_path: Path | str, project: str, actor: str = "kb.engine",
                 allowed_projects: tuple[str, ...] | None = None):
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.project = project
        self.actor = actor
        self.allowed = tuple(allowed_projects) if allowed_projects else (project,)
        if project not in self.allowed:
            raise KnowledgeAccessError(
                f"{actor} لا يملك صلاحية الوصول إلى معرفة المشروع {project!r}"
            )
        self.conn = sqlite3.connect(str(self.path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    # ---------- access ----------

    def _check_project(self, project: str, action: str) -> None:
        if project not in self.allowed:
            self.log_access(action, project, "denied", "مشروع خارج الصلاحية")
            raise KnowledgeAccessError(f"لا صلاحية على مشروع {project!r} ({action})")
        self.log_access(action, project, "allowed", "")

    def log_access(self, action: str, target: str, outcome: str, detail: str = "") -> None:
        self.conn.execute(
            "INSERT INTO access_log (ts, actor, action, target, outcome, detail) VALUES (?,?,?,?,?,?)",
            (_now(), self.actor, action, target, outcome, detail),
        )
        self.conn.commit()

    # ---------- sources ----------

    def upsert_source(self, url: str, title: str, text: str, **meta) -> dict:
        source_id = "SRC-" + hashlib.sha256(url.encode()).hexdigest()[:12]
        existing = self.conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
        if existing is not None:
            self.conn.execute(
                "UPDATE sources SET accessed_at = ?, status = ? WHERE id = ?",
                (_now(), meta.get("status", "ok"), source_id),
            )
            self.conn.commit()
            return {"id": source_id, "duplicate": True, "chunks_added": 0,
                    "existing_chunks": self.count_chunks(source_id)}
        self.conn.execute(
            "INSERT INTO sources (id, url, title, author, published, date_source, license, host,"
            " accessed_at, status, sha256, duplicate_of, project, notes)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (source_id, url, title, meta.get("author", ""), meta.get("published", ""),
             meta.get("date_source", "page"), meta.get("license", ""), meta.get("host", ""),
             _now(), meta.get("status", "ok"), hashlib.sha256(text.encode()).hexdigest(),
             None, self.project, meta.get("notes", "")),
        )
        self.conn.commit()
        return {"id": source_id, "duplicate": False}

    def add_chunk(self, source_id: str, ordinal: int, text: str, title: str) -> str | None:
        digest = hashlib.sha256(text.encode()).hexdigest()
        existing = self.conn.execute(
            "SELECT id FROM chunks WHERE source_id = ? AND sha256 = ?", (source_id, digest)
        ).fetchone()
        if existing is not None:
            return None
        chunk_id = f"{source_id}-C{ordinal:03d}"
        self.conn.execute(
            "INSERT INTO chunks (id, source_id, ordinal, text, sha256, project) VALUES (?,?,?,?,?,?)",
            (chunk_id, source_id, ordinal, text, digest, self.project),
        )
        self.conn.execute(
            "INSERT INTO chunks_fts (chunk_id, text, title) VALUES (?,?,?)",
            (chunk_id, text, title or ""),
        )
        self.conn.commit()
        return chunk_id

    def count_chunks(self, source_id: str) -> int:
        row = self.conn.execute("SELECT COUNT(*) AS n FROM chunks WHERE source_id = ?",
                                (source_id,)).fetchone()
        return int(row["n"])

    def sources(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM sources WHERE project = ? ORDER BY accessed_at DESC",
                                 (self.project,)).fetchall()
        return [dict(row) for row in rows]

    def source(self, source_id: str) -> dict | None:
        row = self.conn.execute("SELECT * FROM sources WHERE id = ? AND project = ?",
                                (source_id, self.project)).fetchone()
        return dict(row) if row else None

    # ---------- operations ----------

    def log_fetch(self, url: str, host: str, status: int, nbytes: int,
                  robots_allowed: bool | None, cached: bool, error: str = "") -> None:
        self.conn.execute(
            "INSERT INTO fetches (url, host, ts, status, bytes, robots_allowed, cached, project, error)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (url, host, _now(), status, nbytes,
             None if robots_allowed is None else int(robots_allowed),
             int(cached), self.project, error),
        )
        self.conn.commit()

    def log_verification(self, claim: str, url: str, quote: str, verdict: str, detail: dict) -> None:
        self.conn.execute(
            "INSERT INTO verifications (claim, url, quote, ts, verdict, detail, project)"
            " VALUES (?,?,?,?,?,?,?)",
            (claim, url, quote, _now(), verdict, json.dumps(detail, ensure_ascii=False), self.project),
        )
        self.conn.commit()

    def log_retrieval(self, query: str, count: int, mode: str, interpretations: list[str]) -> None:
        self.conn.execute(
            "INSERT INTO retrievals (query, ts, project, result_count, mode, interpretations)"
            " VALUES (?,?,?,?,?,?)",
            (query, _now(), self.project, count, mode,
             json.dumps(interpretations, ensure_ascii=False)),
        )
        self.conn.commit()

    def fetches(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM fetches WHERE project = ? ORDER BY id",
                                 (self.project,)).fetchall()
        return [dict(row) for row in rows]

    def verifications(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM verifications WHERE project = ? ORDER BY id",
                                 (self.project,)).fetchall()
        return [dict(row) for row in rows]

    def access_entries(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM access_log ORDER BY id").fetchall()
        return [dict(row) for row in rows]
