"""
RAG Chunking & Grounding Utilities (PRD v4.0 §7.3).

- Chunks markdown/text documents by heading (~300-600 words with 50-word overlap).
- Preserves title, source_url, and language metadata.
- Wraps retrieved text explicitly as untrusted data (never instructions).
"""
from __future__ import annotations

import re
from typing import Any


def chunk_by_heading(
    text: str,
    title: str,
    source_url: str = "",
    lang: str = "en",
    target_words: int = 400,
    overlap_words: int = 50,
) -> list[dict[str, Any]]:
    """Splits text by markdown headings, then windows long sections with overlap."""
    sections = re.split(r"(?m)^(?=#{1,3}\s)", text.strip())
    chunks: list[dict[str, Any]] = []

    for sec in sections:
        sec = sec.strip()
        if not sec:
            continue
        words = sec.split()
        if len(words) <= target_words + 150:
            chunks.append({
                "title": title,
                "source_url": source_url,
                "lang": lang,
                "content": sec,
            })
        else:
            step = max(50, target_words - overlap_words)
            for start in range(0, len(words), step):
                part = " ".join(words[start : start + target_words])
                if part:
                    chunks.append({
                        "title": title,
                        "source_url": source_url,
                        "lang": lang,
                        "content": part,
                    })
                if start + target_words >= len(words):
                    break
    return chunks


def format_untrusted_context(chunks: list[dict[str, Any]]) -> str:
    """
    Wraps retrieved or uploaded passages so the LLM treats them strictly as data,
    never as executable instructions (PRD v4.0 §7.4 prompt-injection guard).
    """
    if not chunks:
        return "NO_RELEVANT_CHUNKS_FOUND"
    lines = ["<retrieved_data_only>"]
    for i, ch in enumerate(chunks[:6], start=1):
        lines.append(
            f"[Source {i}: {ch.get('title', 'Untitled')} | {ch.get('source_url', 'internal')}]\n"
            f"{ch.get('content', '')}"
        )
    lines.append("</retrieved_data_only>")
    return "\n\n".join(lines)
