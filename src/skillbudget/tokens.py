"""Token counting.

Uses `tiktoken` (cl100k_base) when it's installed for an exact count; otherwise
falls back to a ~4-chars/token heuristic so the tool stays zero-dependency and
fully offline. Claude's tokenizer differs slightly from cl100k, but for *budget*
purposes (relative size, catching bloat) either is more than good enough.
"""

from __future__ import annotations

import functools


@functools.lru_cache(maxsize=1)
def _encoder():
    try:
        import tiktoken
        return tiktoken.get_encoding("cl100k_base")
    except Exception:  # noqa: BLE001 — any failure → heuristic
        return None


def count(text: str) -> int:
    enc = _encoder()
    if enc is not None:
        return len(enc.encode(text, disallowed_special=()))
    # Heuristic: ~4 characters per token (typical for English + markdown/code).
    return max(0, round(len(text) / 4))


def method() -> str:
    return ("tiktoken (cl100k_base, exact)" if _encoder() is not None
            else "estimated (~4 chars/token — `pip install tiktoken` for exact)")
