"""استخراج النص وتقسيمه: عنوان، مؤلف، تاريخ، ترخيص، ومقاطع مربوطة بمصدرها."""
from __future__ import annotations

import html as html_module
import re

TAG = re.compile(r"<[^>]+>")
SCRIPT = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.S | re.I)
META = re.compile(r'<meta[^>]+(?:name|property)=["\']([^"\']+)["\'][^>]+content=["\']([^"\']*)["\']', re.I)


def extract(html: str) -> dict:
    title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    title = html_module.unescape(TAG.sub(" ", title_match.group(1))).strip() if title_match else ""
    meta = {name.lower(): value for name, value in META.findall(html)}
    body = SCRIPT.sub(" ", html)
    body = TAG.sub(" ", body)
    text = html_module.unescape(body)
    text = re.sub(r"\s+", " ", text).strip()
    return {
        "title": title,
        "author": meta.get("author", ""),
        "published": meta.get("article:published_time", meta.get("last-modified", ""))[:10],
        "license": meta.get("license", meta.get("copyright", "")),
        "text": text,
    }


def chunk(text: str, size: int = 700, overlap: int = 120) -> list[str]:
    if not text:
        return []
    pieces: list[str] = []
    start = 0
    while start < len(text):
        piece = text[start:start + size].strip()
        if piece:
            pieces.append(piece)
        start += size - overlap
    return pieces
