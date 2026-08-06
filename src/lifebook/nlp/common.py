"""Helpers shared by the two analysis passes, classify (themes/emotions) and entities
(people/places). Kept here so the two stay comparable instead of drifting apart."""

from __future__ import annotations

import unicodedata
from collections import defaultdict


def fold(text: str) -> str:
    # Lowercase and strip accents, so 'Modérée' and 'moderee' compare equal, and so a name
    # written once without its accent still resolves to the same person.
    stripped = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in stripped if not unicodedata.combining(c))
    return stripped.strip().lower()


def _spread(items: list, k: int) -> list:
    """Evenly-spaced pick of k items, preserving the input order (spread, not random)."""
    if k >= len(items):
        return items
    step = len(items) / k
    return [items[int(i * step)] for i in range(k)]


def stratified_sample(rows: list[dict], n: int) -> list[dict]:
    """A spread of ~n entries across entry type and, within each, entry length.

    Deterministic (no randomness), so re-running --sample shows the same entries while you
    tune. Sorting each type bucket by length before spreading guarantees both short and long
    entries appear; era comes along incidentally.
    """
    if n >= len(rows):
        return rows
    buckets: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        buckets[r["type"]].append(r)
    total = len(rows)
    out: list[dict] = []
    for items in buckets.values():
        items.sort(key=lambda r: r["length"])
        k = max(1, round(n * len(items) / total))
        out.extend(_spread(items, k))
    return out
